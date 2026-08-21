"""
Phase 9 Experimental Spatial Effects for Oculens.
Implements the 6 vision-driven spatial experiments:
1. PortalFieldEffect ("Portal Field"): Portal + pulsating spatial energy field.
2. ParticlePortalEffect ("Particle Portal"): Portal border/surface emitter driven by movement.
3. MotionPortalEffect ("Motion Portal"): Fading temporal motion echoes and trail frames.
4. GestureFieldEffect ("Gesture Field"): Reactive field centered on fingertip / palm with continuous pinch focus.
5. SpatialWarpEffect ("Spatial Warp"): Motion-driven camera distortion bounded within portal quad.
6. VisionFieldEffect ("Vision Field"): Combined spatial environment integrating all subsystems.
"""

from __future__ import annotations

import logging
from typing import Any, List, Optional

from app.effects.base import BaseEffect, EffectContext, EffectParameter, FrameResult
from app.effects.color_map import ColorMapEffect
from app.effects.motion_trail import PortalMotionTrail
from app.effects.portal_effects import PortalAdapterEffect
from app.effects.original import OriginalEffect
from app.effects.signature_effect import SignatureEffect
from app.effects.spatial_field import SpatialEnergyField
from app.effects.spatial_particles import ParticleEmissionMode, ParticlePool
from app.effects.spatial_warp import SpatialWarp
from app.interaction.portal_state import PortalState


logger = logging.getLogger(__name__)


# -------------------------------------------------------------------------
# 1. Portal Field Effect
# -------------------------------------------------------------------------
class PortalFieldEffect(BaseEffect):
    """Hand-controlled portal surrounded by a vision-driven spatial energy field."""

    def __init__(self) -> None:
        self.portal_adapter = PortalAdapterEffect(
            name="Portal Field Core",
            description="Portal core adapter",
            delegate=OriginalEffect(),
        )
        self.energy_field = SpatialEnergyField(base_frequency=2.5, num_rings=3)
        self._last_time: float = -1.0

    @property
    def name(self) -> str:
        return "Portal Field"

    @property
    def description(self) -> str:
        return "Interactive portal surrounded by an oscillating spatial energy field responding to rotation, scale, and pinch."

    def get_parameters(self) -> List[EffectParameter]:
        portal_params = self.portal_adapter.get_parameters()
        field_params = [
            EffectParameter(
                name="field_radius",
                label="Field Radius",
                param_type="float",
                default=1.0,
                min_val=0.5,
                max_val=2.5,
            ),
            EffectParameter(
                name="pulse_speed",
                label="Pulse Speed",
                param_type="float",
                default=1.0,
                min_val=0.2,
                max_val=3.0,
            ),
            EffectParameter(
                name="pinch_sensitivity",
                label="Pinch Sensitivity",
                param_type="float",
                default=1.0,
                min_val=0.1,
                max_val=2.0,
            ),
        ]
        return portal_params + field_params

    def initialize(self) -> None:
        self.portal_adapter.initialize()
        self.energy_field.reset()

    def reset(self) -> None:
        self.portal_adapter.reset()
        self.energy_field.reset()
        self._last_time = -1.0

    def process(self, context: EffectContext) -> FrameResult:
        dt = max(0.001, context.timestamp - self._last_time) if self._last_time > 0.0 else 0.016
        self._last_time = context.timestamp

        portal_state: Optional[PortalState] = getattr(context, "portal_state", None)
        motion_int = float(getattr(context, "motion_intensity", 0.0))
        inter_int = float(getattr(context, "interaction_intensity", 0.0))

        # Extract continuous pinch amount from interaction context or gesture
        pinch_amt = 0.0
        if context.interaction is not None:
            pinch_amt = float(getattr(context.interaction, "pinch_amount", 0.0))

        pulse_speed = float(context.parameters.get("pulse_speed", 1.0))
        field_radius = float(context.parameters.get("field_radius", 1.0))
        pinch_sens = float(context.parameters.get("pinch_sensitivity", 1.0))

        # 1. Update energy field
        self.energy_field.update(dt * pulse_speed, motion_intensity=motion_int)

        # 2. Render base portal
        portal_res = self.portal_adapter.process(context)
        out = portal_res.image

        # 3. Draw energy field around portal if portal is active
        if portal_state is not None and portal_state.active and portal_state.geometry is not None:
            geom = portal_state.geometry
            out = self.energy_field.draw(
                out,
                center=geom.center,
                scale=geom.scale * field_radius,
                rotation_deg=geom.rotation_deg,
                interaction_intensity=inter_int,
                pinch_amount=min(1.0, pinch_amt * pinch_sens),
                opacity=portal_state.opacity,
                color=(0, 220, 255),
            )

        return FrameResult(
            image=out,
            metadata={
                "portal_active": portal_state.active if portal_state else False,
                "effect": self.name,
            },
        )


