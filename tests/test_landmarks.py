"""
Tests for Landmark, HandLandmarks, semantic accessors, and HandObservation.
"""

from app.interaction.landmarks import HandLandmarks, HandObservation, Landmark


def test_landmark_creation_and_bounds():
    lm = Landmark(x=0.25, y=0.75, z=-0.05, visibility=0.99)
    assert lm.x == 0.25
    assert lm.y == 0.75
    assert lm.z == -0.05
    assert lm.visibility == 0.99
    assert lm.is_valid is True
    assert lm.as_tuple() == (0.25, 0.75)
    assert lm.to_pixel_coords(1280, 720) == (320, 540)


def test_landmark_invalid_coordinates():
    lm_out = Landmark(x=-0.1, y=1.2)
    assert lm_out.is_valid is False


def test_hand_landmarks_semantic_accessors():
    points = [Landmark(x=float(i) / 20.0, y=float(i) / 20.0) for i in range(21)]
    hl = HandLandmarks(points=points)

    assert len(hl) == 21
    assert hl.wrist is not None and hl.wrist.x == 0.0
    assert hl.thumb_tip is not None and hl.thumb_tip.x == 4.0 / 20.0
    assert hl.index_tip is not None and hl.index_tip.x == 8.0 / 20.0
    assert hl.middle_tip is not None and hl.middle_tip.x == 12.0 / 20.0
    assert hl.ring_tip is not None and hl.ring_tip.x == 16.0 / 20.0
    assert hl.pinky_tip is not None and hl.pinky_tip.x == 1.0

    # Semantic lookup by name and index
    assert hl.get_landmark("index_tip") == hl.index_tip
    assert hl.get_landmark(8) == hl.index_tip
    assert hl.get_landmark("invalid") is None
    assert hl.get_landmark(99) is None


def test_hand_landmarks_bounds():
    hl_empty = HandLandmarks()
    assert hl_empty.bounds() is None

    points = [
        Landmark(x=0.2, y=0.3),
        Landmark(x=0.6, y=0.3),
        Landmark(x=0.6, y=0.8),
        Landmark(x=0.2, y=0.8),
    ]
    hl = HandLandmarks(points=points)
    b = hl.bounds()
    assert b is not None
    x, y, w, h = b
    assert abs(x - 0.2) < 1e-5
    assert abs(y - 0.3) < 1e-5
    assert abs(w - 0.4) < 1e-5
    assert abs(h - 0.5) < 1e-5


def test_hand_observation():
    obs = HandObservation(
        id=0,
        handedness="Left",
        confidence=0.92,
        landmarks=HandLandmarks(points=[Landmark(x=0.5, y=0.5)]),
        bounds=(0.4, 0.4, 0.2, 0.2),
        timestamp=42.0,
    )
    assert obs.id == 0
    assert obs.handedness == "Left"
    assert obs.confidence == 0.92
    assert len(obs.landmarks) == 1
    assert obs.bounds == (0.4, 0.4, 0.2, 0.2)
    assert obs.timestamp == 42.0
