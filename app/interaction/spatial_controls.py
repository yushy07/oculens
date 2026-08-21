"""
Spatial Parameter Controls Subsystem for Phase 7 (Spatial Interaction & Hand-Controlled Parameters).
Provides spatial floating parameter panels, slider layout, index fingertip hit-testing,
temporal hover stabilization, relative pinch-to-grab dragging, parameter clamping, and telemetry.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

from app.effects.base import EffectParameter
from app.interaction.interaction_state import ParameterInteractionState
from app.interaction.parameter_mapper import ParameterMapper


@dataclass
class SpatialSlider:
    """Standardized representation of an in-camera spatial parameter slider."""
    param_name: str
    label: str
    param_type: str  # "float" or "int"
    min_val: float
    max_val: float
    current_value: float
    bounds: Tuple[float, float, float, float]  # Normalized row (x, y, w, h)
    track_bounds: Tuple[float, float, float, float]  # Normalized slider track (x, y, w, h)
    handle_bounds: Tuple[float, float, float, float]  # Normalized handle grab area (x, y, w, h)
    handle_position_norm: float = 0.5  # 0.0 to 1.0 progress along track
    state: ParameterInteractionState = ParameterInteractionState.NORMAL
    hovered: bool = False
    grabbed: bool = False

    def contains_point(self, px: float, py: float) -> bool:
        """Checks if normalized point (px, py) is within the slider row bounds."""
        bx, by, bw, bh = self.bounds
        return bx <= px <= (bx + bw) and by <= py <= (by + bh)

    def handle_contains_point(self, px: float, py: float, tolerance: float = 0.02) -> bool:
        """
        Checks if normalized point (px, py) is inside or close to the slider handle.
        Adds tolerance for easy in-air hand targeting.
        """
        hx, hy, hw, hh = self.handle_bounds
        return (hx - tolerance) <= px <= (hx + hw + tolerance) and (hy - tolerance) <= py <= (hy + hh + tolerance)


@dataclass
class SpatialControlData:
    """Telemetry and rendering snapshot of the spatial parameter controls."""
    active: bool = False
    effect_name: str = ""
    position: Tuple[float, float] = (0.04, 0.28)  # Normalized top-left (x, y)
    size: Tuple[float, float] = (0.32, 0.40)      # Normalized (width, height)
    sliders: List[SpatialSlider] = field(default_factory=list)
    hovered_param_name: Optional[str] = None
    grabbed_param_name: Optional[str] = None
    active_parameter_value: Optional[float] = None
    opacity: float = 0.0
    timestamp: float = 0.0


class SpatialPanel:
    """
    Floating in-camera parameter control panel.
    Exposes only numeric (float/int) parameters belonging to the active effect.
    """

    def __init__(
        self,
        width: float = 0.30,
        slider_height: float = 0.052,
        slider_spacing: float = 0.008,
        header_height: float = 0.038,
        margin: float = 0.012,
        hover_debounce_frames: int = 2,
        fade_duration_sec: float = 0.15,
        smoothing_alpha: float = 0.65,
    ) -> None:
        self.width = width
        self.slider_height = slider_height
        self.slider_spacing = slider_spacing
        self.header_height = header_height
        self.margin = margin
        self.hover_debounce_frames = hover_debounce_frames
        self.fade_duration_sec = fade_duration_sec
        self.smoothing_alpha = smoothing_alpha

        self._active: bool = False
        self._position: Tuple[float, float] = (0.04, 0.25)
        self._effect_name: str = "Original"
        self._parameter_descriptors: List[EffectParameter] = []
        self._sliders: List[SpatialSlider] = []
        self._total_height: float = 0.10

        self._hovered_param_name: Optional[str] = None
        self._candidate_hover_name: Optional[str] = None
        self._hover_candidate_frames: int = 0

        self._grabbed_param_name: Optional[str] = None
        self._grab_anchor_pointer_x: float = 0.0
        self._grab_initial_value: float = 0.0
        self._smoothed_value: Optional[float] = None

        self._opacity: float = 0.0
        self._last_update_time: float = -1.0

    @property
    def is_active(self) -> bool:
        return self._active

    @property
    def is_grabbing(self) -> bool:
        return self._grabbed_param_name is not None

    @property
    def hovered_param_name(self) -> Optional[str]:
        return self._hovered_param_name

    @property
    def grabbed_param_name(self) -> Optional[str]:
        return self._grabbed_param_name

    @property
    def opacity(self) -> float:
        return self._opacity

    @property
    def position(self) -> Tuple[float, float]:
        return self._position

    def _clamp_position(self, x: float, y: float) -> Tuple[float, float]:
        """Clamps panel position to viewport [0.03, 0.97]."""
        min_x = 0.03
        max_x = max(min_x, 0.97 - self.width)
        min_y = 0.03
        max_y = max(min_y, 0.97 - self._total_height)
        return (min(max_x, max(min_x, x)), min(max_y, max(min_y, y)))

    def set_parameters(
        self,
        effect_name: str,
        parameters: List[EffectParameter],
        current_values: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        Populates spatial sliders from effect parameter descriptors.
        Filters strictly for numeric ('float', 'int') parameters.
        """
        self._effect_name = effect_name
        self._parameter_descriptors = [p for p in parameters if p.param_type in ("float", "int")]
        num_sliders = len(self._parameter_descriptors)

        if num_sliders == 0:
            self._total_height = self.header_height + self.margin * 2 + 0.04
        else:
            self._total_height = (
                self.header_height
                + self.margin * 2
                + num_sliders * self.slider_height
                + max(0, num_sliders - 1) * self.slider_spacing
            )

        self._position = self._clamp_position(self._position[0], self._position[1])
        self._rebuild_sliders(current_values or {})

    def _rebuild_sliders(self, current_values: Dict[str, Any]) -> None:
        """Rebuilds bounding boxes and handle locations for all active sliders."""
        self._sliders.clear()
        start_x = self._position[0] + self.margin
        start_y = self._position[1] + self.header_height + self.margin
        slider_w = self.width - (self.margin * 2)

        for i, param in enumerate(self._parameter_descriptors):
            sy = start_y + i * (self.slider_height + self.slider_spacing)
            min_v = float(param.min_val if param.min_val is not None else 0.0)
            max_v = float(param.max_val if param.max_val is not None else 1.0)
            curr_v = float(current_values.get(param.name, param.current_value if param.current_value is not None else param.default))

            # Clamping and progress
            curr_v = ParameterMapper.clamp_parameter(curr_v, min_v, max_v, param.param_type)
            norm_t = ParameterMapper.value_to_normalized(curr_v, min_v, max_v)

            # Track layout within row
            track_x = start_x + 0.015
            track_y = sy + self.slider_height * 0.65
            track_w = slider_w - 0.03
            track_h = 0.008

            # Handle layout
            handle_cx = track_x + norm_t * track_w
            handle_w = 0.024
            handle_h = 0.024
            handle_x = handle_cx - handle_w * 0.5
            handle_y = track_y + track_h * 0.5 - handle_h * 0.5

            is_grabbed = (param.name == self._grabbed_param_name)
            is_hovered = (param.name == self._hovered_param_name)

            if is_grabbed:
                state = ParameterInteractionState.DRAGGING
            elif is_hovered:
                state = ParameterInteractionState.HOVER
            else:
                state = ParameterInteractionState.NORMAL

            self._sliders.append(
                SpatialSlider(
                    param_name=param.name,
                    label=param.label,
                    param_type=param.param_type,
                    min_val=min_v,
                    max_val=max_v,
                    current_value=curr_v,
                    bounds=(start_x, sy, slider_w, self.slider_height),
                    track_bounds=(track_x, track_y, track_w, track_h),
                    handle_bounds=(handle_x, handle_y, handle_w, handle_h),
                    handle_position_norm=norm_t,
                    state=state,
                    hovered=is_hovered,
                    grabbed=is_grabbed,
                )
            )

    def update_external_value(self, param_name: str, value: Any) -> None:
        """Updates slider value from external change (e.g. desktop slider modification)."""
        for slider in self._sliders:
            if slider.param_name == param_name:
                slider.current_value = ParameterMapper.clamp_parameter(
                    float(value), slider.min_val, slider.max_val, slider.param_type
                )
                slider.handle_position_norm = ParameterMapper.value_to_normalized(
                    slider.current_value, slider.min_val, slider.max_val
                )
                # Update handle bounds
                tx, ty, tw, th = slider.track_bounds
                hw, hh = slider.handle_bounds[2], slider.handle_bounds[3]
                hcx = tx + slider.handle_position_norm * tw
                slider.handle_bounds = (hcx - hw * 0.5, ty + th * 0.5 - hh * 0.5, hw, hh)
                break

    def activate(self, anchor_pos: Optional[Tuple[float, float]] = None, timestamp: float = 0.0) -> None:
        """Activates spatial parameter panel display."""
        if anchor_pos is not None:
            # Place panel stably near anchor
            self._position = self._clamp_position(anchor_pos[0] + 0.08, anchor_pos[1] - 0.10)
        self._active = True
        self._last_update_time = timestamp

    def dismiss(self, timestamp: float = 0.0) -> None:
        """Dismisses the spatial parameter panel."""
        self._active = False
        self.cancel_grab(timestamp)
        self._hovered_param_name = None
        self._candidate_hover_name = None
        self._hover_candidate_frames = 0
        self._last_update_time = timestamp

    def reset(self) -> None:
        """Instantly resets panel state to clean hidden defaults."""
        self._active = False
        self._opacity = 0.0
        self._hovered_param_name = None
        self._candidate_hover_name = None
        self._hover_candidate_frames = 0
        self._grabbed_param_name = None
        self._smoothed_value = None
        self._last_update_time = -1.0

    def update_pointer(
        self,
        pointer_pos: Optional[Tuple[float, float]],
        timestamp: float = 0.0,
    ) -> Optional[str]:
        """
        Hit-tests fingertip pointer against slider handles and rows.
        Stabilizes hover via frame debouncing.
        """
        if self._grabbed_param_name is not None:
            return self._grabbed_param_name

        hit_name: Optional[str] = None
        if pointer_pos is not None:
            px, py = pointer_pos
            # First check handle hits (highest specificity)
            for slider in self._sliders:
                if slider.handle_contains_point(px, py, tolerance=0.025):
                    hit_name = slider.param_name
                    break
            # Fallback to row contains point
            if hit_name is None:
                for slider in self._sliders:
                    if slider.contains_point(px, py):
                        hit_name = slider.param_name
                        break

        # Temporal hover debouncing
        if hit_name == self._hovered_param_name:
            self._candidate_hover_name = None
            self._hover_candidate_frames = 0
        elif hit_name == self._candidate_hover_name:
            self._hover_candidate_frames += 1
            if self._hover_candidate_frames >= self.hover_debounce_frames:
                self._hovered_param_name = hit_name
                self._candidate_hover_name = None
                self._hover_candidate_frames = 0
        else:
            self._candidate_hover_name = hit_name
            self._hover_candidate_frames = 1
            if self.hover_debounce_frames <= 1:
                self._hovered_param_name = hit_name
                self._candidate_hover_name = None
                self._hover_candidate_frames = 0

        # Update slider hover states
        for slider in self._sliders:
            slider.hovered = (slider.param_name == self._hovered_param_name)
            if not slider.grabbed:
                slider.state = ParameterInteractionState.HOVER if slider.hovered else ParameterInteractionState.NORMAL

        return self._hovered_param_name

    def start_grab(
        self,
        pointer_pos: Tuple[float, float],
        timestamp: float = 0.0,
    ) -> Optional[str]:
        """
        Initiates a grab on the currently hovered slider upon confirmed pinch.
        Records grab anchor coordinates for smooth relative dragging without jumps.
        """
        if self._hovered_param_name is None:
            return None

        for slider in self._sliders:
            if slider.param_name == self._hovered_param_name:
                self._grabbed_param_name = slider.param_name
                self._grab_anchor_pointer_x = pointer_pos[0]
                self._grab_initial_value = slider.current_value
                self._smoothed_value = slider.current_value
                slider.grabbed = True
                slider.state = ParameterInteractionState.GRABBED
                return slider.param_name

        return None

    def update_drag(
        self,
        pointer_pos: Tuple[float, float],
        timestamp: float = 0.0,
    ) -> Optional[Tuple[str, Union[float, int]]]:
        """
        Updates the currently grabbed parameter according to pointer movement.
        Applies relative drag mapping, bounds clamping, and EMA jitter smoothing.
        """
        if self._grabbed_param_name is None:
            return None

        grabbed_slider: Optional[SpatialSlider] = None
        for slider in self._sliders:
            if slider.param_name == self._grabbed_param_name:
                grabbed_slider = slider
                break

        if grabbed_slider is None:
            return None

        # 1. Calculate relative drag value
        track_w = grabbed_slider.track_bounds[2]
        raw_val = ParameterMapper.calculate_relative_drag(
            current_pointer_x=pointer_pos[0],
            grab_anchor_x=self._grab_anchor_pointer_x,
            initial_value=self._grab_initial_value,
            track_width=track_w,
            min_val=grabbed_slider.min_val,
            max_val=grabbed_slider.max_val,
            param_type=grabbed_slider.param_type,
        )

        # 2. Smooth value with EMA
        smoothed_val = ParameterMapper.smooth(
            float(raw_val), self._smoothed_value, alpha=self.smoothing_alpha
        )
        self._smoothed_value = smoothed_val

        final_val = ParameterMapper.clamp_parameter(
            smoothed_val, grabbed_slider.min_val, grabbed_slider.max_val, grabbed_slider.param_type
        )

        # 3. Update slider state and handle layout
        grabbed_slider.current_value = float(final_val)
        grabbed_slider.handle_position_norm = ParameterMapper.value_to_normalized(
            grabbed_slider.current_value, grabbed_slider.min_val, grabbed_slider.max_val
        )
        tx, ty, tw, th = grabbed_slider.track_bounds
        hw, hh = grabbed_slider.handle_bounds[2], grabbed_slider.handle_bounds[3]
        hcx = tx + grabbed_slider.handle_position_norm * tw
        grabbed_slider.handle_bounds = (hcx - hw * 0.5, ty + th * 0.5 - hh * 0.5, hw, hh)
        grabbed_slider.state = ParameterInteractionState.DRAGGING

        return grabbed_slider.param_name, final_val

    def release_grab(self, timestamp: float = 0.0) -> Optional[str]:
        """
        Releases the active grab when pinch ends.
        Locks the parameter value at its latest state without resetting.
        """
        if self._grabbed_param_name is None:
            return None

        released_name = self._grabbed_param_name
        for slider in self._sliders:
            if slider.param_name == released_name:
                slider.grabbed = False
                slider.state = ParameterInteractionState.RELEASED
                break

        self._grabbed_param_name = None
        self._smoothed_value = None
        return released_name

    def cancel_grab(self, timestamp: float = 0.0) -> None:
        """Safely cancels any active grab on hand loss without value jump."""
        if self._grabbed_param_name is not None:
            for slider in self._sliders:
                if slider.param_name == self._grabbed_param_name:
                    slider.grabbed = False
                    slider.state = ParameterInteractionState.NORMAL
            self._grabbed_param_name = None
            self._smoothed_value = None

    def update(self, timestamp: float = 0.0) -> SpatialControlData:
        """
        Advances panel opacity animations and produces an immutable telemetry snapshot.
        """
        if self._last_update_time < 0.0:
            dt = 0.016
        else:
            dt = max(0.0001, min(1.0, timestamp - self._last_update_time))
        self._last_update_time = timestamp

        # Animate opacity
        if self._active:
            fade_step = dt / max(0.01, self.fade_duration_sec)
            self._opacity = min(1.0, self._opacity + fade_step)
        else:
            fade_step = dt / max(0.01, self.fade_duration_sec)
            self._opacity = max(0.0, self._opacity - fade_step)

        active_val: Optional[float] = None
        if self._grabbed_param_name is not None:
            for slider in self._sliders:
                if slider.param_name == self._grabbed_param_name:
                    active_val = slider.current_value
                    break
        elif self._hovered_param_name is not None:
            for slider in self._sliders:
                if slider.param_name == self._hovered_param_name:
                    active_val = slider.current_value
                    break

        return SpatialControlData(
            active=(self._opacity > 0.01 and len(self._sliders) > 0),
            effect_name=self._effect_name,
            position=self._position,
            size=(self.width, self._total_height),
            sliders=[
                SpatialSlider(
                    param_name=s.param_name,
                    label=s.label,
                    param_type=s.param_type,
                    min_val=s.min_val,
                    max_val=s.max_val,
                    current_value=s.current_value,
                    bounds=s.bounds,
                    track_bounds=s.track_bounds,
                    handle_bounds=s.handle_bounds,
                    handle_position_norm=s.handle_position_norm,
                    state=s.state,
                    hovered=s.hovered,
                    grabbed=s.grabbed,
                )
                for s in self._sliders
            ],
            hovered_param_name=self._hovered_param_name,
            grabbed_param_name=self._grabbed_param_name,
            active_parameter_value=active_val,
            opacity=self._opacity,
            timestamp=timestamp,
        )
