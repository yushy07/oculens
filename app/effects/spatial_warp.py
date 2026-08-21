"""
Spatial Warp and Distortion Subsystem for Phase 9.
Applies motion-driven perspective and radial ripple displacements
strictly bounded within the portal VirtualQuad without image corruption.
"""

from __future__ import annotations

import math

import cv2
import numpy as np

from app.interaction.interaction_geometry import VirtualQuad


class SpatialWarp:
    """
    Applies motion-reactive localized camera distortion inside the portal quad:
    - Radial displacement modulated by portal speed and interaction intensity
    - Ripple wave phase oscillation
    - Strict boundary clamping to prevent image edge corruption
    """

    def __init__(self, max_distortion_px: float = 25.0) -> None:
        self.max_distortion_px = max(2.0, max_distortion_px)
        self._ripple_phase: float = 0.0

    def reset(self) -> None:
        """Resets ripple phase."""
        self._ripple_phase = 0.0

    def update(self, dt: float, speed: float = 0.0) -> None:
        """Advances ripple wave phase."""
        self._ripple_phase += (2.0 + speed * 4.0) * dt

    def apply(
        self,
        frame: np.ndarray,
        quad: VirtualQuad,
        motion_intensity: float = 0.5,
        warp_strength: float = 1.0,
        opacity: float = 1.0,
    ) -> np.ndarray:
        """
        Warps the frame region inside the quad using radial wave displacement.
        """
        if opacity <= 0.01 or warp_strength <= 0.01:
            return frame

        fh, fw = frame.shape[:2]
        dst_pts = quad.as_pixel_coords(fw, fh).astype(np.float32)

        # Get bounding box of quad
        min_x = max(0, int(np.floor(np.min(dst_pts[:, 0]))))
        max_x = min(fw, int(np.ceil(np.max(dst_pts[:, 0]))))
        min_y = max(0, int(np.floor(np.min(dst_pts[:, 1]))))
        max_y = min(fh, int(np.ceil(np.max(dst_pts[:, 1]))))

        qw = max_x - min_x
        qh = max_y - min_y

        if qw <= 10 or qh <= 10:
            return frame

        sub_frame = frame[min_y:max_y, min_x:max_x]
        sh, sw = sub_frame.shape[:2]

        # Build coordinate grid for the sub-region
        cx = sw * 0.5
        cy = sh * 0.5
        max_rad = max(1.0, math.hypot(cx, cy))

        y_indices, x_indices = np.indices((sh, sw), dtype=np.float32)
        dx = x_indices - cx
        dy = y_indices - cy
        r = np.sqrt(dx * dx + dy * dy)

        # Displacement amplitude scaled by motion intensity and warp strength
        amp = self.max_distortion_px * motion_intensity * warp_strength
        if amp < 0.5:
            return frame

        # Wave displacement: displacement falls off at edges of the portal
        falloff = np.clip(1.0 - (r / max_rad), 0.0, 1.0)
        displacement = np.sin(r * 0.08 - self._ripple_phase) * amp * falloff

        # Avoid division by zero
        r_safe = np.where(r > 1e-4, r, 1.0)
        map_x = x_indices + (dx / r_safe) * displacement
        map_y = y_indices + (dy / r_safe) * displacement

        # Clamp maps to valid sub-region coordinates
        map_x = np.clip(map_x, 0.0, float(sw - 1)).astype(np.float32)
        map_y = np.clip(map_y, 0.0, float(sh - 1)).astype(np.float32)

        # Remap sub-region
        warped_sub = cv2.remap(sub_frame, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

        # Build mask for the quad within sub-region
        sub_pts = dst_pts.copy()
        sub_pts[:, 0] -= min_x
        sub_pts[:, 1] -= min_y

        mask = np.zeros((sh, sw), dtype=np.float32)
        cv2.fillConvexPoly(mask, sub_pts.astype(np.int32), 1.0)
        mask = cv2.GaussianBlur(mask, (7, 7), 0)

        # Blend warped sub-region into original frame
        mask_3d = (mask * opacity)[:, :, None]
        blended_sub = sub_frame.astype(np.float32) * (1.0 - mask_3d) + warped_sub.astype(np.float32) * mask_3d

        out = frame.copy()
        out[min_y:max_y, min_x:max_x] = np.clip(blended_sub, 0, 255).astype(np.uint8)
        return out
