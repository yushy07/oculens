"""
Spatial Portal implementation for Phase 10 Spatial Interaction Lab.
Wraps Hand Portal mechanics into a reusable, multi-instance capable SpatialObject
supporting independent transforms, effects, velocities, and lifecycle transitions.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple

from app.interaction.interaction_geometry import InteractionGeometry
from app.interaction.portal_state import PortalState
from app.spatial.capabilities import InteractionCapabilities
from app.spatial.context import SpatialContext
from app.spatial.object import SpatialLayer, SpatialObject, SpatialObjectType
from app.spatial.transform import normalize_angle_diff


@dataclass
class SpatialPortal(SpatialObject):
    """
    Interactive spatial portal object representing a virtual warped viewing window.
    Supports individual effect assignment, 2-hand spatial control, and velocities.
    """
    object_type: str = SpatialObjectType.PORTAL.value
    effect_name: str = "Signature Portal"
    effect_parameters: Dict[str, Any] = field(default_factory=dict)

    # Dynamics & velocities
    velocity: Tuple[float, float] = (0.0, 0.0)
    speed: float = 0.0
    angular_velocity: float = 0.0
    stability: float = 1.0

    # Lifecycle configuration
    fade_in_duration: float = 0.20
    fade_out_duration: float = 0.35
    grace_period_sec: float = 0.40

    # Internal lifecycle tracking
    _last_valid_time: float = -1.0
    _last_update_time: float = -1.0
    _prev_pos: Optional[Tuple[float, float]] = None
    _prev_rot: Optional[float] = None
    _last_valid_geometry: Optional[InteractionGeometry] = None

    def __post_init__(self) -> None:
        super().__post_init__()
        self.capabilities = InteractionCapabilities.for_portal()
        self.layer = SpatialLayer.WORLD

    def to_portal_state(self, timestamp: float = 0.0) -> PortalState:
        """
        Constructs a standardized backward-compatible PortalState snapshot
        from this spatial portal object.
        """
        quad = self.get_quad()
        geom = InteractionGeometry(
            valid=self.active and (self.opacity > 0.05),
            center=self.position,
            width=self.transform.width,
            height=self.transform.height,
            scale=self.scale,
            rotation_deg=self.rotation_deg,
            quad=quad,
            stability=self.stability,
            timestamp=timestamp,
        )

        return PortalState(
            center=self.position,
            width=self.transform.width,
            height=self.transform.height,
            scale=self.scale,
            rotation_deg=self.rotation_deg,
            quad=quad,
            velocity=self.velocity,
            speed=self.speed,
            angular_velocity=self.angular_velocity,
            active=self.active and (self.opacity > 0.01),
            geometry=geom,
            opacity=self.opacity,
            stability=self.stability,
            timestamp=timestamp,
        )

    def update_from_geometry(
        self,
        geometry: Optional[InteractionGeometry],
        timestamp: float = 0.0,
    ) -> None:
        """
        Updates portal position, scale, rotation, and velocities from solved 2-hand geometry.
        """
        dt = max(0.001, timestamp - self._last_update_time) if self._last_update_time > 0.0 else 0.016
        self._last_update_time = timestamp

        is_valid = geometry is not None and geometry.valid

        if is_valid:
            self._last_valid_geometry = geometry
            self._last_valid_time = timestamp

            # Ramp opacity up
            opacity_step = dt / max(0.01, self.fade_in_duration)
            self.opacity = min(1.0, self.opacity + opacity_step)
            self.active = True

            curr_pos = geometry.center
            curr_rot = geometry.rotation_deg

            # Update transform
            self.position = curr_pos
            self.scale = geometry.scale
            self.rotation_deg = curr_rot
            self.transform.size = (geometry.width / max(0.01, geometry.scale), geometry.height / max(0.01, geometry.scale))
            self.stability = geometry.stability

            # Compute linear velocity
            if self._prev_pos is not None:
                vx = (curr_pos[0] - self._prev_pos[0]) / dt
                vy = (curr_pos[1] - self._prev_pos[1]) / dt
                self.velocity = (vx, vy)
                self.speed = math.hypot(vx, vy)
            else:
                self.velocity = (0.0, 0.0)
                self.speed = 0.0

            # Compute angular velocity
            if self._prev_rot is not None:
                diff_rot = normalize_angle_diff(curr_rot, self._prev_rot)
                self.angular_velocity = diff_rot / dt
            else:
                self.angular_velocity = 0.0

            self._prev_pos = curr_pos
            self._prev_rot = curr_rot
            return

        # Geometry lost or invalid: decay velocities
        self.velocity = (self.velocity[0] * 0.8, self.velocity[1] * 0.8)
        self.speed *= 0.8
        self.angular_velocity *= 0.8
        self._prev_pos = None
        self._prev_rot = None

        if self._last_valid_time < 0.0:
            self.opacity = 0.0
            self.active = False
            return

        time_since_valid = timestamp - self._last_valid_time

        if time_since_valid <= self.grace_period_sec:
            # Within grace period: retain geometry and opacity
            self.active = self.opacity > 0.05
            return

        # Grace period expired: fade out
        opacity_step = dt / max(0.01, self.fade_out_duration)
        self.opacity = max(0.0, self.opacity - opacity_step)
        self.active = self.opacity > 0.01

        if not self.active:
            self._last_valid_geometry = None
            self._last_valid_time = -1.0

    def update(self, context: SpatialContext) -> None:
        """Frame update hook."""
        pass

    def get_render_state(self) -> Dict[str, Any]:
        state = super().get_render_state()
        state.update({
            "effect_name": self.effect_name,
            "effect_parameters": dict(self.effect_parameters),
            "velocity": self.velocity,
            "speed": self.speed,
            "angular_velocity": self.angular_velocity,
            "stability": self.stability,
        })
        return state

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "effect_name": self.effect_name,
            "effect_parameters": dict(self.effect_parameters),
            "fade_in_duration": self.fade_in_duration,
            "fade_out_duration": self.fade_out_duration,
            "grace_period_sec": self.grace_period_sec,
        })
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> SpatialPortal:
        base = super().from_dict(data)
        return cls(
            id=base.id,
            object_type=SpatialObjectType.PORTAL.value,
            name=base.name,
            transform=base.transform,
            visible=base.visible,
            enabled=base.enabled,
            interaction_enabled=base.interaction_enabled,
            capabilities=base.capabilities,
            z_index=base.z_index,
            layer=base.layer,
            opacity=base.opacity,
            visual_state=base.visual_state,
            effect_name=str(data.get("effect_name", "Signature Portal")),
            effect_parameters=dict(data.get("effect_parameters", {})),
            fade_in_duration=float(data.get("fade_in_duration", 0.20)),
            fade_out_duration=float(data.get("fade_out_duration", 0.35)),
            grace_period_sec=float(data.get("grace_period_sec", 0.40)),
        )
