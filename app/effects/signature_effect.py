"""
Signature Effect for Oculens.
Combines Target Detection, Tracking, Perspective Geometry, and Motion Dynamics
into an interactive, real-time visual transformation strictly driven by Vision State.
"""

from __future__ import annotations

import collections
import math
from typing import Deque, List, Tuple

import cv2
import numpy as np

from app.core.state import TrackingState
from app.effects.base import BaseEffect, EffectContext, EffectParameter, FrameResult
from app.vision.geometry import Geometry


class SignatureEffect(BaseEffect):
    """
    Signature geometry-aware and motion-reactive visual transformation.
    Every visual behavior is strictly coupled to real vision telemetry:
    - Target center/bounds -> visual anchor position
    - Target dimensions -> perspective grid scale
    - Target velocity vector -> 3D quadrilateral perspective tilt
    - Target speed -> pulse oscillation rate & edge luminance
    - Target direction angle -> dynamic hue angle
    - Confidence & TrackingState -> effect stability & opacity
    - Target loss -> graceful temporal trail fade-out
    """

    def __init__(self) -> None:
        self._trail_history: Deque[Tuple[np.ndarray, Tuple[int, int, int, int], float]] = collections.deque(maxlen=5)
        self._pulse_phase: float = 0.0
        self._fade_alpha: float = 0.0

    @property
    def name(self) -> str:
        return "Signature Effect"

    @property
    def description(self) -> str:
        return "Geometry-aware perspective grid and motion-reactive visual transformation."

    def get_parameters(self) -> List[EffectParameter]:
        return [
            EffectParameter(
                name="motion_sensitivity",
                label="Motion Sensitivity",
                param_type="float",
                default=1.0,
                min_val=0.1,
                max_val=3.0,
            ),
            EffectParameter(
                name="geometry_scale",
                label="Geometry Scale",
                param_type="float",
                default=1.0,
                min_val=0.5,
                max_val=2.0,
            ),
            EffectParameter(
                name="grid_density",
                label="Grid Density",
                param_type="int",
                default=6,
                min_val=2.0,
                max_val=12.0,
            ),
            EffectParameter(
                name="glow_intensity",
                label="Glow Intensity",
                param_type="float",
                default=0.8,
                min_val=0.0,
                max_val=1.0,
            ),
            EffectParameter(
                name="trail_persistence",
                label="Trail Persistence",
                param_type="float",
                default=0.4,
                min_val=0.0,
                max_val=0.9,
            ),
        ]

    def reset(self) -> None:
        self._trail_history.clear()
        self._pulse_phase = 0.0
        self._fade_alpha = 0.0

    def process(self, context: EffectContext) -> FrameResult:
        frame = context.frame
        target = context.target
        fh, fw = frame.shape[:2]

        motion_sens = float(context.parameters.get("motion_sensitivity", 1.0))
        geom_scale = float(context.parameters.get("geometry_scale", 1.0))
        grid_density = max(2, int(context.parameters.get("grid_density", 6)))
        glow_intensity = float(context.parameters.get("glow_intensity", 0.8))
        trail_persistence = float(context.parameters.get("trail_persistence", 0.4))

        out = frame.copy()

        if target is None:
            # Graceful fade out of remaining motion trails on target loss
            if len(self._trail_history) > 0 and self._fade_alpha > 0.05:
                self._fade_alpha *= 0.85
                for past_region, (px, py, pw, ph), weight in list(self._trail_history):
                    cpx, cpy, cpw, cph = Geometry.clamp_bounds((px, py, pw, ph), fw, fh)
                    if cpw > 0 and cph > 0:
                        trail_slice = cv2.resize(past_region, (cpw, cph), interpolation=cv2.INTER_LINEAR)
                        alpha = weight * self._fade_alpha * 0.25
                        current_bg = out[cpy : cpy + cph, cpx : cpx + cpw].astype(np.float32)
                        blended_trail = current_bg * (1.0 - alpha) + trail_slice.astype(np.float32) * alpha
                        out[cpy : cpy + cph, cpx : cpx + cpw] = np.clip(blended_trail, 0, 255).astype(np.uint8)
            else:
                self.reset()
            return FrameResult(image=out)

        # Target is active: update fade alpha with target confidence
        confidence = float(np.clip(target.confidence, 0.2, 1.0))
        stability = 1.0 if target.tracking_state == TrackingState.TRACKING else 0.65
        effective_alpha = confidence * stability
        self._fade_alpha = effective_alpha

        speed = target.speed * motion_sens
        direction_deg = target.direction_deg

        # Advance internal animation phase proportional to velocity
        self._pulse_phase += 0.04 + min(0.25, speed * 0.001)
        pulse = 0.5 + 0.5 * math.sin(self._pulse_phase * 3.0)

        # Scale target bounding box geometrically
        scaled_bounds = Geometry.scale_bounds(target.bounds, geom_scale, fw, fh)
        region, (rx, ry, rw, rh) = Geometry.extract_region(frame, scaled_bounds)

        if region is None or rw <= 0 or rh <= 0:
            return FrameResult(image=frame)

        # 1. Render motion trail from historical buffer
        if trail_persistence > 0.01 and len(self._trail_history) > 0:
            for past_region, (px, py, pw, ph), weight in list(self._trail_history):
                cpx, cpy, cpw, cph = Geometry.clamp_bounds((px, py, pw, ph), fw, fh)
                if cpw > 0 and cph > 0:
                    trail_slice = cv2.resize(past_region, (cpw, cph), interpolation=cv2.INTER_LINEAR)
                    alpha = weight * trail_persistence * effective_alpha * 0.35
                    current_bg = out[cpy : cpy + cph, cpx : cpx + cpw].astype(np.float32)
                    blended_trail = current_bg * (1.0 - alpha) + trail_slice.astype(np.float32) * alpha
                    out[cpy : cpy + cph, cpx : cpx + cpw] = np.clip(blended_trail, 0, 255).astype(np.uint8)

        # Push to trail history
        self._trail_history.append((region, (rx, ry, rw, rh), effective_alpha))

        # 2. Extract motion-reactive edges on target region
        gray_reg = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
        edge_t1 = int(np.clip(40 - speed * 0.05, 15, 80))
        edge_t2 = int(np.clip(120 - speed * 0.1, 50, 200))
        edges = cv2.Canny(gray_reg, edge_t1, edge_t2)

        # Direction-reactive hue
        hue = int((direction_deg / 360.0) * 179)
        neon_bgr = np.zeros_like(region)
        neon_bgr[edges > 0] = [
            int(np.clip(255 * glow_intensity * effective_alpha, 0, 255)),
            int(np.clip((180 + 75 * pulse) * glow_intensity, 0, 255)),
            int(np.clip((50 + 200 * (speed / 300.0)), 0, 255)),
        ]

        region_transformed = region.copy()
        mask = edges > 0
        region_transformed[mask] = cv2.addWeighted(region[mask], 0.3, neon_bgr[mask], 0.7 * effective_alpha, 0)

        # 3. Geometry-aware 3D perspective grid overlay driven by velocity vector
        vx, vy = target.velocity
        tilt_x = float(np.clip(vx * 0.05 * motion_sens, -rw * 0.25, rw * 0.25))
        tilt_y = float(np.clip(vy * 0.05 * motion_sens, -rh * 0.25, rh * 0.25))

        src_quad = np.array([
            [0, 0],
            [rw, 0],
            [rw, rh],
            [0, rh],
        ], dtype=np.float32)

        dst_quad = np.array([
            [tilt_x, tilt_y],
            [rw - tilt_x, -tilt_y],
            [rw + tilt_x, rh + tilt_y],
            [-tilt_x, rh - tilt_y],
        ], dtype=np.float32)

        grid_overlay = np.zeros((rh, rw, 3), dtype=np.uint8)
        step_x = max(2, rw // grid_density)
        step_y = max(2, rh // grid_density)

        grid_color = (
            int(np.clip(255 * glow_intensity * pulse * effective_alpha, 0, 255)),
            int(np.clip(220 * glow_intensity * effective_alpha, 0, 255)),
            int(np.clip((100 + 155 * (speed / 250.0)) * effective_alpha, 0, 255)),
        )

        for gx in range(0, rw, step_x):
            cv2.line(grid_overlay, (gx, 0), (gx, rh), grid_color, 1)
        for gy in range(0, rh, step_y):
            cv2.line(grid_overlay, (0, gy), (rw, gy), grid_color, 1)

        try:
            warped_grid = Geometry.warp_perspective(grid_overlay, src_quad, dst_quad, (rw, rh))
            grid_mask = cv2.cvtColor(warped_grid, cv2.COLOR_BGR2GRAY) > 10
            region_transformed[grid_mask] = cv2.addWeighted(
                region_transformed[grid_mask], 0.4, warped_grid[grid_mask], 0.6 * effective_alpha, 0
            )
        except Exception:
            pass

        # 4. Draw corner target brackets
        corner_len = max(8, min(rw, rh) // 6)
        bracket_color = (0, int(255 * effective_alpha), int((200 + 55 * pulse) * effective_alpha))
        # Top-Left
        cv2.line(region_transformed, (0, 0), (corner_len, 0), bracket_color, 2)
        cv2.line(region_transformed, (0, 0), (0, corner_len), bracket_color, 2)
        # Top-Right
        cv2.line(region_transformed, (rw - 1, 0), (rw - 1 - corner_len, 0), bracket_color, 2)
        cv2.line(region_transformed, (rw - 1, 0), (rw - 1, corner_len), bracket_color, 2)
        # Bottom-Right
        cv2.line(region_transformed, (rw - 1, rh - 1), (rw - 1 - corner_len, rh - 1), bracket_color, 2)
        cv2.line(region_transformed, (rw - 1, rh - 1), (rw - 1, rh - 1 - corner_len), bracket_color, 2)
        # Bottom-Left
        cv2.line(region_transformed, (0, rh - 1), (corner_len, rh - 1), bracket_color, 2)
        cv2.line(region_transformed, (0, rh - 1), (0, rh - 1 - corner_len), bracket_color, 2)

        # 5. Composite transformed region back onto frame
        out[ry : ry + rh, rx : rx + rw] = region_transformed

        return FrameResult(image=out)
