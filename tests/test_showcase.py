"""Focused coverage for the camera-first Oculens showcase."""

import numpy as np

from app.effects.base import EffectContext
from app.effects.showcase_filters import SHOWCASE_EFFECT_NAMES, build_showcase_effects
from app.core.state import MotionState, TrackingState, VisionStatus
from app.core.config import AppConfig
from app.core.pipeline import VisionPipeline
from app.interaction.filter_carousel import FilterCarousel
from app.interaction.gestures import GestureRecognizer
from app.interaction.interaction_geometry import InteractionGeometry, create_virtual_quad
from app.interaction.landmarks import HandLandmarks, HandObservation, Landmark
from app.interaction.portal_state import PortalLifecycleManager, PortalState
from app.vision.scene import SceneState, TargetState


def _hand(hand_id: int, side: str, pinched: bool) -> HandObservation:
    points = [Landmark(0.5, 0.8) for _ in range(21)]
    points[0] = Landmark(0.5, 0.8)
    points[9] = Landmark(0.5, 0.6)
    points[4] = Landmark(0.40, 0.45)
    points[8] = Landmark(0.42 if pinched else 0.58, 0.45)
    points[12] = Landmark(0.48, 0.28)
    points[16] = Landmark(0.56, 0.30)
    points[20] = Landmark(0.64, 0.34)
    return HandObservation(
        id=hand_id,
        handedness=side,
        confidence=0.95,
        landmarks=HandLandmarks(points),
    )


def _portal_context() -> EffectContext:
    frame = np.zeros((120, 160, 3), dtype=np.uint8)
    frame[:, :, 0] = np.arange(160, dtype=np.uint8)[None, :]
    frame[:, :, 1] = 100
    frame[:, :, 2] = 210
    quad = create_virtual_quad((0.5, 0.5), 0.5, 0.35)
    geometry = InteractionGeometry(
        center=(0.5, 0.5), width=0.5, height=0.35, rotation_deg=0.0,
        scale=1.0, quad=quad, valid=True,
    )
    return EffectContext(
        frame=frame,
        scene_state=SceneState(
            frame_id=1,
            timestamp=1.0,
            target=None,
            motion_state=MotionState.STATIONARY,
            vision_status=VisionStatus.LIVE,
            frame_dimensions=(160, 120),
        ),
        target=None,
        portal_state=PortalState(active=True, geometry=geometry, opacity=1.0),
        parameters={"border_style": "Neutral", "glow_intensity": 0.0, "feather_radius": 0},
    )


def test_filter_carousel_direction_cooldown_and_wraparound():
    carousel = FilterCarousel(["A", "B", "C"], cooldown_sec=0.4)
    assert carousel.update([(1, "Right")], 1.0).effect_name == "B"
    assert carousel.update([(1, "Right")], 1.1) is None
    assert carousel.update([(2, "Left")], 1.5).effect_name == "A"
    assert carousel.update([(2, "Left")], 2.0).effect_name == "C"


def test_gesture_recognizer_reports_each_hands_pinch_once():
    recognizer = GestureRecognizer(debounce_frames=2, cooldown_sec=0.0)
    hands = [_hand(1, "Left", True), _hand(2, "Right", True)]
    assert recognizer.update(hands, 1.0).pinch_started_hands == []
    started = recognizer.update(hands, 1.1).pinch_started_hands
    assert set(started) == {(1, "Left"), (2, "Right")}
    assert recognizer.update(hands, 1.2).pinch_started_hands == []


def test_any_two_fingertips_can_trigger_the_same_hand_side_action():
    fingertip_pairs = ((4, 12), (8, 16), (12, 20))
    for first, second in fingertip_pairs:
        recognizer = GestureRecognizer(debounce_frames=1, cooldown_sec=0.0)
        hand = _hand(7, "Left", False)
        hand.landmarks.points[second] = hand.landmarks.points[first]
        started = recognizer.update([hand], 1.0).pinch_started_hands
        assert started == [(7, "Left")]

    carousel = FilterCarousel(["A", "B", "C"], cooldown_sec=0.0)
    assert carousel.update([(1, "Right")], 1.0).effect_name == "B"
    assert carousel.update([(2, "Left")], 1.1).effect_name == "A"


def test_all_showcase_filters_are_portal_local_and_well_formed():
    assert len(SHOWCASE_EFFECT_NAMES) == 16
    for effect in build_showcase_effects():
        context = _portal_context()
        result = effect.process(context)
        assert result.image.shape == context.frame.shape
        assert result.image.dtype == np.uint8
        assert np.array_equal(result.image[2, 2], context.frame[2, 2])
        if effect.name != "Portal Original":
            assert not np.array_equal(result.image[40:80, 50:110], context.frame[40:80, 50:110])
        assert result.metadata["portal_active"] is True


