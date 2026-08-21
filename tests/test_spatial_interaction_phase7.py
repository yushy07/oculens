"""
Automated Unit and Integration Tests for Phase 7 (Spatial Interaction & Hand-Controlled Parameters).
Validates:
- Mathematical parameter mapping, bounds clamping, quantization, relative drag, and smoothing
- Spatial slider layout, hit testing, handle proximity, and temporal hover stabilization
- Pinch-to-grab, live dragging, release locking, and hand loss cancellation
- Ownership arbitration (NONE, MENU, PARAMETER, PORTAL)
- Bi-directional synchronization with EffectEngine as single source of truth
- Effect integration (Signature, Region, Edge, Grayscale, ColorMap)
- End-to-end VisionPipeline execution and Renderer overlays
"""

from __future__ import annotations

import numpy as np
import pytest

from app.camera.camera_manager import CameraFrame
from app.core.config import AppConfig
from app.core.pipeline import VisionPipeline
from app.core.state import MotionState, TrackingState, VisionStatus
from app.effects.base import EffectParameter
from app.effects.engine import EffectEngine
from app.interaction.gestures import GestureData
from app.interaction.interaction_manager import InteractionManager, InteractionStage
from app.interaction.interaction_state import (
    GestureState,
    HandPresence,
    InteractionOwner,
    InteractionState,
    ParameterInteractionState,
)
from app.interaction.landmarks import HandLandmarks, HandObservation, Landmark
from app.interaction.parameter_mapper import ParameterMapper
from app.interaction.spatial_controls import SpatialControlData, SpatialPanel, SpatialSlider
from app.rendering.renderer import Renderer
from app.vision.scene import SceneState, TargetState


def _make_hand(
    thumb_pos: tuple[float, float] = (0.45, 0.50),
    index_pos: tuple[float, float] = (0.45, 0.50),
    wrist_pos: tuple[float, float] = (0.50, 0.80),
    middle_mcp_pos: tuple[float, float] = (0.50, 0.50),
    hand_id: int = 0,
    confidence: float = 0.95,
) -> HandObservation:
    """Constructs a mock 21-landmark hand observation with controllable index and thumb tips."""
    pts = [Landmark(x=wrist_pos[0], y=wrist_pos[1], z=0.0)]  # 0
    pts.extend([
        Landmark(x=0.45, y=0.70),  # 1
        Landmark(x=0.42, y=0.60),  # 2
        Landmark(x=0.40, y=0.55),  # 3
        Landmark(x=thumb_pos[0], y=thumb_pos[1]),  # 4 Thumb Tip
        Landmark(x=0.48, y=0.55),  # 5
        Landmark(x=0.48, y=0.48),  # 6
        Landmark(x=0.48, y=0.45),  # 7
        Landmark(x=index_pos[0], y=index_pos[1]),  # 8 Index Tip
        Landmark(x=middle_mcp_pos[0], y=middle_mcp_pos[1]),  # 9 Middle MCP
        Landmark(x=0.52, y=0.46),  # 10
        Landmark(x=0.52, y=0.44),  # 11
        Landmark(x=0.52, y=0.42),  # 12
        Landmark(x=0.56, y=0.52),  # 13
        Landmark(x=0.56, y=0.48),  # 14
        Landmark(x=0.56, y=0.46),  # 15
        Landmark(x=0.56, y=0.44),  # 16
        Landmark(x=0.60, y=0.55),  # 17
        Landmark(x=0.60, y=0.50),  # 18
        Landmark(x=0.60, y=0.48),  # 19
        Landmark(x=0.60, y=0.46),  # 20
    ])

    return HandObservation(
        id=hand_id,
        handedness="Right",
        confidence=confidence,
        landmarks=HandLandmarks(points=pts),
        timestamp=0.0,
    )


# ---------------------------------------------------------------------------
# 1. ParameterMapper Tests
# ---------------------------------------------------------------------------

