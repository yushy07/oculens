"""
Portal Effects for Oculens (Phase 5: Portal + Effect Engine).
Integrates the two-hand virtual portal with Oculens Effect Engine by reusing existing
full-frame visual effects (Original, Grayscale, ColorMap, Edge, Signature) and rendering them
strictly inside the interactive VirtualQuad with live perspective warping, soft feathered masking,
geometric laboratory borders, and subtle glow.
"""

from __future__ import annotations

import logging
from typing import List, Optional

import cv2
import numpy as np

from app.effects.base import BaseEffect, EffectContext, EffectParameter, FrameResult
from app.effects.color_map import ColorMapEffect
from app.effects.edges import EdgeEffect
from app.effects.grayscale import GrayscaleEffect
from app.effects.original import OriginalEffect
from app.effects.signature_effect import SignatureEffect
from app.interaction.portal_state import PortalState

logger = logging.getLogger(__name__)


class PortalAdapterEffect(BaseEffect):
    """
    Adapter that executes any underlying BaseEffect visual transformation
    and maps the output into the user's hand-controlled VirtualQuad geometry.
    """

    COLOR_PALETTES = {
        "Cyan Glow": {"border": (0, 210, 255), "glow": (0, 160, 255), "corner": (0, 255, 255)},
        "Amber Lab": {"border": (0, 180, 255), "glow": (0, 120, 255), "corner": (0, 220, 255)},
        "Emerald HUD": {"border": (0, 240, 120), "glow": (0, 180, 80), "corner": (100, 255, 160)},
        "Monochrome": {"border": (220, 225, 230), "glow": (140, 150, 160), "corner": (255, 255, 255)},
    }

    def __init__(self, name: str, description: str, delegate: BaseEffect) -> None:
        self._name = name
        self._description = description
        self.delegate = delegate

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    def initialize(self) -> None:
        self.delegate.initialize()

    def reset(self) -> None:
        self.delegate.reset()

    def get_parameters(self) -> List[EffectParameter]:
        """Combines the delegate effect parameters with portal geometry/styling parameters."""
        delegate_params = self.delegate.get_parameters()
        portal_params = [
            EffectParameter(
                name="zoom_factor",
                label="Source Zoom",
                param_type="float",
                default=1.2,
                min_val=0.5,
                max_val=2.5,
            ),
            EffectParameter(
                name="border_style",
                label="Border Style",
                param_type="enum",
                default="Cyan Glow",
                options=["Cyan Glow", "Amber Lab", "Emerald HUD", "Monochrome"],
            ),
            EffectParameter(
                name="glow_intensity",
                label="Glow Intensity",
                param_type="float",
                default=0.7,
                min_val=0.0,
                max_val=1.0,
            ),
            EffectParameter(
                name="feather_radius",
                label="Edge Feather",
                param_type="int",
                default=4,
                min_val=0.0,
                max_val=16.0,
            ),
        ]
        return delegate_params + portal_params

    def _render_portal_boundary_and_glow(
        self,
        img: np.ndarray,
        pts: np.ndarray,
        palette: dict,
        glow_intensity: float,
        opacity: float,
    ) -> np.ndarray:
        """Renders geometric laboratory border lines, outer glow layers, and corner brackets."""
        if opacity <= 0.01:
            return img

        out = img.copy()
        int_pts = pts.astype(np.int32)
        border_col = palette["border"]
        glow_col = palette["glow"]
        corner_col = palette["corner"]

        effective_glow = glow_intensity * opacity

        # 1. Outer Glow passes (blurred polylines)
        if effective_glow > 0.05:
            glow_layer = np.zeros_like(out)
            cv2.polylines(glow_layer, [int_pts], isClosed=True, color=glow_col, thickness=8, lineType=cv2.LINE_AA)
            glow_blurred = cv2.GaussianBlur(glow_layer, (15, 15), 0)
            glow_weight = effective_glow * 0.5
            out = cv2.addWeighted(out, 1.0, glow_blurred, glow_weight, 0)

        # 2. Main sharp geometric border
        border_alpha = min(1.0, opacity * 0.95)
        if border_alpha >= 0.95:
            cv2.polylines(out, [int_pts], isClosed=True, color=border_col, thickness=2, lineType=cv2.LINE_AA)
        else:
            border_layer = out.copy()
            cv2.polylines(border_layer, [int_pts], isClosed=True, color=border_col, thickness=2, lineType=cv2.LINE_AA)
            out = cv2.addWeighted(out, 1.0 - border_alpha, border_layer, border_alpha, 0)

        # 3. Corner bracket indicators at P0, P1, P2, P3
        for i in range(4):
            curr_pt = pts[i]
            prev_pt = pts[(i - 1) % 4]
            next_pt = pts[(i + 1) % 4]

            v_prev = prev_pt - curr_pt
            v_next = next_pt - curr_pt
            len_prev = np.linalg.norm(v_prev)
            len_next = np.linalg.norm(v_next)

            bracket_len = 16.0
            if len_prev > 1.0:
                p_arm1 = (curr_pt + (v_prev / len_prev) * min(bracket_len, len_prev * 0.4)).astype(np.int32)
                cv2.line(out, tuple(curr_pt.astype(np.int32)), tuple(p_arm1), corner_col, 3, cv2.LINE_AA)
            if len_next > 1.0:
                p_arm2 = (curr_pt + (v_next / len_next) * min(bracket_len, len_next * 0.4)).astype(np.int32)
                cv2.line(out, tuple(curr_pt.astype(np.int32)), tuple(p_arm2), corner_col, 3, cv2.LINE_AA)

            cv2.circle(out, tuple(curr_pt.astype(np.int32)), 3, corner_col, -1, cv2.LINE_AA)

        return out

    def process(self, context: EffectContext) -> FrameResult:
        frame = context.frame
        fh, fw = frame.shape[:2]

        # Extract portal geometry and state
        portal_state: Optional[PortalState] = getattr(context, "portal_state", None)
        geometry = None
        opacity = 0.0

        if portal_state is not None and portal_state.active and portal_state.geometry is not None:
            geometry = portal_state.geometry
            opacity = portal_state.opacity
        elif context.interaction_state is not None and getattr(context.interaction_state, "geometry", None) is not None:
            geom = context.interaction_state.geometry
            if geom.valid:
                geometry = geom
                opacity = 1.0

        # If no active portal geometry or zero opacity, return original frame cleanly
        if geometry is None or opacity <= 0.001:
            return FrameResult(image=frame, metadata={"portal_active": False, "opacity": 0.0})

        # Extract portal styling parameters
        zoom_factor = float(context.parameters.get("zoom_factor", 1.2))
        border_style = str(context.parameters.get("border_style", "Cyan Glow"))
        glow_intensity = float(context.parameters.get("glow_intensity", 0.7))
        feather_radius = max(0, int(context.parameters.get("feather_radius", 4)))

        palette = self.COLOR_PALETTES.get(border_style, self.COLOR_PALETTES["Cyan Glow"])

        # 1. Execute delegate visual effect on the input frame
        try:
            delegate_res = self.delegate.process(context)
            processed_source = delegate_res.image
        except Exception as e:
            logger.exception(f"Delegate effect '{self.delegate.name}' failed in portal: {e}")
            processed_source = frame

        # 2. Get destination quad points in pixel coordinates
        quad = geometry.quad
        dst_pts = quad.as_pixel_coords(fw, fh).astype(np.float32)

        # 3. Derive source crop rectangle in pixel coordinates
        src_cx = fw * 0.5
        src_cy = fh * 0.5
        src_w = max(40.0, min(float(fw), fw * geometry.width * zoom_factor))
        src_h = max(30.0, min(float(fh), fh * geometry.height * zoom_factor))

        src_hw = src_w * 0.5
        src_hh = src_h * 0.5

        src_p0 = (max(0.0, src_cx - src_hw), max(0.0, src_cy - src_hh))
        src_p1 = (min(float(fw - 1), src_cx + src_hw), max(0.0, src_cy - src_hh))
        src_p2 = (min(float(fw - 1), src_cx + src_hw), min(float(fh - 1), src_cy + src_hh))
        src_p3 = (max(0.0, src_cx - src_hw), min(float(fh - 1), src_cy + src_hh))

        src_pts = np.array([src_p0, src_p1, src_p2, src_p3], dtype=np.float32)

        # 4. Compute perspective transformation matrix
        try:
            M = cv2.getPerspectiveTransform(src_pts, dst_pts)
        except Exception:
            return FrameResult(image=frame, metadata={"error": "Perspective transform failed"})

        # 5. Warp processed source into destination perspective space
        warped = cv2.warpPerspective(
            processed_source,
            M,
            (fw, fh),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REFLECT_101,
        )

        # 6. Build polygon mask with optional edge feathering
        mask = np.zeros((fh, fw), dtype=np.float32)
        cv2.fillConvexPoly(mask, dst_pts.astype(np.int32), 1.0)

        if feather_radius > 0:
            ksize = feather_radius * 2 + 1
            mask = cv2.GaussianBlur(mask, (ksize, ksize), 0)

        # 7. Alpha composite warped portal content into base frame
        mask_3d = (mask * opacity)[:, :, None]
        base_float = frame.astype(np.float32)
        warped_float = warped.astype(np.float32)
        blended = base_float * (1.0 - mask_3d) + warped_float * mask_3d
        out = np.clip(blended, 0, 255).astype(np.uint8)

        # 8. Render geometric border, glow, and corner indicators
        out = self._render_portal_boundary_and_glow(out, dst_pts, palette, glow_intensity, opacity)

        return FrameResult(
            image=out,
            metadata={
                "portal_active": True,
                "portal_effect": self._name,
                "opacity": opacity,
                "center": geometry.center,
                "rotation_deg": geometry.rotation_deg,
                "scale": geometry.scale,
            },
        )


