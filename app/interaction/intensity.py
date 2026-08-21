"""
Interaction and Motion Intensity Calculation Subsystem for Phase 9.
Calculates normalized motion intensity, continuous gesture contribution,
and overall smoothed interaction intensity with tracking confidence weighting.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from app.interaction.interaction_state import GestureState


@dataclass
class IntensityWeights:
    """Configurable weights for interaction intensity calculation."""
    motion_weight: float = 0.40
    gesture_weight: float = 0.30
    pinch_weight: float = 0.30

    def __post_init__(self) -> None:
        total = self.motion_weight + self.gesture_weight + self.pinch_weight
        if total > 0:
            self.motion_weight /= total
            self.gesture_weight /= total
            self.pinch_weight /= total


class InteractionIntensityCalculator:
    """
    Computes normalized and smoothed interaction intensity signals:
    - Motion Intensity V_s = EMA(clamp(V / V_ref, 0, 1))
    - Gesture Contribution G in [0, 1]
    - Pinch Contribution P in [0, 1]
    - Interaction Intensity I = w_v * V_s + w_g * G + w_p * P
    - Confidence Attenuation: I_effective = I * C
    """

    GESTURE_CONTRIBUTIONS = {
        GestureState.NONE: 0.0,
        GestureState.OPEN_HAND: 0.50,
        GestureState.PINCH_CANDIDATE: 0.70,
        GestureState.PINCHED: 1.0,
        GestureState.RELEASED: 0.20,
        GestureState.TWO_HAND_PRESENT: 0.60,
        GestureState.TWO_HAND_INTERACTION: 0.90,
    }

    def __init__(
        self,
        reference_speed: float = 400.0,
        alpha_smoothing: float = 0.35,
        weights: Optional[IntensityWeights] = None,
        min_confidence: float = 0.15,
    ) -> None:
        self.reference_speed = max(1.0, reference_speed)
        self.alpha_smoothing = max(0.01, min(1.0, alpha_smoothing))
        self.weights = weights if weights is not None else IntensityWeights()
        self.min_confidence = min_confidence

        self._smoothed_motion_intensity: float = 0.0
        self._smoothed_interaction_intensity: float = 0.0
        self._last_timestamp: float = -1.0

    @property
    def motion_intensity(self) -> float:
        """Current smoothed motion intensity in [0, 1]."""
        return self._smoothed_motion_intensity

    @property
    def interaction_intensity(self) -> float:
        """Current smoothed interaction intensity in [0, 1]."""
        return self._smoothed_interaction_intensity

    def reset(self) -> None:
        """Resets temporal smoothing buffers."""
        self._smoothed_motion_intensity = 0.0
        self._smoothed_interaction_intensity = 0.0
        self._last_timestamp = -1.0

    @staticmethod
    def normalize_speed(speed: float, reference_speed: float = 400.0) -> float:
        """Clamps and normalizes a speed measurement to [0.0, 1.0]."""
        if reference_speed <= 0.0:
            return 0.0
        return max(0.0, min(1.0, float(speed) / reference_speed))

    def update(
        self,
        speed: float,
        gesture: GestureState,
        pinch_amount: float = 0.0,
        confidence: float = 1.0,
        timestamp: float = 0.0,
    ) -> Tuple[float, float]:
        """
        Updates the intensity calculator with current frame metrics.
        Returns:
            Tuple of (smoothed_motion_intensity, smoothed_interaction_intensity)
        """
        dt = max(0.001, timestamp - self._last_timestamp) if self._last_timestamp > 0.0 else 0.016
        self._last_timestamp = timestamp

        # 1. Normalize speed
        v_norm = self.normalize_speed(speed, self.reference_speed)

        # 2. Smooth motion intensity using EMA
        alpha = self.alpha_smoothing
        self._smoothed_motion_intensity = alpha * v_norm + (1.0 - alpha) * self._smoothed_motion_intensity
        self._smoothed_motion_intensity = max(0.0, min(1.0, self._smoothed_motion_intensity))

        # 3. Gesture and pinch contributions
        g_contrib = self.GESTURE_CONTRIBUTIONS.get(gesture, 0.0)
        p_contrib = max(0.0, min(1.0, float(pinch_amount)))

        # 4. Raw weighted intensity
        raw_intensity = (
            self.weights.motion_weight * self._smoothed_motion_intensity
            + self.weights.gesture_weight * g_contrib
            + self.weights.pinch_weight * p_contrib
        )

        # 5. Confidence attenuation
        conf_clamped = max(0.0, min(1.0, float(confidence)))
        if conf_clamped < self.min_confidence:
            conf_scale = conf_clamped / max(1e-4, self.min_confidence)
        else:
            conf_scale = 1.0
        effective_intensity = raw_intensity * conf_scale

        # 6. Smooth interaction intensity
        self._smoothed_interaction_intensity = (
            alpha * effective_intensity + (1.0 - alpha) * self._smoothed_interaction_intensity
        )
        self._smoothed_interaction_intensity = max(0.0, min(1.0, self._smoothed_interaction_intensity))

        return self._smoothed_motion_intensity, self._smoothed_interaction_intensity