# -------------------------------------------------------------------------
# 2. Particle Portal Effect
# -------------------------------------------------------------------------
class ParticlePortalEffect(BaseEffect):
    """Hand portal that emits reactive particle fields from its border or surface."""

    def __init__(self, max_particles: int = 150) -> None:
        self.portal_adapter = PortalAdapterEffect(
            name="Particle Portal Core",
            description="Portal core adapter",
            delegate=OriginalEffect(),
        )
        self.particle_pool = ParticlePool(max_particles=max_particles)
        self._last_time: float = -1.0

    @property
    def name(self) -> str:
        return "Particle Portal"

    @property
    def description(self) -> str:
        return "Two-hand portal with continuous particle field emissions responding to movement and interaction."

    def get_parameters(self) -> List[EffectParameter]:
        portal_params = self.portal_adapter.get_parameters()
        particle_params = [
            EffectParameter(
                name="emission_rate",
                label="Emission Rate",
                param_type="int",
                default=6,
                min_val=1.0,
                max_val=20.0,
            ),
            EffectParameter(
                name="particle_lifetime",
                label="Particle Lifetime",
                param_type="float",
                default=1.0,
                min_val=0.3,
                max_val=3.0,
            ),
            EffectParameter(
                name="particle_size",
                label="Particle Size",
                param_type="float",
                default=3.5,
                min_val=1.0,
                max_val=8.0,
            ),
            EffectParameter(
                name="emission_mode",
                label="Emission Mode",
                param_type="enum",
                default="Portal Border",
                options=["Portal Border", "Portal Surface", "Portal Center", "Directional"],
            ),
        ]
        return portal_params + particle_params

    def initialize(self) -> None:
        self.portal_adapter.initialize()
        self.particle_pool.reset()

    def reset(self) -> None:
        self.portal_adapter.reset()
        self.particle_pool.reset()
        self._last_time = -1.0

    def process(self, context: EffectContext) -> FrameResult:
        dt = max(0.001, context.timestamp - self._last_time) if self._last_time > 0.0 else 0.016
        self._last_time = context.timestamp

        portal_state: Optional[PortalState] = getattr(context, "portal_state", None)
        inter_int = float(getattr(context, "interaction_intensity", 0.0))

        rate = int(context.parameters.get("emission_rate", 6))
        mode_str = str(context.parameters.get("emission_mode", "Portal Border"))

        mode_map = {
            "Portal Border": ParticleEmissionMode.PORTAL_BORDER,
            "Portal Surface": ParticleEmissionMode.PORTAL_SURFACE,
            "Portal Center": ParticleEmissionMode.PORTAL_CENTER,
            "Directional": ParticleEmissionMode.DIRECTIONAL,
        }
        mode = mode_map.get(mode_str, ParticleEmissionMode.PORTAL_BORDER)

        # 1. Update particle physics
        self.particle_pool.update(dt)

        # 2. Emit new particles if portal is active
        if portal_state is not None and portal_state.active and portal_state.geometry is not None:
            geom = portal_state.geometry
            emit_count = max(1, int(round(rate * (0.6 + 0.8 * inter_int))))
            base_vel = (portal_state.velocity[0] * 0.001, portal_state.velocity[1] * 0.001)
            self.particle_pool.emit_from_quad(
                quad=geom.quad,
                mode=mode,
                count=emit_count,
                interaction_intensity=inter_int,
                base_velocity=base_vel,
                color=(0, 220, 255),
            )

        # 3. Render portal base
        portal_res = self.portal_adapter.process(context)
        out = portal_res.image

        # 4. Draw particles
        out = self.particle_pool.draw(out, global_opacity=portal_state.opacity if portal_state else 1.0)

        return FrameResult(
            image=out,
            metadata={
                "portal_active": portal_state.active if portal_state else False,
                "particle_count": self.particle_pool.active_count,
                "effect": self.name,
            },
        )


