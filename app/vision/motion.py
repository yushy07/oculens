"""
Motion Analysis module for Oculens.
Calculates position delta, velocity vector, speed, direction angle, and motion state
with temporal velocity smoothing to reduce discrete frame-time jitter.
"""

from __future__ import annotations

import math
from typing import Optional, Tuple

from app.core.state import MotionState
from app.vision.scene import TargetState


class MotionAnalyzer:
    """Calculates motion dynamics (velocity, speed, direction, motion state) with temporal filtering."""

    def __init__(
        self,
        stationary_threshold_px_s: float = 20.0,
        fast_movement_threshold_px_s: float = 220.0,
        velocity_smoothing: float = 0.4,
    ) -> None:
        self.stationary_threshold = stationary_threshold_px_s
        self.fast_movement_threshold = fast_movement_threshold_px_s
        self.velocity_smoothing = velocity_smoothing

        self._prev_center: Optional[Tuple[float, float]] = None
        self._prev_timestamp: float = 0.0
        self._smoothed_vx: float = 0.0
        self._smoothed_vy: float = 0.0
        self._smoothed_speed: float = 0.0

    def reset(self) -> None:
        """Resets motion history."""
        self._prev_center = None
        self._prev_timestamp = 0.0
        self._smoothed_vx = 0.0
        self._smoothed_vy = 0.0
        self._smoothed_speed = 0.0

    def analyze(self, target: Optional[TargetState], current_timestamp: float) -> MotionState:
        """
        Analyzes target movement over time. Updates target velocity, speed, and direction fields.
        Returns the classified MotionState.
        """
        if target is None:
            self.reset()
            return MotionState.STATIONARY

        cx, cy = target.center

        if self._prev_center is None or self._prev_timestamp <= 0:
            self._prev_center = (float(cx), float(cy))
            self._prev_timestamp = current_timestamp
            self._smoothed_vx = 0.0
            self._smoothed_vy = 0.0
            self._smoothed_speed = 0.0
            target.velocity = (0.0, 0.0)
            target.speed = 0.0
            target.direction_deg = 0.0
            return MotionState.STATIONARY

        dt = max(0.001, current_timestamp - self._prev_timestamp)
        prev_cx, prev_cy = self._prev_center

        dx = cx - prev_cx
        dy = cy - prev_cy

        raw_vx = dx / dt
        raw_vy = dy / dt
        raw_speed = math.sqrt(dx * dx + dy * dy) / dt

        # Smooth velocity and speed
        alpha = self.velocity_smoothing
        self._smoothed_vx = alpha * raw_vx + (1.0 - alpha) * self._smoothed_vx
        self._smoothed_vy = alpha * raw_vy + (1.0 - alpha) * self._smoothed_vy
        self._smoothed_speed = alpha * raw_speed + (1.0 - alpha) * self._smoothed_speed

        # Calculate direction angle (0 to 360 degrees: 0=Right, 90=Down, 180=Left, 270=Up)
        if self._smoothed_speed > 2.0:
            rad = math.atan2(self._smoothed_vy, self._smoothed_vx)
            deg = (math.degrees(rad) + 360.0) % 360.0
        else:
            deg = target.direction_deg if target.direction_deg > 0 else 0.0

        # Update target state
        target.velocity = (self._smoothed_vx, self._smoothed_vy)
        target.speed = self._smoothed_speed
        target.direction_deg = deg

        # Update history
        self._prev_center = (float(cx), float(cy))
        self._prev_timestamp = current_timestamp

        # Classify state
        if self._smoothed_speed < self.stationary_threshold:
            return MotionState.STATIONARY
        elif self._smoothed_speed >= self.fast_movement_threshold:
            return MotionState.FAST_MOVEMENT
        else:
            return MotionState.MOVING

    @staticmethod
    def get_heading_arrow(direction_deg: float, speed: float) -> str:
        """Returns directional unicode arrow based on angle in degrees."""
        if speed < 15.0:
            return "•"
        # 8-cardinal directions
        # 0=Right (→), 45=Down-Right (↘), 90=Down (↓), 135=Down-Left (↙), 180=Left (←), 225=Up-Left (↖), 270=Up (↑), 315=Up-Right (↗)
        idx = int((direction_deg + 22.5) // 45) % 8
        arrows = ["→", "↘", "↓", "↙", "←", "↖", "↑", "↗"]
        return arrows[idx]
