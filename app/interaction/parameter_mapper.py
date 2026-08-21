"""
Parameter Mapping, Bounds Clamping, Quantization, and Smoothing Subsystem for Phase 7.
Provides mathematical conversion between normalized spatial hand coordinates and
effect parameter spaces, relative offset dragging, deadzone filtering, and jitter smoothing.
"""

from __future__ import annotations

from typing import Optional, Union


class ParameterMapper:
    """
    Mathematical parameter mapper and smoother for spatial controls.
    """

    @staticmethod
    def clamp(val: float, min_val: float, max_val: float) -> float:
        """Clamps a floating-point value to [min_val, max_val]."""
        if min_val > max_val:
            min_val, max_val = max_val, min_val
        return max(min_val, min(max_val, val))

    @classmethod
    def clamp_parameter(
        cls,
        value: float,
        min_val: float,
        max_val: float,
        param_type: str = "float",
    ) -> Union[float, int]:
        """Clamps value to range and quantizes according to parameter type."""
        clamped = cls.clamp(value, min_val, max_val)
        if param_type == "int":
            return int(round(clamped))
        return float(clamped)

    @classmethod
    def normalized_to_value(
        cls,
        norm_t: float,
        min_val: float,
        max_val: float,
        param_type: str = "float",
    ) -> Union[float, int]:
        """
        Maps normalized progress t in [0.0, 1.0] to parameter value in [min_val, max_val].
        Clamps t to [0.0, 1.0] before mapping.
        """
        clamped_t = cls.clamp(norm_t, 0.0, 1.0)
        val = min_val + clamped_t * (max_val - min_val)
        return cls.clamp_parameter(val, min_val, max_val, param_type)

    @classmethod
    def value_to_normalized(
        cls,
        value: float,
        min_val: float,
        max_val: float,
    ) -> float:
        """
        Maps a parameter value to normalized progress t in [0.0, 1.0].
        """
        span = max_val - min_val
        if abs(span) < 1e-6:
            return 0.0
        t = (value - min_val) / span
        return cls.clamp(t, 0.0, 1.0)

    @classmethod
    def smooth(
        cls,
        new_val: float,
        prev_val: Optional[float],
        alpha: float = 0.65,
    ) -> float:
        """
        Applies Exponential Moving Average (EMA) smoothing:
        V_smooth = alpha * V_new + (1 - alpha) * V_prev
        Alpha close to 1.0 is fast/responsive; lower alpha is smoother.
        """
        if prev_val is None:
            return new_val
        alpha_clamped = cls.clamp(alpha, 0.01, 1.0)
        return alpha_clamped * new_val + (1.0 - alpha_clamped) * prev_val

    @classmethod
    def calculate_relative_drag(
        cls,
        current_pointer_x: float,
        grab_anchor_x: float,
        initial_value: float,
        track_width: float,
        min_val: float,
        max_val: float,
        param_type: str = "float",
        deadzone: float = 0.003,
    ) -> Union[float, int]:
        """
        Calculates parameter value based on relative hand displacement from grab anchor.
        Prevents value jumps when user grabs handle slightly off-center.
        """
        delta_x = current_pointer_x - grab_anchor_x

        # Apply deadzone filtering
        if abs(delta_x) < deadzone:
            delta_x = 0.0

        if track_width <= 1e-4:
            return initial_value

        value_range = max_val - min_val
        delta_value = (delta_x / track_width) * value_range
        target_value = initial_value + delta_value

        return cls.clamp_parameter(target_value, min_val, max_val, param_type)