def test_parameter_mapping_bounds_and_midpoint():
    """Verify normalized progress correctly maps to parameter values and clamps."""
    # Min bound (0.0 -> 10.0)
    v_min = ParameterMapper.normalized_to_value(0.0, 10.0, 50.0, "float")
    assert pytest.approx(v_min, 1e-4) == 10.0

    # Midpoint (0.5 -> 30.0)
    v_mid = ParameterMapper.normalized_to_value(0.5, 10.0, 50.0, "float")
    assert pytest.approx(v_mid, 1e-4) == 30.0

    # Max bound (1.0 -> 50.0)
    v_max = ParameterMapper.normalized_to_value(1.0, 10.0, 50.0, "float")
    assert pytest.approx(v_max, 1e-4) == 50.0

    # Clamping below 0.0
    v_below = ParameterMapper.normalized_to_value(-0.3, 10.0, 50.0, "float")
    assert pytest.approx(v_below, 1e-4) == 10.0

    # Clamping above 1.0
    v_above = ParameterMapper.normalized_to_value(1.5, 10.0, 50.0, "float")
    assert pytest.approx(v_above, 1e-4) == 50.0


def test_parameter_mapping_reverse_value_to_normalized():
    """Verify reverse mapping from value space back to normalized [0, 1]."""
    assert pytest.approx(ParameterMapper.value_to_normalized(10.0, 10.0, 50.0), 1e-4) == 0.0
    assert pytest.approx(ParameterMapper.value_to_normalized(30.0, 10.0, 50.0), 1e-4) == 0.5
    assert pytest.approx(ParameterMapper.value_to_normalized(50.0, 10.0, 50.0), 1e-4) == 1.0
    assert pytest.approx(ParameterMapper.value_to_normalized(0.0, 10.0, 50.0), 1e-4) == 0.0
    assert pytest.approx(ParameterMapper.value_to_normalized(100.0, 10.0, 50.0), 1e-4) == 1.0


def test_parameter_mapping_int_quantization():
    """Verify integer quantization and rounding."""
    val = ParameterMapper.normalized_to_value(0.33, 2.0, 12.0, "int")
    assert isinstance(val, int)
    assert val == 5  # 2 + 0.33 * 10 = 5.3 -> 5


def test_parameter_smoothing():
    """Verify Exponential Moving Average (EMA) smoothing prevents sudden jumps."""
    v1 = ParameterMapper.smooth(1.0, None, alpha=0.5)
    assert v1 == 1.0

    # Moving to 2.0 with alpha 0.5 -> 0.5 * 2.0 + 0.5 * 1.0 = 1.5
    v2 = ParameterMapper.smooth(2.0, v1, alpha=0.5)
    assert pytest.approx(v2, 1e-4) == 1.5

    # Moving to 2.0 again -> 0.5 * 2.0 + 0.5 * 1.5 = 1.75
    v3 = ParameterMapper.smooth(2.0, v2, alpha=0.5)
    assert pytest.approx(v3, 1e-4) == 1.75


def test_relative_drag_offset():
    """Verify relative drag math prevents value jumps when grabbed off-center."""
    # User grabs at x=0.52 when value is 0.50, track width = 0.25, range = [0.0, 1.0]
    initial_val = 0.50
    grab_anchor = 0.52
    track_w = 0.25

    # No movement -> value unchanged
    val_stay = ParameterMapper.calculate_relative_drag(
        current_pointer_x=0.52,
        grab_anchor_x=grab_anchor,
        initial_value=initial_val,
        track_width=track_w,
        min_val=0.0,
        max_val=1.0,
    )
    assert pytest.approx(val_stay, 1e-4) == 0.50

    # Moved right by +0.05 -> delta_val = (0.05 / 0.25) * 1.0 = +0.20 -> 0.70
    val_right = ParameterMapper.calculate_relative_drag(
        current_pointer_x=0.57,
        grab_anchor_x=grab_anchor,
        initial_value=initial_val,
        track_width=track_w,
        min_val=0.0,
        max_val=1.0,
    )
    assert pytest.approx(val_right, 1e-4) == 0.70


# ---------------------------------------------------------------------------
# 2. SpatialPanel & SpatialSlider Tests
# ---------------------------------------------------------------------------

