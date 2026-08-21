"""
Edge Detection effect using Canny algorithm with threshold, color, and overlay controls.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import cv2
import numpy as np

from app.effects.base import BaseEffect, EffectContext, EffectParameter, FrameResult

EDGE_COLORS: Dict[str, Tuple[int, int, int]] = {
    "Neon Cyan": (255, 210, 0),      # BGR
    "Cyber Green": (80, 255, 0),     # BGR
    "Laser Pink": (200, 0, 255),     # BGR
    "Electric Gold": (0, 215, 255),   # BGR
    "White": (255, 255, 255),        # BGR
}


class EdgeEffect(BaseEffect):
    """Applies Canny edge detection with threshold tuning and optional overlay/color modes."""

    @property
    def name(self) -> str:
        return "Edge"

    @property
    def description(self) -> str:
        return "Highlights structural edges with customizable thresholds, palettes, and overlays."

    def get_parameters(self) -> List[EffectParameter]:
        return [
            EffectParameter(
                name="threshold1",
                label="Lower Threshold",
                param_type="int",
                default=50,
                min_val=10.0,
                max_val=200.0,
            ),
            EffectParameter(
                name="threshold2",
                label="Upper Threshold",
                param_type="int",
                default=150,
                min_val=50.0,
                max_val=300.0,
            ),
            EffectParameter(
                name="edge_color",
                label="Edge Color",
                param_type="enum",
                default="Neon Cyan",
                options=list(EDGE_COLORS.keys()),
            ),
            EffectParameter(
                name="overlay_on_original",
                label="Overlay on Original",
                param_type="bool",
                default=False,
            ),
        ]

    def process(self, context: EffectContext) -> FrameResult:
        t1 = int(context.parameters.get("threshold1", 50))
        t2 = int(context.parameters.get("threshold2", 150))
        color_name = str(context.parameters.get("edge_color", "Neon Cyan"))
        overlay = bool(context.parameters.get("overlay_on_original", False))

        frame = context.frame
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (3, 3), 0)
        edges = cv2.Canny(blurred, min(t1, t2), max(t1, t2))

        bgr_color = EDGE_COLORS.get(color_name, (255, 210, 0))

        if overlay:
            colored_edges = np.zeros_like(frame)
            colored_edges[edges > 0] = bgr_color
            out = frame.copy()
            mask = edges > 0
            out[mask] = colored_edges[mask]
            return FrameResult(image=out)
        else:
            colored_edges = np.zeros_like(frame)
            colored_edges[edges > 0] = bgr_color
            return FrameResult(image=colored_edges)
