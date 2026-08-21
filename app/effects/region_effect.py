"""
Target Region Effect for Oculens.
Applies transformations selectively to the tracked target with feathered alpha blending
to eliminate hard rectangular seams.
"""

from __future__ import annotations

from typing import List

import cv2
import numpy as np

from app.effects.base import BaseEffect, EffectContext, EffectParameter, FrameResult
from app.vision.geometry import Geometry


class RegionEffect(BaseEffect):
    """Processes only the detected target region with feathered edge blending and multiple modes."""

    @property
    def name(self) -> str:
        return "Region Effect"

    @property
    def description(self) -> str:
        return "Applies visual transformation selectively to the tracked target with feathered borders."

    def get_parameters(self) -> List[EffectParameter]:
        return [
            EffectParameter(
                name="mode",
                label="Region Mode",
                param_type="enum",
                default="Pixelate",
                options=["Pixelate", "Invert", "Edge", "Color Pop", "Thermal Region"],
            ),
            EffectParameter(
                name="pixel_size",
                label="Pixel Block Size",
                param_type="int",
                default=12,
                min_val=4.0,
                max_val=32.0,
            ),
            EffectParameter(
                name="feather_radius",
                label="Feather Edge Radius",
                param_type="int",
                default=8,
                min_val=0.0,
                max_val=24.0,
            ),
            EffectParameter(
                name="mask_shape",
                label="Region Shape",
                param_type="enum",
                default="Rectangle",
                options=["Rectangle", "Ellipse"],
            ),
            EffectParameter(
                name="border_highlight",
                label="Highlight Border",
                param_type="bool",
                default=True,
            ),
        ]

    def process(self, context: EffectContext) -> FrameResult:
        frame = context.frame
        target = context.target

        if target is None:
            return FrameResult(image=frame)

        mode = str(context.parameters.get("mode", "Pixelate"))
        pixel_size = int(context.parameters.get("pixel_size", 12))
        feather_radius = max(0, int(context.parameters.get("feather_radius", 8)))
        mask_shape = str(context.parameters.get("mask_shape", "Rectangle"))
        border = bool(context.parameters.get("border_highlight", True))

        region, (rx, ry, rw, rh) = Geometry.extract_region(frame, target.bounds)
        if region is None or rw <= 0 or rh <= 0:
            return FrameResult(image=frame)

        # 1. Produce transformed region
        if mode == "Color Pop":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            out = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
            hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV).astype(np.float32)
            hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.35, 0, 255)
            transformed_region = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

        elif mode == "Pixelate":
            out = frame.copy()
            block_size = max(2, pixel_size)
            small_w = max(1, rw // block_size)
            small_h = max(1, rh // block_size)
            small = cv2.resize(region, (small_w, small_h), interpolation=cv2.INTER_LINEAR)
            transformed_region = cv2.resize(small, (rw, rh), interpolation=cv2.INTER_NEAREST)

        elif mode == "Invert":
            out = frame.copy()
            transformed_region = cv2.bitwise_not(region)

        elif mode == "Edge":
            out = frame.copy()
            gray_reg = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
            edges_reg = cv2.Canny(gray_reg, 50, 150)
            edge_bgr = np.zeros_like(region)
            edge_bgr[edges_reg > 0] = [0, 240, 255]
            transformed_region = edge_bgr

        elif mode == "Thermal Region":
            out = frame.copy()
            gray_reg = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
            transformed_region = cv2.applyColorMap(gray_reg, cv2.COLORMAP_INFERNO)

        else:
            out = frame.copy()
            transformed_region = region

        # 2. Build feathered alpha mask
        mask = np.zeros((rh, rw), dtype=np.float32)
        if mask_shape == "Ellipse":
            cv2.ellipse(mask, (rw // 2, rh // 2), (rw // 2, rh // 2), 0, 0, 360, 1.0, -1)
        else:
            mask.fill(1.0)

        if feather_radius > 0:
            ksize = feather_radius * 2 + 1
            mask = cv2.GaussianBlur(mask, (ksize, ksize), 0)

        # 3. Alpha blend transformed region into target slice
        bg_slice = out[ry : ry + rh, rx : rx + rw].astype(np.float32)
        fg_slice = transformed_region.astype(np.float32)
        mask_3d = mask[:, :, None]

        blended_slice = bg_slice * (1.0 - mask_3d) + fg_slice * mask_3d
        out[ry : ry + rh, rx : rx + rw] = np.clip(blended_slice, 0, 255).astype(np.uint8)

        # 4. Optional subtle border highlight
        if border:
            if mask_shape == "Ellipse":
                cv2.ellipse(out, (rx + rw // 2, ry + rh // 2), (rw // 2, rh // 2), 0, 0, 360, (0, 210, 255), 2)
            else:
                cv2.rectangle(out, (rx, ry), (rx + rw, ry + rh), (0, 210, 255), 2)

        return FrameResult(image=out)
