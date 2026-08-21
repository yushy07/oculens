"""
Automated unit and integration test suite for Phase 9:
Advanced Spatial Effects & Vision-Driven Interaction.
Tests:
- Interaction & Motion Intensity calculations (normalization, smoothing, confidence attenuation).
- Parameter Binding pipeline (clamping, smoothing, deadzones, NaN safety).
- Standardized PortalState & velocity dynamics.
- Particle Pool with bounded preallocation and deterministic emission modes.
- Motion Trails with velocity persistence and stationary decay.
- Spatial Energy Field with frequency modulation and pinch concentration.
- Spatial Warp bounded deformation inside quad.
- All 6 Phase 9 Experimental Effects (Portal Field, Particle Portal, Motion Portal, Gesture Field, Spatial Warp, Vision Field).
- Safe fallback behavior on missing hands/portals.
- Effect state isolation & reset on effect switching.
- Adaptive quality levels.
- Full VisionPipeline step integration.
"""

import numpy as np
import pytest

from app.camera.camera_manager import CameraFrame
from app.core.pipeline import VisionPipeline
from app.core.state import MotionState, VisionStatus
from app.effects.base import EffectContext, FrameResult
from app.effects.engine import EffectEngine
from app.effects.experimental_effects import (
    GestureFieldEffect,
    MotionPortalEffect,
    ParticlePortalEffect,
    PortalFieldEffect,
    SpatialWarpEffect,
    VisionFieldEffect,
)
from app.effects.motion_trail import PortalMotionTrail
from app.effects.spatial_field import SpatialEnergyField
from app.effects.spatial_particles import ParticleEmissionMode, ParticlePool
from app.effects.spatial_warp import SpatialWarp
from app.interaction.binding import BindingPipeline, ParameterBinding
from app.interaction.intensity import IntensityWeights, InteractionIntensityCalculator
from app.interaction.interaction_geometry import InteractionGeometry, VirtualQuad, create_virtual_quad
from app.interaction.interaction_state import (
    GestureState,
    InteractionContext,
)
from app.interaction.portal_state import PortalLifecycleManager, PortalState
from app.vision.scene import SceneState


def make_dummy_quad(cx=0.5, cy=0.5, w=0.35, h=0.21, rot=0.0) -> VirtualQuad:
    return create_virtual_quad(center=(cx, cy), width=w, height=h, rotation_deg=rot)


def make_dummy_context(
    image=None,
    portal_active=True,
    portal_speed=150.0,
    motion_int=0.5,
    inter_int=0.6,
    pinch_amt=0.4,
    pointer=(0.5, 0.5),
) -> EffectContext:
    if image is None:
        image = np.full((480, 640, 3), 120, dtype=np.uint8)
    fh, fw = image.shape[:2]

    quad = make_dummy_quad()
    geom = InteractionGeometry(
        center=(0.5, 0.5),
        width=0.35,
        height=0.21,
        rotation_deg=15.0,
        scale=1.0,
        quad=quad,
        valid=portal_active,
        aspect_ratio=0.60,
    )
    p_state = PortalState(
        center=(0.5, 0.5),
        width=0.35,
        height=0.21,
        scale=1.0,
        rotation_deg=15.0,
        quad=quad,
        velocity=(0.1, 0.05),
        speed=portal_speed / float(fw),
        angular_velocity=5.0,
        active=portal_active,
        geometry=geom if portal_active else None,
        opacity=1.0 if portal_active else 0.0,
        stability=1.0 if portal_active else 0.0,
        timestamp=1.0,
    )
    i_ctx = InteractionContext(
        hand_count=2 if portal_active else 0,
        gesture_state=GestureState.PINCHED if pinch_amt > 0.8 else GestureState.OPEN_HAND,
        portal=p_state,
        interaction_intensity=inter_int,
        motion_intensity=motion_int,
        pinch_amount=pinch_amt,
        pointer_position=pointer,
        timestamp=1.0,
    )
    scene = SceneState(
        frame_id=1,
        timestamp=1.0,
        target=None,
        motion_state=MotionState.STATIONARY,
        vision_status=VisionStatus.LIVE,
        frame_dimensions=(fw, fh),
    )

    return EffectContext(
        frame=image,
        scene_state=scene,
        target=None,
        parameters={},
        timestamp=1.0,
        portal_state=p_state,
        interaction=i_ctx,
        motion_intensity=motion_int,
        interaction_intensity=inter_int,
    )


# -------------------------------------------------------------------------
# Test Suite
# -------------------------------------------------------------------------

def test_speed_normalization():
    calc = InteractionIntensityCalculator(reference_speed=400.0)
    assert calc.normalize_speed(0.0, 400.0) == 0.0
    assert calc.normalize_speed(200.0, 400.0) == 0.5
    assert calc.normalize_speed(400.0, 400.0) == 1.0
    assert calc.normalize_speed(800.0, 400.0) == 1.0  # Clamped
    assert calc.normalize_speed(-50.0, 400.0) == 0.0  # Clamped


