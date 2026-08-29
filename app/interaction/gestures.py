"""
Gesture recognition algorithms, scale normalization, temporal state machine, and event dispatching for Oculens.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

from app.interaction.landmarks import HandObservation, Landmark
from app.interaction.interaction_state import GestureState


class GestureEvent(Enum):
    """One-shot gesture transition events."""
    PINCH_STARTED = "PINCH_STARTED"
    PINCH_RELEASED = "PINCH_RELEASED"
    GESTURE_ENTERED = "GESTURE_ENTERED"
    GESTURE_EXITED = "GESTURE_EXITED"


@dataclass
class GestureData:
    """Comprehensive structured telemetry output of the gesture system."""
    active_gesture: GestureState = GestureState.NONE
    previous_gesture: GestureState = GestureState.NONE
    confidence: float = 0.0
    active_hand_id: Optional[int] = None
    two_hand_present: bool = False
    pinch_distance: Optional[float] = None
    normalized_pinch_distance: Optional[float] = None
    pinch_amount: float = 0.0  # Continuous 0.0 (wide open) to 1.0 (firmly pinched)
    events: List[GestureEvent] = field(default_factory=list)
    pinch_started_hands: List[Tuple[int, str]] = field(default_factory=list)
    timestamp: float = 0.0


class GestureRecognizer:
    """
    Temporal gesture recognition engine.
    Computes hand-scale normalized pinch distance with dual-threshold hysteresis,
    debounce confirmation, open hand detection, and cooldown gating.
    """

    def __init__(
        self,
        pinch_enter_threshold: float = 0.38,
        pinch_release_threshold: float = 0.55,
        debounce_frames: int = 2,
        cooldown_sec: float = 0.3,
    ) -> None:
        self.pinch_enter_threshold = pinch_enter_threshold
        self.pinch_release_threshold = pinch_release_threshold
        self.debounce_frames = debounce_frames
        self.cooldown_sec = cooldown_sec

        self._current_state: GestureState = GestureState.NONE
        self._previous_state: GestureState = GestureState.NONE
        self._last_action_time: float = -1.0
        self._candidate_frames: int = 0
        self._active_hand_id: Optional[int] = None
        self._per_hand_pinched: Dict[int, bool] = {}
        self._per_hand_candidate_frames: Dict[int, int] = {}

    @property
    def current_state(self) -> GestureState:
        return self._current_state

    @property
    def previous_state(self) -> GestureState:
        return self._previous_state

    def reset(self) -> None:
        """Reset gesture recognition temporal buffers."""
        self._current_state = GestureState.NONE
        self._previous_state = GestureState.NONE
        self._last_action_time = -1.0
        self._candidate_frames = 0
        self._active_hand_id = None
        self._per_hand_pinched.clear()
        self._per_hand_candidate_frames.clear()

    def _update_per_hand_pinches(self, hands: List[HandObservation]) -> List[Tuple[int, str]]:
        """Return one-shot pinch starts independently for every visible hand."""
        started: List[Tuple[int, str]] = []
        visible_ids = {hand.id for hand in hands}

        for hand in hands:
            pts = hand.landmarks.points
            normalized = self._closest_fingertip_distance(hand)
            if normalized is None:
                continue
            is_pinched = self._per_hand_pinched.get(hand.id, False)

            if is_pinched:
                if normalized >= self.pinch_release_threshold:
                    self._per_hand_pinched[hand.id] = False
                    self._per_hand_candidate_frames[hand.id] = 0
            elif normalized <= self.pinch_enter_threshold:
                candidate_frames = self._per_hand_candidate_frames.get(hand.id, 0) + 1
                self._per_hand_candidate_frames[hand.id] = candidate_frames
                if candidate_frames >= self.debounce_frames:
                    self._per_hand_pinched[hand.id] = True
                    self._per_hand_candidate_frames[hand.id] = 0
                    started.append((hand.id, hand.handedness or "Unknown"))
            else:
                self._per_hand_candidate_frames[hand.id] = 0

        for hand_id in list(self._per_hand_pinched):
            if hand_id not in visible_ids:
                self._per_hand_pinched.pop(hand_id, None)
                self._per_hand_candidate_frames.pop(hand_id, None)

        return started

    def _closest_fingertip_distance(self, hand: HandObservation) -> Optional[float]:
        """Return the closest normalized distance between any two fingertips."""
        pts = hand.landmarks.points
        fingertip_indices = (4, 8, 12, 16, 20)
        if len(pts) <= fingertip_indices[-1]:
            return None

        closest = min(
            math.hypot(pts[first].x - pts[second].x, pts[first].y - pts[second].y)
            * (1.35 if first != 4 else 1.0)
            for pair_index, first in enumerate(fingertip_indices)
            for second in fingertip_indices[pair_index + 1:]
        )
        return closest / max(1e-4, self._calculate_hand_scale(hand))

    def _calculate_hand_scale(self, obs: HandObservation) -> float:
        """
        Calculate reference hand scale using distance from wrist (0) to middle MCP (9).
        Fallback to palm width (5 to 17) if needed.
        """
        pts = obs.landmarks.points
        if len(pts) >= 10:
            wrist = pts[0]
            middle_mcp = pts[9]
            scale = math.hypot(middle_mcp.x - wrist.x, middle_mcp.y - wrist.y)
            if scale > 0.03:
                return scale

        if len(pts) >= 18:
            idx_mcp = pts[5]
            pinky_mcp = pts[17]
            scale = math.hypot(pinky_mcp.x - idx_mcp.x, pinky_mcp.y - idx_mcp.y)
            if scale > 0.03:
                return scale

        # Safe fallback scale if landmarks are sparse
        return 0.15

    def _is_finger_extended(self, pts: List[Landmark], tip_idx: int, pip_idx: int) -> bool:
        """Check if fingertip is extended further from wrist than its PIP joint."""
        if len(pts) <= max(tip_idx, pip_idx):
            return False
        wrist = pts[0]
        tip = pts[tip_idx]
        pip = pts[pip_idx]

        dist_tip = math.hypot(tip.x - wrist.x, tip.y - wrist.y)
        dist_pip = math.hypot(pip.x - wrist.x, pip.y - wrist.y)
        return dist_tip > dist_pip * 1.1

    def _is_open_hand(self, obs: HandObservation) -> bool:
        """Determine if all 4 fingers (index, middle, ring, pinky) are extended."""
        pts = obs.landmarks.points
        if len(pts) < 21:
            return False

        index_ext = self._is_finger_extended(pts, 8, 6)
        middle_ext = self._is_finger_extended(pts, 12, 10)
        ring_ext = self._is_finger_extended(pts, 16, 14)
        pinky_ext = self._is_finger_extended(pts, 20, 18)

        return index_ext and middle_ext and ring_ext and pinky_ext

    def update(
        self,
        hands: List[HandObservation],
        timestamp: float = 0.0,
    ) -> GestureData:
        """
        Process current frame observations and advance the gesture state machine.
        """
        events: List[GestureEvent] = []
        two_hand_present = len(hands) >= 2

        if not hands:
            # Transition safely to NONE
            if self._current_state in (GestureState.PINCHED, GestureState.PINCH_CANDIDATE):
                events.append(GestureEvent.PINCH_RELEASED)
            if self._current_state != GestureState.NONE:
                events.append(GestureEvent.GESTURE_EXITED)

            self._previous_state = self._current_state
            self._current_state = GestureState.NONE
            self._candidate_frames = 0
            self._active_hand_id = None
            self._per_hand_pinched.clear()
            self._per_hand_candidate_frames.clear()

            return GestureData(
                active_gesture=GestureState.NONE,
                previous_gesture=self._previous_state,
                confidence=0.0,
                active_hand_id=None,
                two_hand_present=False,
                pinch_distance=None,
                normalized_pinch_distance=None,
                pinch_amount=0.0,
                events=events,
                timestamp=timestamp,
            )

        pinch_started_hands = self._update_per_hand_pinches(hands)

        # 1. Select active hand (maintain continuity if active hand still present)
        active_obs: Optional[HandObservation] = None
        if self._active_hand_id is not None:
            for h in hands:
                if h.id == self._active_hand_id:
                    active_obs = h
                    break

        if active_obs is None:
            # Default to primary hand (highest confidence)
            active_obs = max(hands, key=lambda h: h.confidence)
            self._active_hand_id = active_obs.id

        confidence = active_obs.confidence

        # 2. Keep the legacy interaction state machine thumb-to-index based.
        # The showcase carousel independently accepts any fingertip pair via
        # _update_per_hand_pinches above.
        pts = active_obs.landmarks.points
        pinch_dist = None
        norm_pinch_dist = None
        pinch_amount = 0.0

        if len(pts) >= 9:
            thumb = pts[4]
            index = pts[8]
            pinch_dist = math.hypot(index.x - thumb.x, index.y - thumb.y)
            hand_scale = self._calculate_hand_scale(active_obs)
            norm_pinch_dist = pinch_dist / max(1e-4, hand_scale)

            # Continuous pinch amount: 1.0 when norm_dist <= enter_thresh, 0.0 when >= release_thresh * 1.5
            max_open = self.pinch_release_threshold * 1.6
            clamped = min(max_open, max(self.pinch_enter_threshold, norm_pinch_dist))
            pinch_amount = float(1.0 - (clamped - self.pinch_enter_threshold) / max(1e-4, max_open - self.pinch_enter_threshold))

        # 3. State machine transitions
        self._previous_state = self._current_state
        in_cooldown = (timestamp - self._last_action_time) < self.cooldown_sec

        if norm_pinch_dist is not None:
            if self._current_state == GestureState.PINCHED:
                # Release condition: norm_dist exceeds release threshold
                if norm_pinch_dist >= self.pinch_release_threshold:
                    self._current_state = GestureState.RELEASED
                    self._last_action_time = timestamp
                    events.append(GestureEvent.PINCH_RELEASED)
                    self._candidate_frames = 0
            elif self._current_state == GestureState.RELEASED:
                # Automatically transition to OPEN_HAND or NONE after 1 frame in RELEASED
                if self._is_open_hand(active_obs):
                    self._current_state = GestureState.OPEN_HAND
                elif two_hand_present:
                    self._current_state = GestureState.TWO_HAND_INTERACTION
                else:
                    self._current_state = GestureState.NONE
            else:
                # Enter condition: norm_dist below enter threshold (if not in cooldown)
                if norm_pinch_dist <= self.pinch_enter_threshold and not in_cooldown:
                    self._candidate_frames += 1
                    if self._candidate_frames >= self.debounce_frames:
                        self._current_state = GestureState.PINCHED
                        if self._previous_state != GestureState.PINCHED:
                            events.append(GestureEvent.PINCH_STARTED)
                    else:
                        self._current_state = GestureState.PINCH_CANDIDATE
                else:
                    self._candidate_frames = 0
                    if two_hand_present:
                        self._current_state = GestureState.TWO_HAND_INTERACTION
                    elif self._is_open_hand(active_obs):
                        self._current_state = GestureState.OPEN_HAND
                    else:
                        self._current_state = GestureState.NONE

        if self._current_state != self._previous_state:
            events.append(GestureEvent.GESTURE_ENTERED)

        return GestureData(
            active_gesture=self._current_state,
            previous_gesture=self._previous_state,
            confidence=confidence,
            active_hand_id=self._active_hand_id,
            two_hand_present=two_hand_present,
            pinch_distance=pinch_dist,
            normalized_pinch_distance=norm_pinch_dist,
            pinch_amount=pinch_amount,
            events=events,
            pinch_started_hands=pinch_started_hands,
            timestamp=timestamp,
        )