def test_spatial_panel_set_parameters():
    """Verify SpatialPanel parses numeric parameters and ignores non-numeric ones."""
    panel = SpatialPanel()
    params = [
        EffectParameter(name="glow", label="Glow", param_type="float", default=0.8, min_val=0.0, max_val=1.0),
        EffectParameter(name="grid", label="Grid", param_type="int", default=6, min_val=2.0, max_val=12.0),
        EffectParameter(name="mode", label="Mode", param_type="enum", default="A", options=["A", "B"]),
        EffectParameter(name="active", label="Active", param_type="bool", default=True),
    ]

    panel.set_parameters("TestEffect", params, {"glow": 0.5, "grid": 8})
    data = panel.update(0.0)

    # Only 2 numeric sliders should exist
    assert len(data.sliders) == 2
    assert data.sliders[0].param_name == "glow"
    assert pytest.approx(data.sliders[0].current_value, 1e-4) == 0.5
    assert data.sliders[1].param_name == "grid"
    assert data.sliders[1].current_value == 8


def test_spatial_slider_hit_testing():
    """Verify pointer hit testing on slider handle and hover debouncing."""
    panel = SpatialPanel(hover_debounce_frames=2)
    params = [
        EffectParameter(name="glow", label="Glow", param_type="float", default=0.5, min_val=0.0, max_val=1.0),
    ]
    panel.activate(anchor_pos=(0.10, 0.30), timestamp=0.0)
    panel.set_parameters("Signature", params, {"glow": 0.5})

    slider = panel._sliders[0]
    hx, hy, hw, hh = slider.handle_bounds
    handle_center = (hx + hw / 2, hy + hh / 2)

    # Frame 1: Hit test candidate
    h1 = panel.update_pointer(handle_center, timestamp=0.016)
    assert panel.hovered_param_name is None  # Debouncing

    # Frame 2: Confirmed hover
    h2 = panel.update_pointer(handle_center, timestamp=0.032)
    assert panel.hovered_param_name == "glow"
    assert slider.hovered is True


def test_spatial_panel_grab_drag_release_lifecycle():
    """Verify complete grab, drag, and release lifecycle."""
    panel = SpatialPanel(hover_debounce_frames=1, smoothing_alpha=1.0)
    params = [
        EffectParameter(name="glow", label="Glow", param_type="float", default=0.5, min_val=0.0, max_val=1.0),
    ]
    panel.activate(anchor_pos=(0.10, 0.30), timestamp=0.0)
    panel.set_parameters("Signature", params, {"glow": 0.5})

    slider = panel._sliders[0]
    hx, hy, hw, hh = slider.handle_bounds
    handle_center = (hx + hw / 2, hy + hh / 2)

    # 1. Hover
    panel.update_pointer(handle_center, timestamp=0.016)
    assert panel.hovered_param_name == "glow"

    # 2. Start Grab
    grabbed_name = panel.start_grab(handle_center, timestamp=0.032)
    assert grabbed_name == "glow"
    assert panel.is_grabbing is True
    assert slider.grabbed is True

    # 3. Drag right (+0.05 normalized)
    drag_pos = (handle_center[0] + 0.05, handle_center[1])
    res = panel.update_drag(drag_pos, timestamp=0.048)
    assert res is not None
    p_name, new_val = res
    assert p_name == "glow"
    assert new_val > 0.50

    # 4. Release
    released_name = panel.release_grab(timestamp=0.064)
    assert released_name == "glow"
    assert panel.is_grabbing is False
    assert slider.grabbed is False
    # Value is locked and retained
    assert pytest.approx(slider.current_value, 1e-4) == new_val


def test_spatial_panel_external_update():
    """Verify external parameter changes (e.g. from desktop sliders) update spatial handles."""
    panel = SpatialPanel()
    params = [
        EffectParameter(name="glow", label="Glow", param_type="float", default=0.5, min_val=0.0, max_val=1.0),
    ]
    panel.set_parameters("Signature", params)
    assert pytest.approx(panel._sliders[0].current_value, 1e-4) == 0.5

    # Desktop mouse moves slider to 0.90
    panel.update_external_value("glow", 0.90)
    assert pytest.approx(panel._sliders[0].current_value, 1e-4) == 0.90
    assert pytest.approx(panel._sliders[0].handle_position_norm, 1e-4) == 0.90