# -------------------------------------------------------------------------
# 3. Motion Portal Effect
# -------------------------------------------------------------------------
class MotionPortalEffect(BaseEffect):
    """Hand portal displaying fading temporal motion echoes and trail frames."""

    def __init__(self, max_history: int = 8) -> None:
        self.portal_adapter = PortalAdapterEffect(
            name="Motion Portal Core",
            description="Portal core adapter",
            delegate=OriginalEffect(),
        )
        self.motion_trail = PortalMotionTrail(max_history=max_history)
        self._last_time: float = -1.0

    @property
    def name(self) -> str:
        return "Motion Portal"

    @property
    def description(self) -> str:
        return "Temporal motion trail echoes following portal movement with velocity-dependent persistence."

    def get_parameters(self) -> List[EffectParameter]:
        portal_params = self.portal_adapter.get_parameters()
        trail_params = [
            EffectParameter(
                name="trail_length",
                label="Trail Length",
                param_type="int",
                default=6,
                min_val=2.0,
                max_val=12.0,
            ),
            EffectParameter(
                name="trail_persistence",
                label="Trail Persistence",
                param_type="float",
                default=0.6,
                min_val=0.1,
                max_val=0.95,
            ),
            EffectParameter(
                name="motion_sensitivity",
                label="Motion Sensitivity",
                param_type="float",
                default=1.2,
                min_val=0.2,
                max_val=3.0,
            ),
        ]
        return portal_params + trail_params

    def initialize(self) -> None:
        self.portal_adapter.initialize()
        self.motion_trail.reset()

    def reset(self) -> None:
        self.portal_adapter.reset()
        self.motion_trail.reset()
        self._last_time = -1.0

    def process(self, context: EffectContext) -> FrameResult:
        dt = max(0.001, context.timestamp - self._last_time) if self._last_time > 0.0 else 0.016
        self._last_time = context.timestamp

        portal_state: Optional[PortalState] = getattr(context, "portal_state", None)

        trail_len = int(context.parameters.get("trail_length", 6))
        trail_persist = float(context.parameters.get("trail_persistence", 0.6))
        motion_sens = float(context.parameters.get("motion_sensitivity", 1.2))

        self.motion_trail.set_max_history(trail_len)
        self.motion_trail.decay_rate = trail_persist

        # 1. Push new portal geometry to trail if active
        if portal_state is not None and portal_state.active and portal_state.geometry is not None:
            geom = portal_state.geometry
            spd = portal_state.speed * motion_sens
            self.motion_trail.push(geom.quad, portal_speed=spd, timestamp=context.timestamp, color=(0, 210, 255))
        else:
            self.motion_trail.decay()

        # 2. Render base portal
        portal_res = self.portal_adapter.process(context)
        out = portal_res.image

        # 3. Draw motion trails
        out = self.motion_trail.draw(out, global_opacity=portal_state.opacity if portal_state else 1.0)

        return FrameResult(
            image=out,
            metadata={
                "portal_active": portal_state.active if portal_state else False,
                "trail_length": self.motion_trail.length,
                "effect": self.name,
            },
        )


