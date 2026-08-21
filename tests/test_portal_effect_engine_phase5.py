"""
Automated unit and integration tests for Phase 5 (Portal + Effect Engine).
Validates portal-local effect processing, reusing existing effects (Original, Grayscale, Color Map,
Edge, Signature), perspective mapping, quad masking, boundary safety, effect switching, reset,
and VisionPipeline integration.
"""

import numpy as np

from app.camera.camera_manager import CameraFrame
from app.core.config import AppConfig
from app.core.pipeline import VisionPipeline
from app.core.state import MotionState, TrackingState, VisionStatus
from app.effects.base import EffectContext
from app.effects.engine import EffectEngine
from app.effects.portal_effects import (
    ColorMapPortalEffect,
    EdgePortalEffect,
    GrayscalePortalEffect,
    OriginalPortalEffect,
    SignaturePortalEffect,
)
from app.interaction.interaction_geometry import (
    InteractionGeometry,
    create_virtual_quad,
)
from app.interaction.portal_state import PortalState
from app.vision.scene import SceneState, TargetState


def _make_test_portal_context(
    active: bool = True,
    opacity: float = 1.0,
    center: tuple[float, float] = (0.5, 0.5),
    width: float = 0.4,
    height: float = 0.25,
    rotation_deg: float = 0.0,
    has_target: bool = True,
    parameters: dict = None,
) -> EffectContext:
    """Creates a deterministic EffectContext with portal geometry and optional face target."""
    frame = np.full((480, 640, 3), 100, dtype=np.uint8)
    # Add identifiable pattern to frame
    frame[100:200, 100:200] = [200, 50, 50]
    frame[250:350, 350:450] = [50, 200, 50]

    quad = create_virtual_quad(center=center, width=width, height=height, rotation_deg=rotation_deg)
    geom = InteractionGeometry(
        center=center,
        width=width,
        height=height,
        rotation_deg=rotation_deg,
        scale=1.0,
        aspect_ratio=height / width if width > 0 else 0.6,
        quad=quad,
        valid=active,
        timestamp=1.0,
    )

    portal_state = PortalState(
        active=active,
        geometry=geom if active else None,
        opacity=opacity if active else 0.0,
        stability=1.0 if active else 0.0,
        timestamp=1.0,
    )

    target = None
    if has_target:
        target = TargetState(
            id=1,
            target_type="face",
            bounds=(200, 150, 150, 150),
            normalized_bounds=(200 / 640, 150 / 480, 150 / 640, 150 / 480),
            center=(275, 225),
            normalized_center=(275 / 640, 225 / 480),
            size=(150, 150),
            confidence=0.95,
            tracking_state=TrackingState.TRACKING,
            velocity=(20.0, 0.0),
            speed=20.0,
            direction_deg=0.0,
        )

    scene = SceneState(
        frame_id=1,
        timestamp=1.0,
        target=target,
        motion_state=MotionState.MOVING if has_target else MotionState.STATIONARY,
        vision_status=VisionStatus.LIVE if has_target else VisionStatus.TARGET_NOT_FOUND,
        frame_dimensions=(640, 480),
    )

    return EffectContext(
        frame=frame,
        scene_state=scene,
        target=target,
        parameters=parameters or {},
        timestamp=1.0,
        portal_state=portal_state,
    )


def test_portal_effect_context():
    ctx = _make_test_portal_context(active=True, opacity=0.85)
    assert ctx.portal_state is not None
    assert ctx.portal_state.active is True
    assert ctx.portal_state.opacity == 0.85
    assert ctx.portal_state.geometry is not None
    assert ctx.portal_state.geometry.valid is True


def test_original_portal():
    effect = OriginalPortalEffect()
    assert effect.name == "Original Portal"
    ctx = _make_test_portal_context()
    res = effect.process(ctx)

    assert res.image is not None
    assert res.image.shape == (480, 640, 3)
    assert res.metadata.get("portal_active") is True
    assert res.metadata.get("portal_effect") == "Original Portal"


def test_grayscale_portal():
    effect = GrayscalePortalEffect()
    assert effect.name == "Grayscale Portal"
    ctx = _make_test_portal_context(parameters={"intensity": 1.0, "tint": "Cold Cyan"})
    res = effect.process(ctx)

    assert res.image is not None
    assert res.image.shape == (480, 640, 3)
    assert res.metadata.get("portal_active") is True

    # Check that pixels outside the portal region (e.g. corner (10, 10)) remain unchanged
    orig_corner = ctx.frame[10, 10]
    out_corner = res.image[10, 10]
    assert np.array_equal(orig_corner, out_corner)


def test_colormap_portal():
    effect = ColorMapPortalEffect()
    assert effect.name == "Color Map Portal"
    ctx = _make_test_portal_context(parameters={"color_map": "Inferno", "blend_factor": 1.0})
    res = effect.process(ctx)

    assert res.image is not None
    assert res.image.shape == (480, 640, 3)
    assert res.metadata.get("portal_active") is True

    # Pixels outside portal are unaffected
    assert np.array_equal(ctx.frame[10, 10], res.image[10, 10])


def test_edge_portal():
    effect = EdgePortalEffect()
    assert effect.name == "Edge Portal"
    ctx = _make_test_portal_context(parameters={"threshold1": 30, "threshold2": 120, "edge_color": "Neon Cyan"})
    res = effect.process(ctx)

    assert res.image is not None
    assert res.image.shape == (480, 640, 3)
    assert res.metadata.get("portal_active") is True

    # Pixels outside portal are unaffected
    assert np.array_equal(ctx.frame[10, 10], res.image[10, 10])


