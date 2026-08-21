"""
Geometry and Coordinate Conversion module for Oculens.
Centralizes coordinate normalization, region bounds clamping, aspect scaling,
and perspective warping.
"""

from __future__ import annotations

from typing import Optional, Tuple

import cv2
import numpy as np


class Geometry:
    """Centralized geometric operations and coordinate conversions."""

    @staticmethod
    def normalize_coordinates(x: float, y: float, frame_w: int, frame_h: int) -> Tuple[float, float]:
        """Converts pixel coordinates to normalized range [0.0, 1.0]."""
        fw = max(float(frame_w), 1.0)
        fh = max(float(frame_h), 1.0)
        nx = float(np.clip(x / fw, 0.0, 1.0))
        ny = float(np.clip(y / fh, 0.0, 1.0))
        return (nx, ny)

    @staticmethod
    def denormalize_coordinates(nx: float, ny: float, frame_w: int, frame_h: int) -> Tuple[int, int]:
        """Converts normalized coordinates [0.0, 1.0] to pixel coordinates."""
        x = int(round(nx * frame_w))
        y = int(round(ny * frame_h))
        return (x, y)

    @staticmethod
    def clamp_bounds(bounds: Tuple[int, int, int, int], frame_w: int, frame_h: int) -> Tuple[int, int, int, int]:
        """
        Clamps (x, y, w, h) bounding box to valid image frame dimensions.
        Guarantees non-negative coordinates and valid width/height within image boundaries.
        Returns (0, 0, 0, 0) if bounding box is completely outside frame.
        """
        x, y, w, h = bounds
        if frame_w <= 0 or frame_h <= 0 or w <= 0 or h <= 0:
            return (0, 0, 0, 0)

        x1 = max(0, x)
        y1 = max(0, y)
        x2 = min(frame_w, x + w)
        y2 = min(frame_h, y + h)

        if x1 >= x2 or y1 >= y2:
            return (0, 0, 0, 0)

        return (int(x1), int(y1), int(x2 - x1), int(y2 - y1))

    @staticmethod
    def scale_bounds(
        bounds: Tuple[int, int, int, int],
        scale_factor: float,
        frame_w: int,
        frame_h: int,
    ) -> Tuple[int, int, int, int]:
        """Scales a bounding box relative to its center, clamped to frame dimensions."""
        x, y, w, h = bounds
        if w <= 0 or h <= 0 or scale_factor <= 0:
            return Geometry.clamp_bounds(bounds, frame_w, frame_h)

        cx = x + w / 2.0
        cy = y + h / 2.0

        new_w = w * scale_factor
        new_h = h * scale_factor

        new_x = int(round(cx - new_w / 2.0))
        new_y = int(round(cy - new_h / 2.0))
        new_iw = int(round(new_w))
        new_ih = int(round(new_h))

        return Geometry.clamp_bounds((new_x, new_y, new_iw, new_ih), frame_w, frame_h)

    @staticmethod
    def extract_region(
        frame: np.ndarray,
        bounds: Tuple[int, int, int, int],
    ) -> Tuple[Optional[np.ndarray], Tuple[int, int, int, int]]:
        """
        Safely extracts an image slice from frame using bounds (x, y, w, h).
        Returns (region_array, valid_clamped_bounds). Returns (None, (0,0,0,0)) if invalid.
        """
        if frame is None or frame.size == 0:
            return None, (0, 0, 0, 0)

        fh, fw = frame.shape[:2]
        cx, cy, cw, ch = Geometry.clamp_bounds(bounds, fw, fh)

        if cw <= 0 or ch <= 0:
            return None, (cx, cy, 0, 0)

        region = frame[cy : cy + ch, cx : cx + cw].copy()
        return region, (cx, cy, cw, ch)

    @staticmethod
    def compute_perspective_quad(
        bounds: Tuple[int, int, int, int],
        rotation_deg: float = 0.0,
        tilt_x: float = 0.0,
        tilt_y: float = 0.0,
    ) -> np.ndarray:
        """
        Computes 4 corner points (top-left, top-right, bottom-right, bottom-left) in float32
        for perspective warping based on bounding box, rotation, and tilt deltas.
        """
        x, y, w, h = bounds
        # Base rectangle points
        pts = np.array([
            [x + tilt_x, y + tilt_y],           # Top-left
            [x + w - tilt_x, y - tilt_y],       # Top-right
            [x + w + tilt_x, y + h + tilt_y],   # Bottom-right
            [x - tilt_x, y + h - tilt_y],       # Bottom-left
        ], dtype=np.float32)

        if abs(rotation_deg) > 0.01:
            cx = x + w / 2.0
            cy = y + h / 2.0
            rad = np.radians(rotation_deg)
            cos_a = np.cos(rad)
            sin_a = np.sin(rad)

            rotated_pts = np.zeros_like(pts)
            for i, (px, py) in enumerate(pts):
                dx = px - cx
                dy = py - cy
                rx = cx + (dx * cos_a - dy * sin_a)
                ry = cy + (dx * sin_a + dy * cos_a)
                rotated_pts[i] = [rx, ry]
            return rotated_pts

        return pts

    @staticmethod
    def warp_perspective(
        image: np.ndarray,
        src_quad: np.ndarray,
        dst_quad: np.ndarray,
        out_size: Tuple[int, int],
    ) -> np.ndarray:
        """Warps image from src_quad to dst_quad with output size (width, height)."""
        matrix = cv2.getPerspectiveTransform(src_quad.astype(np.float32), dst_quad.astype(np.float32))
        warped = cv2.warpPerspective(image, matrix, out_size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        return warped
