"""
Hand-Controlled Virtual Portal Effect for Oculens (Phase 4).
Maps transformed live camera content into the two-hand VirtualQuad with perspective warping,
geometric laboratory borders, subtle ambient glow, and smooth alpha blending.
"""

from __future__ import annotations

from typing import List, Optional

import cv2
import numpy as np

from app.effects.base import BaseEffect, EffectContext, EffectParameter, FrameResult
from app.interaction.portal_state import PortalState


class HandPortalEffect(BaseEffect):
    """
    Two-hand controlled virtual portal effect.
    Transforms live camera region into the user's interactive VirtualQuad geometry.
    """

    COLOR_PALETTES = {
        "Cyan Glow": {"border": (0, 210, 255), "glow": (0, 160, 255), "corner": (0, 255, 255)},
        "Amber Lab": {"border": (0, 180, 255), "glow": (0, 120, 255), "corner": (0, 220, 255)},
        "Emerald HUD": {"border": (0, 240, 120), "glow": (0, 180, 80), "corner": (100, 255, 160)},
        "Monochrome": {"border": (220, 225, 230), "glow": (140, 150, 160), "corner": (255, 255, 255)},
    }

    @property
    def name(self) -> str:
        return "Hand Portal"

    @property
    def description(self) -> str:
        return "Two-hand controlled virtual portal with live perspective mapping and laboratory border glow."

    def get_parameters(self) -> List[EffectParameter]:
        return [
            EffectParameter(
                name="portal_content",
                label="Portal Content",
                param_type="enum",
                default="Live Feed",
                options=["Live Feed", "Mirror Feed", "Thermal Vision", "Edge Portal", "Cyberpunk Color"],
            ),
            EffectParameter(
                name="zoom_factor",
                label="Source Zoom",
                param_type="float",
                default=1.2,
                min_val=0.6,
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

    def _prepare_source_image(self, frame: np.ndarray, content_mode: str) -> np.ndarray:
        """Applies style treatment to the source image before perspective mapping."""
        if content_mode == "Mirror Feed":
            return cv2.flip(frame, 1)

        elif content_mode == "Thermal Vision":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            return cv2.applyColorMap(gray, cv2.COLORMAP_INFERNO)

        elif content_mode == "Edge Portal":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 60, 160)
            edge_bgr = np.zeros_like(frame)
            edge_bgr[edges > 0] = [0, 230, 255]
            # Subtle background dimming
            dimmed = (frame * 0.25).astype(np.uint8)
            return cv2.add(dimmed, edge_bgr)

        elif content_mode == "Cyberpunk Color":
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)
            hsv[:, :, 0] = (hsv[:, :, 0] + 15) % 180  # Hue shift
            hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.45, 0, 255)  # Saturation boost
            hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.1, 0, 255)  # Value boost
            return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

        # Default Live Feed
        return frame

    def _render_portal_boundary_and_glow(
        self,
        img: np.ndarray,
        pts: np.ndarray,
        palette: dict,
        glow_intensity: float,
        opacity: float,
    ) -> np.ndarray:
        """
        Renders geometric laboratory border lines, outer glow layers, and corner brackets.
        """
        if opacity <= 0.01:
            return img

        out = img.copy()
        int_pts = pts.astype(np.int32)
        border_col = palette["border"]
        glow_col = palette["glow"]
        corner_col = palette["corner"]

        effective_glow = glow_intensity * opacity

        # 1. Outer Glow passes (subtle semi-transparent blurred contours)
        if effective_glow > 0.05:
            glow_layer = np.zeros_like(out)
            # Thicker soft glow line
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

            # Unit vectors towards neighboring vertices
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

            # Center corner dot
            cv2.circle(out, tuple(curr_pt.astype(np.int32)), 3, corner_col, -1, cv2.LINE_AA)

        return out

    def process(self, context: EffectContext) -> FrameResult:
        frame = context.frame
        fh, fw = frame.shape[:2]

        # Extract parameters
        content_mode = str(context.parameters.get("portal_content", "Live Feed"))
        zoom_factor = float(context.parameters.get("zoom_factor", 1.2))
        border_style = str(context.parameters.get("border_style", "Cyan Glow"))
        glow_intensity = float(context.parameters.get("glow_intensity", 0.7))
        feather_radius = max(0, int(context.parameters.get("feather_radius", 4)))

        palette = self.COLOR_PALETTES.get(border_style, self.COLOR_PALETTES["Cyan Glow"])

        # Check for portal state or interaction geometry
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

        if geometry is None or opacity <= 0.001:
            return FrameResult(image=frame, metadata={"portal_active": False, "opacity": 0.0})

        # 1. Get destination quad points in pixel coordinates
        quad = geometry.quad
        dst_pts = quad.as_pixel_coords(fw, fh).astype(np.float32)

        # 2. Derive source crop rectangle in pixel coordinates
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

        # 3. Compute perspective transformation matrix
        try:
            M = cv2.getPerspectiveTransform(src_pts, dst_pts)
        except Exception:
            return FrameResult(image=frame, metadata={"error": "Perspective transform computation failed"})

        # 4. Prepare styled source content
        source_frame = self._prepare_source_image(frame, content_mode)

        # 5. Warp source into destination space
        warped = cv2.warpPerspective(
            source_frame,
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

        # 7. Alpha composite warped portal into base frame
        mask_3d = (mask * opacity)[:, :, None]
        base_float = frame.astype(np.float32)
        warped_float = warped.astype(np.float32)
        blended = base_float * (1.0 - mask_3d) + warped_float * mask_3d
        out = np.clip(blended, 0, 255).astype(np.uint8)

        # 8. Render portal border, glow, and corner indicators
        out = self._render_portal_boundary_and_glow(out, dst_pts, palette, glow_intensity, opacity)

        return FrameResult(
            image=out,
            metadata={
                "portal_active": True,
                "opacity": opacity,
                "center": geometry.center,
                "rotation_deg": geometry.rotation_deg,
                "scale": geometry.scale,
            },
        )
