"""
Color Map transformation effect using OpenCV colormaps.
"""

from __future__ import annotations

from typing import Dict, List

import cv2

from app.effects.base import BaseEffect, EffectContext, EffectParameter, FrameResult

COLORMAP_MAP: Dict[str, int] = {
    "Inferno": cv2.COLORMAP_INFERNO,
    "Viridis": cv2.COLORMAP_VIRIDIS,
    "Ocean": cv2.COLORMAP_OCEAN,
    "Jet": cv2.COLORMAP_JET,
    "Bone": cv2.COLORMAP_BONE,
    "Plasma": cv2.COLORMAP_PLASMA,
    "Magma": cv2.COLORMAP_MAGMA,
}


class ColorMapEffect(BaseEffect):
    """Applies pseudocolor colormaps to the video feed."""

    @property
    def name(self) -> str:
        return "Color Map"

    @property
    def description(self) -> str:
        return "Applies pseudocolor thermal/spectral maps."

    def get_parameters(self) -> List[EffectParameter]:
        return [
            EffectParameter(
                name="colormap",
                label="Color Palette",
                param_type="enum",
                default="Inferno",
                options=list(COLORMAP_MAP.keys()),
            ),
            EffectParameter(
                name="blend",
                label="Color Blend",
                param_type="float",
                default=1.0,
                min_val=0.0,
                max_val=1.0,
            ),
        ]

    def process(self, context: EffectContext) -> FrameResult:
        palette_name = str(context.parameters.get("colormap", "Inferno"))
        blend = float(context.parameters.get("blend", 1.0))
        frame = context.frame

        cv_cmap = COLORMAP_MAP.get(palette_name, cv2.COLORMAP_INFERNO)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        colored = cv2.applyColorMap(gray, cv_cmap)

        if blend >= 0.99:
            return FrameResult(image=colored)
        elif blend <= 0.01:
            return FrameResult(image=frame)

        blended = cv2.addWeighted(colored, blend, frame, 1.0 - blend, 0.0)
        return FrameResult(image=blended)