def test_face_aware_showcase_filters_use_tracked_landmarks_inside_portal():
    context = _portal_context()
    context.target = TargetState(
        id=1,
        target_type="face",
        bounds=(52, 30, 56, 70),
        normalized_bounds=(0.325, 0.25, 0.35, 0.583),
        center=(80, 65),
        normalized_center=(0.5, 0.542),
        size=(56, 70),
        confidence=0.95,
        tracking_state=TrackingState.TRACKING,
        face_landmarks=((67, 52), (93, 52), (80, 66), (69, 80), (91, 80)),
    )
    context.scene_state.target = context.target
    effects = {effect.name: effect for effect in build_showcase_effects()}

    blush = effects["Portal Rose Blush"].process(context).image
    glasses = effects["Portal Cyber Glasses"].process(context).image

    assert not np.array_equal(blush[65, 70], context.frame[65, 70])
    assert not np.array_equal(glasses[52, 67], context.frame[52, 67])
    assert np.array_equal(blush[2, 2], context.frame[2, 2])
    assert np.array_equal(glasses[2, 2], context.frame[2, 2])


def test_portal_lifecycle_holds_then_fades_after_hand_loss():
    manager = PortalLifecycleManager(fade_in_duration=0.1, fade_out_duration=0.2, grace_period_sec=0.3)
    quad = create_virtual_quad((0.5, 0.5), 0.4, 0.24)
    geometry = InteractionGeometry(
        center=(0.5, 0.5), width=0.4, height=0.24, rotation_deg=0.0,
        scale=1.0, quad=quad, valid=True,
    )
    active = manager.update(geometry, 1.0)
    held = manager.update(None, 1.2)
    fading = manager.update(None, 1.5)
    assert active.active is True
    assert held.active is True and held.geometry is geometry
    assert fading.opacity < held.opacity


def test_showcase_pipeline_restores_legacy_effect_and_hides_spatial_lab():
    config = AppConfig()
    config.effects.active_effect = "Grayscale Portal"
    pipeline = VisionPipeline(config=config, showcase_mode=True)
    assert pipeline.effect_engine.active_effect_name == "Portal High Contrast Mono"
    assert pipeline.filter_carousel.current_effect == "Portal High Contrast Mono"
    assert len(pipeline.spatial_world.objects) == 0


def test_showcase_geometry_rejects_collapsed_portal():
    pipeline = VisionPipeline(config=AppConfig(), showcase_mode=True)
    left = _hand(1, "Left", False)
    right = _hand(2, "Right", False)
    left.landmarks.points[8] = Landmark(0.50, 0.50)
    right.landmarks.points[8] = Landmark(0.52, 0.50)
    geometry = pipeline.geometry_solver.solve([left, right], timestamp=1.0)
    assert geometry.valid is False


def test_showcase_portal_filters_pixels_already_inside_box_without_rotation():
    context = _portal_context()
    center = (0.72, 0.38)
    geometry = InteractionGeometry(
        center=center,
        width=0.30,
        height=0.22,
        rotation_deg=18.0,
        scale=1.0,
        quad=create_virtual_quad(center, 0.30, 0.22, 18.0),
        valid=True,
    )
    context.portal_state.geometry = geometry
    result = build_showcase_effects()[0].process(context)
    px = int(center[0] * context.frame.shape[1])
    py = int(center[1] * context.frame.shape[0])
    assert np.array_equal(result.image[py, px], context.frame[py, px])


def test_showcase_geometry_uses_index_thumb_frame_and_screen_order():
    pipeline = VisionPipeline(config=AppConfig(), showcase_mode=True)
    left = _hand(1, "Right", False)   # Labels intentionally reversed.
    right = _hand(2, "Left", False)
    left.landmarks.points[8] = Landmark(0.25, 0.28)
    left.landmarks.points[4] = Landmark(0.25, 0.72)
    right.landmarks.points[8] = Landmark(0.75, 0.28)
    right.landmarks.points[4] = Landmark(0.75, 0.72)
    geometry = pipeline.geometry_solver.solve([right, left], timestamp=1.0)
    assert geometry.valid is True
    assert abs(geometry.rotation_deg) < 1.0
    assert geometry.height / geometry.width >= 0.5
    assert abs(geometry.center[0] - 0.5) < 0.02