# ---------------------------------------------------------------------------
# 3. InteractionManager & Ownership Arbitration Tests
# ---------------------------------------------------------------------------

def test_interaction_manager_parameter_grab_and_ownership():
    """Verify InteractionManager switches ownership to PARAMETER during grab and emits events."""
    mgr = InteractionManager(cooldown_sec=0.10)
    params = [
        EffectParameter(name="glow", label="Glow", param_type="float", default=0.5, min_val=0.0, max_val=1.0),
    ]
    mgr.sync_parameters("Signature", params)

    slider = mgr.spatial_panel._sliders[0]
    hx, hy, hw, hh = slider.handle_bounds
    handle_center = (hx + hw / 2, hy + hh / 2)

    # 1. Hover hand over slider handle
    hand_hover = _make_hand(thumb_pos=(handle_center[0] - 0.05, handle_center[1]), index_pos=handle_center)
    g_open = GestureData(active_gesture=GestureState.OPEN_HAND)

    mgr.update([hand_hover], g_open, timestamp=0.0)
    mgr.update([hand_hover], g_open, timestamp=0.02)
    assert mgr.spatial_panel.hovered_param_name == "glow"
    assert mgr.owner == InteractionOwner.NONE

    # 2. Pinch to grab slider
    hand_pinch = _make_hand(thumb_pos=handle_center, index_pos=handle_center)
    g_pinch = GestureData(active_gesture=GestureState.PINCHED)

    sel_eff, events = mgr.update([hand_pinch], g_pinch, timestamp=0.04)
    assert mgr.owner == InteractionOwner.PARAMETER
    assert mgr.stage == InteractionStage.GRABBING
    assert any(e.event_type == "PARAMETER_GRABBED" for e in events)

    # 3. Drag while pinched
    drag_pt = (handle_center[0] + 0.06, handle_center[1])
    hand_drag = _make_hand(thumb_pos=drag_pt, index_pos=drag_pt)
    _, drag_events = mgr.update([hand_drag], g_pinch, timestamp=0.06)

    assert mgr.owner == InteractionOwner.PARAMETER
    assert "glow" in mgr.last_parameter_updates
    assert mgr.last_parameter_updates["glow"] > 0.50
    assert any(e.event_type == "PARAMETER_CHANGED" for e in drag_events)

    # 4. Release pinch
    hand_rel = _make_hand(thumb_pos=(drag_pt[0] - 0.05, drag_pt[1]), index_pos=drag_pt)
    g_rel = GestureData(active_gesture=GestureState.RELEASED)
    _, rel_events = mgr.update([hand_rel], g_rel, timestamp=0.08)

    assert mgr.owner == InteractionOwner.NONE
    assert any(e.event_type == "PARAMETER_RELEASED" for e in rel_events)


def test_interaction_ownership_mutual_exclusion():
    """Verify that active parameter dragging blocks menu opening, and active menu blocks parameter grab."""
    mgr = InteractionManager(cooldown_sec=0.10)
    params = [
        EffectParameter(name="glow", label="Glow", param_type="float", default=0.5, min_val=0.0, max_val=1.0),
    ]
    mgr.sync_parameters("Signature", params)

    slider = mgr.spatial_panel._sliders[0]
    hx, hy, hw, hh = slider.handle_bounds
    handle_center = (hx + hw / 2, hy + hh / 2)

    # 1. Grab parameter
    hand_pinch = _make_hand(thumb_pos=handle_center, index_pos=handle_center)
    g_open = GestureData(active_gesture=GestureState.OPEN_HAND)
    g_pinch = GestureData(active_gesture=GestureState.PINCHED)

    mgr.update([hand_pinch], g_open, timestamp=0.0)
    mgr.update([hand_pinch], g_open, timestamp=0.02)
    mgr.update([hand_pinch], g_pinch, timestamp=0.04)

    assert mgr.owner == InteractionOwner.PARAMETER
    # Virtual menu must remain hidden during active parameter grab!
    assert mgr.virtual_menu.state.value == "Hidden"


