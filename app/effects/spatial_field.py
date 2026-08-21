"""
Spatial Energy Field Subsystem for Phase 9.
Generates interactive, motion-reactive, frequency-modulated energy pulse rings
and radiant field auras that scale, rotate, and concentrate with hand gestures.
"""

from __future__ import annotations

import math
from typing import Optional, Tuple

import cv2
import numpy as np


class SpatialEnergyField:
    """
    Simulates a dynamic oscillating energy field surrounding the portal:
    - Time-based oscillator: P(t) = (sin(omega * t) + 1) / 2
    - Frequency modulation: omega = omega_0 + V_s * omega_motion
    - Rotational alignment with portal orientation
    - Continuous pinch concentration (tightens energy field)
    - Open hand dilation (expands energy field)
    """

    def __init__(
        self,
        base_frequency: float = 2.5,
        motion_frequency_scale: float = 6.0,
        num_rings: int = 3,
        base_color: Tuple[int, int, int] = (0, 220, 255),
    ) -> None:
        self.base_frequency = base_frequency
        self.motion_frequency_scale = motion_frequency_scale
        self.num_rings = max(1, num_rings)
        self.base_color = base_color

        self._phase: float = 0.0

    def reset(self) -> None:
        """Resets field oscillator phase."""
        self._phase = 0.0

    def update(self, dt: float, motion_intensity: float = 0.0) -> float:
        """
        Advances the field oscillator phase proportional to motion intensity.
        Returns the normalized pulse value in [0.0, 1.0].
        """
        omega = self.base_frequency + float(motion_intensity) * self.motion_frequency_scale
        self._phase += omega * dt
        pulse = (math.sin(self._phase) + 1.0) * 0.5
        return pulse

    def draw(
        self,
        frame: np.ndarray,
        center: Tuple[float, float],
        scale: float = 1.0,
        rotation_deg: float = 0.0,
        interaction_intensity: float = 0.5,
        pinch_amount: float = 0.0,
        opacity: float = 1.0,
        color: Optional[Tuple[int, int, int]] = None,
    ) -> np.ndarray:
        """
        Renders concentric oscillating harmonic energy rings and field aura.
        """
        if opacity <= 0.01:
            return frame

        fh, fw = frame.shape[:2]
        out = frame.copy()

        cx = int(round(center[0] * fw))
        cy = int(round(center[1] * fh))
        pulse = (math.sin(self._phase) + 1.0) * 0.5

        # Base radius scaled by portal scale, expanded by interaction, tightened by pinch
        pinch_factor = max(0.2, 1.0 - pinch_amount * 0.6)
        expand_factor = 1.0 + interaction_intensity * 0.5
        base_rx = int(round(fw * 0.18 * scale * expand_factor * pinch_factor))
        base_ry = int(round(fh * 0.12 * scale * expand_factor * pinch_factor))

        field_color = color if color is not None else self.base_color

        # Render concentric pulsating energy ellipses
        overlay = np.zeros_like(out)
        for i in range(self.num_rings):
            ring_offset = (i / float(self.num_rings)) * 0.4
            ring_phase = (self._phase + ring_offset * math.pi * 2.0) % (math.pi * 2.0)
            ring_pulse = (math.sin(ring_phase) + 1.0) * 0.5

            rx = int(round(base_rx * (0.8 + 0.4 * i + 0.2 * ring_pulse)))
            ry = int(round(base_ry * (0.8 + 0.4 * i + 0.2 * ring_pulse)))

            if rx <= 2 or ry <= 2:
                continue

            ring_alpha = float(min(1.0, opacity * (0.35 + 0.45 * ring_pulse * (1.0 - i * 0.2))))
            ring_color = (
                int(min(255, field_color[0] + 40 * ring_pulse)),
                int(min(255, field_color[1] + 35 * ring_pulse)),
                int(min(255, field_color[2] + 50 * ring_pulse)),
            )

            cv2.ellipse(
                overlay,
                (cx, cy),
                (rx, ry),
                angle=rotation_deg,
                startAngle=0,
                endAngle=360,
                color=ring_color,
                thickness=max(1, int(round(2 + ring_pulse * 2))),
                lineType=cv2.LINE_AA,
            )

        # Soft glow blur on overlay
        glow = cv2.GaussianBlur(overlay, (17, 17), 0)
        out = cv2.addWeighted(out, 1.0, glow, float(min(1.0, opacity * 0.6)), 0)
        out = cv2.addWeighted(out, 1.0, overlay, float(min(1.0, opacity * 0.8)), 0)

        return out
