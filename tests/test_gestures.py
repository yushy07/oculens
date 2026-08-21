"""
Tests for GestureRecognizer interface and gesture state model.
"""

from app.interaction.gestures import GestureRecognizer
from app.interaction.landmarks import HandLandmarks, HandObservation, Landmark
from app.interaction.interaction_state import GestureState


def _create_open_hand(hand_id: int = 1) -> HandObservation:
    pts = [Landmark(x=0.5, y=0.8, z=0.0)]
    pts.extend([Landmark(x=0.45, y=0.7), Landmark(x=0.42, y=0.6), Landmark(x=0.40, y=0.55), Landmark(x=0.30, y=0.45)])
    pts.extend([Landmark(x=0.48, y=0.55), Landmark(x=0.48, y=0.45), Landmark(x=0.48, y=0.35), Landmark(x=0.48, y=0.20)])
    pts.extend([Landmark(x=0.52, y=0.50), Landmark(x=0.52, y=0.40), Landmark(x=0.52, y=0.30), Landmark(x=0.52, y=0.18)])
    pts.extend([Landmark(x=0.56, y=0.52), Landmark(x=0.56, y=0.42), Landmark(x=0.56, y=0.32), Landmark(x=0.56, y=0.22)])
    pts.extend([Landmark(x=0.60, y=0.55), Landmark(x=0.60, y=0.45), Landmark(x=0.60, y=0.36), Landmark(x=0.60, y=0.26)])
    return HandObservation(id=hand_id, confidence=0.9, landmarks=HandLandmarks(points=pts), timestamp=2.0)


def test_gesture_recognizer_lifecycle_and_reset():
    recognizer = GestureRecognizer()
    assert recognizer.current_state == GestureState.NONE
    assert recognizer.previous_state == GestureState.NONE

    # Test empty hands
    data = recognizer.update(hands=[], timestamp=1.0)
    assert data.active_gesture == GestureState.NONE
    assert recognizer.current_state == GestureState.NONE

    # Test single hand baseline
    obs = _create_open_hand(hand_id=1)
    data = recognizer.update(hands=[obs], timestamp=2.0)
    assert data.active_gesture == GestureState.OPEN_HAND
    assert recognizer.current_state == GestureState.OPEN_HAND
    assert recognizer.previous_state == GestureState.NONE

    # Test two hands baseline
    obs2 = _create_open_hand(hand_id=2)
    data = recognizer.update(hands=[obs, obs2], timestamp=3.0)
    assert data.active_gesture == GestureState.TWO_HAND_INTERACTION
    assert recognizer.previous_state == GestureState.OPEN_HAND

    # Reset
    recognizer.reset()
    assert recognizer.current_state == GestureState.NONE
    assert recognizer.previous_state == GestureState.NONE
