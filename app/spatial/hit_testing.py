"""
Spatial Hit-Testing Utilities for Phase 10 Spatial Interaction Lab.
Provides robust 2D point-in-geometry intersection algorithms for axis-aligned rectangles,
rotated rectangles, and arbitrary 4-vertex quads with configurable in-air tolerance.
"""

from __future__ import annotations

import math
from typing import Any, List, Tuple


def point_in_rect(
    point: Tuple[float, float],
    bounds: Tuple[float, float, float, float],
    tolerance: float = 0.0,
) -> bool:
    """
    Checks if a normalized point (px, py) lies within axis-aligned bounds (x, y, w, h).
    """
    px, py = point
    bx, by, bw, bh = bounds
    return (bx - tolerance) <= px <= (bx + bw + tolerance) and (by - tolerance) <= py <= (by + bh + tolerance)


def point_in_rotated_rect(
    point: Tuple[float, float],
    center: Tuple[float, float],
    size: Tuple[float, float],
    rotation_deg: float = 0.0,
    tolerance: float = 0.0,
) -> bool:
    """
    Checks if a point (px, py) lies within a rotated rectangle defined by center (cx, cy),
    dimensions (w, h), and rotation in degrees.
    """
    cx, cy = center
    w, h = size
    dx = point[0] - cx
    dy = point[1] - cy

    # Transform into unrotated local coordinate space
    rad = math.radians(-rotation_deg)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)
    lx = dx * cos_a - dy * sin_a
    ly = dx * sin_a + dy * cos_a

    half_w = (w * 0.5) + tolerance
    half_h = (h * 0.5) + tolerance

    return (-half_w <= lx <= half_w) and (-half_h <= ly <= half_h)


def point_in_polygon(
    point: Tuple[float, float],
    polygon: List[Tuple[float, float]],
    tolerance: float = 0.0,
) -> bool:
    """
    Determines if a point is inside a polygon using ray casting / cross-product algorithm.
    """
    if len(polygon) < 3:
        return False

    px, py = point

    # If tolerance is requested, check if point is within tolerance of any edge or bounding box
    if tolerance > 0.0:
        min_x = min(p[0] for p in polygon) - tolerance
        max_x = max(p[0] for p in polygon) + tolerance
        min_y = min(p[1] for p in polygon) - tolerance
        max_y = max(p[1] for p in polygon) + tolerance
        if not (min_x <= px <= max_x and min_y <= py <= max_y):
            return False

    # Ray-casting algorithm
    n = len(polygon)
    inside = False
    p1x, p1y = polygon[0]
    for i in range(1, n + 1):
        p2x, p2y = polygon[i % n]
        if py > min(p1y, p2y):
            if py <= max(p1y, p2y):
                if p1y != p2y:
                    xinters = (py - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                    if p1x == p2x or px <= xinters:
                        inside = not inside
        p1x, p1y = p2x, p2y

    return inside


def point_in_quad(
    point: Tuple[float, float],
    quad_points: List[Tuple[float, float]],
    tolerance: float = 0.0,
) -> bool:
    """
    Checks if a point (px, py) is within a 4-vertex convex quad [P0, P1, P2, P3].
    """
    if len(quad_points) != 4:
        return False
    return point_in_polygon(point, quad_points, tolerance=tolerance)


def hit_test_spatial_object(
    point: Tuple[float, float],
    spatial_obj: Any,
    tolerance: float = 0.0,
) -> bool:
    """
    Hit-tests a normalized point against a spatial object using its transform or custom geometry.
    """
    if hasattr(spatial_obj, "contains_point"):
        return spatial_obj.contains_point(point, tolerance=tolerance)
    elif hasattr(spatial_obj, "transform"):
        tf = spatial_obj.transform
        return point_in_rotated_rect(
            point=point,
            center=tf.position,
            size=tf.effective_size,
            rotation_deg=tf.rotation_deg,
            tolerance=tolerance,
        )
    return False