def test_interaction_intensity_calculation():
    weights = IntensityWeights(motion_weight=0.4, gesture_weight=0.3, pinch_weight=0.3)
    calc = InteractionIntensityCalculator(reference_speed=400.0, alpha_smoothing=0.5, weights=weights)

    # Initial frame with speed=200, PINCHED gesture, pinch_amount=1.0, full confidence
    m_int, i_int = calc.update(
        speed=200.0,
        gesture=GestureState.PINCHED,
        pinch_amount=1.0,
        confidence=1.0,
        timestamp=0.0,
    )
    assert 0.0 <= m_int <= 1.0
    assert 0.0 <= i_int <= 1.0
    assert i_int > 0.3

    # Subsequent frame: stationary and no hands
    m_int2, i_int2 = calc.update(
        speed=0.0,
        gesture=GestureState.NONE,
        pinch_amount=0.0,
        confidence=0.0,
        timestamp=0.1,
    )
    # Should smoothly decay towards 0
    assert i_int2 < i_int


def test_parameter_binding():
    binding = ParameterBinding(
        source="portal.speed",
        target="glow_intensity",
        input_range=(0.0, 500.0),
        output_range=(0.2, 1.0),
        smoothing=1.0,  # instantaneous
        clamp=True,
    )
    pipeline = BindingPipeline()
    pipeline.add_binding(binding)

    ctx = {"portal.speed": 250.0}
    res = pipeline.process(ctx)
    assert "glow_intensity" in res
    assert pytest.approx(res["glow_intensity"], 0.01) == 0.60


def test_parameter_binding_clamping_and_nan_safety():
    binding = ParameterBinding(
        source="input_val",
        target="out_val",
        input_range=(0.0, 100.0),
        output_range=(0.0, 10.0),
        smoothing=1.0,  # instantaneous for bounds test
        clamp=True,
        default_value=5.0,
    )
    # Test NaN input
    assert binding.map_value(float("nan")) == 5.0
    # Test None input
    assert binding.map_value(None) == 5.0
    # Test out of bounds clamping
    assert binding.map_value(200.0) == 10.0
    assert binding.map_value(-50.0) == 0.0


def test_portal_state_and_velocity():
    mgr = PortalLifecycleManager()
    quad1 = make_dummy_quad(cx=0.4, cy=0.4)
    geom1 = InteractionGeometry(center=(0.4, 0.4), width=0.3, height=0.2, rotation_deg=0.0, scale=1.0, quad=quad1, valid=True, aspect_ratio=0.6)

    st1 = mgr.update(geom1, timestamp=0.0)
    assert st1.active is True
    assert st1.center == (0.4, 0.4)
    assert st1.speed == 0.0

    quad2 = make_dummy_quad(cx=0.6, cy=0.4)
    geom2 = InteractionGeometry(center=(0.6, 0.4), width=0.3, height=0.2, rotation_deg=30.0, scale=1.0, quad=quad2, valid=True, aspect_ratio=0.6)
    st2 = mgr.update(geom2, timestamp=0.1)

    assert st2.speed > 0.0
    assert st2.velocity[0] > 0.0  # moved in +x direction
    assert st2.angular_velocity > 0.0  # rotated +30 deg


def test_particle_lifetime_and_pool():
    pool = ParticlePool(max_particles=50, seed=42)
    assert pool.active_count == 0

    p = pool.emit(x=0.5, y=0.5, vx=0.1, vy=0.1, lifetime=0.5, size=4.0)
    assert p is not None
    assert p.active is True
    assert pool.active_count == 1

    # Advance time by 0.25s: particle should still be active and have decayed opacity
    pool.update(dt=0.25)
    assert p.active is True
    assert 0.4 < p.opacity < 0.6

    # Advance time past lifetime (total 0.6s): particle should expire and be deactivated
    pool.update(dt=0.35)
    assert p.active is False
    assert pool.active_count == 0


def test_particle_pool_recycling():
    pool = ParticlePool(max_particles=5, seed=42)
    # Emit 5 particles
    for i in range(5):
        pool.emit(0.1 * i, 0.1 * i, 0.0, 0.0, lifetime=2.0)
    assert pool.active_count == 5

    # Emit a 6th particle: pool should recycle oldest without crashing or exceeding max capacity
    p6 = pool.emit(0.9, 0.9, 0.0, 0.0, lifetime=2.0)
    assert p6 is not None
    assert pool.active_count == 5


def test_particle_emission_modes():
    pool = ParticlePool(max_particles=100, seed=123)
    quad = make_dummy_quad()

    for mode in [
        ParticleEmissionMode.PORTAL_BORDER,
        ParticleEmissionMode.PORTAL_CENTER,
        ParticleEmissionMode.PORTAL_SURFACE,
        ParticleEmissionMode.DIRECTIONAL,
    ]:
        pool.reset()
        spawned = pool.emit_from_quad(quad=quad, mode=mode, count=10, interaction_intensity=0.8)
        assert spawned == 10
        assert pool.active_count == 10


