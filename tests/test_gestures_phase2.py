"""
Comprehensive tests for Phase 2 gesture recognition, pinch normalization,
hysteresis, debounce, cooldown, and one-shot event transitions.
"""

from __future__ import annotations

from app.interaction.gestures import GestureEvent, GestureRecognizer
from app.interaction.interaction_state import GestureState
from app.interaction.landmarks import HandLandmarks, HandObservation, Landmark


def _create_hand_observation(
    thumb_pos: tuple[float, float],
    index_pos: tuple[float, float],
    is_open: bool = False,
    hand_id: int = 0,
    confidence: float = 0.95,
) -> HandObservation:
    """Helper to build a mock 21-landmark hand."""
    # 0: Wrist at (0.5, 0.8)
    # 9: Middle MCP at (0.5, 0.5) -> hand scale = 0.3
    pts = [Landmark(x=0.5, y=0.8, z=0.0)]
    # Thumb 1..4
    pts.extend([
        Landmark(x=0.45, y=0.7),
        Landmark(x=0.42, y=0.6),
        Landmark(x=0.40, y=0.55),
        Landmark(x=thumb_pos[0], y=thumb_pos[1]),  # thumb tip (4)
    ])
    # Index 5..8
    if is_open:
        pts.extend([
            Landmark(x=0.48, y=0.55),  # 5
            Landmark(x=0.48, y=0.45),  # 6 PIP
            Landmark(x=0.48, y=0.35),  # 7
            Landmark(x=0.48, y=0.20),  # 8 tip (extended beyond PIP)
        ])
    else:
        pts.extend([
            Landmark(x=0.48, y=0.55),
            Landmark(x=0.48, y=0.48),
            Landmark(x=0.48, y=0.45),
            Landmark(x=index_pos[0], y=index_pos[1]),  # index tip (8)
        ])
    # Middle 9..12
    if is_open:
        pts.extend([
            Landmark(x=0.52, y=0.50),  # 9 Middle MCP
            Landmark(x=0.52, y=0.40),  # 10 PIP
            Landmark(x=0.52, y=0.30),  # 11
            Landmark(x=0.52, y=0.18),  # 12 tip
        ])
    else:
        pts.extend([
            Landmark(x=0.52, y=0.50),
            Landmark(x=0.52, y=0.46),
            Landmark(x=0.52, y=0.44),
            Landmark(x=0.52, y=0.42),
        ])
    # Ring 13..16
    if is_open:
        pts.extend([
            Landmark(x=0.56, y=0.52),  # 13
            Landmark(x=0.56, y=0.42),  # 14 PIP
            Landmark(x=0.56, y=0.32),  # 15
            Landmark(x=0.56, y=0.22),  # 16 tip
        ])
    else:
        pts.extend([
            Landmark(x=0.56, y=0.52),
            Landmark(x=0.56, y=0.48),
            Landmark(x=0.56, y=0.46),
            Landmark(x=0.56, y=0.44),
        ])
    # Pinky 17..20
    if is_open:
        pts.extend([
            Landmark(x=0.60, y=0.55),  # 17
            Landmark(x=0.60, y=0.45),  # 18 PIP
            Landmark(x=0.60, y=0.36),  # 19
            Landmark(x=0.60, y=0.26),  # 20 tip
        ])
    else:
        pts.extend([
            Landmark(x=0.60, y=0.55),
            Landmark(x=0.60, y=0.50),
            Landmark(x=0.60, y=0.48),
            Landmark(x=0.60, y=0.46),
        ])

    return HandObservation(
        id=hand_id,
        handedness="Right",
        confidence=confidence,
        landmarks=HandLandmarks(points=pts),
        timestamp=0.0,
    )


def test_no_hands_produces_none() -> None:
    rec = GestureRecognizer()
    data = rec.update([], timestamp=1.0)
    assert data.active_gesture == GestureState.NONE
    assert data.two_hand_present is False
    assert data.confidence == 0.0


def test_open_hand_recognition() -> None:
    rec = GestureRecognizer()
    # Wide open hand (fingers extended, thumb far from index)
    hand = _create_hand_observation(thumb_pos=(0.30, 0.45), index_pos=(0.48, 0.20), is_open=True)
    data = rec.update([hand], timestamp=1.0)
    assert data.active_gesture == GestureState.OPEN_HAND
    assert data.confidence == 0.95
    assert data.two_hand_present is False