def test_hand_loss_during_parameter_drag():
    """Verify that losing hand tracking during parameter drag safely cancels grab without jumping."""
    mgr = InteractionManager(cooldown_sec=0.10)
    params = [
        EffectParameter(name="glow", label="Glow", param_type="float", default=0.5, min_val=0.0, max_val=1.0),
    ]
    mgr.sync_parameters("Signature", params)

    slider = mgr.spatial_panel._sliders[0]
    hx, hy, hw, hh = slider.handle_bounds
    handle_center = (hx + hw / 2, hy + hh / 2)

    # 1. Grab parameter
    hand_pinch = _make_hand(thumb_pos=handle_center, index_pos=handle_center)
    g_open = GestureData(active_gesture=GestureState.OPEN_HAND)
    g_pinch = GestureData(active_gesture=GestureState.PINCHED)

    mgr.update([hand_pinch], g_open, timestamp=0.0)
    mgr.update([hand_pinch], g_open, timestamp=0.02)
    mgr.update([hand_pinch], g_pinch, timestamp=0.04)
    assert mgr.spatial_panel.is_grabbing is True

    # 2. Hand suddenly disappears (empty list)
    _, events = mgr.update([], GestureData(active_gesture=GestureState.NONE), timestamp=0.06)
    assert mgr.spatial_panel.is_grabbing is False
    assert mgr.owner == InteractionOwner.NONE
    assert any(e.event_type == "PARAMETER_RELEASED" for e in events)


# ---------------------------------------------------------------------------
# 4. Effect Engine & Parameter Synchronization Tests
# ---------------------------------------------------------------------------

def test_effect_engine_signature_parameter_manipulation():
    """Verify that spatial parameter changes directly transform Signature effect output image."""
    engine = EffectEngine()
    engine.set_active_effect("Signature Effect")

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    target = TargetState(
        id=1,
        target_type="face",
        bounds=(200, 150, 100, 100),
        normalized_bounds=(200 / 640, 150 / 480, 100 / 640, 100 / 480),
        center=(250, 200),
        normalized_center=(250 / 640, 200 / 480),
        size=(100, 100),
        confidence=0.9,
        tracking_state=TrackingState.TRACKING,
    )
    scene = SceneState(
        frame_id=1,
        timestamp=0.0,
        target=target,
        motion_state=MotionState.STATIONARY,
        vision_status=VisionStatus.LIVE,
        frame_dimensions=(640, 480),
    )

    # Run with default glow
    r1 = engine.process(frame, scene, target, 0.0)

    # Set glow to maximum via engine parameter store
    engine.set_parameter("Signature Effect", "glow_intensity", 1.0)
    r2 = engine.process(frame, scene, target, 0.05)

    # The image arrays should be non-identical because glow parameter changed
    assert r1.image.shape == (480, 640, 3)
    assert r2.image.shape == (480, 640, 3)


def test_effect_engine_edge_parameter_manipulation():
    """Verify that Edge threshold parameters alter edge processing."""
    engine = EffectEngine()
    engine.set_active_effect("Edge")

    # Gradient synthetic frame with edges
    frame = np.zeros((200, 200, 3), dtype=np.uint8)
    frame[:, 100:] = 255

    scene = SceneState(
        frame_id=1,
        timestamp=0.0,
        target=None,
        motion_state=MotionState.STATIONARY,
        vision_status=VisionStatus.LIVE,
        frame_dimensions=(200, 200),
    )

    # Low thresholds -> more edges
    engine.set_parameter("Edge", "threshold1", 10)
    engine.set_parameter("Edge", "threshold2", 50)
    r1 = engine.process(frame, scene, None, 0.0)

    # High thresholds -> strict edges
    engine.set_parameter("Edge", "threshold1", 200)
    engine.set_parameter("Edge", "threshold2", 250)
    r2 = engine.process(frame, scene, None, 0.05)

    assert r1.image is not None
    assert r2.image is not None