# -------------------------------------------------------------------------
# 4. Gesture Field Effect
# -------------------------------------------------------------------------
class GestureFieldEffect(BaseEffect):
    """Reactive visual energy field anchored directly to index fingertips and palm center."""

    def __init__(self) -> None:
        self.energy_field = SpatialEnergyField(base_frequency=3.0, num_rings=4)
        self._last_time: float = -1.0

    @property
    def name(self) -> str:
        return "Gesture Field"

    @property
    def description(self) -> str:
        return "Vision-driven spatial energy aura following hand landmarks with continuous pinch concentration."

    def get_parameters(self) -> List[EffectParameter]:
        return [
            EffectParameter(
                name="field_scale",
                label="Field Scale",
                param_type="float",
                default=1.0,
                min_val=0.4,
                max_val=2.5,
            ),
            EffectParameter(
                name="pinch_focus",
                label="Pinch Focus",
                param_type="float",
                default=1.0,
                min_val=0.2,
                max_val=2.0,
            ),
            EffectParameter(
                name="pulse_rate",
                label="Pulse Rate",
                param_type="float",
                default=1.2,
                min_val=0.2,
                max_val=3.0,
            ),
            EffectParameter(
                name="glow_intensity",
                label="Glow Intensity",
                param_type="float",
                default=0.85,
                min_val=0.0,
                max_val=1.0,
            ),
        ]

    def initialize(self) -> None:
        self.energy_field.reset()

    def reset(self) -> None:
        self.energy_field.reset()
        self._last_time = -1.0

    def process(self, context: EffectContext) -> FrameResult:
        dt = max(0.001, context.timestamp - self._last_time) if self._last_time > 0.0 else 0.016
        self._last_time = context.timestamp

        frame = context.frame
        motion_int = float(getattr(context, "motion_intensity", 0.0))
        inter_int = float(getattr(context, "interaction_intensity", 0.0))

        pinch_amt = 0.0
        pointer_pos = None
        if context.interaction is not None:
            pinch_amt = float(getattr(context.interaction, "pinch_amount", 0.0))
            pointer_pos = getattr(context.interaction, "pointer_position", None)
        elif context.interaction_state is not None:
            pointer_pos = getattr(context.interaction_state, "pointer_position", None)
            if getattr(context.interaction_state, "gesture_data", None):
                pinch_amt = float(getattr(context.interaction_state.gesture_data, "pinch_amount", 0.0))

        field_scale = float(context.parameters.get("field_scale", 1.0))
        pinch_focus = float(context.parameters.get("pinch_focus", 1.0))
        pulse_rate = float(context.parameters.get("pulse_rate", 1.2))
        glow_int = float(context.parameters.get("glow_intensity", 0.85))

        self.energy_field.update(dt * pulse_rate, motion_intensity=motion_int)
        out = frame.copy()

        # If pointer / fingertip is available, anchor field to fingertip
        if pointer_pos is not None:
            out = self.energy_field.draw(
                out,
                center=pointer_pos,
                scale=field_scale,
                rotation_deg=0.0,
                interaction_intensity=inter_int,
                pinch_amount=min(1.0, pinch_amt * pinch_focus),
                opacity=glow_int,
                color=(0, 240, 160),
            )

        return FrameResult(image=out, metadata={"effect": self.name})


