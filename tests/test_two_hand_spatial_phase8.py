"""
Automated Unit and Integration Tests for Phase 8: Advanced Two-Hand Spatial Control.
Validates:
- Two-hand detection, left/right hand pairing, and identity stability.
- Hand crossing stability without identity flip.
- Stabilization state transitions (Candidate -> Ready).
- Midpoint, distance, and angle calculation.
- Relative translation mapping (M_current - M_0).
- Relative scale mapping (D_current / D_0) and min/max scale clamping.
- Relative rotation mapping and angle unwrapping across +/-180 boundary.
- Combined translation + scale + rotation transform.
- Interaction baseline management (prevention of jumps on interaction start).
- Viewport boundary soft clamping.
- Safe freeze and graceful release on hand loss.
- Fresh interaction requirement on hand reacquisition.
- Interaction ownership arbitration and locking (TWO_HAND_TRANSFORM).
- Two-hand parameter mapping foundation.
- Signature Effect & Portal Effect response to transformed portal geometry.
- End-to-end VisionPipeline integration and Renderer overlays.
"""

from __future__ import annotations

import math
import numpy as np
import pytest

from app.camera.camera_manager import CameraFrame
from app.core.config import DebugConfig
from app.core.pipeline import VisionPipeline
from app.core.state import MotionState, VisionStatus
from app.effects.base import EffectContext
from app.effects.portal_effects import SignaturePortalEffect
from app.interaction.gestures import GestureData
from app.interaction.interaction_geometry import (
    InteractionGeometry,
    VirtualQuad,
    angle_between_points,
    distance_between_points,
    midpoint,
)
from app.interaction.interaction_manager import InteractionManager
from app.interaction.interaction_state import (
    GestureState,
    InteractionOwner,
    InteractionState,
)
from app.interaction.landmarks import HandLandmarks, HandObservation, Landmark
from app.interaction.portal_state import PortalState
from app.interaction.two_hand_spatial import (
    TwoHandParameterMapper,
    TwoHandSpatialController,
    TwoHandState,
    TwoHandStatus,
    TwoHandTransform,
    normalize_angle_diff,
)
from app.rendering.renderer import Renderer
from app.vision.scene import SceneState


