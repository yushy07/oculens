"""
Portal state model and lifecycle management for Phase 4, Phase 8, and Phase 9.
Standardizes portal representation as a reusable spatial object with center, dimensions,
rotation, scale, quad geometry, velocities, and graceful activation/deactivation transitions.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Tuple

from app.interaction.interaction_geometry import InteractionGeometry, VirtualQuad


@dataclass
class PortalState:
    """
    Standardized runtime spatial state of the Hand Portal system.
    """
    center: Tuple[float, float] = (0.5, 0.5)
    width: float = 0.35
    height: float = 0.21
    scale: float = 1.0
    rotation_deg: float = 0.0
    quad: Optional[VirtualQuad] = None
    velocity: Tuple[float, float] = (0.0, 0.0)
    speed: float = 0.0
    angular_velocity: float = 0.0
    active: bool = False
    geometry: Optional[InteractionGeometry] = None
    opacity: float = 0.0
    stability: float = 0.0
    timestamp: float = 0.0


class PortalLifecycleManager:
    """
    Manages the lifecycle, spatial dynamics, and transitions of the Hand Portal:
    - Standardizes portal spatial properties (center, dimensions, scale, rotation, quad).
    - Measures spatial linear velocity, speed, and angular velocity.
    - Smooth activation ramp when valid 2-hand geometry appears.
    - Grace period buffer on temporary hand loss to avoid visual popping.
    - Smooth deactivation fade-out when hands remain lost.
    - Instant reacquisition with fresh geometry when hands return.
    """

    def __init__(
        self,
        fade_in_duration: float = 0.2,
        fade_out_duration: float = 0.35,
        grace_period_sec: float = 0.4,
    ) -> None:
        self.fade_in_duration = max(0.05, fade_in_duration)
        self.fade_out_duration = max(0.05, fade_out_duration)
        self.grace_period_sec = max(0.0, grace_period_sec)

        self._opacity: float = 0.0
        self._last_valid_geometry: Optional[InteractionGeometry] = None
        self._last_valid_time: float = -1.0
        self._last_update_time: float = -1.0

        # Spatial dynamics tracking
        self._prev_center: Optional[Tuple[float, float]] = None
        self._prev_rotation: Optional[float] = None
        self._velocity: Tuple[float, float] = (0.0, 0.0)
        self._speed: float = 0.0
        self._angular_velocity: float = 0.0

    def reset(self) -> None:
        """Reset internal portal lifecycle and dynamics state."""
        self._opacity = 0.0
        self._last_valid_geometry = None
        self._last_valid_time = -1.0
        self._last_update_time = -1.0
        self._prev_center = None
        self._prev_rotation = None
        self._velocity = (0.0, 0.0)
        self._speed = 0.0
        self._angular_velocity = 0.0

    def update(
        self,
        geometry: Optional[InteractionGeometry],
        timestamp: float = 0.0,
    ) -> PortalState:
        """
        Advance portal lifecycle state machine with current geometry and timestamp,
        computing spatial velocities and standardized properties.
        """
        if self._last_update_time < 0.0:
            dt = 0.016
        else:
            dt = max(0.0001, min(1.0, timestamp - self._last_update_time))
        self._last_update_time = timestamp

        is_valid = geometry is not None and geometry.valid

        if is_valid:
            # Active tracking
            self._last_valid_geometry = geometry
            self._last_valid_time = timestamp

            # Ramp opacity up
            opacity_step = dt / self.fade_in_duration
            self._opacity = min(1.0, self._opacity + opacity_step)

            # Compute velocities
            curr_center = geometry.center
            curr_rot = geometry.rotation_deg

            if self._prev_center is not None:
                vx = (curr_center[0] - self._prev_center[0]) / dt
                vy = (curr_center[1] - self._prev_center[1]) / dt
                self._velocity = (vx, vy)
                self._speed = math.hypot(vx, vy)
            else:
                self._velocity = (0.0, 0.0)
                self._speed = 0.0

            if self._prev_rotation is not None:
                diff_rot = (curr_rot - self._prev_rotation + 180.0) % 360.0 - 180.0
                self._angular_velocity = diff_rot / dt
            else:
                self._angular_velocity = 0.0

            self._prev_center = curr_center
            self._prev_rotation = curr_rot

            return PortalState(
                center=geometry.center,
                width=geometry.width,
                height=geometry.height,
                scale=geometry.scale,
                rotation_deg=geometry.rotation_deg,
                quad=geometry.quad,
                velocity=self._velocity,
                speed=self._speed,
                angular_velocity=self._angular_velocity,
                active=True,
                geometry=geometry,
                opacity=self._opacity,
                stability=geometry.stability,
                timestamp=timestamp,
            )

        # Hands lost or invalid geometry: decay velocities
        self._velocity = (self._velocity[0] * 0.8, self._velocity[1] * 0.8)
        self._speed *= 0.8
        self._angular_velocity *= 0.8
        self._prev_center = None
        self._prev_rotation = None

        if self._last_valid_time < 0.0:
            # Never activated
            self._opacity = 0.0
            return PortalState(
                active=False,
                geometry=None,
                opacity=0.0,
                stability=0.0,
                timestamp=timestamp,
            )

        time_since_valid = timestamp - self._last_valid_time

        if time_since_valid <= self.grace_period_sec:
            # Inside grace period: retain last known geometry and hold opacity
            last_g = self._last_valid_geometry
            return PortalState(
                center=last_g.center if last_g else (0.5, 0.5),
                width=last_g.width if last_g else 0.35,
                height=last_g.height if last_g else 0.21,
                scale=last_g.scale if last_g else 1.0,
                rotation_deg=last_g.rotation_deg if last_g else 0.0,
                quad=last_g.quad if last_g else None,
                velocity=self._velocity,
                speed=self._speed,
                angular_velocity=self._angular_velocity,
                active=self._opacity > 0.05,
                geometry=self._last_valid_geometry,
                opacity=self._opacity,
                stability=0.0,
                timestamp=timestamp,
            )

        # Grace period expired: fade out opacity
        opacity_step = dt / self.fade_out_duration
        self._opacity = max(0.0, self._opacity - opacity_step)

        is_still_active = self._opacity > 0.01
        active_geom = self._last_valid_geometry if is_still_active else None

        if not is_still_active:
            self._last_valid_geometry = None
            self._last_valid_time = -1.0

        last_g = active_geom
        return PortalState(
            center=last_g.center if last_g else (0.5, 0.5),
            width=last_g.width if last_g else 0.35,
            height=last_g.height if last_g else 0.21,
            scale=last_g.scale if last_g else 1.0,
            rotation_deg=last_g.rotation_deg if last_g else 0.0,
            quad=last_g.quad if last_g else None,
            velocity=self._velocity,
            speed=self._speed,
            angular_velocity=self._angular_velocity,
            active=is_still_active,
            geometry=active_geom,
            opacity=self._opacity,
            stability=0.0,
            timestamp=timestamp,
        )