def test_signature_portal():
    effect = SignaturePortalEffect()
    assert effect.name == "Signature Portal"
    ctx = _make_test_portal_context(
        has_target=True,
        parameters={"motion_sensitivity": 1.2, "glow_intensity": 0.8, "grid_density": 6},
    )
    res = effect.process(ctx)

    assert res.image is not None
    assert res.image.shape == (480, 640, 3)
    assert res.metadata.get("portal_active") is True


def test_portal_effect_switching():
    engine = EffectEngine()
    portal_effects = [
        "Original Portal",
        "Grayscale Portal",
        "Color Map Portal",
        "Edge Portal",
        "Signature Portal",
    ]

    for name in portal_effects:
        assert name in engine.get_available_effects()
        success = engine.set_active_effect(name)
        assert success is True
        assert engine.active_effect_name == name

        ctx = _make_test_portal_context()
        res = engine.process(
            frame=ctx.frame,
            scene_state=ctx.scene_state,
            target=ctx.target,
            timestamp=ctx.timestamp,
            portal_state=ctx.portal_state,
        )
        assert res.image is not None
        assert res.metadata.get("portal_active") is True


def test_portal_geometry_persistence():
    engine = EffectEngine()
    ctx = _make_test_portal_context(center=(0.6, 0.4), width=0.5, height=0.3, rotation_deg=25.0)

    # Switch across effects and verify geometry metadata remains identical
    for name in ["Original Portal", "Grayscale Portal", "Signature Portal"]:
        engine.set_active_effect(name)
        res = engine.process(
            frame=ctx.frame,
            scene_state=ctx.scene_state,
            target=ctx.target,
            timestamp=ctx.timestamp,
            portal_state=ctx.portal_state,
        )
        assert res.metadata.get("center") == (0.6, 0.4)
        assert res.metadata.get("rotation_deg") == 25.0


def test_portal_mask_and_compositing():
    effect = GrayscalePortalEffect()

    # Test full opacity (1.0)
    ctx_full = _make_test_portal_context(opacity=1.0)
    res_full = effect.process(ctx_full)
    assert res_full.metadata.get("opacity") == 1.0

    # Test half opacity (0.5)
    ctx_half = _make_test_portal_context(opacity=0.5)
    res_half = effect.process(ctx_half)
    assert res_half.metadata.get("opacity") == 0.5


def test_portal_boundary_safety():
    effect = EdgePortalEffect()

    # Extreme positions (near corners and edges)
    boundary_cases = [
        {"center": (0.05, 0.05), "width": 0.1, "height": 0.06, "rot": 0.0},
        {"center": (0.95, 0.95), "width": 0.1, "height": 0.06, "rot": 45.0},
        {"center": (0.5, 0.5), "width": 0.9, "height": 0.8, "rot": 180.0},
        {"center": (0.5, 0.5), "width": 0.05, "height": 0.03, "rot": -75.0},
    ]

    for b in boundary_cases:
        ctx = _make_test_portal_context(
            center=b["center"],
            width=b["width"],
            height=b["height"],
            rotation_deg=b["rot"],
        )
        res = effect.process(ctx)
        assert res.image is not None
        assert res.image.shape == (480, 640, 3)


def test_portal_hand_loss():
    effect = OriginalPortalEffect()
    # Inactive portal (hands lost and expired)
    ctx_inactive = _make_test_portal_context(active=False, opacity=0.0)
    res = effect.process(ctx_inactive)

    assert res.metadata.get("portal_active") is False
    # When inactive, returns original frame unchanged
    assert np.array_equal(res.image, ctx_inactive.frame)


def test_portal_effect_reset():
    engine = EffectEngine()
    engine.set_active_effect("Grayscale Portal")
    engine.set_parameter("Grayscale Portal", "intensity", 0.3)
    engine.set_parameter("Grayscale Portal", "zoom_factor", 1.8)

    params = engine.get_parameters_for_active_effect()
    int_param = next(p for p in params if p.name == "intensity")
    zoom_param = next(p for p in params if p.name == "zoom_factor")
    assert int_param.current_value == 0.3
    assert zoom_param.current_value == 1.8

    engine.reset_active_effect()
    params_after = engine.get_parameters_for_active_effect()
    int_after = next(p for p in params_after if p.name == "intensity")
    zoom_after = next(p for p in params_after if p.name == "zoom_factor")
    assert int_after.current_value == 1.0  # default intensity
    assert zoom_after.current_value == 1.2  # default zoom_factor


def test_pipeline_integration_with_phase5_portals():
    config = AppConfig()
    config.interaction.enabled = True
    pipeline = VisionPipeline(config)

    for portal_name in ["Original Portal", "Grayscale Portal", "Color Map Portal", "Edge Portal", "Signature Portal"]:
        pipeline.effect_engine.set_active_effect(portal_name)

        img = np.full((480, 640, 3), 60, dtype=np.uint8)
        cam_frame = CameraFrame(image=img, timestamp=1.0, frame_id=1, width=640, height=480)

        rendered = pipeline.step(custom_frame=cam_frame)
        assert rendered is not None
        assert rendered.shape == (480, 640, 3)
        assert pipeline.runtime_state.active_experiment == portal_name