# Concrete Phase 5 Portal Experiment Classes

class OriginalPortalEffect(PortalAdapterEffect):
    """Hand-controlled portal displaying live camera content with perspective mapping."""

    def __init__(self) -> None:
        super().__init__(
            name="Original Portal",
            description="Live camera feed mapped into two-hand virtual portal with perspective transformation.",
            delegate=OriginalEffect(),
        )


class GrayscalePortalEffect(PortalAdapterEffect):
    """Hand-controlled portal displaying grayscale transformation with tint options."""

    def __init__(self) -> None:
        super().__init__(
            name="Grayscale Portal",
            description="Grayscale luminance and laboratory tint transformation inside hand portal.",
            delegate=GrayscaleEffect(),
        )


class ColorMapPortalEffect(PortalAdapterEffect):
    """Hand-controlled portal displaying OpenCV false-color mappings."""

    def __init__(self) -> None:
        super().__init__(
            name="Color Map Portal",
            description="False-color spectral visualization mapped into two-hand portal.",
            delegate=ColorMapEffect(),
        )


class EdgePortalEffect(PortalAdapterEffect):
    """Hand-controlled portal displaying Canny edge detection and neon lines."""

    def __init__(self) -> None:
        super().__init__(
            name="Edge Portal",
            description="Multi-scale edge detection and neon luminescence inside hand portal.",
            delegate=EdgeEffect(),
        )


class SignaturePortalEffect(PortalAdapterEffect):
    """Hand-controlled portal combining vision tracking, motion dynamics, and perspective grid."""

    def __init__(self) -> None:
        super().__init__(
            name="Signature Portal",
            description="Geometry-aware perspective grid and motion-reactive signature transformation inside hand portal.",
            delegate=SignatureEffect(),
        )