def test_pinch_scale_normalization_and_debounce() -> None:
    rec = GestureRecognizer(pinch_enter_threshold=0.38, debounce_frames=2)
    # Hand scale = 0.3 (wrist at 0.8, middle_mcp at 0.5)
    # Pinch distance: thumb at (0.45, 0.50), index at (0.46, 0.50) -> dist = 0.01 -> norm_dist = 0.01 / 0.3 = 0.033 < 0.38
    pinched_hand = _create_hand_observation(thumb_pos=(0.45, 0.50), index_pos=(0.46, 0.50), is_open=False)

    # Frame 1: Should be PINCH_CANDIDATE (debounce requires 2 frames)
    data1 = rec.update([pinched_hand], timestamp=1.0)
    assert data1.active_gesture == GestureState.PINCH_CANDIDATE
    assert data1.normalized_pinch_distance is not None
    assert data1.normalized_pinch_distance < 0.38
    assert GestureEvent.PINCH_STARTED not in data1.events

    # Frame 2: Should enter PINCHED and emit PINCH_STARTED
    data2 = rec.update([pinched_hand], timestamp=1.033)
    assert data2.active_gesture == GestureState.PINCHED
    assert GestureEvent.PINCH_STARTED in data2.events


def test_pinch_hysteresis() -> None:
    rec = GestureRecognizer(pinch_enter_threshold=0.38, pinch_release_threshold=0.55, debounce_frames=1)
    # Scale = 0.3
    # 1. Close pinch: dist = 0.03 -> norm_dist = 0.10 < 0.38 -> enters PINCHED
    h1 = _create_hand_observation(thumb_pos=(0.45, 0.50), index_pos=(0.48, 0.50))
    d1 = rec.update([h1], timestamp=1.0)
    assert d1.active_gesture == GestureState.PINCHED

    # 2. Intermediate distance: dist = 0.14 -> norm_dist = 0.466 (between 0.38 and 0.55) -> must REMAIN PINCHED
    h2 = _create_hand_observation(thumb_pos=(0.40, 0.50), index_pos=(0.54, 0.50))
    d2 = rec.update([h2], timestamp=1.033)
    assert d2.active_gesture == GestureState.PINCHED
    assert 0.38 < d2.normalized_pinch_distance < 0.55

    # 3. Release distance: dist = 0.20 -> norm_dist = 0.666 > 0.55 -> transitions to RELEASED and emits PINCH_RELEASED
    h3 = _create_hand_observation(thumb_pos=(0.35, 0.50), index_pos=(0.55, 0.50))
    d3 = rec.update([h3], timestamp=1.066)
    assert d3.active_gesture == GestureState.RELEASED
    assert GestureEvent.PINCH_RELEASED in d3.events


def test_pinch_cooldown() -> None:
    rec = GestureRecognizer(pinch_enter_threshold=0.38, pinch_release_threshold=0.55, debounce_frames=1, cooldown_sec=0.3)
    # 1. Pinch
    h_pinch = _create_hand_observation(thumb_pos=(0.45, 0.50), index_pos=(0.46, 0.50))
    rec.update([h_pinch], timestamp=1.0)
    assert rec.current_state == GestureState.PINCHED

    # 2. Release at t=1.1
    h_rel = _create_hand_observation(thumb_pos=(0.30, 0.50), index_pos=(0.60, 0.50))
    d_rel = rec.update([h_rel], timestamp=1.1)
    assert d_rel.active_gesture == GestureState.RELEASED

    # 3. Re-pinch immediately at t=1.15 (during 0.3s cooldown) -> should NOT enter PINCHED
    d_re = rec.update([h_pinch], timestamp=1.15)
    assert d_re.active_gesture != GestureState.PINCHED

    # 4. Re-pinch after cooldown at t=1.5 -> enters PINCHED
    d_after = rec.update([h_pinch], timestamp=1.5)
    assert d_after.active_gesture == GestureState.PINCHED


def test_two_hands_present() -> None:
    rec = GestureRecognizer()
    h1 = _create_hand_observation(thumb_pos=(0.20, 0.50), index_pos=(0.50, 0.50), hand_id=0)
    h2 = _create_hand_observation(thumb_pos=(0.60, 0.50), index_pos=(0.90, 0.50), hand_id=1)

    data = rec.update([h1, h2], timestamp=1.0)
    assert data.two_hand_present is True
    assert data.active_gesture in (GestureState.TWO_HAND_INTERACTION, GestureState.TWO_HAND_PRESENT)



def test_hand_disappears_while_pinched() -> None:
    rec = GestureRecognizer(debounce_frames=1)
    h_pinch = _create_hand_observation(thumb_pos=(0.45, 0.50), index_pos=(0.46, 0.50))
    rec.update([h_pinch], timestamp=1.0)
    assert rec.current_state == GestureState.PINCHED

    # Hand completely lost in next frame
    data_lost = rec.update([], timestamp=1.033)
    assert data_lost.active_gesture == GestureState.NONE
    assert GestureEvent.PINCH_RELEASED in data_lost.events
