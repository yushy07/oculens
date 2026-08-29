"""
Target Tracker for Oculens.
Maintains temporal continuity, smooths jitter with decoupled center & size EMA,
and manages tracking state machine (NO_TARGET, DETECTED, TRACKING, UNCERTAIN, LOST).
"""

from __future__ import annotations

import logging
import math
from typing import Optional, Tuple

import numpy as np

from app.core.state import TrackingState
from app.vision.detector import DetectionResult
from app.vision.face_mesh import build_face_mesh
from app.vision.scene import TargetState

logger = logging.getLogger(__name__)


class TargetTracker:
    """Temporal tracking state machine with decoupled center/size EMA smoothing and reacquisition timeout."""

    def __init__(self, smoothing_factor: float = 0.7, reacquire_timeout_sec: float = 1.5) -> None:
        self.smoothing_factor = smoothing_factor
        self.reacquire_timeout_sec = reacquire_timeout_sec

        self._state: TrackingState = TrackingState.NO_TARGET
        self._target_id: int = 1
        self._target_type: str = "face"

        # Current smoothed state
        self._smoothed_bounds: Optional[Tuple[float, float, float, float]] = None # (x, y, w, h)
        self._smoothed_center: Optional[Tuple[float, float]] = None               # (cx, cy)
        self._confidence: float = 0.0
        self._rotation_deg: float = 0.0
        self._smoothed_landmarks: Tuple[Tuple[float, float], ...] = ()

        # Timing
        self._last_detection_timestamp: float = 0.0
        self._last_update_timestamp: float = 0.0

    @property
    def current_state(self) -> TrackingState:
        return self._state

    @property
    def current_bounds(self) -> Optional[Tuple[int, int, int, int]]:
        """Returns integer bounding box of currently tracked face if active."""
        if self._smoothed_bounds is not None and self._state not in (TrackingState.NO_TARGET, TrackingState.LOST):
            x, y, w, h = self._smoothed_bounds
            return (int(round(x)), int(round(y)), int(round(w)), int(round(h)))
        return None

    def reset(self) -> None:
        """Resets tracker to initial state."""
        self._state = TrackingState.NO_TARGET
        self._smoothed_bounds = None
        self._smoothed_center = None
        self._confidence = 0.0
        self._rotation_deg = 0.0
        self._smoothed_landmarks = ()
        self._last_detection_timestamp = 0.0
        self._last_update_timestamp = 0.0

    def update(
        self,
        detection: Optional[DetectionResult],
        timestamp: float,
        frame_w: int,
        frame_h: int,
    ) -> Optional[TargetState]:
        """
        Updates tracking state machine with latest detection result and frame timestamp.
        Returns TargetState if target is active (DETECTED, TRACKING, UNCERTAIN), else None.
        """
        self._last_update_timestamp = timestamp

        if detection is not None:
            # Positive detection hit
            self._last_detection_timestamp = timestamp
            self._target_type = detection.target_type
            raw_x, raw_y, raw_w, raw_h = detection.bounds
            raw_cx, raw_cy = detection.center

            if self._smoothed_bounds is None or self._state in (TrackingState.NO_TARGET, TrackingState.LOST):
                # Initial detection or freshly reacquired
                self._state = TrackingState.DETECTED
                self._smoothed_bounds = (float(raw_x), float(raw_y), float(raw_w), float(raw_h))
                self._smoothed_center = (float(raw_cx), float(raw_cy))
                self._confidence = detection.confidence
                self._smoothed_landmarks = tuple(detection.face_landmarks)
            else:
                # Continuous tracking with decoupled center and size EMA smoothing
                self._state = TrackingState.TRACKING
                prev_x, prev_y, prev_w, prev_h = self._smoothed_bounds
                prev_cx, prev_cy = self._smoothed_center

                # Adaptive alpha for center: higher when moving fast to preserve responsiveness,
                # lower when stationary to eliminate micro-jitter
                dist = math.hypot(raw_cx - prev_cx, raw_cy - prev_cy)
                if dist > 35.0:
                    alpha_pos = min(0.85, self.smoothing_factor + 0.15)
                elif dist < 4.0:
                    alpha_pos = max(0.45, self.smoothing_factor - 0.2)
                else:
                    alpha_pos = self.smoothing_factor

                alpha_size = 0.55  # Size smooth factor

                new_cx = alpha_pos * raw_cx + (1.0 - alpha_pos) * prev_cx
                new_cy = alpha_pos * raw_cy + (1.0 - alpha_pos) * prev_cy

                new_w = alpha_size * raw_w + (1.0 - alpha_size) * prev_w
                new_h = alpha_size * raw_h + (1.0 - alpha_size) * prev_h

                new_x = new_cx - new_w / 2.0
                new_y = new_cy - new_h / 2.0

                self._smoothed_bounds = (new_x, new_y, new_w, new_h)
                self._smoothed_center = (new_cx, new_cy)
                self._confidence = 0.7 * detection.confidence + 0.3 * self._confidence

                if detection.face_landmarks:
                    if len(self._smoothed_landmarks) == len(detection.face_landmarks):
                        landmark_alpha = min(0.78, max(0.48, alpha_pos))
                        self._smoothed_landmarks = tuple(
                            (
                                previous[0] + landmark_alpha * (current[0] - previous[0]),
                                previous[1] + landmark_alpha * (current[1] - previous[1]),
                            )
                            for previous, current in zip(self._smoothed_landmarks, detection.face_landmarks)
                        )
                    else:
                        self._smoothed_landmarks = tuple(detection.face_landmarks)

            self._rotation_deg = detection.rotation_deg

        else:
            # Detection miss
            if self._state in (TrackingState.DETECTED, TrackingState.TRACKING):
                self._state = TrackingState.UNCERTAIN
                self._confidence *= 0.95

            elif self._state == TrackingState.UNCERTAIN:
                time_elapsed = timestamp - self._last_detection_timestamp
                self._confidence *= 0.92
                if time_elapsed > self.reacquire_timeout_sec:
                    self._state = TrackingState.LOST
                    self._confidence = 0.0

        if self._state in (TrackingState.NO_TARGET, TrackingState.LOST) or self._smoothed_bounds is None:
            return None

        # Build TargetState with integer pixel values and normalized values
        sx, sy, sw, sh = self._smoothed_bounds
        scx, scy = self._smoothed_center

        ix = int(round(sx))
        iy = int(round(sy))
        iw = int(round(sw))
        ih = int(round(sh))
        icx = int(round(scx))
        icy = int(round(scy))

        # Clamp normalized values between 0.0 and 1.0
        fw = max(float(frame_w), 1.0)
        fh = max(float(frame_h), 1.0)
        nx = float(np.clip(sx / fw, 0.0, 1.0))
        ny = float(np.clip(sy / fh, 0.0, 1.0))
        nw = float(np.clip(sw / fw, 0.0, 1.0))
        nh = float(np.clip(sh / fh, 0.0, 1.0))
        ncx = float(np.clip(scx / fw, 0.0, 1.0))
        ncy = float(np.clip(scy / fh, 0.0, 1.0))

        time_since_det = max(0.0, timestamp - self._last_detection_timestamp)
        integer_landmarks = tuple(
            (int(round(point_x)), int(round(point_y)))
            for point_x, point_y in self._smoothed_landmarks
        )
        mesh_points, mesh_polygons = build_face_mesh(
            self._smoothed_bounds,
            self._smoothed_landmarks,
        )

        return TargetState(
            id=self._target_id,
            target_type=self._target_type,
            bounds=(ix, iy, iw, ih),
            normalized_bounds=(nx, ny, nw, nh),
            center=(icx, icy),
            normalized_center=(ncx, ncy),
            size=(iw, ih),
            confidence=float(np.clip(self._confidence, 0.0, 1.0)),
            tracking_state=self._state,
            rotation_deg=self._rotation_deg,
            time_since_detection=time_since_det,
            face_landmarks=integer_landmarks,
            face_mesh_points=mesh_points,
            face_mesh_polygons=mesh_polygons,
        )