# -------------------------------------------------------------------------
# 5. Spatial Warp Effect
# -------------------------------------------------------------------------
class SpatialWarpEffect(BaseEffect):
    """Hand portal applying motion-driven radial and perspective distortion."""

    def __init__(self) -> None:
        self.portal_adapter = PortalAdapterEffect(
            name="Spatial Warp Core",
            description="Portal core adapter",
            delegate=OriginalEffect(),
        )
        self.spatial_warp = SpatialWarp(max_distortion_px=25.0)
        self._last_time: float = -1.0

    @property
    def name(self) -> str:
        return "Spatial Warp"

    @property
    def description(self) -> str:
        return "Motion-reactive radial and ripple camera distortion bounded inside the portal quad."

    def get_parameters(self) -> List[EffectParameter]:
        portal_params = self.portal_adapter.get_parameters()
        warp_params = [
            EffectParameter(
                name="warp_strength",
                label="Warp Strength",
                param_type="float",
                default=1.0,
                min_val=0.1,
                max_val=3.0,
            ),
            EffectParameter(
                name="max_distortion",
                label="Max Distortion",
                param_type="float",
                default=20.0,
                min_val=5.0,
                max_val=50.0,
            ),
        ]
        return portal_params + warp_params

    def initialize(self) -> None:
        self.portal_adapter.initialize()
        self.spatial_warp.reset()

    def reset(self) -> None:
        self.portal_adapter.reset()
        self.spatial_warp.reset()
        self._last_time = -1.0

    def process(self, context: EffectContext) -> FrameResult:
        dt = max(0.001, context.timestamp - self._last_time) if self._last_time > 0.0 else 0.016
        self._last_time = context.timestamp

        portal_state: Optional[PortalState] = getattr(context, "portal_state", None)
        motion_int = float(getattr(context, "motion_intensity", 0.0))

        warp_str = float(context.parameters.get("warp_strength", 1.0))
        max_dist = float(context.parameters.get("max_distortion", 20.0))
        self.spatial_warp.max_distortion_px = max_dist

        # 1. Update ripple physics
        speed = portal_state.speed if portal_state else 0.0
        self.spatial_warp.update(dt, speed=speed)

        # 2. Render base portal
        portal_res = self.portal_adapter.process(context)
        out = portal_res.image

        # 3. Apply localized spatial distortion inside portal
        if portal_state is not None and portal_state.active and portal_state.geometry is not None:
            geom = portal_state.geometry
            out = self.spatial_warp.apply(
                out,
                quad=geom.quad,
                motion_intensity=max(0.3, motion_int),
                warp_strength=warp_str,
                opacity=portal_state.opacity,
            )

        return FrameResult(
            image=out,
            metadata={
                "portal_active": portal_state.active if portal_state else False,
                "effect": self.name,
            },
        )


