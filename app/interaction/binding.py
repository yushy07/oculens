"""
Parameter Binding and Mapping Pipeline for Phase 9.
Converts vision measurements and interaction signals into bound effect parameters
with clamping, smoothing, deadzones, and safety fallbacks.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple, Union


@dataclass
class ParameterBinding:
    """
    Binds an input interaction/vision signal to a destination effect parameter.
    Example:
        ParameterBinding(
            source="portal.speed",
            target="glow_intensity",
            input_range=(0.0, 500.0),
            output_range=(0.2, 1.0),
            smoothing=0.35,
            clamp=True,
            default_value=0.2,
        )
    """
    source: str
    target: str
    input_range: Tuple[float, float] = (0.0, 1.0)
    output_range: Tuple[float, float] = (0.0, 1.0)
    smoothing: float = 0.35
    clamp: bool = True
    param_type: str = "float"  # "float", "int", "bool"
    default_value: Any = 0.0
    deadzone: float = 0.0

    def __post_init__(self) -> None:
        self._smoothed_value: Optional[float] = None

    def reset(self) -> None:
        self._smoothed_value = None

    def map_value(self, raw_input: Optional[Union[float, int]]) -> Union[float, int, bool]:
        """
        Maps raw input value through input/output ranges with deadzone, clamping,
        and exponential moving average smoothing.
        """
        if raw_input is None or math.isnan(raw_input) or math.isinf(raw_input):
            return self.default_value

        in_min, in_max = self.input_range
        out_min, out_max = self.output_range

        # 1. Normalize input to [0, 1]
        span = in_max - in_min
        if abs(span) < 1e-6:
            norm = 0.0
        else:
            norm = (float(raw_input) - in_min) / span

        if self.clamp:
            norm = max(0.0, min(1.0, norm))

        # 2. Deadzone
        if self.deadzone > 0.0 and abs(norm) < self.deadzone:
            norm = 0.0

        # 3. Target value calculation
        target_val = out_min + norm * (out_max - out_min)
        if self.clamp:
            c_min = min(out_min, out_max)
            c_max = max(out_min, out_max)
            target_val = max(c_min, min(c_max, target_val))

        # 4. Smoothing
        if self._smoothed_value is None or self.smoothing >= 0.99:
            self._smoothed_value = target_val
        else:
            alpha = max(0.01, min(1.0, self.smoothing))
            self._smoothed_value = alpha * target_val + (1.0 - alpha) * self._smoothed_value

        # 5. Type casting
        if self.param_type == "int":
            return int(round(self._smoothed_value))
        elif self.param_type == "bool":
            return bool(self._smoothed_value > 0.5)
        return float(self._smoothed_value)


class BindingPipeline:
    """
    Manages multiple ParameterBindings and resolves source parameters
    from a data context dictionary.
    """

    def __init__(self) -> None:
        self._bindings: Dict[str, ParameterBinding] = {}

    def add_binding(self, binding: ParameterBinding) -> None:
        """Registers a parameter binding."""
        self._bindings[binding.target] = binding

    def remove_binding(self, target: str) -> None:
        """Removes a parameter binding by target name."""
        if target in self._bindings:
            del self._bindings[target]

    def reset(self) -> None:
        """Resets all bindings."""
        for b in self._bindings.values():
            b.reset()

    def process(self, context_dict: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluates all active bindings against the provided context dictionary.
        Returns a dictionary of {target_param_name: mapped_value}.
        """
        results: Dict[str, Any] = {}
        for target, binding in self._bindings.items():
            raw_val = context_dict.get(binding.source, None)
            mapped = binding.map_value(raw_val)
            results[target] = mapped
        return results
