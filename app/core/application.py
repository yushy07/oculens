"""
Application Controller for Oculens.
Orchestrates application lifecycle, configuration management, and bridges UI with the VisionPipeline.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, List, Optional

import numpy as np

from app.core.config import AppConfig
from app.core.pipeline import VisionPipeline
from app.core.state import RuntimeState
from app.effects.base import EffectParameter

logger = logging.getLogger(__name__)


class ApplicationController:
    """Central controller managing application configuration, lifecycle, and the vision pipeline."""

    def __init__(self, config_path: Optional[str | Path] = None) -> None:
        self.config_path = Path(config_path) if config_path else Path("config/default_config.json")
        self.config = AppConfig.load(self.config_path) if self.config_path.exists() else AppConfig()
        self.pipeline = VisionPipeline(
            config=self.config,
            showcase_mode=config_path is not None,
        )

    @property
    def runtime_state(self) -> RuntimeState:
        return self.pipeline.runtime_state

    def start(self) -> bool:
        """Starts the camera and vision pipeline."""
        return self.pipeline.start_camera()

    def stop(self) -> None:
        """Stops the camera and releases resources."""
        self.pipeline.stop_camera()

    def shutdown(self) -> None:
        """Saves configuration and shuts down cleanly."""
        self.stop()
        try:
            self.config.save(self.config_path)
        except Exception as e:
            logger.warning(f"Failed to persist config: {e}")
        logger.info("Application shutdown complete.")

    def step(self) -> Optional[np.ndarray]:
        """Runs a single frame step through the vision pipeline."""
        return self.pipeline.step()

    # Effect Management
    def get_available_effects(self) -> List[str]:
        return self.pipeline.effect_engine.get_available_effects()

    @property
    def active_effect_name(self) -> str:
        return self.pipeline.effect_engine.active_effect_name

    def set_active_effect(self, name: str) -> bool:
        success = self.pipeline.effect_engine.set_active_effect(name)
        if success:
            self.config.effects.active_effect = name
        return success

    def get_active_effect_parameters(self) -> List[EffectParameter]:
        return self.pipeline.effect_engine.get_parameters_for_active_effect()

    def set_effect_parameter(self, param_name: str, value: Any) -> None:
        effect_name = self.pipeline.effect_engine.active_effect_name
        self.pipeline.effect_engine.set_parameter(effect_name, param_name, value)
        if effect_name not in self.config.effects.parameters:
            self.config.effects.parameters[effect_name] = {}
        self.config.effects.parameters[effect_name][param_name] = value

    def reset_active_effect(self) -> None:
        self.pipeline.effect_engine.reset_active_effect()

    # Debug Management
    def set_debug_enabled(self, enabled: bool) -> None:
        self.config.debug.enabled = enabled

    @property
    def is_debug_enabled(self) -> bool:
        return self.config.debug.enabled

    # Camera Management
    def configure_camera(self, device_index: int, width: int, height: int, target_fps: int = 60) -> bool:
        """Reconfigures camera device and resolution settings."""
        was_running = self.pipeline.camera_manager.is_running
        self.stop()

        self.config.camera.device_index = device_index
        self.config.camera.width = width
        self.config.camera.height = height
        self.config.camera.target_fps = target_fps

        self.pipeline.camera_manager = self.pipeline.camera_manager.__class__(
            device_index=device_index,
            width=width,
            height=height,
            target_fps=target_fps,
        )

        if was_running:
            return self.start()
        return True

    # Spatial World Management (Phase 10)
    @property
    def spatial_world(self):
        return self.pipeline.spatial_world

    def add_spatial_portal(self, effect_name: Optional[str] = None) -> Optional[str]:
        """Adds a new spatial portal to the world with smart effect assignment."""
        if not effect_name:
            active = self.active_effect_name
            if "Portal" in active:
                effect_name = active
            else:
                candidate = f"{active} Portal"
                if candidate in self.get_available_effects():
                    effect_name = candidate
                else:
                    effect_name = "Signature Portal"

        portal_id = f"portal_{len(self.pipeline.spatial_world.objects) + 1:02d}"
        from app.spatial.portal import SpatialPortal
        from app.spatial.transform import SpatialTransform

        offset_idx = len(self.pipeline.spatial_world.objects) % 3
        offset_x = 0.5 + (offset_idx - 1) * 0.18 if offset_idx > 0 else 0.5
        offset_y = 0.5 + (offset_idx - 1) * 0.06 if offset_idx > 0 else 0.5

        portal = SpatialPortal(
            id=portal_id,
            name=f"Portal {len(self.pipeline.spatial_world.objects) + 1}",
            transform=SpatialTransform(
                position=(offset_x, offset_y),
                size=(0.35, 0.21),
                scale=1.0,
                rotation_deg=0.0,
            ),
            effect_name=effect_name,
            z_index=len(self.pipeline.spatial_world.objects) + 1,
        )
        success = self.pipeline.spatial_world.add_object(portal)
        return portal_id if success else None

    def add_spatial_control(
        self,
        param_name: Optional[str] = None,
        label: Optional[str] = None,
        min_val: float = 0.0,
        max_val: float = 1.0,
        default_val: float = 0.5,
        name: Optional[str] = None,
        target_effect: Optional[str] = None,
        min_value: Optional[float] = None,
        max_value: Optional[float] = None,
        current_value: Optional[float] = None,
    ) -> Optional[str]:
        """Adds a new spatial parameter control to the world with flexible keyword support."""
        actual_name = name or param_name or "glow_intensity"
        actual_label = label or actual_name.replace("_", " ").title()
        actual_min = min_value if min_value is not None else min_val
        actual_max = max_value if max_value is not None else max_val
        actual_default = current_value if current_value is not None else default_val
        actual_effect = target_effect or self.active_effect_name

        ctrl_id = f"control_{actual_name}_{len(self.pipeline.spatial_world.objects) + 1}"
        from app.spatial.control import SpatialControl
        from app.spatial.transform import SpatialTransform

        row_idx = len(self.pipeline.spatial_world.objects) % 6
        ctrl = SpatialControl(
            id=ctrl_id,
            name=f"Control {actual_label}",
            transform=SpatialTransform(
                position=(0.82, 0.30 + row_idx * 0.08),
                size=(0.24, 0.055),
                scale=1.0,
                rotation_deg=0.0,
            ),
            parameter_name=actual_name,
            target_effect=actual_effect,
            label=actual_label,
            min_value=actual_min,
            max_value=actual_max,
            current_value=actual_default,
            z_index=10 + len(self.pipeline.spatial_world.objects),
        )
        success = self.pipeline.spatial_world.add_object(ctrl)
        return ctrl_id if success else None

    def delete_selected_spatial_object(self) -> Optional[str]:
        """Removes the currently active / selected spatial object."""
        active_id = self.pipeline.spatial_world.active_object_id
        if active_id:
            removed = self.pipeline.spatial_world.remove_object(active_id)
            return active_id if removed else None
        return None

    def reset_spatial_world(self) -> None:
        """Resets the spatial world to default state."""
        self.pipeline.spatial_world.reset()

    def load_spatial_preset(self, preset_name: str) -> None:
        """Loads a laboratory preset layout."""
        self.pipeline.spatial_world.load_preset(preset_name)

    def save_spatial_layout(self, filepath: str) -> bool:
        """Saves current world layout to local JSON file."""
        return self.pipeline.spatial_world.save_to_file(filepath)

    def load_spatial_layout(self, filepath: str) -> bool:
        """Loads world layout from local JSON file."""
        return self.pipeline.spatial_world.load_from_file(filepath)