# -------------------------------------------------------------------------
# 6. Vision Field Effect (Combined Phase 9 Environment)
# -------------------------------------------------------------------------
class VisionFieldEffect(BaseEffect):
    """Complete integrated Phase 9 spatial environment (Portal + Field + Particles + Warp + Trails)."""

    def __init__(self) -> None:
        self.portal_adapter = PortalAdapterEffect(
            name="Vision Field Core",
            description="Portal core adapter",
            delegate=OriginalEffect(),
        )
        self.energy_field = SpatialEnergyField(base_frequency=2.5, num_rings=3)
        self.particle_pool = ParticlePool(max_particles=150)
        self.motion_trail = PortalMotionTrail(max_history=8)
        self.spatial_warp = SpatialWarp(max_distortion_px=20.0)
        self._last_time: float = -1.0

    @property
    def name(self) -> str:
        return "Vision Field"

    @property
    def description(self) -> str:
        return "Combined vision-driven spatial environment integrating portal, energy fields, particle emission, motion trails, and distortion."

    def get_parameters(self) -> List[EffectParameter]:
        portal_params = self.portal_adapter.get_parameters()
        combined_params = [
            EffectParameter(
                name="field_intensity",
                label="Field Intensity",
                param_type="float",
                default=1.0,
                min_val=0.0,
                max_val=2.0,
            ),
            EffectParameter(
                name="particle_density",
                label="Particle Density",
                param_type="int",
                default=6,
                min_val=1.0,
                max_val=20.0,
            ),
            EffectParameter(
                name="trail_strength",
                label="Trail Strength",
                param_type="float",
                default=0.5,
                min_val=0.0,
                max_val=1.0,
            ),
            EffectParameter(
                name="warp_strength",
                label="Warp Strength",
                param_type="float",
                default=0.7,
                min_val=0.0,
                max_val=2.0,
            ),
        ]
        return portal_params + combined_params

    def initialize(self) -> None:
        self.portal_adapter.initialize()
        self.energy_field.reset()
        self.particle_pool.reset()
        self.motion_trail.reset()
        self.spatial_warp.reset()

    def reset(self) -> None:
        self.portal_adapter.reset()
        self.energy_field.reset()
        self.particle_pool.reset()
        self.motion_trail.reset()
        self.spatial_warp.reset()
        self._last_time = -1.0

    def process(self, context: EffectContext) -> FrameResult:
        dt = max(0.001, context.timestamp - self._last_time) if self._last_time > 0.0 else 0.016
        self._last_time = context.timestamp

        portal_state: Optional[PortalState] = getattr(context, "portal_state", None)
        motion_int = float(getattr(context, "motion_intensity", 0.0))
        inter_int = float(getattr(context, "interaction_intensity", 0.0))

        pinch_amt = 0.0
        if context.interaction is not None:
            pinch_amt = float(getattr(context.interaction, "pinch_amount", 0.0))

        field_int = float(context.parameters.get("field_intensity", 1.0))
        particle_dens = int(context.parameters.get("particle_density", 6))
        trail_str = float(context.parameters.get("trail_strength", 0.5))
        warp_str = float(context.parameters.get("warp_strength", 0.7))

        # 1. Update temporal simulations
        self.energy_field.update(dt, motion_intensity=motion_int)
        self.particle_pool.update(dt)
        self.spatial_warp.update(dt, speed=portal_state.speed if portal_state else 0.0)

        # 2. Emit particles & push trails if portal is active
        if portal_state is not None and portal_state.active and portal_state.geometry is not None:
            geom = portal_state.geometry
            emit_count = max(1, int(round(particle_dens * (0.5 + 0.8 * inter_int))))
            base_vel = (portal_state.velocity[0] * 0.001, portal_state.velocity[1] * 0.001)
            self.particle_pool.emit_from_quad(
                quad=geom.quad,
                mode=ParticleEmissionMode.PORTAL_BORDER,
                count=emit_count,
                interaction_intensity=inter_int,
                base_velocity=base_vel,
                color=(0, 220, 255),
            )
            if trail_str > 0.05:
                self.motion_trail.push(geom.quad, portal_speed=portal_state.speed, timestamp=context.timestamp)
        else:
            self.motion_trail.decay()

        # 3. Render base portal
        portal_res = self.portal_adapter.process(context)
        out = portal_res.image

        # 4. Render spatial warp
        if portal_state is not None and portal_state.active and portal_state.geometry is not None and warp_str > 0.05:
            geom = portal_state.geometry
            out = self.spatial_warp.apply(
                out,
                quad=geom.quad,
                motion_intensity=motion_int,
                warp_strength=warp_str,
                opacity=portal_state.opacity,
            )

        # 5. Render energy field
        if portal_state is not None and portal_state.active and portal_state.geometry is not None and field_int > 0.05:
            geom = portal_state.geometry
            out = self.energy_field.draw(
                out,
                center=geom.center,
                scale=geom.scale,
                rotation_deg=geom.rotation_deg,
                interaction_intensity=inter_int,
                pinch_amount=pinch_amt,
                opacity=portal_state.opacity * field_int,
                color=(0, 220, 255),
            )

        # 6. Render motion trails
        if trail_str > 0.05:
            out = self.motion_trail.draw(out, global_opacity=portal_state.opacity * trail_str if portal_state else 1.0)

        # 7. Render particles
        out = self.particle_pool.draw(out, global_opacity=portal_state.opacity if portal_state else 1.0)

        return FrameResult(
            image=out,
            metadata={
                "portal_active": portal_state.active if portal_state else False,
                "particle_count": self.particle_pool.active_count,
                "trail_length": self.motion_trail.length,
                "effect": self.name,
            },
        )


