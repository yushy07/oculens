"""
Pipeline Coordinator for Oculens.
Coordinates the frame lifecycle across capture, detection, tracking, motion analysis,
hand vision, geometry solving, portal lifecycle, gesture interaction, spatial intensity calculation,
effect transformation, and rendering. Measures per-stage performance timings.
"""

from __future__ import annotations

import collections
import logging
import math
import time
from typing import Deque, Optional

import numpy as np

from app.camera.camera_manager import CameraFrame, CameraManager
from app.camera.frame_manager import FrameManager
from app.core.config import AppConfig
from app.core.state import (
    CameraStatus,
    MotionState,
    RuntimeState,
    StageTimings,
    TrackingState,
    VisionStatus,
)
from app.effects.engine import EffectEngine
from app.effects.showcase_filters import SHOWCASE_EFFECT_NAMES
from app.interaction.filter_carousel import FilterCarousel
from app.interaction.hand_detector import AsyncHandDetector, BaseHandDetector, MediaPipeHandDetector, NullHandDetector
from app.interaction.gestures import GestureRecognizer
from app.interaction.intensity import InteractionIntensityCalculator
from app.interaction.interaction_geometry import GeometrySolver
from app.interaction.interaction_manager import InteractionManager
from app.interaction.interaction_state import (
    GestureState,
    InteractionContext,
    InteractionState,
    ParameterInteractionState,
)
from app.interaction.portal_state import PortalLifecycleManager
from app.rendering.renderer import Renderer
from app.spatial.context import SpatialContext
from app.spatial.portal import SpatialPortal
from app.spatial.world import SpatialWorld
from app.vision.detector import AsyncDetector, BaseDetector, FaceDetector
from app.vision.motion import MotionAnalyzer
from app.vision.scene import SceneState, TargetState
from app.vision.tracker import TargetTracker

logger = logging.getLogger(__name__)


