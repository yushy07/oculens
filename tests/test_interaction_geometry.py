"""
Tests for interaction geometry, VirtualQuad, and mathematical utilities.
"""

import numpy as np

from app.interaction.interaction_geometry import (
    VirtualQuad,
    angle_between_points,
    create_virtual_quad,
    distance_between_points,
    midpoint,
    quad_center,
    quad_height,
    quad_rotation,
    quad_width,
)


def test_distance_and_midpoint():
    p1 = (0.2, 0.4)
    p2 = (0.8, 0.4)

    assert abs(distance_between_points(p1, p2) - 0.6) < 1e-6
    mid = midpoint(p1, p2)
    assert abs(mid[0] - 0.5) < 1e-6
    assert abs(mid[1] - 0.4) < 1e-6


def test_angle_between_points():
    p1 = (0.0, 0.0)
    p_right = (1.0, 0.0)
    p_down = (0.0, 1.0)
    p_left = (-1.0, 0.0)
    p_up = (0.0, -1.0)

    assert abs(angle_between_points(p1, p_right) - 0.0) < 1e-5
    assert abs(angle_between_points(p1, p_down) - 90.0) < 1e-5
    assert abs(angle_between_points(p1, p_left) - 180.0) < 1e-5
    assert abs(angle_between_points(p1, p_up) - (-90.0)) < 1e-5


def test_virtual_quad_properties_and_pixel_projection():
    quad = VirtualQuad(
        p0=(0.2, 0.2),
        p1=(0.8, 0.2),
        p2=(0.8, 0.6),
        p3=(0.2, 0.6),
    )

    arr = quad.as_array()
    assert arr.shape == (4, 2)
    assert np.allclose(arr[0], [0.2, 0.2])

    px = quad.as_pixel_coords(1000, 1000)
    assert px.shape == (4, 2)
    assert np.array_equal(px[0], [200, 200])
    assert np.array_equal(px[1], [800, 200])
    assert np.array_equal(px[2], [800, 600])
    assert np.array_equal(px[3], [200, 600])

    center = quad_center(quad)
    assert abs(center[0] - 0.5) < 1e-5
    assert abs(center[1] - 0.4) < 1e-5

    assert abs(quad_width(quad) - 0.6) < 1e-5
    assert abs(quad_height(quad) - 0.4) < 1e-5
    assert abs(quad_rotation(quad) - 0.0) < 1e-5


def test_create_virtual_quad_rotated():
    quad_unrotated = create_virtual_quad(center=(0.5, 0.5), width=0.4, height=0.2, rotation_deg=0.0)
    assert abs(quad_center(quad_unrotated)[0] - 0.5) < 1e-5
    assert abs(quad_center(quad_unrotated)[1] - 0.5) < 1e-5
    assert abs(quad_width(quad_unrotated) - 0.4) < 1e-5
    assert abs(quad_height(quad_unrotated) - 0.2) < 1e-5

    quad_rotated = create_virtual_quad(center=(0.5, 0.5), width=0.4, height=0.2, rotation_deg=45.0)
    center_rot = quad_center(quad_rotated)
    assert abs(center_rot[0] - 0.5) < 1e-5
    assert abs(center_rot[1] - 0.5) < 1e-5
    assert abs(quad_rotation(quad_rotated) - 45.0) < 1e-5