# -------------------------------------------------------------------------
# 7. Dual Portal Effect (Phase 10 Multi-Portal Lab)
# -------------------------------------------------------------------------
class DualPortalEffect(BaseEffect):
    """Two concurrent spatial portals with independent transforms and effects."""

    def __init__(self) -> None:
        self.portal_adapter1 = PortalAdapterEffect(
            name="Dual Portal Alpha",
            description="Alpha portal",
            delegate=SignatureEffect(),
        )
        self.portal_adapter2 = PortalAdapterEffect(
            name="Dual Portal Beta",
            description="Beta portal",
            delegate=ColorMapEffect(),
        )
        self.particle_pool = ParticlePool(max_particles=80)
        self._last_time: float = -1.0

    @property
    def name(self) -> str:
        return "Dual Portal"

    @property
    def description(self) -> str:
        return "Multi-portal spatial laboratory with two independent portals and simultaneous visual effects."

    def get_parameters(self) -> List[EffectParameter]:
        return [
            EffectParameter(
                name="glow_intensity",
                label="Glow Intensity",
                param_type="float",
                default=0.8,
                min_val=0.0,
                max_val=1.5,
            ),
            EffectParameter(
                name="border_thickness",
                label="Border Width",
                param_type="int",
                default=2,
                min_val=1,
                max_val=6,
            ),
            EffectParameter(
                name="particle_emission",
                label="Particles",
                param_type="bool",
                default=True,
            ),
        ]

    def initialize(self) -> None:
        self.portal_adapter1.initialize()
        self.portal_adapter2.initialize()
        self.particle_pool.reset()

    def reset(self) -> None:
        self.portal_adapter1.reset()
        self.portal_adapter2.reset()
        self.particle_pool.reset()
        self._last_time = -1.0

    def process(self, context: EffectContext) -> FrameResult:
        dt = max(0.001, context.timestamp - self._last_time) if self._last_time > 0.0 else 0.016
        self._last_time = context.timestamp

        out = context.frame.copy()
        fh, fw = out.shape[:2]

        world = getattr(context, "spatial_world", None)
        portals: List[Any] = []
        if world is not None:
            portals = world.get_objects_by_type("PORTAL")

        # Fallback to dual portals if world has < 2 portals
        if len(portals) < 2:
            from app.spatial.portal import SpatialPortal
            from app.spatial.transform import SpatialTransform
            p1_state = getattr(context, "portal_state", None)
            c1 = p1_state.center if (p1_state and p1_state.active) else (0.32, 0.50)
            p1 = SpatialPortal(
                id="portal_01",
                name="Alpha Portal",
                transform=SpatialTransform(position=c1, size=(0.30, 0.20), scale=1.0),
                effect_name="Signature Portal",
                opacity=p1_state.opacity if (p1_state and p1_state.active) else 1.0,
            )
            p2 = SpatialPortal(
                id="portal_02",
                name="Beta Portal",
                transform=SpatialTransform(position=(0.68, 0.50), size=(0.30, 0.20), scale=1.0),
                effect_name="Color Map Portal",
                opacity=1.0,
            )
            portals = [p1, p2]

        # Render first portal (Signature delegate)
        p1 = portals[0]
        ctx1 = EffectContext(
            frame=out,
            scene_state=context.scene_state,
            target=context.target,
            parameters=context.parameters,
            timestamp=context.timestamp,
            portal_state=p1.to_portal_state(context.timestamp) if hasattr(p1, "to_portal_state") else getattr(context, "portal_state", None),
            interaction=context.interaction,
            motion_intensity=context.motion_intensity,
            interaction_intensity=context.interaction_intensity,
        )
        res1 = self.portal_adapter1.process(ctx1)
        out = res1.image

        # Render second portal (Color Map delegate)
        if len(portals) >= 2:
            p2 = portals[1]
            ctx2 = EffectContext(
                frame=out,
                scene_state=context.scene_state,
                target=context.target,
                parameters=context.parameters,
                timestamp=context.timestamp,
                portal_state=p2.to_portal_state(context.timestamp) if hasattr(p2, "to_portal_state") else None,
                interaction=context.interaction,
                motion_intensity=context.motion_intensity,
                interaction_intensity=context.interaction_intensity,
            )
            res2 = self.portal_adapter2.process(ctx2)
            out = res2.image

        # Emit particles along active portals if enabled
        if bool(context.parameters.get("particle_emission", True)):
            self.particle_pool.update(dt)
            for p in portals[:2]:
                if getattr(p, "opacity", 0.0) > 0.05:
                    q = p.get_quad() if hasattr(p, "get_quad") else None
                    if q is not None:
                        self.particle_pool.emit_from_quad(
                            quad=q,
                            mode=ParticleEmissionMode.PORTAL_BORDER,
                            count=2,
                            interaction_intensity=context.interaction_intensity,
                            color=(0, 220, 255) if p == portals[0] else (255, 120, 0),
                        )
            out = self.particle_pool.draw(out, global_opacity=1.0)

        return FrameResult(
            image=out,
            metadata={
                "dual_portals_active": len(portals),
                "particle_count": self.particle_pool.active_count,
                "effect": self.name,
            },
        )


