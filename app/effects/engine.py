"""
Effect Engine for Oculens.
Coordinates effect registry, active effect switching, parameter dispatch, execution safety,
and Phase 9 experimental spatial effect management.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import numpy as np

from app.effects.base import BaseEffect, EffectContext, EffectParameter, FrameResult
from app.effects.color_map import ColorMapEffect
from app.effects.edges import EdgeEffect
from app.effects.experimental_effects import (
    DualPortalEffect,
    GestureFieldEffect,
    MotionPortalEffect,
    ParticlePortalEffect,
    PortalFieldEffect,
    SpatialLabEffect,
    SpatialWarpEffect,
    VisionFieldEffect,
)
from app.effects.grayscale import GrayscaleEffect
from app.effects.hand_portal import HandPortalEffect
from app.effects.original import OriginalEffect
from app.effects.portal_effects import (
    ColorMapPortalEffect,
    EdgePortalEffect,
    GrayscalePortalEffect,
    OriginalPortalEffect,
    SignaturePortalEffect,
)
from app.effects.region_effect import RegionEffect
from app.effects.signature_effect import SignatureEffect
from app.effects.showcase_filters import build_showcase_effects
from app.vision.scene import SceneState, TargetState

logger = logging.getLogger(__name__)


class EffectEngine:
    """Manages visual experiments, parameter states, quality presets, and execution dispatch."""

    def __init__(self, quality_level: str = "MEDIUM") -> None:
        self._effects: Dict[str, BaseEffect] = {}
        self._parameter_store: Dict[str, Dict[str, Any]] = {}
        self._active_effect_name: str = "Original"
        self._quality_level: str = quality_level

        # Register Full-Frame visual experiments
        self.register_effect(OriginalEffect())
        self.register_effect(GrayscaleEffect())
        self.register_effect(EdgeEffect())
        self.register_effect(ColorMapEffect())
        self.register_effect(RegionEffect())
        self.register_effect(SignatureEffect())
        self.register_effect(HandPortalEffect())

        # Register Hand Portal visual experiments (Phase 5)
        self.register_effect(OriginalPortalEffect())
        self.register_effect(GrayscalePortalEffect())
        self.register_effect(ColorMapPortalEffect())
        self.register_effect(EdgePortalEffect())
        self.register_effect(SignaturePortalEffect())

        # Register Phase 9 Experimental Spatial Effects
        self.register_effect(PortalFieldEffect())
        self.register_effect(ParticlePortalEffect())
        self.register_effect(MotionPortalEffect())
        self.register_effect(GestureFieldEffect())
        self.register_effect(SpatialWarpEffect())
        self.register_effect(VisionFieldEffect())

        # Register Phase 10 Spatial Interaction Lab Experiments
        self.register_effect(DualPortalEffect())
        self.register_effect(SpatialLabEffect())

        # Camera-first showcase filters (kept together in carousel order).
        for effect in build_showcase_effects():
            self.register_effect(effect)

    @property
    def quality_level(self) -> str:
        return self._quality_level

    @quality_level.setter
    def quality_level(self, level: str) -> None:
        self._quality_level = level.upper()

    def register_effect(self, effect: BaseEffect) -> None:
        """Registers an effect in the engine."""
        self._effects[effect.name] = effect
        # Initialize default parameters
        defaults: Dict[str, Any] = {}
        for param in effect.get_parameters():
            defaults[param.name] = param.default
        self._parameter_store[effect.name] = defaults
        effect.initialize()

    def get_available_effects(self) -> List[str]:
        """Returns list of registered effect names."""
        return list(self._effects.keys())

    @property
    def active_effect_name(self) -> str:
        return self._active_effect_name

    def set_active_effect(self, name: str) -> bool:
        """Switches the active effect with support for aliases and exact names, resetting previous state."""
        target_name = name
        if target_name not in self._effects:
            aliases = {
                "Signature": "Signature Effect",
                "Region": "Region Effect",
                "ColorMap": "Color Map",
                "Colormap": "Color Map",
                "ColorMap Portal": "Color Map Portal",
                "Colormap Portal": "Color Map Portal",
            }
            if target_name in aliases and aliases[target_name] in self._effects:
                target_name = aliases[target_name]
            else:
                for eff_key in self._effects.keys():
                    if eff_key.lower() == target_name.lower():
                        target_name = eff_key
                        break

        if target_name in self._effects:
            if self._active_effect_name in self._effects and self._active_effect_name != target_name:
                self._effects[self._active_effect_name].reset()
            self._active_effect_name = target_name
            logger.info(f"Active effect set to: {target_name}")
            return True
        logger.warning(f"Attempted to set unknown effect: {name}")
        return False

    def get_active_effect(self) -> BaseEffect:
        """Returns the active effect instance."""
        return self._effects.get(self._active_effect_name, self._effects["Original"])

    def get_parameters_for_active_effect(self) -> List[EffectParameter]:
        """Returns parameter descriptors for the current active effect with current values."""
        effect = self.get_active_effect()
        params = effect.get_parameters()
        stored = self._parameter_store.get(effect.name, {})
        for p in params:
            if p.name in stored:
                p.current_value = stored[p.name]
        return params

    def set_parameter(self, effect_name: str, param_name: str, value: Any) -> None:
        """Sets an effect parameter value."""
        if effect_name in self._parameter_store:
            self._parameter_store[effect_name][param_name] = value

    def reset_active_effect(self) -> None:
        """Resets the state and parameters of the active effect."""
        effect = self.get_active_effect()
        effect.reset()
        # Reset parameters to defaults
        defaults: Dict[str, Any] = {}
        for param in effect.get_parameters():
            defaults[param.name] = param.default
        self._parameter_store[effect.name] = defaults

    def process(
        self,
        frame: np.ndarray,
        scene_state: SceneState,
        target: Optional[TargetState],
        timestamp: float,
        interaction_state: Optional[Any] = None,
        portal_state: Optional[Any] = None,
        interaction_context: Optional[Any] = None,
        motion_intensity: float = 0.0,
        interaction_intensity: float = 0.0,
        spatial_world: Optional[Any] = None,
    ) -> FrameResult:
        """
        Executes active effect within standardized EffectContext.
        Guarantees safety fallback to original frame on exception.
        """
        effect = self.get_active_effect()
        current_params = self._parameter_store.get(effect.name, {})

        context = EffectContext(
            frame=frame,
            scene_state=scene_state,
            target=target,
            parameters=current_params,
            timestamp=timestamp,
            interaction_state=interaction_state,
            portal_state=portal_state,
            interaction=interaction_context,
            motion_intensity=motion_intensity,
            interaction_intensity=interaction_intensity,
            quality_level=self._quality_level,
            spatial_world=spatial_world,
        )

        try:
            return effect.process(context)
        except Exception as e:
            logger.exception(f"Exception processing effect '{effect.name}': {e}")
            return FrameResult(image=frame, metadata={"error": str(e)})
