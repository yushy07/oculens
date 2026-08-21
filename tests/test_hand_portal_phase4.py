"""
Automated unit and integration tests for Phase 4 (Hand-Controlled Portal).
Validates portal lifecycle, activation ramp, hand-loss grace period, deactivation fade-out,
perspective mapping, styling palettes, parameters, and VisionPipeline integration.
"""

import numpy as np

from app.camera.camera_manager import CameraFrame
from app.core.config import AppConfig
from app.core.pipeline import VisionPipeline
from app.core.state import MotionState, VisionStatus
from app.effects.base import EffectContext
from app.effects.engine import EffectEngine
from app.effects.hand_portal import HandPortalEffect
from app.interaction.interaction_geometry import (
    InteractionGeometry,
    create_virtual_quad,
)
from app.interaction.landmarks import HandLandmarks, HandObservation, Landmark
from app.interaction.portal_state import PortalLifecycleManager, PortalState
from app.vision.scene import SceneState


def _make_hand(
    hand_id: int,
    handedness: str,
    index_tip: tuple[float, float],
    confidence: float = 0.9,
) -> HandObservation:
    """Helper to create a HandObservation with 21 landmarks and a specified index fingertip (idx 8)."""
    points = [Landmark(x=0.5, y=0.5) for _ in range(21)]
    points[8] = Landmark(x=index_tip[0], y=index_tip[1])
    return HandObservation(
        id=hand_id,
        handedness=handedness,
        confidence=confidence,
        landmarks=HandLandmarks(points=points),
        timestamp=1.0,
    )


def test_portal_lifecycle_activation_and_ramp():
    mgr = PortalLifecycleManager(fade_in_duration=0.2, fade_out_duration=0.3, grace_period_sec=0.4)

    quad = create_virtual_quad(center=(0.5, 0.5), width=0.4, height=0.24)
    geom = InteractionGeometry(
        center=(0.5, 0.5),
        width=0.4,
        height=0.24,
        rotation_deg=0.0,
        scale=1.0,
        aspect_ratio=0.6,
        quad=quad,
        valid=True,
        timestamp=1.0,
    )

    # Frame 1: Valid geometry
    state1 = mgr.update(geom, timestamp=1.0)
    assert state1.active is True
    assert state1.opacity > 0.0
    assert state1.geometry is geom

    # Frame 2: 0.2s later (should reach full opacity 1.0)
    state2 = mgr.update(geom, timestamp=1.20)
    assert state2.active is True
    assert abs(state2.opacity - 1.0) < 1e-4


def test_portal_lifecycle_grace_period_and_fade_out():
    mgr = PortalLifecycleManager(fade_in_duration=0.1, fade_out_duration=0.2, grace_period_sec=0.3)

    quad = create_virtual_quad(center=(0.5, 0.5), width=0.4, height=0.24)
    geom = InteractionGeometry(
        center=(0.5, 0.5),
        width=0.4,
        height=0.24,
        rotation_deg=0.0,
        scale=1.0,
        aspect_ratio=0.6,
        quad=quad,
        valid=True,
        timestamp=1.0,
    )

    # Activate fully
    mgr.update(geom, timestamp=1.0)
    mgr.update(geom, timestamp=1.1)

    # Hand disappears (invalid geometry)
    invalid_geom = InteractionGeometry(
        center=(0.5, 0.5),
        width=0.0,
        height=0.0,
        rotation_deg=0.0,
        scale=0.0,
        aspect_ratio=0.6,
        quad=quad,
        valid=False,
        timestamp=1.15,
    )

    # 1. Inside grace period (t = 1.25, 0.15s after loss < 0.3s grace period)
    state_grace = mgr.update(invalid_geom, timestamp=1.25)
    assert state_grace.active is True
    assert state_grace.geometry is not None
    assert abs(state_grace.opacity - 1.0) < 1e-4

    # 2. After grace period (t = 1.55, 0.45s after loss > 0.3s grace period)
    state_fading = mgr.update(invalid_geom, timestamp=1.55)
    assert state_fading.opacity < 1.0

    # 3. Fully expired (t = 2.0)
    state_expired = mgr.update(invalid_geom, timestamp=2.0)
    assert state_expired.active is False
    assert state_expired.opacity == 0.0