# -------------------------------------------------------------------------
# 8. Spatial Lab Effect (Phase 10 Reusable Spatial Laboratory)
# -------------------------------------------------------------------------
class SpatialLabEffect(BaseEffect):
    """Reusable spatial interaction laboratory with multi-object support."""

    def __init__(self) -> None:
        self.portal_adapter = PortalAdapterEffect(
            name="Spatial Lab Portal",
            description="Portal adapter for lab",
            delegate=SignatureEffect(),
        )
        self.energy_field = SpatialEnergyField(base_frequency=2.0, num_rings=3)
        self.particle_pool = ParticlePool(max_particles=100)
        self._last_time: float = -1.0

    @property
    def name(self) -> str:
        return "Spatial Lab"

    @property
    def description(self) -> str:
        return "Unified spatial interaction laboratory combining multi-portal manipulation, particle emitters, and spatial field."

    def get_parameters(self) -> List[EffectParameter]:
        return [
            EffectParameter(
                name="field_intensity",
                label="Field Glow",
                param_type="float",
                default=0.8,
                min_val=0.0,
                max_val=1.5,
            ),
            EffectParameter(
                name="particle_density",
                label="Particle Count",
                param_type="int",
                default=6,
                min_val=1,
                max_val=15,
            ),
            EffectParameter(
                name="glow_intensity",
                label="Portal Glow",
                param_type="float",
                default=0.7,
                min_val=0.0,
                max_val=1.5,
            ),
        ]

    def initialize(self) -> None:
        self.portal_adapter.initialize()
        self.energy_field.reset()
        self.particle_pool.reset()

    def reset(self) -> None:
        self.portal_adapter.reset()
        self.energy_field.reset()
        self.particle_pool.reset()
        self._last_time = -1.0

    def process(self, context: EffectContext) -> FrameResult:
        dt = max(0.001, context.timestamp - self._last_time) if self._last_time > 0.0 else 0.016
        self._last_time = context.timestamp

        out = context.frame.copy()
        portal_state = getattr(context, "portal_state", None)
        motion_int = float(getattr(context, "motion_intensity", 0.0))
        inter_int = float(getattr(context, "interaction_intensity", 0.0))
        field_int = float(context.parameters.get("field_intensity", 0.8))

        self.energy_field.update(dt, motion_intensity=motion_int)
        self.particle_pool.update(dt)

        # Render active portal
        res = self.portal_adapter.process(context)
        out = res.image

        # Spatial energy field
        if portal_state is not None and portal_state.active and portal_state.geometry is not None and field_int > 0.05:
            geom = portal_state.geometry
            out = self.energy_field.draw(
                out,
                center=geom.center,
                scale=geom.scale,
                rotation_deg=geom.rotation_deg,
                interaction_intensity=inter_int,
                opacity=portal_state.opacity * field_int,
                color=(0, 240, 200),
            )
            # Emit particles
            self.particle_pool.emit_from_quad(
                quad=geom.quad,
                mode=ParticleEmissionMode.PORTAL_BORDER,
                count=int(context.parameters.get("particle_density", 6)),
                interaction_intensity=inter_int,
                color=(0, 255, 180),
            )

        out = self.particle_pool.draw(out, global_opacity=1.0)

        return FrameResult(
            image=out,
            metadata={
                "particle_count": self.particle_pool.active_count,
                "effect": self.name,
            },
        )

