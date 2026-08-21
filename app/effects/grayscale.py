"""
Grayscale effect with adjustable blend intensity and color tinting options.
"""

from __future__ import annotations

from typing import List

import cv2
import numpy as np

from app.effects.base import BaseEffect, EffectContext, EffectParameter, FrameResult


class GrayscaleEffect(BaseEffect):
    """Converts the frame to grayscale with adjustable blend intensity and artistic tint options."""

    @property
    def name(self) -> str:
        return "Grayscale"

    @property
    def description(self) -> str:
        return "Converts frame to monochromatic luminance with optional artistic tinting."

    def get_parameters(self) -> List[EffectParameter]:
        return [
            EffectParameter(
                name="intensity",
                label="Blend Intensity",
                param_type="float",
                default=1.0,
                min_val=0.0,
                max_val=1.0,
            ),
            EffectParameter(
                name="tint",
                label="Color Tint",
                param_type="enum",
                default="Neutral",
                options=["Neutral", "Cold Cyan", "Warm Sepia", "Matrix Green"],
            ),
        ]

    def process(self, context: EffectContext) -> FrameResult:
        intensity = float(context.parameters.get("intensity", 1.0))
        tint = str(context.parameters.get("tint", "Neutral"))
        frame = context.frame

        if intensity <= 0.01:
            return FrameResult(image=frame)

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        if tint == "Cold Cyan":
            b = np.clip(gray * 1.15, 0, 255).astype(np.uint8)
            g = np.clip(gray * 1.05, 0, 255).astype(np.uint8)
            r = np.clip(gray * 0.85, 0, 255).astype(np.uint8)
            styled = cv2.merge([b, g, r])
        elif tint == "Warm Sepia":
            b = np.clip(gray * 0.75, 0, 255).astype(np.uint8)
            g = np.clip(gray * 0.95, 0, 255).astype(np.uint8)
            r = np.clip(gray * 1.20, 0, 255).astype(np.uint8)
            styled = cv2.merge([b, g, r])
        elif tint == "Matrix Green":
            b = np.clip(gray * 0.50, 0, 255).astype(np.uint8)
            g = np.clip(gray * 1.25, 0, 255).astype(np.uint8)
            r = np.clip(gray * 0.50, 0, 255).astype(np.uint8)
            styled = cv2.merge([b, g, r])
        else:
            styled = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

        if intensity >= 0.99:
            return FrameResult(image=styled)

        blended = cv2.addWeighted(styled, intensity, frame, 1.0 - intensity, 0.0)
        return FrameResult(image=blended)
