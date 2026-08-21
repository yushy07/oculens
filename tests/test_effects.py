"""
Unit tests for Effect Engine and all 6 MVP visual effects.
"""

import numpy as np
from app.core.state import MotionState, TrackingState, VisionStatus
from app.effects.base import EffectContext
from app.effects.edges import EdgeEffect
from app.effects.engine import EffectEngine
from app.effects.grayscale import GrayscaleEffect
from app.effects.region_effect import RegionEffect
from app.vision.scene import SceneState, TargetState


def create_test_context(has_target: bool = True) -> EffectContext:
    frame = np.full((480, 640, 3), 120, dtype=np.uint8)
    frame[150:300, 200:350] = 240

    target = None
    if has_target:
        target = TargetState(
            id=1,
            target_type="face",
            bounds=(200, 150, 150, 150),
            normalized_bounds=(200/640, 150/480, 150/640, 150/480),
            center=(275, 225),
            normalized_center=(275/640, 225/480),
            size=(150, 150),
            confidence=0.95,
            tracking_state=TrackingState.TRACKING,
            velocity=(50.0, 0.0),
            speed=50.0,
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

    return EffectContext(frame=frame, scene_state=scene, target=target, parameters={}, timestamp=1.0)


def test_effect_engine_registry_and_switching():
    engine = EffectEngine()
    effects = engine.get_available_effects()
    expected = [
        "Original", "Grayscale", "Edge", "Color Map", "Region Effect", "Signature Effect", "Hand Portal",
        "Original Portal", "Grayscale Portal", "Color Map Portal", "Edge Portal", "Signature Portal"
    ]
    for exp in expected:
        assert exp in effects

    assert engine.active_effect_name == "Original"
    assert engine.set_active_effect("Signature Effect") is True
    assert engine.active_effect_name == "Signature Effect"
    assert engine.set_active_effect("NonExistent") is False


def test_all_effects_execution():
    engine = EffectEngine()
    context = create_test_context(has_target=True)

    for name in engine.get_available_effects():
        engine.set_active_effect(name)
        res = engine.process(context.frame, context.scene_state, context.target, context.timestamp)
        assert res.image is not None
        assert res.image.shape == (480, 640, 3)
        assert res.image.dtype == np.uint8


def test_effects_without_target():
    engine = EffectEngine()
    context_no_target = create_test_context(has_target=False)

    for name in engine.get_available_effects():
        engine.set_active_effect(name)
        res = engine.process(context_no_target.frame, context_no_target.scene_state, None, context_no_target.timestamp)
        assert res.image is not None
        assert res.image.shape == (480, 640, 3)


def test_parameter_updates_and_reset():
    engine = EffectEngine()
    engine.set_active_effect("Grayscale")
    engine.set_parameter("Grayscale", "intensity", 0.5)

    params = engine.get_parameters_for_active_effect()
    intensity_param = next(p for p in params if p.name == "intensity")
    assert intensity_param.current_value == 0.5

    engine.reset_active_effect()
    params_after = engine.get_parameters_for_active_effect()
    intensity_after = next(p for p in params_after if p.name == "intensity")
    assert intensity_after.current_value == 1.0


def test_grayscale_tints():
    effect = GrayscaleEffect()
    context = create_test_context()

    for tint in ["Neutral", "Cold Cyan", "Warm Sepia", "Matrix Green"]:
        context.parameters = {"intensity": 1.0, "tint": tint}
        res = effect.process(context)
        assert res.image.shape == (480, 640, 3)


def test_edge_colors_and_overlay():
    effect = EdgeEffect()
    context = create_test_context()

    for color in ["Neon Cyan", "Cyber Green", "Laser Pink", "Electric Gold", "White"]:
        context.parameters = {"threshold1": 30, "threshold2": 100, "edge_color": color, "overlay_on_original": True}
        res = effect.process(context)
        assert res.image.shape == (480, 640, 3)


def test_region_modes_and_shapes():
    effect = RegionEffect()
    context = create_test_context()

    for mode in ["Pixelate", "Invert", "Edge", "Color Pop", "Thermal Region"]:
        for shape in ["Rectangle", "Ellipse"]:
            context.parameters = {"mode": mode, "mask_shape": shape, "border_highlight": True}
            res = effect.process(context)
            assert res.image.shape == (480, 640, 3)
