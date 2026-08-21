"""
Interaction geometry primitives, mathematical utilities, and two-hand geometry solver for Oculens.
Transforms real-time hand landmarks into a stable VirtualQuad in normalized coordinates.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple

import numpy as np

from app.interaction.landmarks import HandObservation


@dataclass
class VirtualQuad:
    """
    Four-corner virtual quadrilateral in normalized camera coordinates [0.0, 1.0].
    Ordering:
        p0: Top-Left
        p1: Top-Right
        p2: Bottom-Right
        p3: Bottom-Left
    """
    p0: Tuple[float, float]
    p1: Tuple[float, float]
    p2: Tuple[float, float]
    p3: Tuple[float, float]

    @property
    def points(self) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float], Tuple[float, float]]:
        """Returns tuple of the 4 corner points (p0, p1, p2, p3)."""
        return (self.p0, self.p1, self.p2, self.p3)

    def as_array(self) -> np.ndarray:
        """Returns 4x2 float array representing the quad vertices."""
        return np.array([self.p0, self.p1, self.p2, self.p3], dtype=np.float32)

    def as_pixel_coords(self, width: int, height: int) -> np.ndarray:
        """Returns 4x2 integer pixel coordinates scaled to image dimensions."""
        pts = self.as_array()
        scaled = np.empty_like(pts, dtype=np.int32)
        scaled[:, 0] = np.clip(np.round(pts[:, 0] * width), 0, width - 1)
        scaled[:, 1] = np.clip(np.round(pts[:, 1] * height), 0, height - 1)
        return scaled


@dataclass
class InteractionGeometry:
    """
    Standardized two-hand virtual geometry representation for Phase 3 and Phase 4.
    """
    center: Tuple[float, float]
    width: float
    height: float
    rotation_deg: float
    scale: float
    quad: VirtualQuad
    valid: bool
    aspect_ratio: float = 0.60
    timestamp: float = 0.0
    left_anchor: Optional[Tuple[float, float]] = None
    right_anchor: Optional[Tuple[float, float]] = None
    stability: float = 1.0


def distance_between_points(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    """Calculate Euclidean distance between two 2D points."""
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])


def midpoint(p1: Tuple[float, float], p2: Tuple[float, float]) -> Tuple[float, float]:
    """Calculate midpoint between two 2D points."""
    return ((p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5)


def angle_between_points(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    """
    Calculate angle in degrees from p1 to p2 relative to positive x-axis.
    Returns angle in [-180.0, 180.0].
    """
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    return math.degrees(math.atan2(dy, dx))


def quad_center(quad: VirtualQuad) -> Tuple[float, float]:
    """Calculate geometric centroid of the quad."""
    cx = (quad.p0[0] + quad.p1[0] + quad.p2[0] + quad.p3[0]) * 0.25
    cy = (quad.p0[1] + quad.p1[1] + quad.p2[1] + quad.p3[1]) * 0.25
    return (cx, cy)


def quad_width(quad: VirtualQuad) -> float:
    """Calculate average width of the quad (top and bottom edges)."""
    top_w = distance_between_points(quad.p0, quad.p1)
    bottom_w = distance_between_points(quad.p3, quad.p2)
    return (top_w + bottom_w) * 0.5


def quad_height(quad: VirtualQuad) -> float:
    """Calculate average height of the quad (left and right edges)."""
    left_h = distance_between_points(quad.p0, quad.p3)
    right_h = distance_between_points(quad.p1, quad.p2)
    return (left_h + right_h) * 0.5


def quad_rotation(quad: VirtualQuad) -> float:
    """Calculate primary orientation angle in degrees along top edge (p0 -> p1)."""
    return angle_between_points(quad.p0, quad.p1)


def create_virtual_quad(
    center: Tuple[float, float],
    width: float,
    height: float,
    rotation_deg: float = 0.0,
) -> VirtualQuad:
    """
    Construct a VirtualQuad rotated around its center in normalized coordinates.
    Corner ordering is always:
        P0: Top-Left
        P1: Top-Right
        P2: Bottom-Right
        P3: Bottom-Left
    """
    rad = math.radians(rotation_deg)
    cos_a = math.cos(rad)
    sin_a = math.sin(rad)

    hw = width * 0.5
    hh = height * 0.5

    # Local corners relative to center before rotation
    local_corners = [
        (-hw, -hh),  # p0: Top-Left
        (hw, -hh),   # p1: Top-Right
        (hw, hh),    # p2: Bottom-Right
        (-hw, hh),   # p3: Bottom-Left
    ]

    rotated_pts = []
    for lx, ly in local_corners:
        rx = lx * cos_a - ly * sin_a + center[0]
        ry = lx * sin_a + ly * cos_a + center[1]
        rotated_pts.append((rx, ry))

    return VirtualQuad(
        p0=rotated_pts[0],
        p1=rotated_pts[1],
        p2=rotated_pts[2],
        p3=rotated_pts[3],
    )


class GeometrySolver:
    """
    Solves two-hand index fingertip interaction geometry with temporal stabilization,
    adaptive velocity-aware smoothing, rotation continuity, and safe bounding constraints.
    """

    INDEX_FINGER_TIP_INDEX = 8

    def __init__(
        self,
        geometry_scale: float = 1.0,
        aspect_ratio: float = 0.6,
        min_distance: float = 0.05,
        max_distance: float = 0.9,
        min_width: float = 0.08,
        max_width: float = 0.95,
        base_smoothing: float = 0.35,
    ) -> None:
        self.geometry_scale = geometry_scale
        self.aspect_ratio = aspect_ratio
        self.min_distance = min_distance
        self.max_distance = max_distance
        self.min_width = min_width
        self.max_width = max_width
        self.base_smoothing = base_smoothing

        # Temporal filter states
        self._smoothed_center: Optional[Tuple[float, float]] = None
        self._smoothed_width: Optional[float] = None
        self._smoothed_height: Optional[float] = None
        self._smoothed_rotation: Optional[float] = None
        self._smoothed_scale: Optional[float] = None
        self._last_timestamp: float = 0.0
        self._stability: float = 1.0

    def reset(self) -> None:
        """Reset temporal smoothing filters."""
        self._smoothed_center = None
        self._smoothed_width = None
        self._smoothed_height = None
        self._smoothed_rotation = None
        self._smoothed_scale = None
        self._last_timestamp = 0.0
        self._stability = 1.0

    def _extract_index_tips(
        self, hands: List[HandObservation]
    ) -> Optional[Tuple[Tuple[float, float], Tuple[float, float]]]:
        """
        Extracts index fingertip coordinates from two hands.
        Returns (left_tip, right_tip) ordered primarily by handedness or x-coordinate.
        """
        if len(hands) < 2:
            return None

        hand_tips: List[Tuple[str, Tuple[float, float]]] = []
        for hand in hands[:2]:
            pts = hand.landmarks.points
            if len(pts) > self.INDEX_FINGER_TIP_INDEX:
                tip = pts[self.INDEX_FINGER_TIP_INDEX]
                handedness = hand.handedness or "Unknown"
                hand_tips.append((handedness, (tip.x, tip.y)))

        if len(hand_tips) < 2:
            return None

        # Determine Left vs Right anchor
        h1_side, h1_pt = hand_tips[0]
        h2_side, h2_pt = hand_tips[1]

        if h1_side == "Left" and h2_side == "Right":
            left_pt, right_pt = h1_pt, h2_pt
        elif h1_side == "Right" and h2_side == "Left":
            left_pt, right_pt = h2_pt, h1_pt
        else:
            # Sort by horizontal coordinate (left-most x is Left anchor)
            if h1_pt[0] <= h2_pt[0]:
                left_pt, right_pt = h1_pt, h2_pt
            else:
                left_pt, right_pt = h2_pt, h1_pt

        return (left_pt, right_pt)

    def _smooth_angle(self, prev_deg: float, target_deg: float, alpha: float) -> float:
        """Smooths angle accounting for -180/180 degree boundary wrap-around."""
        diff = (target_deg - prev_deg + 180.0) % 360.0 - 180.0
        smoothed = prev_deg + alpha * diff
        return (smoothed + 180.0) % 360.0 - 180.0

    def solve(
        self,
        hands: List[HandObservation],
        timestamp: float = 0.0,
        two_hand_transform: Optional[Any] = None,
    ) -> InteractionGeometry:
        """
        Derives interaction geometry from two hands.
        If two_hand_transform is provided and active, uses its transformed geometry.
        Returns an InteractionGeometry dataclass.
        """
        tips = self._extract_index_tips(hands)
        if tips is None:
            # Not enough hands or missing index fingertip landmarks
            default_quad = VirtualQuad((0.0, 0.0), (0.0, 0.0), (0.0, 0.0), (0.0, 0.0))
            return InteractionGeometry(
                center=(0.5, 0.5) if self._smoothed_center is None else self._smoothed_center,
                width=0.0 if self._smoothed_width is None else self._smoothed_width,
                height=0.0 if self._smoothed_height is None else self._smoothed_height,
                rotation_deg=0.0 if self._smoothed_rotation is None else self._smoothed_rotation,
                scale=0.0 if self._smoothed_scale is None else self._smoothed_scale,
                aspect_ratio=self.aspect_ratio,
                quad=default_quad,
                valid=False,
                timestamp=timestamp,
                left_anchor=None,
                right_anchor=None,
                stability=0.0,
            )

        p_left, p_right = tips

        # If active Phase 8 TwoHandTransform is provided, use its quad and attributes
        if two_hand_transform is not None and getattr(two_hand_transform, "is_active", False) and getattr(two_hand_transform, "portal_quad", None) is not None:
            return InteractionGeometry(
                center=two_hand_transform.portal_center,
                width=two_hand_transform.portal_width,
                height=two_hand_transform.portal_height,
                rotation_deg=two_hand_transform.portal_rotation,
                scale=two_hand_transform.scale,
                aspect_ratio=self.aspect_ratio,
                quad=two_hand_transform.portal_quad,
                valid=True,
                timestamp=timestamp,
                left_anchor=p_left,
                right_anchor=p_right,
                stability=self._stability,
            )

        # 1. Calculate raw geometric properties
        raw_center = midpoint(p_left, p_right)
        raw_distance = distance_between_points(p_left, p_right)
        clamped_distance = max(self.min_distance, min(self.max_distance, raw_distance))

        raw_rotation = angle_between_points(p_left, p_right)
        raw_width = max(self.min_width, min(self.max_width, clamped_distance * self.geometry_scale))
        raw_height = raw_width * self.aspect_ratio
        raw_scale = clamped_distance / 0.35  # Normalized scale reference

        # 2. Velocity-adaptive temporal smoothing
        if self._smoothed_center is None:
            # First frame initialization
            smoothed_center = raw_center
            smoothed_width = raw_width
            smoothed_height = raw_height
            smoothed_rotation = raw_rotation
            smoothed_scale = raw_scale
            stability = 1.0
        else:
            # Measure velocity (movement magnitude)
            movement = distance_between_points(self._smoothed_center, raw_center)
            # Fast movement -> higher alpha (more responsive), Slow movement -> lower alpha (smooth)
            adaptive_alpha = min(0.85, max(self.base_smoothing, self.base_smoothing + movement * 3.0))

            cx = self._smoothed_center[0] + adaptive_alpha * (raw_center[0] - self._smoothed_center[0])
            cy = self._smoothed_center[1] + adaptive_alpha * (raw_center[1] - self._smoothed_center[1])
            smoothed_center = (cx, cy)

            smoothed_width = self._smoothed_width + adaptive_alpha * (raw_width - self._smoothed_width)
            smoothed_height = smoothed_width * self.aspect_ratio
            smoothed_scale = self._smoothed_scale + adaptive_alpha * (raw_scale - self._smoothed_scale)
            smoothed_rotation = self._smooth_angle(self._smoothed_rotation, raw_rotation, adaptive_alpha)

            # Stability metric: high when movement is low
            stability = float(max(0.0, min(1.0, 1.0 - movement * 5.0)))

        # Update cached smoothing states
        self._smoothed_center = smoothed_center
        self._smoothed_width = smoothed_width
        self._smoothed_height = smoothed_height
        self._smoothed_rotation = smoothed_rotation
        self._smoothed_scale = smoothed_scale
        self._last_timestamp = timestamp
        self._stability = stability

        # 3. Position safety constraints
        # Ensure center stays within [0.05, 0.95]
        safe_cx = max(0.05, min(0.95, smoothed_center[0]))
        safe_cy = max(0.05, min(0.95, smoothed_center[1]))
        safe_center = (safe_cx, safe_cy)

        # 4. Generate VirtualQuad corners
        quad = create_virtual_quad(
            center=safe_center,
            width=smoothed_width,
            height=smoothed_height,
            rotation_deg=smoothed_rotation,
        )

        return InteractionGeometry(
            center=safe_center,
            width=smoothed_width,
            height=smoothed_height,
            rotation_deg=smoothed_rotation,
            scale=smoothed_scale,
            aspect_ratio=self.aspect_ratio,
            quad=quad,
            valid=True,
            timestamp=timestamp,
            left_anchor=p_left,
            right_anchor=p_right,
            stability=stability,
        )
