"""
Automated unit and deterministic mathematical tests for Phase 3 (Virtual Geometry System).
Validates anchors, midpoint center, distance scaling, orientation, VirtualQuad corner ordering,
temporal smoothing, velocity awareness, bounding constraints, and missing-hand safety.
"""

from app.interaction.landmarks import HandLandmarks, HandObservation, Landmark
from app.interaction.interaction_geometry import (
    GeometrySolver,
    VirtualQuad,
    angle_between_points,
    create_virtual_quad,
    distance_between_points,
    midpoint,
    quad_center,
    quad_rotation,
)


def _make_hand(
    hand_id: int,
    handedness: str,
    index_tip: tuple[float, float],
    confidence: float = 0.9,
) -> HandObservation:
    """Helper to create a HandObservation with 21 landmarks and a specified index fingertip (idx 8)."""
    points = [Landmark(x=0.5, y=0.5) for _ in range(21)]
    points[8] = Landmark(x=index_tip[0], y=index_tip[1])
    return HandObservation(
        id=hand_id,
        handedness=handedness,
        confidence=confidence,
        landmarks=HandLandmarks(points=points),
        timestamp=1.0,
    )


def test_midpoint_and_distance_calculations():
    p_left = (0.2, 0.4)
    p_right = (0.8, 0.4)

    mid = midpoint(p_left, p_right)
    assert abs(mid[0] - 0.5) < 1e-6
    assert abs(mid[1] - 0.4) < 1e-6

    dist = distance_between_points(p_left, p_right)
    assert abs(dist - 0.6) < 1e-6


def test_orientation_angles():
    p_center = (0.5, 0.5)
    p_right = (0.8, 0.5)
    p_down = (0.5, 0.8)
    p_left = (0.2, 0.5)
    p_up = (0.5, 0.2)

    assert abs(angle_between_points(p_center, p_right) - 0.0) < 1e-5
    assert abs(angle_between_points(p_center, p_down) - 90.0) < 1e-5
    assert abs(angle_between_points(p_center, p_left) - 180.0) < 1e-5
    assert abs(angle_between_points(p_center, p_up) - (-90.0)) < 1e-5


def test_virtual_quad_creation_and_corner_ordering():
    # Center at (0.5, 0.5), width 0.4, height 0.2
    quad = create_virtual_quad(center=(0.5, 0.5), width=0.4, height=0.2, rotation_deg=0.0)

    # Ordering must be: P0 (Top-Left), P1 (Top-Right), P2 (Bottom-Right), P3 (Bottom-Left)
    assert abs(quad.p0[0] - 0.3) < 1e-5
    assert abs(quad.p0[1] - 0.4) < 1e-5

    assert abs(quad.p1[0] - 0.7) < 1e-5
    assert abs(quad.p1[1] - 0.4) < 1e-5

    assert abs(quad.p2[0] - 0.7) < 1e-5
    assert abs(quad.p2[1] - 0.6) < 1e-5

    assert abs(quad.p3[0] - 0.3) < 1e-5
    assert abs(quad.p3[1] - 0.6) < 1e-5

    # Rotated by 90 degrees
    quad_90 = create_virtual_quad(center=(0.5, 0.5), width=0.4, height=0.2, rotation_deg=90.0)
    assert abs(quad_rotation(quad_90) - 90.0) < 1e-5
    assert abs(quad_center(quad_90)[0] - 0.5) < 1e-5
    assert abs(quad_center(quad_90)[1] - 0.5) < 1e-5


def test_geometry_solver_two_hands_basic():
    solver = GeometrySolver(geometry_scale=1.0, aspect_ratio=0.6)
    left_hand = _make_hand(1, "Left", (0.3, 0.5))
    right_hand = _make_hand(2, "Right", (0.7, 0.5))

    geom = solver.solve([left_hand, right_hand], timestamp=1.0)

    assert geom.valid is True
    assert abs(geom.center[0] - 0.5) < 1e-5
    assert abs(geom.center[1] - 0.5) < 1e-5
    assert abs(geom.width - 0.4) < 1e-5
    assert abs(geom.height - 0.24) < 1e-5
    assert abs(geom.rotation_deg - 0.0) < 1e-5
    assert geom.left_anchor == (0.3, 0.5)
    assert geom.right_anchor == (0.7, 0.5)


def test_geometry_solver_handedness_or_x_sorting():
    solver = GeometrySolver()
    # Left hand physically to the left (x=0.2), Right hand to the right (x=0.8)
    h_left = _make_hand(1, "Left", (0.2, 0.4))
    h_right = _make_hand(2, "Right", (0.8, 0.4))

    # Test when hands are passed in reversed list order
    geom = solver.solve([h_right, h_left], timestamp=1.0)
    assert geom.valid is True
    assert geom.left_anchor == (0.2, 0.4)
    assert geom.right_anchor == (0.8, 0.4)


def test_geometry_solver_distance_and_aspect_ratio_scaling():
    solver = GeometrySolver(geometry_scale=1.0, aspect_ratio=0.5)
    h1 = _make_hand(1, "Left", (0.2, 0.5))
    h2 = _make_hand(2, "Right", (0.8, 0.5))

    geom = solver.solve([h1, h2], timestamp=1.0)
    assert geom.valid is True
    assert abs(geom.width - 0.6) < 1e-5
    assert abs(geom.height - 0.3) < 1e-5
    assert abs(geom.aspect_ratio - 0.5) < 1e-5


def test_geometry_solver_missing_hands():
    solver = GeometrySolver()

    # 0 hands
    geom_0 = solver.solve([], timestamp=1.0)
    assert geom_0.valid is False

    # 1 hand
    h1 = _make_hand(1, "Left", (0.3, 0.5))
    geom_1 = solver.solve([h1], timestamp=1.1)
    assert geom_1.valid is False


def test_geometry_solver_bounding_constraints():
    solver = GeometrySolver(min_width=0.1, max_width=0.8, min_distance=0.1, max_distance=0.7)

    # Extremely close hands
    h_close_1 = _make_hand(1, "Left", (0.50, 0.50))
    h_close_2 = _make_hand(2, "Right", (0.51, 0.50))
    geom_close = solver.solve([h_close_1, h_close_2], timestamp=1.0)
    assert geom_close.valid is True
    assert geom_close.width >= 0.1

    # Extremely wide hands
    solver.reset()
    h_far_1 = _make_hand(1, "Left", (0.01, 0.50))
    h_far_2 = _make_hand(2, "Right", (0.99, 0.50))
    geom_far = solver.solve([h_far_1, h_far_2], timestamp=1.0)
    assert geom_far.valid is True
    assert geom_far.width <= 0.8


def test_geometry_solver_temporal_smoothing():
    solver = GeometrySolver(base_smoothing=0.3)

    # Initial frame
    h1 = _make_hand(1, "Left", (0.3, 0.5))
    h2 = _make_hand(2, "Right", (0.7, 0.5))
    geom_init = solver.solve([h1, h2], timestamp=1.0)
    assert abs(geom_init.center[0] - 0.5) < 1e-5

    # Slight jitter shift to (0.52, 0.5)
    h1_jit = _make_hand(1, "Left", (0.32, 0.5))
    h2_jit = _make_hand(2, "Right", (0.72, 0.5))
    geom_smoothed = solver.solve([h1_jit, h2_jit], timestamp=1.033)

    # Smoothed center should be between 0.50 and 0.52
    assert 0.50 < geom_smoothed.center[0] < 0.52
