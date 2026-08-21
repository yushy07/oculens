"""
Unit tests for HandState, Palm Center derivation, and HandLandmarks semantic accessors.
"""

from __future__ import annotations

from app.interaction.landmarks import (
    HandLandmarks,
    HandObservation,
    HandState,
    Landmark,
    calculate_palm_center,
)


def _create_mock_landmarks() -> HandLandmarks:
    # Create 21 mock landmarks
    pts = [Landmark(x=0.5, y=0.8, z=0.0)]  # 0: wrist
    # Thumb 1..4
    pts.extend([Landmark(x=0.45, y=0.7), Landmark(x=0.42, y=0.6), Landmark(x=0.40, y=0.52), Landmark(x=0.38, y=0.48)])
    # Index 5..8
    pts.extend([Landmark(x=0.48, y=0.58), Landmark(x=0.48, y=0.45), Landmark(x=0.48, y=0.35), Landmark(x=0.48, y=0.25)])
    # Middle 9..12
    pts.extend([Landmark(x=0.52, y=0.56), Landmark(x=0.52, y=0.42), Landmark(x=0.52, y=0.32), Landmark(x=0.52, y=0.22)])
    # Ring 13..16
    pts.extend([Landmark(x=0.56, y=0.58), Landmark(x=0.56, y=0.46), Landmark(x=0.56, y=0.36), Landmark(x=0.56, y=0.28)])
    # Pinky 17..20
    pts.extend([Landmark(x=0.60, y=0.62), Landmark(x=0.60, y=0.52), Landmark(x=0.60, y=0.44), Landmark(x=0.60, y=0.38)])
    return HandLandmarks(points=pts)


def test_calculate_palm_center() -> None:
    lms = _create_mock_landmarks()
    palm_c = calculate_palm_center(lms)
    
    assert 0.0 <= palm_c.x <= 1.0
    assert 0.0 <= palm_c.y <= 1.0
    # Palm center should be between wrist (0.8) and middle MCP (0.56)
    assert 0.55 <= palm_c.y <= 0.75
    # Palm center X should be roughly centered
    assert 0.45 <= palm_c.x <= 0.60


def test_hand_state_from_observation() -> None:
    lms = _create_mock_landmarks()
    obs = HandObservation(
        id=0,
        handedness="Right",
        confidence=0.92,
        landmarks=lms,
        bounds=(0.35, 0.20, 0.30, 0.65),
        timestamp=10.5,
    )

    state = HandState.from_observation(obs)
    assert state.id == 0
    assert state.handedness == "Right"
    assert state.confidence == 0.92
    assert state.wrist.x == 0.5 and state.wrist.y == 0.8
    assert state.thumb_tip.x == 0.38
    assert state.index_tip.x == 0.48 and state.index_tip.y == 0.25
    assert state.middle_tip.x == 0.52
    assert state.ring_tip.x == 0.56
    assert state.pinky_tip.x == 0.60
    assert state.palm_center is not None
    assert state.bounding_box == (0.35, 0.20, 0.30, 0.65)
    assert state.timestamp == 10.5


def test_hand_state_empty_observation() -> None:
    obs = HandObservation(id=None, handedness=None, confidence=0.0, landmarks=HandLandmarks())
    state = HandState.from_observation(obs)
    assert state.id is None
    assert state.wrist is not None
    assert state.palm_center is not None
    assert state.confidence == 0.0