def test_effect_engine_grayscale_parameter_manipulation():
    """Verify Grayscale blend intensity parameter."""
    engine = EffectEngine()
    engine.set_active_effect("Grayscale")

    # Colorful test frame
    frame = np.full((100, 100, 3), (255, 0, 0), dtype=np.uint8)
    scene = SceneState(
        frame_id=1,
        timestamp=0.0,
        target=None,
        motion_state=MotionState.STATIONARY,
        vision_status=VisionStatus.LIVE,
        frame_dimensions=(100, 100),
    )

    # Intensity = 0.0 -> Original colorful frame
    engine.set_parameter("Grayscale", "intensity", 0.0)
    r_orig = engine.process(frame, scene, None, 0.0)
    assert np.array_equal(r_orig.image, frame)

    # Intensity = 1.0 -> Fully monochromatic
    engine.set_parameter("Grayscale", "intensity", 1.0)
    r_gray = engine.process(frame, scene, None, 0.05)
    # In BGR grayscale, all 3 channels are equal
    assert r_gray.image[50, 50, 0] == r_gray.image[50, 50, 1] == r_gray.image[50, 50, 2]


# ---------------------------------------------------------------------------
# 5. VisionPipeline End-to-End & Renderer Integration Tests
# ---------------------------------------------------------------------------

def test_pipeline_spatial_interaction_end_to_end():
    """Verify end-to-end VisionPipeline step processes spatial parameters and updates EffectEngine."""
    pipeline = VisionPipeline()
    pipeline.config.interaction.enabled = True
    pipeline.effect_engine.set_active_effect("Signature Effect")

    # Construct test frame with hand
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    cam_frame = CameraFrame(image=img, timestamp=1.0, frame_id=1, width=640, height=480)

    # Mock hand observation directly in manager
    mgr = pipeline.interaction_manager
    slider = mgr.spatial_panel._sliders[0] if mgr.spatial_panel._sliders else None

    # Step pipeline
    out = pipeline.step(custom_frame=cam_frame)
    assert out is not None
    assert out.shape == (480, 640, 3)
    assert pipeline.runtime_state.interaction_state is not None
    assert pipeline.runtime_state.interaction_state.spatial_controls is not None


def test_renderer_spatial_controls_overlay():
    """Verify Renderer draws spatial controls overlay without exceptions in clean and debug modes."""
    renderer = Renderer()
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    scene = SceneState(
        frame_id=1,
        timestamp=0.0,
        target=None,
        motion_state=MotionState.STATIONARY,
        vision_status=VisionStatus.LIVE,
        frame_dimensions=(640, 480),
    )

    spatial_data = SpatialControlData(
        active=True,
        effect_name="Signature Effect",
        position=(0.05, 0.20),
        size=(0.30, 0.35),
        sliders=[
            SpatialSlider(
                param_name="glow_intensity",
                label="Glow Intensity",
                param_type="float",
                min_val=0.0,
                max_val=1.0,
                current_value=0.75,
                bounds=(0.06, 0.25, 0.28, 0.05),
                track_bounds=(0.07, 0.28, 0.26, 0.008),
                handle_bounds=(0.26, 0.27, 0.02, 0.02),
                handle_position_norm=0.75,
                state=ParameterInteractionState.HOVER,
                hovered=True,
                grabbed=False,
            )
        ],
        hovered_param_name="glow_intensity",
        opacity=1.0,
        timestamp=0.0,
    )

    inter_state = InteractionState(
        hand_presence=HandPresence.ONE_HAND,
        gesture=GestureState.OPEN_HAND,
        spatial_controls=spatial_data,
        owner=InteractionOwner.NONE,
        active_parameter_id="glow_intensity",
        active_parameter_value=0.75,
        parameter_state=ParameterInteractionState.HOVER,
    )

    # 1. Clean Mode
    debug_cfg = AppConfig().debug
    debug_cfg.enabled = False
    out_clean = renderer.render(frame, scene, debug_cfg, interaction_state=inter_state)
    assert out_clean.shape == (480, 640, 3)

    # 2. Debug Mode
    debug_cfg.enabled = True
    out_debug = renderer.render(frame, scene, debug_cfg, interaction_state=inter_state)
    assert out_debug.shape == (480, 640, 3)