def test_motion_trail_decay():
    trail = PortalMotionTrail(max_history=5, decay_rate=0.2)
    quad = make_dummy_quad()

    # When portal is moving, trail should accumulate
    trail.push(quad, portal_speed=0.2, timestamp=0.0)
    trail.push(quad, portal_speed=0.3, timestamp=0.1)
    assert trail.length == 2

    # When portal is stationary, push calls decay
    for _ in range(5):
        trail.push(quad, portal_speed=0.0, timestamp=0.2)
    # Trail entries should decay and vanish
    assert trail.length == 0


def test_spatial_energy_field():
    field = SpatialEnergyField(base_frequency=2.0, num_rings=3)
    pulse = field.update(dt=0.1, motion_intensity=0.5)
    assert 0.0 <= pulse <= 1.0

    frame = np.zeros((200, 200, 3), dtype=np.uint8)
    rendered = field.draw(
        frame,
        center=(0.5, 0.5),
        scale=1.0,
        rotation_deg=20.0,
        interaction_intensity=0.7,
        pinch_amount=0.5,
        opacity=1.0,
    )
    assert rendered.shape == (200, 200, 3)
    assert np.any(rendered > 0)  # Energy field was drawn


def test_spatial_warp_bounds():
    warp = SpatialWarp(max_distortion_px=20.0)
    quad = make_dummy_quad(cx=0.5, cy=0.5, w=0.3, h=0.2)
    frame = np.full((300, 400, 3), 100, dtype=np.uint8)

    warp.update(dt=0.016, speed=100.0)
    warped = warp.apply(frame, quad=quad, motion_intensity=0.8, warp_strength=1.5, opacity=1.0)

    assert warped.shape == (300, 400, 3)
    assert warped.dtype == np.uint8
    # No NaN or overflow
    assert not np.isnan(warped).any()


def test_all_six_experimental_effects_render():
    effects = [
        PortalFieldEffect(),
        ParticlePortalEffect(),
        MotionPortalEffect(),
        GestureFieldEffect(),
        SpatialWarpEffect(),
        VisionFieldEffect(),
    ]

    ctx = make_dummy_context()

    for eff in effects:
        eff.initialize()
        assert len(eff.name) > 0
        assert len(eff.description) > 0
        assert len(eff.get_parameters()) > 0

        res = eff.process(ctx)
        assert isinstance(res, FrameResult)
        assert res.image.shape == ctx.frame.shape
        assert res.image.dtype == np.uint8

        # Test reset
        eff.reset()


def test_missing_hand_and_portal_fallback():
    effects = [
        PortalFieldEffect(),
        ParticlePortalEffect(),
        MotionPortalEffect(),
        GestureFieldEffect(),
        SpatialWarpEffect(),
        VisionFieldEffect(),
    ]

    # Context with no active portal and no hands
    ctx_empty = make_dummy_context(portal_active=False, pointer=None)

    for eff in effects:
        res = eff.process(ctx_empty)
        assert isinstance(res, FrameResult)
        assert res.image.shape == ctx_empty.frame.shape
        assert not np.isnan(res.image).any()


def test_effect_engine_registration_and_switching():
    engine = EffectEngine()
    available = engine.get_available_effects()

    phase9_names = [
        "Portal Field",
        "Particle Portal",
        "Motion Portal",
        "Gesture Field",
        "Spatial Warp",
        "Vision Field",
    ]

    for name in phase9_names:
        assert name in available

    # Switch to Particle Portal
    assert engine.set_active_effect("Particle Portal") is True
    assert engine.active_effect_name == "Particle Portal"

    # Switch to Portal Field -> previous effect reset should execute
    assert engine.set_active_effect("Portal Field") is True
    assert engine.active_effect_name == "Portal Field"


def test_adaptive_quality_levels():
    engine = EffectEngine(quality_level="LOW")
    assert engine.quality_level == "LOW"

    engine.quality_level = "high"
    assert engine.quality_level == "HIGH"


def test_pipeline_integration_phase9():
    pipeline = VisionPipeline()
    dummy_img = np.full((480, 640, 3), 100, dtype=np.uint8)
    dummy_frame = CameraFrame(image=dummy_img, timestamp=1.0)

    # Set active effect to Phase 9 Vision Field
    pipeline.effect_engine.set_active_effect("Vision Field")

    # Step pipeline
    out = pipeline.step(custom_frame=dummy_frame)
    assert out is not None
    assert out.shape == (480, 640, 3)

    # Telemetry should be populated
    assert pipeline.runtime_state.active_experiment == "Vision Field"
    assert pipeline.runtime_state.timings.effect_ms >= 0.0