def _make_hand_obs(
    index_pos: tuple[float, float],
    thumb_pos: tuple[float, float] = (0.5, 0.5),
    handedness: str = "Right",
    hand_id: int = 0,
    confidence: float = 0.95,
) -> HandObservation:
    """Helper to construct a mock HandObservation with specified index fingertip position."""
    pts = [Landmark(x=0.5, y=0.8, z=0.0)]  # 0 Wrist
    pts.extend([
        Landmark(x=0.48, y=0.7),  # 1
        Landmark(x=0.46, y=0.6),  # 2
        Landmark(x=0.44, y=0.55),  # 3
        Landmark(x=thumb_pos[0], y=thumb_pos[1]),  # 4 Thumb Tip
        Landmark(x=0.48, y=0.55),  # 5
        Landmark(x=0.48, y=0.48),  # 6
        Landmark(x=0.48, y=0.45),  # 7
        Landmark(x=index_pos[0], y=index_pos[1]),  # 8 Index Tip
        Landmark(x=0.50, y=0.50),  # 9 Middle MCP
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
        handedness=handedness,
        confidence=confidence,
        landmarks=HandLandmarks(points=pts),
        timestamp=0.0,
    )


# ---------------------------------------------------------------------------
# 1. Geometry & Utility Tests
# ---------------------------------------------------------------------------

def test_midpoint_calculation():
    """Verify midpoint between P1=(0.2, 0.5) and P2=(0.8, 0.5) is (0.5, 0.5)."""
    p1 = (0.2, 0.5)
    p2 = (0.8, 0.5)
    m = midpoint(p1, p2)
    assert pytest.approx(m[0], 1e-5) == 0.5
    assert pytest.approx(m[1], 1e-5) == 0.5


def test_hand_distance_calculation():
    """Verify Euclidean distance between (0.2, 0.5) and (0.8, 0.5) is 0.6."""
    p1 = (0.2, 0.5)
    p2 = (0.8, 0.5)
    d = distance_between_points(p1, p2)
    assert pytest.approx(d, 1e-5) == 0.6


def test_hand_angle_calculation():
    """Verify angle between points for horizontal, diagonal, and vertical vectors."""
    # Horizontal Right (0 deg)
    assert pytest.approx(angle_between_points((0.2, 0.5), (0.8, 0.5)), 1e-4) == 0.0
    # Vertical Down (+90 deg in image coords where y is down)
    assert pytest.approx(angle_between_points((0.5, 0.2), (0.5, 0.8)), 1e-4) == 90.0
    # Diagonal (+45 deg)
    assert pytest.approx(angle_between_points((0.2, 0.2), (0.6, 0.6)), 1e-4) == 45.0


def test_angle_unwrapping():
    """Verify normalize_angle_diff handles wrap-around near +/-180 and 360 deg boundary."""
    # 359° to 1° is +2°, not -358°
    diff = normalize_angle_diff(1.0, 359.0)
    assert pytest.approx(diff, 1e-4) == 2.0

    # 179° to -179° is +2°
    diff2 = normalize_angle_diff(-179.0, 179.0)
    assert pytest.approx(diff2, 1e-4) == 2.0

    # -179° to 179° is -2°
    diff3 = normalize_angle_diff(179.0, -179.0)
    assert pytest.approx(diff3, 1e-4) == -2.0

    # 0° to 30° is +30°
    assert pytest.approx(normalize_angle_diff(30.0, 0.0), 1e-4) == 30.0


# ---------------------------------------------------------------------------
# 2. Hand Pairing and Stability Tests
# ---------------------------------------------------------------------------

def test_two_hand_pairing_by_handedness():
    """Verify hand pairing correctly assigns left and right hands by detector handedness."""
    ctrl = TwoHandSpatialController()
    h_left = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left", hand_id=10)
    h_right = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right", hand_id=20)

    # Order in detection list reversed: Right first, then Left
    left, right, l_tip, r_tip = ctrl.pair_hands([h_right, h_left])

    assert left.id == 10
    assert right.id == 20
    assert l_tip == (0.3, 0.5)
    assert r_tip == (0.7, 0.5)


def test_crossing_hands_stability():
    """Verify that when hands cross spatially, handedness identities do not flip."""
    ctrl = TwoHandSpatialController()
    # Left hand is on the right side of the screen (x=0.7), Right hand on the left (x=0.3)
    h_left = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Left", hand_id=1)
    h_right = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Right", hand_id=2)

    left, right, l_tip, r_tip = ctrl.pair_hands([h_left, h_right])

    assert left.id == 1
    assert right.id == 2
    assert l_tip == (0.7, 0.5)
    assert r_tip == (0.3, 0.5)


# ---------------------------------------------------------------------------
# 3. Stabilization State Machine Tests
# ---------------------------------------------------------------------------

def test_two_hand_stabilization_lifecycle():
    """Verify temporal progression: NO_HANDS -> CANDIDATE -> READY."""
    ctrl = TwoHandSpatialController(stabilization_frames=3, base_smoothing=1.0)
    h1 = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left", hand_id=1)
    h2 = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right", hand_id=2)

    # Frame 1: CANDIDATE
    st1 = ctrl.update([h1, h2], timestamp=0.05, auto_start_transform=False)
    assert st1.status == TwoHandStatus.TWO_HAND_CANDIDATE
    assert st1.both_visible is True

    # Frame 2: CANDIDATE
    st2 = ctrl.update([h1, h2], timestamp=0.10, auto_start_transform=False)
    assert st2.status == TwoHandStatus.TWO_HAND_CANDIDATE

    # Frame 3: READY
    st3 = ctrl.update([h1, h2], timestamp=0.15, auto_start_transform=False)
    assert st3.status == TwoHandStatus.TWO_HAND_READY


# ---------------------------------------------------------------------------
# 4. Translation, Scale, and Rotation Mapping Tests
# ---------------------------------------------------------------------------

def test_two_hand_translation_mapping():
    """Verify relative midpoint shift (M_current - M_0) shifts the portal center by (dx, dy)."""
    ctrl = TwoHandSpatialController(base_smoothing=1.0)
    h_l = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left")
    h_r = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right")

    # Establish baseline at midpoint=(0.5, 0.5)
    for i in range(4):
        st = ctrl.update([h_l, h_r], timestamp=i * 0.05, auto_start_transform=True, current_portal_center=(0.5, 0.5))

    assert st.status == TwoHandStatus.TWO_HAND_TRANSFORM
    assert st.transform is not None
    assert pytest.approx(st.transform.portal_center[0], 1e-4) == 0.5
    assert pytest.approx(st.transform.portal_center[1], 1e-4) == 0.5

    # Move both hands right by +0.10
    h_l_moved = _make_hand_obs(index_pos=(0.4, 0.5), handedness="Left")
    h_r_moved = _make_hand_obs(index_pos=(0.8, 0.5), handedness="Right")

    st_moved = ctrl.update([h_l_moved, h_r_moved], timestamp=0.25, auto_start_transform=False)
    assert st_moved.transform is not None
    assert pytest.approx(st_moved.transform.translation[0], 1e-4) == 0.10
    assert pytest.approx(st_moved.transform.portal_center[0], 1e-4) == 0.60
    assert pytest.approx(st_moved.transform.portal_center[1], 1e-4) == 0.50


def test_two_hand_scale_mapping():
    """Verify moving hands apart scales the portal proportionally (D_current / D_0)."""
    ctrl = TwoHandSpatialController(base_smoothing=1.0)
    # Initial distance = 0.40
    h_l = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left")
    h_r = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right")

    for i in range(4):
        st = ctrl.update([h_l, h_r], timestamp=i * 0.05, auto_start_transform=True, current_portal_width=0.40)

    # Double distance: 0.40 -> 0.80 (Scale multiplier = 2.0x)
    h_l_wide = _make_hand_obs(index_pos=(0.1, 0.5), handedness="Left")
    h_r_wide = _make_hand_obs(index_pos=(0.9, 0.5), handedness="Right")

    st_wide = ctrl.update([h_l_wide, h_r_wide], timestamp=0.25, auto_start_transform=False)
    assert st_wide.transform is not None
    assert pytest.approx(st_wide.transform.scale, 1e-2) == 2.0
    assert pytest.approx(st_wide.transform.portal_width, 1e-2) == 0.80


def test_two_hand_scale_clamping():
    """Verify scale is safely bounded by min_scale and max_scale."""
    ctrl = TwoHandSpatialController(min_scale=0.5, max_scale=2.0, base_smoothing=1.0)
    h_l = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left")
    h_r = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right")

    for i in range(4):
        ctrl.update([h_l, h_r], timestamp=i * 0.05, auto_start_transform=True)

    # Exceed maximum distance (factor of 4.0x) -> Clamped to 2.0x
    h_l_far = _make_hand_obs(index_pos=(0.0, 0.5), handedness="Left")
    h_r_far = _make_hand_obs(index_pos=(1.6, 0.5), handedness="Right")
    st_far = ctrl.update([h_l_far, h_r_far], timestamp=0.25, auto_start_transform=False)
    assert st_far.transform.scale == 2.0

    # Very small distance (factor of 0.1x) -> Clamped to 0.5x
    h_l_close = _make_hand_obs(index_pos=(0.48, 0.5), handedness="Left")
    h_r_close = _make_hand_obs(index_pos=(0.52, 0.5), handedness="Right")
    st_close = ctrl.update([h_l_close, h_r_close], timestamp=0.30, auto_start_transform=False)
    assert st_close.transform.scale == 0.5


def test_two_hand_rotation_mapping():
    """Verify rotating hand axis translates to portal rotation delta."""
    ctrl = TwoHandSpatialController(base_smoothing=1.0)
    # Initial angle = 0.0 deg (horizontal)
    h_l = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left")
    h_r = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right")

    for i in range(4):
        ctrl.update([h_l, h_r], timestamp=i * 0.05, auto_start_transform=True, current_portal_rotation=10.0)

    # Rotate by 45 deg
    rad = math.radians(45.0)
    hw = 0.2
    h_l_rot = _make_hand_obs(index_pos=(0.5 - hw * math.cos(rad), 0.5 - hw * math.sin(rad)), handedness="Left")
    h_r_rot = _make_hand_obs(index_pos=(0.5 + hw * math.cos(rad), 0.5 + hw * math.sin(rad)), handedness="Right")

    st_rot = ctrl.update([h_l_rot, h_r_rot], timestamp=0.25, auto_start_transform=False)
    assert st_rot.transform is not None
    assert pytest.approx(st_rot.transform.rotation_deg, 0.5) == 45.0
    assert pytest.approx(st_rot.transform.portal_rotation, 0.5) == 55.0  # 10 + 45


def test_two_hand_viewport_soft_clamping():
    """Verify portal center is clamped within viewport boundaries [0.05, 0.95]."""
    ctrl = TwoHandSpatialController(viewport_padding=0.05, base_smoothing=1.0)
    h_l = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left")
    h_r = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right")

    for i in range(4):
        ctrl.update([h_l, h_r], timestamp=i * 0.05, auto_start_transform=True, current_portal_center=(0.5, 0.5))

    # Move hands far off to the right (midpoint x = 1.4)
    h_l_far = _make_hand_obs(index_pos=(1.2, 0.5), handedness="Left")
    h_r_far = _make_hand_obs(index_pos=(1.6, 0.5), handedness="Right")

    st_far = ctrl.update([h_l_far, h_r_far], timestamp=0.25, auto_start_transform=False)
    assert st_far.transform.portal_center[0] == 0.95


# ---------------------------------------------------------------------------
# 5. Hand Loss, Freezing, and Reacquisition Tests
# ---------------------------------------------------------------------------

def test_hand_loss_during_transform_freezes():
    """Verify removing one hand during active transform freezes geometry and transitions to release."""
    ctrl = TwoHandSpatialController(base_smoothing=1.0)
    h_l = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left")
    h_r = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right")

    for i in range(4):
        st = ctrl.update([h_l, h_r], timestamp=i * 0.05, auto_start_transform=True, current_portal_center=(0.5, 0.5))

    # Hand loss: only 1 hand remains
    st_loss = ctrl.update([h_l], timestamp=0.25, auto_start_transform=False)
    assert st_loss.status == TwoHandStatus.TWO_HAND_RELEASE
    assert st_loss.both_visible is False
    # Frozen transform preserved
    assert st_loss.transform is not None
    assert pytest.approx(st_loss.transform.portal_center[0], 1e-4) == 0.5


def test_hand_reacquisition_requires_fresh_baseline():
    """Verify that when 2nd hand returns after loss, it stabilizes before starting a fresh transform."""
    ctrl = TwoHandSpatialController(stabilization_frames=2, base_smoothing=1.0)
    h_l = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left")
    h_r = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right")

    # 1. Establish initial transform
    for i in range(4):
        ctrl.update([h_l, h_r], timestamp=i * 0.05, auto_start_transform=True)

    # 2. Hand loss
    ctrl.update([h_l], timestamp=0.25, auto_start_transform=False)

    # 3. Reacquisition: Frame 1 -> CANDIDATE
    st_reac1 = ctrl.update([h_l, h_r], timestamp=0.60, auto_start_transform=False)
    assert st_reac1.status == TwoHandStatus.TWO_HAND_CANDIDATE

    # Frame 2 -> READY
    st_reac2 = ctrl.update([h_l, h_r], timestamp=0.65, auto_start_transform=False)
    assert st_reac2.status == TwoHandStatus.TWO_HAND_READY


# ---------------------------------------------------------------------------
# 6. Interaction Manager & Ownership Locking Tests
# ---------------------------------------------------------------------------

def test_interaction_manager_two_hand_ownership():
    """Verify InteractionManager assigns TWO_HAND_TRANSFORM owner and emits lifecycle events."""
    mgr = InteractionManager()
    h_l = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left")
    h_r = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right")
    g_data = GestureData(active_gesture=GestureState.TWO_HAND_INTERACTION)

    # Advance frames to stabilize two hands
    for i in range(4):
        _, events = mgr.update([h_l, h_r], g_data, timestamp=i * 0.05, portal_active=True)

    assert mgr.owner == InteractionOwner.TWO_HAND_TRANSFORM
    assert mgr.two_hand_state is not None
    assert mgr.two_hand_state.status == TwoHandStatus.TWO_HAND_TRANSFORM


def test_interaction_ownership_priority():
    """Verify parameter grab has higher priority than two-hand transform."""
    mgr = InteractionManager()
    mgr.spatial_panel.activate(timestamp=0.0)
    # Simulate active parameter grab
    mgr.spatial_panel._grabbed_param_name = "glow_intensity"

    h_l = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left")
    h_r = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right")
    g_data = GestureData(active_gesture=GestureState.PINCHED)

    mgr.update([h_l, h_r], g_data, timestamp=0.1, portal_active=True)
    assert mgr.owner == InteractionOwner.PARAMETER


# ---------------------------------------------------------------------------
# 7. Two-Hand Parameter Mapper Foundation Tests
# ---------------------------------------------------------------------------

def test_two_hand_parameter_mapper():
    """Verify TwoHandParameterMapper maps distance ranges to parameter values."""
    # Min distance (0.10 -> 0.0)
    v_min = TwoHandParameterMapper.map_distance_to_value(0.10, min_distance=0.10, max_distance=0.60, param_min=0.0, param_max=1.0)
    assert pytest.approx(v_min, 1e-4) == 0.0

    # Max distance (0.60 -> 1.0)
    v_max = TwoHandParameterMapper.map_distance_to_value(0.60, min_distance=0.10, max_distance=0.60, param_min=0.0, param_max=1.0)
    assert pytest.approx(v_max, 1e-4) == 1.0

    # Midpoint distance (0.35 -> 0.5)
    v_mid = TwoHandParameterMapper.map_distance_to_value(0.35, min_distance=0.10, max_distance=0.60, param_min=0.0, param_max=1.0)
    assert pytest.approx(v_mid, 1e-4) == 0.5

    # Integer mapping
    v_int = TwoHandParameterMapper.map_distance_to_value(0.35, min_distance=0.10, max_distance=0.60, param_min=2.0, param_max=10.0, param_type="int")
    assert v_int == 6
    assert isinstance(v_int, int)


# ---------------------------------------------------------------------------
# 8. Signature Effect & Portal Integration Tests
# ---------------------------------------------------------------------------

def test_signature_portal_with_two_hand_transform():
    """Verify SignaturePortalEffect composites inside two-hand transformed VirtualQuad."""
    effect = SignaturePortalEffect()
    frame = np.full((480, 640, 3), 40, dtype=np.uint8)
    scene = SceneState(frame_id=1, timestamp=0.0, target=None, motion_state=MotionState.STATIONARY, vision_status=VisionStatus.LIVE, frame_dimensions=(640, 480))

    # Transformed geometry: center at (0.6, 0.4), rotated 15 deg
    quad = VirtualQuad((0.45, 0.30), (0.75, 0.35), (0.70, 0.55), (0.40, 0.50))
    geom = InteractionGeometry(
        center=(0.6, 0.4),
        width=0.35,
        height=0.21,
        rotation_deg=15.0,
        scale=1.2,
        aspect_ratio=0.6,
        quad=quad,
        valid=True,
    )
    portal_st = PortalState(active=True, geometry=geom, opacity=1.0)

    ctx = EffectContext(
        frame=frame,
        scene_state=scene,
        target=None,
        parameters={"border_style": "Cyan Glow", "glow_intensity": 0.8},
        timestamp=0.0,
        portal_state=portal_st,
    )

    res = effect.process(ctx)
    assert res.image is not None
    assert res.image.shape == frame.shape
    assert res.metadata.get("portal_active") is True


# ---------------------------------------------------------------------------
# 9. Pipeline End-to-End & Renderer Telemetry Tests
# ---------------------------------------------------------------------------

def test_pipeline_step_with_two_hands():
    """Verify VisionPipeline step() processes two-hand frames and populates TwoHandState."""
    pipeline = VisionPipeline()
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    frame = CameraFrame(image=img, width=640, height=480, timestamp=1.0, frame_id=1)

    # Mock hand observations
    h_l = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left")
    h_r = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right")
    pipeline.hand_detector.detect = lambda img, ts: [h_l, h_r]

    # Execute multiple steps to stabilize and transform
    for i in range(5):
        frame.timestamp = 1.0 + i * 0.05
        out = pipeline.step(custom_frame=frame)

    assert out is not None
    assert pipeline.runtime_state.interaction_state is not None
    assert pipeline.runtime_state.interaction_state.two_hand_state is not None
    assert pipeline.runtime_state.interaction_state.two_hand_state.both_visible is True


def test_renderer_two_hand_debug_overlay():
    """Verify Renderer draws two-hand telemetry overlay cleanly without exceptions."""
    renderer = Renderer()
    frame = np.full((480, 640, 3), 30, dtype=np.uint8)
    scene = SceneState(frame_id=1, timestamp=0.0, target=None, motion_state=MotionState.STATIONARY, vision_status=VisionStatus.LIVE, frame_dimensions=(640, 480))

    h_l = _make_hand_obs(index_pos=(0.3, 0.5), handedness="Left")
    h_r = _make_hand_obs(index_pos=(0.7, 0.5), handedness="Right")

    tf = TwoHandTransform(
        translation=(0.05, -0.02),
        scale=1.15,
        rotation_deg=12.5,
        portal_center=(0.55, 0.48),
        portal_width=0.40,
        portal_height=0.24,
        portal_rotation=12.5,
        is_active=True,
    )
    t2 = TwoHandState(
        left_hand=h_l,
        right_hand=h_r,
        left_tip=(0.3, 0.5),
        right_tip=(0.7, 0.5),
        both_visible=True,
        status=TwoHandStatus.TWO_HAND_TRANSFORM,
        distance=0.40,
        angle_deg=0.0,
        transform=tf,
    )
    quad = VirtualQuad((0.35, 0.35), (0.75, 0.35), (0.75, 0.60), (0.35, 0.60))
    geom = InteractionGeometry(
        center=(0.55, 0.48),
        width=0.40,
        height=0.24,
        rotation_deg=12.5,
        scale=1.15,
        aspect_ratio=0.6,
        quad=quad,
        valid=True,
        left_anchor=(0.3, 0.5),
        right_anchor=(0.7, 0.5),
    )

    istate = InteractionState(
        hands=[h_l, h_r],
        owner=InteractionOwner.TWO_HAND_TRANSFORM,
        two_hand_state=t2,
        geometry=geom,
    )

    dbg_cfg = DebugConfig(enabled=True, show_timings=True)
    out = renderer.render(
        frame=frame,
        scene_state=scene,
        debug_config=dbg_cfg,
        interaction_state=istate,
        portal_state=PortalState(active=True, geometry=geom, opacity=1.0),
    )

    assert out is not None
    assert out.shape == frame.shape
