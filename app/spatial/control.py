"""
Spatial Control implementation for Phase 10 Spatial Interaction Lab.
Provides in-camera parameter controls (sliders/buttons) that bind directly
to effect engine parameters via spatial fingertip interaction.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple, Union

from app.interaction.parameter_mapper import ParameterMapper
from app.spatial.capabilities import InteractionCapabilities
from app.spatial.context import SpatialContext
from app.spatial.object import SpatialLayer, SpatialObject, SpatialObjectType
from app.spatial.transform import SpatialTransform


@dataclass
class SpatialControl(SpatialObject):
    """
    Spatial parameter control object (slider / dial) residing in the virtual world.
    Maps spatial hand positioning and pinching to numeric effect parameters.
    """
    object_type: str = SpatialObjectType.CONTROL.value
    parameter_name: str = "glow_intensity"
    target_effect: str = "Signature"
    label: str = "Glow"
    param_type: str = "float"  # "float", "int", "bool"
    min_value: float = 0.0
    max_value: float = 1.0
    current_value: float = 0.5

    # Drag tracking state
    _grab_anchor_x: float = 0.0
    _grab_initial_val: float = 0.0
    _smoothed_val: Optional[float] = None

    def __init__(
        self,
        id: str = "",
        name: str = "",
        transform: Optional[SpatialTransform] = None,
        layer: SpatialLayer = SpatialLayer.INTERACTION,
        z_index: int = 10,
        parameter_name: str = "glow_intensity",
        param_name: Optional[str] = None,
        target_effect: str = "Signature",
        label: str = "Glow",
        param_type: str = "float",
        min_value: float = 0.0,
        max_value: float = 1.0,
        current_value: float = 0.5,
        default_value: Optional[float] = None,
        **kwargs: Any,
    ) -> None:
        p_name = param_name if param_name is not None else parameter_name
        c_val = default_value if default_value is not None else current_value
        super().__init__(
            id=id,
            name=name or f"Control_{p_name}",
            transform=transform or SpatialTransform(size=(0.25, 0.06)),
            layer=layer,
            z_index=z_index,
            **kwargs,
        )
        self.object_type = SpatialObjectType.CONTROL.value
        self.parameter_name = p_name
        self.target_effect = target_effect
        self.label = label
        self.param_type = param_type
        self.min_value = min_value
        self.max_value = max_value
        self.current_value = c_val
        self.capabilities = InteractionCapabilities.for_control()

    @property
    def normalized_progress(self) -> float:
        """Normalized 0.0 to 1.0 position along slider track."""
        return ParameterMapper.value_to_normalized(
            self.current_value, self.min_value, self.max_value
        )

    def set_progress(self, progress: float) -> float:
        """Sets parameter value from normalized progress [0.0, 1.0] and returns clamped value."""
        val = ParameterMapper.normalized_to_value(
            progress, self.min_value, self.max_value, self.param_type
        )
        self.set_value(val)
        return self.current_value

    def set_value(self, val: Union[float, int]) -> None:
        """Sets and clamps control parameter value."""
        clamped = ParameterMapper.clamp_parameter(
            float(val), self.min_value, self.max_value, self.param_type
        )
        self.current_value = clamped

    def start_drag(self, pointer: Union[float, Tuple[float, float]]) -> None:
        """Initiates grab/drag session at pointer coordinate or point."""
        px = pointer[0] if isinstance(pointer, (tuple, list)) else float(pointer)
        self.grabbed = True
        self._grab_anchor_x = px
        self._grab_initial_val = self.current_value
        self._smoothed_val = None

    def update_drag(self, pointer: Union[float, Tuple[float, float]], alpha: float = 0.65) -> float:
        """
        Updates parameter value based on pointer displacement along control width.
        """
        if not self.grabbed:
            return self.current_value

        px = pointer[0] if isinstance(pointer, (tuple, list)) else float(pointer)
        track_w = max(0.01, self.transform.width)
        raw_val = ParameterMapper.calculate_relative_drag(
            current_pointer_x=px,
            grab_anchor_x=self._grab_anchor_x,
            initial_value=self._grab_initial_val,
            track_width=track_w,
            min_val=self.min_value,
            max_val=self.max_value,
            param_type=self.param_type,
        )

        if self._smoothed_val is None:
            smoothed = float(raw_val)
        else:
            smoothed = ParameterMapper.smooth(float(raw_val), self._smoothed_val, alpha=alpha)
        self._smoothed_val = smoothed

        final_val = ParameterMapper.clamp_parameter(
            smoothed, self.min_value, self.max_value, self.param_type
        )
        self.current_value = final_val
        return self.current_value


    def release_drag(self) -> float:
        """Ends active grab/drag session."""
        self.grabbed = False
        self._smoothed_val = None
        return self.current_value

    def end_drag(self) -> float:
        """Alias for release_drag."""
        return self.release_drag()


    def update(self, context: SpatialContext) -> None:
        """Frame update hook."""
        pass

    def get_render_state(self) -> Dict[str, Any]:
        state = super().get_render_state()
        state.update({
            "parameter_name": self.parameter_name,
            "target_effect": self.target_effect,
            "label": self.label,
            "param_type": self.param_type,
            "min_value": self.min_value,
            "max_value": self.max_value,
            "current_value": self.current_value,
            "normalized_progress": self.normalized_progress,
        })
        return state

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "parameter_name": self.parameter_name,
            "target_effect": self.target_effect,
            "label": self.label,
            "param_type": self.param_type,
            "min_value": self.min_value,
            "max_value": self.max_value,
            "current_value": self.current_value,
        })
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> SpatialControl:
        base = super().from_dict(data)
        return cls(
            id=base.id,
            object_type=SpatialObjectType.CONTROL.value,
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
            parameter_name=str(data.get("parameter_name", "glow_intensity")),
            target_effect=str(data.get("target_effect", "Signature")),
            label=str(data.get("label", "Glow")),
            param_type=str(data.get("param_type", "float")),
            min_value=float(data.get("min_value", 0.0)),
            max_value=float(data.get("max_value", 1.0)),
            current_value=float(data.get("current_value", 0.5)),
        )