class VisionPipeline:
    """Coordinates real-time sequential vision, interaction, spatial world, and rendering stages."""

    def __init__(self, config: Optional[AppConfig] = None, showcase_mode: bool = False) -> None:
        self.config = config if config is not None else AppConfig()
        self.showcase_mode = showcase_mode

        # Pipeline components
        self.camera_manager = CameraManager(
            device_index=self.config.camera.device_index,
            width=self.config.camera.width,
            height=self.config.camera.height,
            target_fps=self.config.camera.target_fps,
        )
        self.frame_manager = FrameManager(
            process_width=self.config.vision.process_width,
            process_height=self.config.vision.process_height,
        )
        base_face_detector: BaseDetector = FaceDetector(
            process_max_dim=480,
            score_threshold=self.config.vision.min_confidence,
        )
        self.detector = (
            AsyncDetector(base_face_detector, max_inference_fps=12.0)
            if self.showcase_mode
            else base_face_detector
        )
        self.tracker = TargetTracker(
            smoothing_factor=self.config.vision.smoothing_factor,
            reacquire_timeout_sec=self.config.vision.reacquire_timeout_sec,
        )
        self.motion_analyzer = MotionAnalyzer()

        # Interaction subsystem (Phases 1-8)
        try:
            base_hand_detector: BaseHandDetector = MediaPipeHandDetector(max_hands=self.config.interaction.max_hands)
            self.hand_detector = (
                AsyncHandDetector(base_hand_detector, max_inference_fps=30.0)
                if self.showcase_mode
                else base_hand_detector
            )
        except Exception as e:
            logger.warning(f"Could not load MediaPipeHandDetector, falling back to NullHandDetector: {e}")
            self.hand_detector = NullHandDetector()

        self.gesture_recognizer = GestureRecognizer()
        self.geometry_solver = GeometrySolver(
            min_distance=0.10,
            min_width=0.22,
            geometry_scale=1.12,
            base_smoothing=0.22,
            reject_below_min_distance=True,
            adaptive_hand_height=True,
        )
        self.portal_lifecycle = PortalLifecycleManager()
        self.interaction_manager = InteractionManager(showcase_mode=self.showcase_mode)
        self.intensity_calculator = InteractionIntensityCalculator()

        # Phase 10: Spatial Interaction Lab World
        self.spatial_world = SpatialWorld(populate_default=not self.showcase_mode)

        self.effect_engine = EffectEngine()
        self.filter_carousel = FilterCarousel(SHOWCASE_EFFECT_NAMES)

        # Restore persisted selection while mapping older portal names into the
        # new camera-first collection.
        saved_effect_aliases = {
            "Original Portal": "Portal Original",
            "Grayscale": "Portal High Contrast Mono",
            "Grayscale Portal": "Portal High Contrast Mono",
            "Edge": "Portal Sketch",
            "Edge Portal": "Portal Sketch",
            "Color Map": "Portal Thermal",
            "Color Map Portal": "Portal Thermal",
        }
        requested_effect = self.config.effects.active_effect
        if self.showcase_mode:
            requested_effect = saved_effect_aliases.get(requested_effect, requested_effect)
            if requested_effect not in SHOWCASE_EFFECT_NAMES:
                requested_effect = "Portal Original"
            self.filter_carousel.set_current(requested_effect)
            self.config.effects.active_effect = requested_effect
        self.effect_engine.set_active_effect(requested_effect)
        for effect_name, values in self.config.effects.parameters.items():
            if effect_name in self.effect_engine.get_available_effects():
                for param_name, value in values.items():
                    self.effect_engine.set_parameter(effect_name, param_name, value)

        self.renderer = Renderer()


        # Runtime state and performance metrics
        self.runtime_state = RuntimeState()
        self.stage_timings = StageTimings()
        self.last_target: Optional[TargetState] = None

        # FPS calculation over sliding window of frame timestamps
        self._timestamp_history: Deque[float] = collections.deque(maxlen=30)
        self._frame_count: int = 0

    def start_camera(self) -> bool:
        """Starts the physical camera device."""
        self.runtime_state.camera_status = CameraStatus.CONNECTING
        success = self.camera_manager.start()
        if success:
            self.runtime_state.camera_status = CameraStatus.LIVE
            self.runtime_state.vision_status = VisionStatus.LIVE
            self.runtime_state.error_message = None
            logger.info("Camera started successfully.")
            return True
        else:
            self.runtime_state.camera_status = CameraStatus.ERROR
            self.runtime_state.vision_status = VisionStatus.CAMERA_ERROR
            self.runtime_state.error_message = self.camera_manager.last_error or "Failed to open camera."
            logger.error(f"Camera start failed: {self.runtime_state.error_message}")
            return False

    def stop_camera(self) -> None:
        """Stops the camera device and clears frame state."""
        self.camera_manager.stop()
        self.frame_manager.clear()
        self.tracker.reset()
        if hasattr(self.detector, "reset"):
            self.detector.reset()
        self.motion_analyzer.reset()
        if hasattr(self.hand_detector, "reset"):
            self.hand_detector.reset()
        self.gesture_recognizer.reset()
        self.geometry_solver.reset()
        self.portal_lifecycle.reset()
        self.interaction_manager.reset()
        self.intensity_calculator.reset()
        self.spatial_world.reset()
        self.effect_engine.reset_active_effect()
        self.runtime_state.camera_status = CameraStatus.DISCONNECTED
        self.runtime_state.vision_status = VisionStatus.IDLE
        self.runtime_state.tracking_state = TrackingState.NO_TARGET
        self.runtime_state.target_detected = False
        self.runtime_state.interaction_state = None
        self.runtime_state.portal_state = None
        self.runtime_state.interaction_context = None
        self.runtime_state.spatial_world = None
        self.runtime_state.spatial_object_count = 0
        self.runtime_state.active_spatial_object_id = None
        self.runtime_state.spatial_owner_id = None
        self.runtime_state.spatial_operation = None


    def step(self, custom_frame: Optional[CameraFrame] = None) -> Optional[np.ndarray]:
        """
        Executes one complete pipeline step:
        Capture -> Face Detect/Track -> Hand Vision -> Gestures -> Geometry -> Portal -> Gesture Menu -> Spatial Intensity -> Effect -> Render.
        Returns the final rendered BGR numpy array, or None if no frame is available.
        """
        t_total_start = time.perf_counter()

        # 1. Capture Stage
        t_cap_start = time.perf_counter()
        if custom_frame is not None:
            frame = custom_frame
            self.runtime_state.camera_status = CameraStatus.LIVE
        else:
            if not self.camera_manager.is_running:
                return None
            frame = self.camera_manager.read_frame()

        t_cap_end = time.perf_counter()
        self.stage_timings.capture_ms = (t_cap_end - t_cap_start) * 1000.0

        if frame is None:
            if custom_frame is None and not self.camera_manager.is_running:
                self.runtime_state.camera_status = CameraStatus.ERROR
                self.runtime_state.vision_status = VisionStatus.CAMERA_ERROR
                self.runtime_state.error_message = self.camera_manager.last_error
            return None

        self.frame_manager.update_frame(frame)
        self._frame_count += 1
        self.runtime_state.frame_count = self._frame_count

        now = frame.timestamp
        self._timestamp_history.append(now)
        if len(self._timestamp_history) > 1:
            dt = self._timestamp_history[-1] - self._timestamp_history[0]
            if dt > 0.001:
                self.runtime_state.measured_fps = (len(self._timestamp_history) - 1) / dt

        orig_image = frame.image
        if self.showcase_mode and custom_frame is None:
            # Selfie-style mirroring makes the portal follow the user's hands
            # naturally, matching the reference interaction.
            orig_image = np.ascontiguousarray(orig_image[:, ::-1])
        fh, fw = orig_image.shape[:2]

        # 2. Vision Detection & Tracking Stage (Face)
        t_det_start = time.perf_counter()
        detection = None
        detection_interval = max(1, self.config.vision.detection_interval)
        if self.showcase_mode:
            # Async wrapper self-throttles; polling every display frame lets a
            # completed result reach the tracker immediately without blocking.
            should_detect = True
        else:
            should_detect = (
                self._frame_count % detection_interval == 0
                or self.tracker.current_state in (TrackingState.NO_TARGET, TrackingState.LOST, TrackingState.UNCERTAIN)
            )

        if should_detect:
            # Run detection on downscaled view with single-target temporal association
            detection = self.detector.detect(orig_image, tracked_bounds=self.tracker.current_bounds)

        t_det_end = time.perf_counter()
        self.stage_timings.detection_ms = (t_det_end - t_det_start) * 1000.0

        t_track_start = time.perf_counter()
        target: Optional[TargetState] = self.tracker.update(detection, now, fw, fh)
        t_track_end = time.perf_counter()
        self.stage_timings.tracking_ms = (t_track_end - t_track_start) * 1000.0

        # 3. Hand Vision, Gestures, Geometry, Portal, Menu & Spatial Parameter Controls (Phases 1-8)
        interaction_state = None
        portal_state = None
        interaction_context = None
        motion_int = 0.0
        inter_int = 0.0

        if self.config.interaction.enabled:
            # Hand Detection
            t_hand_start = time.perf_counter()
            hand_observations = self.hand_detector.detect(orig_image, now)
            t_hand_end = time.perf_counter()
            self.stage_timings.hand_detection_ms = (t_hand_end - t_hand_start) * 1000.0

            # Gesture Recognition
            t_gest_start = time.perf_counter()
            gesture_data = self.gesture_recognizer.update(hand_observations, now)

            carousel_action = self.filter_carousel.update(
                gesture_data.pinch_started_hands,
                now,
            ) if self.showcase_mode else None
            if carousel_action is not None:
                self.effect_engine.set_active_effect(carousel_action.effect_name)
                self.config.effects.active_effect = carousel_action.effect_name

            # Sync active effect parameters to Spatial Controls
            active_effect_inst = self.effect_engine.get_active_effect()
            active_params = self.effect_engine.get_parameters_for_active_effect()
            active_values = self.effect_engine._parameter_store.get(active_effect_inst.name, {})
            self.interaction_manager.sync_parameters(active_effect_inst.name, active_params, active_values)

            # Get current portal transform metrics for baseline capture
            prev_geom = self.portal_lifecycle._last_valid_geometry
            curr_p_center = prev_geom.center if prev_geom else (0.5, 0.5)
            curr_p_scale = prev_geom.scale if prev_geom else 1.0
            curr_p_rot = prev_geom.rotation_deg if prev_geom else 0.0
            curr_p_w = prev_geom.width if prev_geom else 0.35
            curr_p_h = prev_geom.height if prev_geom else 0.21

            # Update Interaction Manager & Two-Hand Controller (Phases 6, 7 & 8)
            is_portal_active = bool(self.portal_lifecycle._opacity > 0.01)
            selected_effect, _ = self.interaction_manager.update(
                hand_observations,
                gesture_data,
                now,
                portal_active=is_portal_active,
                portal_center=curr_p_center,
                portal_scale=curr_p_scale,
                portal_rotation=curr_p_rot,
                portal_width=curr_p_w,
                portal_height=curr_p_h,
            )
            if selected_effect is not None:
                self.effect_engine.set_active_effect(selected_effect)
                self.config.effects.active_effect = selected_effect

            # Apply any parameter updates from spatial dragging to EffectEngine
            for p_name, p_val in self.interaction_manager.last_parameter_updates.items():
                self.effect_engine.set_parameter(self.effect_engine.active_effect_name, p_name, p_val)
                if self.effect_engine.active_effect_name not in self.config.effects.parameters:
                    self.config.effects.parameters[self.effect_engine.active_effect_name] = {}
                self.config.effects.parameters[self.effect_engine.active_effect_name][p_name] = p_val

            two_hand_state = self.interaction_manager.two_hand_state

            # Virtual Geometry Solver (Phase 3 & Phase 8 Two-Hand Transform)
            two_hand_tf = None if self.showcase_mode else (two_hand_state.transform if two_hand_state is not None else None)
            interaction_geometry = self.geometry_solver.solve(
                hand_observations,
                now,
                two_hand_transform=two_hand_tf,
            )

            # Portal Lifecycle Management (Phase 4, 8 & 9)
            portal_state = self.portal_lifecycle.update(interaction_geometry, now)

            t_gest_end = time.perf_counter()
            self.stage_timings.gesture_ms = (t_gest_end - t_gest_start) * 1000.0
            self.stage_timings.portal_geometry_ms = 0.0

            # Phase 9: Compute interaction and motion intensity
            t_inter_start = time.perf_counter()
            speed_metric = portal_state.speed * fw if portal_state.active else 0.0
            if speed_metric < 1.0 and two_hand_state is not None and two_hand_state.both_visible:
                speed_metric = math.hypot(two_hand_state.midpoint_velocity[0], two_hand_state.midpoint_velocity[1]) * fw

            conf = gesture_data.confidence if gesture_data else 1.0
            motion_int, inter_int = self.intensity_calculator.update(
                speed=speed_metric,
                gesture=gesture_data.active_gesture if gesture_data else GestureState.NONE,
                pinch_amount=gesture_data.pinch_amount if gesture_data else 0.0,
                confidence=conf,
                timestamp=now,
            )
            t_inter_end = time.perf_counter()
            self.stage_timings.interaction_ms = (t_inter_end - t_inter_start) * 1000.0

            # Build InteractionState with Phase 6 Menu, Phase 7 Spatial Controls, & Phase 8 Two-Hand Telemetry
            menu_data = self.interaction_manager.virtual_menu.update(now)
            spatial_data = self.interaction_manager.spatial_panel.update(now)

            active_param_id = (
                self.interaction_manager.spatial_panel.grabbed_param_name
                or self.interaction_manager.spatial_panel.hovered_param_name
            )
            if self.interaction_manager.spatial_panel.is_grabbing:
                param_st = ParameterInteractionState.DRAGGING
            elif self.interaction_manager.spatial_panel.hovered_param_name is not None:
                param_st = ParameterInteractionState.HOVER
            else:
                param_st = ParameterInteractionState.NORMAL

            interaction_state = InteractionState.from_observations(
                hands=hand_observations,
                gesture=gesture_data.active_gesture if gesture_data else GestureState.NONE,
                active_hand_id=gesture_data.active_hand_id if gesture_data else None,
                gesture_data=gesture_data,
                geometry=interaction_geometry,
                menu_state=self.interaction_manager.menu_state,
                pointer_position=self.interaction_manager.pointer_position,
                hovered_item=self.interaction_manager.virtual_menu.hovered_item_id,
                selected_item=self.interaction_manager.virtual_menu.selected_item_id,
                menu_data=menu_data,
                owner=self.interaction_manager.owner,
                spatial_controls=spatial_data,
                active_parameter_id=active_param_id,
                active_parameter_value=spatial_data.active_parameter_value,
                parameter_state=param_st,
                two_hand_state=two_hand_state,
                timestamp=now,
            )

            # Build standardized Phase 9 InteractionContext
            left_h = None
            right_h = None
            if two_hand_state is not None:
                left_h = two_hand_state.left_hand
                right_h = two_hand_state.right_hand

            interaction_context = InteractionContext(
                hand_count=len(hand_observations),
                left_hand=left_h,
                right_hand=right_h,
                gesture_state=gesture_data.active_gesture if gesture_data else GestureState.NONE,
                two_hand_state=two_hand_state,
                portal=portal_state,
                interaction_owner=self.interaction_manager.owner,
                interaction_intensity=inter_int,
                motion_intensity=motion_int,
                pinch_amount=gesture_data.pinch_amount if gesture_data else 0.0,
                pointer_position=self.interaction_manager.pointer_position,
                state=interaction_state,
                geometry=interaction_geometry,
                timestamp=now,
            )

            # Phase 10: Spatial Interaction Lab World Update
            t_spat_start = time.perf_counter()
            spatial_context = SpatialContext(
                scene_state=None,
                hand_observations=hand_observations,
                gesture_state=gesture_data.active_gesture if gesture_data else GestureState.NONE,
                gesture_data=gesture_data,
                interaction_state=interaction_state,
                interaction_context=interaction_context,
                pointer_position=self.interaction_manager.pointer_position,
                timestamp=now,
                delta_time=0.016,
                frame_dimensions=(fw, fh),
            )
            self.spatial_world.update(spatial_context)

            # Apply any parameter updates from Spatial Controls to EffectEngine
            for p_name, p_val in self.spatial_world.last_parameter_updates.items():
                self.effect_engine.set_parameter(self.effect_engine.active_effect_name, p_name, p_val)
                if self.effect_engine.active_effect_name not in self.config.effects.parameters:
                    self.config.effects.parameters[self.effect_engine.active_effect_name] = {}
                self.config.effects.parameters[self.effect_engine.active_effect_name][p_name] = p_val

            # Use active portal from SpatialWorld if active and present
            active_spatial_portal = self.spatial_world.active_object
            if active_spatial_portal is not None and isinstance(active_spatial_portal, SpatialPortal) and active_spatial_portal.active:
                portal_state = active_spatial_portal.to_portal_state(now)
                interaction_context.portal = portal_state

            t_spat_end = time.perf_counter()
            self.stage_timings.spatial_update_ms = (t_spat_end - t_spat_start) * 1000.0

            self.runtime_state.interaction_state = interaction_state
            self.runtime_state.portal_state = portal_state
            self.runtime_state.interaction_context = interaction_context
            self.runtime_state.interaction_intensity = inter_int
            self.runtime_state.motion_intensity = motion_int
            self.runtime_state.pinch_amount = gesture_data.pinch_amount if gesture_data else 0.0

            # Spatial World Telemetry
            self.runtime_state.spatial_world = self.spatial_world
            self.runtime_state.spatial_object_count = len(self.spatial_world.objects)
            self.runtime_state.active_spatial_object_id = self.spatial_world.active_object_id
            self.runtime_state.spatial_owner_id = self.spatial_world.current_session.owner_id if self.spatial_world.current_session else None
            self.runtime_state.spatial_operation = self.spatial_world.current_session.operation.value if self.spatial_world.current_session else None
        else:
            self.stage_timings.hand_detection_ms = 0.0
            self.stage_timings.gesture_ms = 0.0
            self.stage_timings.portal_geometry_ms = 0.0
            self.stage_timings.interaction_ms = 0.0
            self.stage_timings.spatial_update_ms = 0.0
            self.runtime_state.interaction_state = None
            self.runtime_state.portal_state = None
            self.runtime_state.interaction_context = None
            self.runtime_state.spatial_world = self.spatial_world
            self.runtime_state.spatial_object_count = len(self.spatial_world.objects)

        # 4. Motion & Scene State
        t_motion_start = time.perf_counter()
        motion_state = self.motion_analyzer.analyze(target, now)

        self.last_target = target
        if target is not None:
            self.runtime_state.target_detected = True
            self.runtime_state.target_confidence = target.confidence
            self.runtime_state.tracking_state = target.tracking_state
            self.runtime_state.motion_state = motion_state
            if target.tracking_state == TrackingState.UNCERTAIN:
                self.runtime_state.vision_status = VisionStatus.TRACKING_UNCERTAIN
            else:
                self.runtime_state.vision_status = VisionStatus.LIVE
        else:
            self.runtime_state.target_detected = False
            self.runtime_state.target_confidence = 0.0
            self.runtime_state.tracking_state = self.tracker.current_state
            self.runtime_state.motion_state = MotionState.STATIONARY
            self.runtime_state.vision_status = VisionStatus.TARGET_NOT_FOUND

        scene_state = SceneState(
            frame_id=self._frame_count,
            timestamp=now,
            target=target,
            motion_state=motion_state,
            vision_status=self.runtime_state.vision_status,
            frame_dimensions=(fw, fh),
        )
        t_motion_end = time.perf_counter()
        self.stage_timings.geometry_ms = (t_motion_end - t_motion_start) * 1000.0

        # 5. Effect Engine Stage
        t_eff_start = time.perf_counter()
        self.runtime_state.active_experiment = self.effect_engine.active_effect_name
        frame_result = self.effect_engine.process(
            orig_image,
            scene_state,
            target,
            now,
            interaction_state=interaction_state,
            portal_state=portal_state,
            interaction_context=interaction_context,
            motion_intensity=motion_int,
            interaction_intensity=inter_int,
            spatial_world=self.spatial_world,
        )
        t_eff_end = time.perf_counter()
        self.stage_timings.effect_ms = (t_eff_end - t_eff_start) * 1000.0

        # Record particle count / trail metadata in runtime state if present
        if "particle_count" in frame_result.metadata:
            self.runtime_state.particle_count = frame_result.metadata["particle_count"]
        if "trail_length" in frame_result.metadata:
            self.runtime_state.trail_length = frame_result.metadata["trail_length"]

        # 6. Rendering & Presentation Stage
        t_rnd_start = time.perf_counter()
        rendered = self.renderer.render(
            frame=frame_result.image,
            scene_state=scene_state,
            debug_config=self.config.debug,
            timings=self.stage_timings,
            interaction_state=interaction_state,
            portal_state=portal_state,
            interaction_context=interaction_context,
            measured_fps=self.runtime_state.measured_fps,
            spatial_world=None if self.showcase_mode else self.spatial_world,
            showcase_effect_name=self.effect_engine.active_effect_name if self.showcase_mode else None,
            showcase_message=self.filter_carousel.message(now) if self.showcase_mode else None,
        )
        t_rnd_end = time.perf_counter()
        self.stage_timings.render_ms = (t_rnd_end - t_rnd_start) * 1000.0

        t_total_end = time.perf_counter()
        self.stage_timings.total_frame_ms = (t_total_end - t_total_start) * 1000.0
        self.runtime_state.timings = self.stage_timings

        return rendered
