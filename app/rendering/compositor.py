"""
Compositor module for Oculens.
Handles safe region blending, edge clamping, and masked compositing.
"""

from __future__ import annotations

from typing import Tuple

import cv2
import numpy as np

from app.vision.geometry import Geometry


class Compositor:
    """Safely blends processed regions and overlays back onto the base frame."""

    @staticmethod
    def composite_region(
        base_frame: np.ndarray,
        region: np.ndarray,
        bounds: Tuple[int, int, int, int],
        alpha: float = 1.0,
    ) -> np.ndarray:
        """
        Composites a region image onto base_frame at specified bounds with alpha blending.
        Clamps bounds safely to prevent buffer overflows or slicing errors.
        """
        if base_frame is None or region is None or region.size == 0:
            return base_frame

        fh, fw = base_frame.shape[:2]
        cx, cy, cw, ch = Geometry.clamp_bounds(bounds, fw, fh)

        if cw <= 0 or ch <= 0:
            return base_frame

        out = base_frame.copy()
        reg_resized = cv2.resize(region, (cw, ch), interpolation=cv2.INTER_LINEAR)

        if alpha >= 0.99:
            out[cy : cy + ch, cx : cx + cw] = reg_resized
        elif alpha <= 0.01:
            pass
        else:
            current_slice = out[cy : cy + ch, cx : cx + cw].astype(np.float32)
            reg_float = reg_resized.astype(np.float32)
            blended = current_slice * (1.0 - alpha) + reg_float * alpha
            out[cy : cy + ch, cx : cx + cw] = np.clip(blended, 0, 255).astype(np.uint8)

        return out