def test_hand_portal_effect_processing():
    effect = HandPortalEffect()
    assert effect.name == "Hand Portal"
    assert len(effect.get_parameters()) >= 4

    frame = np.full((480, 640, 3), 100, dtype=np.uint8)
    quad = create_virtual_quad(center=(0.5, 0.5), width=0.4, height=0.24)
    geom = InteractionGeometry(
        center=(0.5, 0.5),
        width=0.4,
        height=0.24,
        rotation_deg=0.0,
        scale=1.0,
        aspect_ratio=0.6,
        quad=quad,
        valid=True,
        timestamp=1.0,
    )

    portal_state = PortalState(
        active=True,
        geometry=geom,
        opacity=1.0,
        stability=1.0,
        timestamp=1.0,
    )

    scene_state = SceneState(
        frame_id=1,
        timestamp=1.0,
        target=None,
        motion_state=MotionState.STATIONARY,
        vision_status=VisionStatus.LIVE,
        frame_dimensions=(640, 480),
    )

    context = EffectContext(
        frame=frame,
        scene_state=scene_state,
        target=None,
        parameters={"portal_content": "Thermal Vision", "zoom_factor": 1.2, "border_style": "Cyan Glow"},
        timestamp=1.0,
        portal_state=portal_state,
    )

    result = effect.process(context)
    assert result.image is not None
    assert result.image.shape == (480, 640, 3)
    assert result.metadata.get("portal_active") is True


def test_hand_portal_content_modes():
    effect = HandPortalEffect()
    frame = np.full((240, 320, 3), 120, dtype=np.uint8)
    quad = create_virtual_quad(center=(0.5, 0.5), width=0.5, height=0.3)
    geom = InteractionGeometry(
        center=(0.5, 0.5),
        width=0.5,
        height=0.3,
        rotation_deg=15.0,
        scale=1.0,
        aspect_ratio=0.6,
        quad=quad,
        valid=True,
        timestamp=1.0,
    )
    portal_state = PortalState(active=True, geometry=geom, opacity=1.0, timestamp=1.0)
    scene = SceneState(
        frame_id=1,
        timestamp=1.0,
        target=None,
        motion_state=MotionState.STATIONARY,
        vision_status=VisionStatus.LIVE,
        frame_dimensions=(320, 240),
    )

    for mode in ["Live Feed", "Mirror Feed", "Thermal Vision", "Edge Portal", "Cyberpunk Color"]:
        ctx = EffectContext(
            frame=frame,
            scene_state=scene,
            target=None,
            parameters={"portal_content": mode},
            timestamp=1.0,
            portal_state=portal_state,
        )
        res = effect.process(ctx)
        assert res.image is not None
        assert res.image.shape == (240, 320, 3)


def test_hand_portal_in_effect_engine():
    engine = EffectEngine()
    available = engine.get_available_effects()
    assert "Hand Portal" in available

    success = engine.set_active_effect("Hand Portal")
    assert success is True
    assert engine.active_effect_name == "Hand Portal"

    params = engine.get_parameters_for_active_effect()
    param_names = [p.name for p in params]
    assert "portal_content" in param_names
    assert "zoom_factor" in param_names
    assert "border_style" in param_names


def test_pipeline_integration_with_hand_portal():
    config = AppConfig()
    config.interaction.enabled = True
    pipeline = VisionPipeline(config)
    pipeline.effect_engine.set_active_effect("Hand Portal")

    # Create dummy camera frame
    img = np.full((480, 640, 3), 50, dtype=np.uint8)
    cam_frame = CameraFrame(image=img, timestamp=1.0, frame_id=1, width=640, height=480)

    rendered = pipeline.step(custom_frame=cam_frame)
    assert rendered is not None
    assert rendered.shape == (480, 640, 3)
    assert pipeline.runtime_state.active_experiment == "Hand Portal"
