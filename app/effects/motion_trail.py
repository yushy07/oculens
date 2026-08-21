"""
Portal Motion Trail Subsystem for Phase 9.
Maintains a bounded historical buffer of portal geometry states,
rendering fading temporal motion echoes and trail frames proportional to portal velocity.
"""

from __future__ import annotations

import collections
from dataclasses import dataclass
from typing import Deque, Tuple

import cv2
import numpy as np

from app.interaction.interaction_geometry import VirtualQuad


@dataclass
class TrailEntry:
    """A snapshot of portal spatial state at a previous point in time."""
    quad: VirtualQuad
    opacity: float
    timestamp: float
    color: Tuple[int, int, int] = (0, 210, 255)


class PortalMotionTrail:
    """
    Manages bounded history of portal transformations to render fading motion trails.
    """

    def __init__(self, max_history: int = 8, decay_rate: float = 0.85) -> None:
        self.max_history = max(2, max_history)
        self.decay_rate = max(0.1, min(0.99, decay_rate))
        self._history: Deque[TrailEntry] = collections.deque(maxlen=self.max_history)

    @property
    def length(self) -> int:
        """Returns the number of active trail entries."""
        return len(self._history)

    def reset(self) -> None:
        """Clears trail history."""
        self._history.clear()

    def set_max_history(self, max_history: int) -> None:
        """Adjusts trail history capacity (e.g. for adaptive quality levels)."""
        new_max = max(2, max_history)
        new_deque = collections.deque(self._history, maxlen=new_max)
        self._history = new_deque
        self.max_history = new_max

    def push(
        self,
        quad: VirtualQuad,
        portal_speed: float,
        timestamp: float,
        color: Tuple[int, int, int] = (0, 210, 255),
    ) -> None:
        """
        Pushes a new portal state into the trail buffer if moving above minimum speed threshold.
        """
        # Only add trail when portal is moving
        if portal_speed > 0.05:
            entry = TrailEntry(
                quad=quad,
                opacity=min(1.0, portal_speed * 1.5),
                timestamp=timestamp,
                color=color,
            )
            self._history.append(entry)
        else:
            # Decay existing trail when stationary
            self.decay()

    def decay(self) -> None:
        """Decays opacity of existing trail entries and removes fully faded entries."""
        to_keep = []
        for entry in self._history:
            entry.opacity *= self.decay_rate
            if entry.opacity > 0.02:
                to_keep.append(entry)
        self._history = collections.deque(to_keep, maxlen=self.max_history)

    def draw(
        self,
        frame: np.ndarray,
        global_opacity: float = 1.0,
    ) -> np.ndarray:
        """
        Renders fading trail outlines and echoes onto the frame.
        """
        if global_opacity <= 0.01 or not self._history:
            return frame

        fh, fw = frame.shape[:2]
        out = frame.copy()
        n = len(self._history)

        for i, entry in enumerate(self._history):
            # Progressive trail weight: oldest entries have lower weight
            weight = (i + 1) / float(n)
            alpha = float(min(1.0, entry.opacity * global_opacity * weight * 0.6))
            if alpha <= 0.01:
                continue

            pts = entry.quad.as_pixel_coords(fw, fh).astype(np.int32)
            trail_layer = out.copy()
            cv2.polylines(trail_layer, [pts], isClosed=True, color=entry.color, thickness=2, lineType=cv2.LINE_AA)
            out = cv2.addWeighted(trail_layer, alpha, out, 1.0 - alpha, 0)

        return out
