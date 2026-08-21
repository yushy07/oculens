"""
Spatial Transform and Coordinate Utilities for Phase 10 Spatial Interaction Lab.
Provides normalized 2D spatial transformation representation, forward/inverse coordinate
projections, rotated quad generation, and bounding box calculations.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Tuple

from app.interaction.interaction_geometry import VirtualQuad, create_virtual_quad


def normalize_angle_deg(deg: float) -> float:
    """Normalizes an angle in degrees into [-180.0, 180.0]."""
    return (deg + 180.0) % 360.0 - 180.0


def normalize_angle_diff(current_deg: float, initial_deg: float) -> float:
    """Calculates shortest angular difference (current - initial) in degrees."""
    return (current_deg - initial_deg + 180.0) % 360.0 - 180.0


def normalized_to_pixel(point: Tuple[float, float], width: int, height: int) -> Tuple[int, int]:
    """Converts normalized coordinates (x, y) in [0, 1] to pixel coordinates."""
    px = int(round(point[0] * width))
    py = int(round(point[1] * height))
    return (px, py)


def pixel_to_normalized(point: Tuple[int, int], width: int, height: int) -> Tuple[float, float]:
    """Converts pixel coordinates (px, py) to normalized [0, 1] coordinates."""
    w = max(1, width)
    h = max(1, height)
    return (point[0] / float(w), point[1] / float(h))


@dataclass
class SpatialTransform:
    """
    Standardized spatial transform representing position, size, scale, and rotation.
    All coordinates and sizes are in normalized [0, 1] units.
    """
    position: Tuple[float, float] = (0.5, 0.5)  # Normalized center (cx, cy)
    size: Tuple[float, float] = (0.35, 0.21)    # Base unscaled (width, height)
    scale: float = 1.0
    rotation_deg: float = 0.0

    @property
    def width(self) -> float:
        return self.size[0] * self.scale

    @property
    def height(self) -> float:
        return self.size[1] * self.scale

    @property
    def effective_size(self) -> Tuple[float, float]:
        return (self.width, self.height)

    def get_corners(self) -> List[Tuple[float, float]]:
        """
        Returns the 4 rotated corner coordinates in normalized space:
        [P0 (Top-Left), P1 (Top-Right), P2 (Bottom-Right), P3 (Bottom-Left)].
        """
        cx, cy = self.position
        w, h = self.width, self.height
        rad = math.radians(self.rotation_deg)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)

        half_w = w * 0.5
        half_h = h * 0.5

        # Unrotated local corners relative to center
        local_corners = [
            (-half_w, -half_h),  # P0: TL
            (half_w, -half_h),   # P1: TR
            (half_w, half_h),    # P2: BR
            (-half_w, half_h),   # P3: BL
        ]

        # Rotate and translate
        world_corners: List[Tuple[float, float]] = []
        for lx, ly in local_corners:
            rx = cx + (lx * cos_a - ly * sin_a)
            ry = cy + (lx * sin_a + ly * cos_a)
            world_corners.append((rx, ry))

        return world_corners

    def get_bounds(self) -> Tuple[float, float, float, float]:
        """
        Calculates axis-aligned bounding box (min_x, min_y, max_x, max_y)
        enclosing all 4 rotated corners in normalized space.
        """
        corners = self.get_corners()
        xs = [c[0] for c in corners]
        ys = [c[1] for c in corners]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        return (min_x, min_y, max_x, max_y)

    def get_bounds_rect(self) -> Tuple[float, float, float, float]:
        """Calculates (min_x, min_y, width, height) bounding rectangle."""
        min_x, min_y, max_x, max_y = self.get_bounds()
        return (min_x, min_y, max_x - min_x, max_y - min_y)


    def to_quad(self) -> VirtualQuad:
        """Converts spatial transform to a standard VirtualQuad."""
        return create_virtual_quad(
            center=self.position,
            width=self.width,
            height=self.height,
            rotation_deg=self.rotation_deg,
        )

    def transform_point(self, local_pt: Tuple[float, float]) -> Tuple[float, float]:
        """
        Transforms a point from local coordinate space (relative to unrotated center)
        to world normalized coordinate space.
        """
        cx, cy = self.position
        rad = math.radians(self.rotation_deg)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        lx, ly = local_pt
        rx = cx + (lx * cos_a - ly * sin_a)
        ry = cy + (lx * sin_a + ly * cos_a)
        return (rx, ry)

    def inverse_transform_point(self, world_pt: Tuple[float, float]) -> Tuple[float, float]:
        """
        Transforms a world normalized point into local unrotated coordinate space
        centered at (0, 0).
        """
        cx, cy = self.position
        dx = world_pt[0] - cx
        dy = world_pt[1] - cy
        rad = math.radians(-self.rotation_deg)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        lx = dx * cos_a - dy * sin_a
        ly = dx * sin_a + dy * cos_a
        return (lx, ly)
