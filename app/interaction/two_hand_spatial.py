"""
Two-Hand Spatial Control Subsystem for Phase 8.
Provides:
- Stable two-hand identification, left/right hand pairing, and hand-crossing stability.
- Two-hand readiness temporal stabilization.
- Midpoint, distance, and angle calculation with angle unwrapping.
- Relative interaction baseline (prevents jump glitches on start).
- Relative translation, scale, and rotation transform derivation.
- Safe viewport spatial clamping and scale bounds.
- Velocity-adaptive smoothing.
- Hand loss freezing and safe release.
- Reacquisition fresh baseline requirement.
- Two-hand parameter mapping foundation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Tuple, Union

from app.interaction.interaction_geometry import (
    VirtualQuad,
    create_virtual_quad,
    distance_between_points,
    midpoint,
)
from app.interaction.landmarks import HandObservation


class TwoHandStatus(Enum):
    """Lifecycle and interaction readiness states of two-hand control."""
    NO_HANDS = "No Hands"
    ONE_HAND = "One Hand"
    TWO_HAND_CANDIDATE = "Two Hand Candidate"
    TWO_HAND_READY = "Two Hand Ready"
    TWO_HAND_TRANSFORM = "Two Hand Transform"
    TWO_HAND_RELEASE = "Two Hand Release"
    COOLDOWN = "Cooldown"


@dataclass
class TwoHandInteractionBaseline:
    """
    Interaction baseline recorded at the instant two-hand manipulation starts.
    Stores initial hand geometry and initial portal transformation to derive relative changes.
    """
    initial_midpoint: Tuple[float, float]
    initial_distance: float
    initial_angle_deg: float
    initial_portal_position: Tuple[float, float] = (0.5, 0.5)
    initial_portal_scale: float = 1.0
    initial_portal_rotation: float = 0.0
    initial_portal_width: float = 0.35
    initial_portal_height: float = 0.21
    timestamp: float = 0.0


@dataclass
class TwoHandTransform:
    """
    Computed two-hand spatial transformation result.
    """
    translation: Tuple[float, float] = (0.0, 0.0)  # (dx, dy) delta from baseline midpoint
    scale: float = 1.0                              # Scale multiplier relative to baseline
    rotation_deg: float = 0.0                       # Delta angle in degrees relative to baseline
    portal_center: Tuple[float, float] = (0.5, 0.5) # Transformed portal center
    portal_width: float = 0.35                      # Transformed portal width
    portal_height: float = 0.21                     # Transformed portal height
    portal_rotation: float = 0.0                    # Total transformed portal rotation in degrees
    portal_quad: Optional[VirtualQuad] = None       # Resulting 4-vertex VirtualQuad
    is_active: bool = False


@dataclass
class TwoHandState:
    """
    Standardized telemetry and geometry snapshot of the two-hand interaction subsystem.
    """
    left_hand: Optional[HandObservation] = None
    right_hand: Optional[HandObservation] = None
    left_tip: Optional[Tuple[float, float]] = None
    right_tip: Optional[Tuple[float, float]] = None
    both_visible: bool = False
    status: TwoHandStatus = TwoHandStatus.NO_HANDS
    midpoint: Optional[Tuple[float, float]] = None
    distance: float = 0.0
    angle_deg: float = 0.0
    midpoint_velocity: Tuple[float, float] = (0.0, 0.0)
    distance_velocity: float = 0.0
    angular_velocity: float = 0.0
    transform: Optional[TwoHandTransform] = None
    baseline: Optional[TwoHandInteractionBaseline] = None
    confidence: float = 0.0
    stability: float = 1.0
    timestamp: float = 0.0


def normalize_angle_deg(angle: float) -> float:
    """Normalizes an angle in degrees to the [-180.0, 180.0] range."""
    return (angle + 180.0) % 360.0 - 180.0


def normalize_angle_diff(current_deg: float, initial_deg: float) -> float:
    """
    Calculates the shortest angular difference (current - initial) in degrees
    accounting for +/-180 wrap-around (e.g., 359° to 1° is +2°, not -358°).
    """
    diff = (current_deg - initial_deg + 180.0) % 360.0 - 180.0
    return diff


class TwoHandParameterMapper:
    """
    Maps two-hand spatial metrics (e.g., distance between hands) to effect parameter values.
    """

    @staticmethod
    def map_distance_to_value(
        distance: float,
        min_distance: float = 0.10,
        max_distance: float = 0.70,
        param_min: float = 0.0,
        param_max: float = 1.0,
        param_type: str = "float",
    ) -> Union[float, int]:
        """
        Maps hand distance in [min_distance, max_distance] to parameter value in [param_min, param_max].
        Clamps normalized progress t into [0.0, 1.0].
        """
        span = max(1e-4, max_distance - min_distance)
        t = max(0.0, min(1.0, (distance - min_distance) / span))
        val = param_min + t * (param_max - param_min)
        if param_type == "int":
            return int(round(val))
        return float(val)


class TwoHandSpatialController:
    """
    Core Controller for Two-Hand Spatial Interaction.
    Manages:
    - Hand pairing and identity stability (handedness + temporal memory to handle crossing).
    - Multi-frame stabilization gating (Candidate -> Ready).
    - Baseline capture on interaction start.
    - Relative translation, scale, and rotation computation.
    - Viewport boundary soft clamping.
    - Velocity-adaptive smoothing.
    - Safe freeze on hand loss and fresh baseline on reacquisition.
    """

    INDEX_FINGER_TIP_INDEX = 8

    def __init__(
        self,
        min_scale: float = 0.25,
        max_scale: float = 2.50,
        min_width: float = 0.08,
        max_width: float = 0.95,
        aspect_ratio: float = 0.60,
        stabilization_frames: int = 3,
        cooldown_sec: float = 0.25,
        base_smoothing: float = 0.40,
        viewport_padding: float = 0.05,
    ) -> None:
        self.min_scale = min_scale
        self.max_scale = max_scale
        self.min_width = min_width
        self.max_width = max_width
        self.aspect_ratio = aspect_ratio
        self.stabilization_frames = stabilization_frames
        self.cooldown_sec = cooldown_sec
        self.base_smoothing = base_smoothing
        self.viewport_padding = viewport_padding

        # Internal state
        self._status: TwoHandStatus = TwoHandStatus.NO_HANDS
        self._candidate_frames: int = 0
        self._last_release_time: float = -1.0
        self._baseline: Optional[TwoHandInteractionBaseline] = None
        self._is_transforming: bool = False

        # Persistent hand identity tracking (hand_id -> handedness)
        self._known_left_id: Optional[int] = None
        self._known_right_id: Optional[int] = None

        # Smoothed state caches
        self._smoothed_midpoint: Optional[Tuple[float, float]] = None
        self._smoothed_distance: Optional[float] = None
        self._smoothed_angle: Optional[float] = None
        self._prev_midpoint: Optional[Tuple[float, float]] = None
        self._prev_distance: Optional[float] = None
        self._prev_angle: Optional[float] = None
        self._last_timestamp: float = 0.0

        # Frozen transform on hand loss
        self._frozen_transform: Optional[TwoHandTransform] = None

    @property
    def status(self) -> TwoHandStatus:
        return self._status

    @property
    def is_transforming(self) -> bool:
        return self._is_transforming

    @property
    def baseline(self) -> Optional[TwoHandInteractionBaseline]:
        return self._baseline

    def reset(self) -> None:
        """Resets all internal two-hand states, filters, and baselines."""
        self._status = TwoHandStatus.NO_HANDS
        self._candidate_frames = 0
        self._last_release_time = -1.0
        self._baseline = None
        self._is_transforming = False
        self._known_left_id = None
        self._known_right_id = None
        self._smoothed_midpoint = None
        self._smoothed_distance = None
        self._smoothed_angle = None
        self._prev_midpoint = None
        self._prev_distance = None
        self._prev_angle = None
        self._last_timestamp = 0.0
        self._frozen_transform = None

    def _extract_index_tip(self, hand: HandObservation) -> Optional[Tuple[float, float]]:
        """Extracts normalized index fingertip coordinates (x, y) from a HandObservation."""
        pts = hand.landmarks.points
        if len(pts) > self.INDEX_FINGER_TIP_INDEX:
            tip = pts[self.INDEX_FINGER_TIP_INDEX]
            return (float(tip.x), float(tip.y))
        return None

    def pair_hands(
        self, hands: List[HandObservation]
    ) -> Tuple[Optional[HandObservation], Optional[HandObservation], Optional[Tuple[float, float]], Optional[Tuple[float, float]]]:
        """
        Pairs detected hands into (left_hand, right_hand, left_tip, right_tip).
        Uses detector handedness first, preserves ID continuity, and handles spatial crossing
        without flipping hand identities.
        """
        if not hands:
            return None, None, None, None

        if len(hands) == 1:
            h = hands[0]
            tip = self._extract_index_tip(h)
            if h.handedness == "Left":
                return h, None, tip, None
            elif h.handedness == "Right":
                return None, h, None, tip
            else:
                # Default unknown single hand
                return h, None, tip, None

        # Two or more hands: inspect first two
        h1, h2 = hands[0], hands[1]
        tip1 = self._extract_index_tip(h1)
        tip2 = self._extract_index_tip(h2)

        # 1. Primary classification by handedness label
        if h1.handedness == "Left" and h2.handedness == "Right":
            self._known_left_id = h1.id
            self._known_right_id = h2.id
            return h1, h2, tip1, tip2

        if h1.handedness == "Right" and h2.handedness == "Left":
            self._known_left_id = h2.id
            self._known_right_id = h1.id
            return h2, h1, tip2, tip1

        # 2. Secondary classification by previously known hand IDs
        if self._known_left_id is not None and self._known_right_id is not None:
            if h1.id == self._known_left_id and h2.id == self._known_right_id:
                return h1, h2, tip1, tip2
            if h2.id == self._known_left_id and h1.id == self._known_right_id:
                return h2, h1, tip2, tip1

        # 3. Fallback: classify based on horizontal coordinate (leftmost x = Left hand)
        x1 = tip1[0] if tip1 is not None else 0.0
        x2 = tip2[0] if tip2 is not None else 0.0
        if x1 <= x2:
            self._known_left_id = h1.id
            self._known_right_id = h2.id
            return h1, h2, tip1, tip2
        else:
            self._known_left_id = h2.id
            self._known_right_id = h1.id
            return h2, h1, tip2, tip1

    def _smooth_angle(self, prev_deg: float, target_deg: float, alpha: float) -> float:
        """Smooths angle accounting for -180/180 degree wrap-around."""
        diff = normalize_angle_diff(target_deg, prev_deg)
        smoothed = prev_deg + alpha * diff
        return normalize_angle_deg(smoothed)

    def start_transform(
        self,
        current_portal_position: Tuple[float, float] = (0.5, 0.5),
        current_portal_scale: float = 1.0,
        current_portal_rotation: float = 0.0,
        current_portal_width: float = 0.35,
        current_portal_height: float = 0.21,
        timestamp: float = 0.0,
    ) -> bool:
        """
        Starts a two-hand transform session by capturing the initial baseline.
        Returns True if successfully started.
        """
        if self._smoothed_midpoint is None or self._smoothed_distance is None or self._smoothed_angle is None:
            return False

        self._baseline = TwoHandInteractionBaseline(
            initial_midpoint=self._smoothed_midpoint,
            initial_distance=max(0.01, self._smoothed_distance),
            initial_angle_deg=self._smoothed_angle,
            initial_portal_position=current_portal_position,
            initial_portal_scale=current_portal_scale,
            initial_portal_rotation=current_portal_rotation,
            initial_portal_width=current_portal_width,
            initial_portal_height=current_portal_height,
            timestamp=timestamp,
        )
        self._is_transforming = True
        self._status = TwoHandStatus.TWO_HAND_TRANSFORM
        return True

    def release_transform(self, timestamp: float = 0.0) -> None:
        """Releases the active two-hand transform and enters cooldown."""
        self._is_transforming = False
        self._baseline = None
        self._last_release_time = timestamp
        self._status = TwoHandStatus.TWO_HAND_RELEASE

    def update(
        self,
        hands: List[HandObservation],
        timestamp: float = 0.0,
        auto_start_transform: bool = True,
        current_portal_center: Tuple[float, float] = (0.5, 0.5),
        current_portal_scale: float = 1.0,
        current_portal_rotation: float = 0.0,
        current_portal_width: float = 0.35,
        current_portal_height: float = 0.21,
    ) -> TwoHandState:
        """
        Processes two-hand observation frame, evaluates stabilization and geometry,
        computes relative transform against baseline, and updates state machine.
        """
        dt = max(0.001, timestamp - self._last_timestamp) if self._last_timestamp > 0.0 else 0.016
        self._last_timestamp = timestamp

        left_h, right_h, left_tip, right_tip = self.pair_hands(hands)
        both_visible = (left_tip is not None and right_tip is not None)

        in_cooldown = (timestamp - self._last_release_time) < self.cooldown_sec

        # ---------------------------------------------------------
        # 1. State Machine & Hand Loss Handling
        # ---------------------------------------------------------
        if not both_visible:
            self._candidate_frames = 0
            if self._is_transforming:
                # Freeze current transform and release safely without snapping!
                self._is_transforming = False
                self._baseline = None
                self._last_release_time = timestamp
                self._status = TwoHandStatus.TWO_HAND_RELEASE
            elif in_cooldown:
                self._status = TwoHandStatus.COOLDOWN
            elif left_tip is not None or right_tip is not None:
                self._status = TwoHandStatus.ONE_HAND
            else:
                self._status = TwoHandStatus.NO_HANDS
                self._known_left_id = None
                self._known_right_id = None

            return TwoHandState(
                left_hand=left_h,
                right_hand=right_h,
                left_tip=left_tip,
                right_tip=right_tip,
                both_visible=False,
                status=self._status,
                midpoint=self._smoothed_midpoint,
                distance=self._smoothed_distance if self._smoothed_distance is not None else 0.0,
                angle_deg=self._smoothed_angle if self._smoothed_angle is not None else 0.0,
                midpoint_velocity=(0.0, 0.0),
                distance_velocity=0.0,
                angular_velocity=0.0,
                transform=self._frozen_transform,
                baseline=None,
                confidence=0.0,
                stability=0.0,
                timestamp=timestamp,
            )

        # Both hands are visible: calculate raw geometric properties
        raw_midpoint = midpoint(left_tip, right_tip)
        raw_dist = distance_between_points(left_tip, right_tip)
        raw_angle = math.degrees(math.atan2(right_tip[1] - left_tip[1], right_tip[0] - left_tip[0]))

        # Calculate average confidence
        conf1 = left_h.confidence if left_h else 0.0
        conf2 = right_h.confidence if right_h else 0.0
        avg_conf = (conf1 + conf2) * 0.5

        # ---------------------------------------------------------
        # 2. Velocity-Adaptive Smoothing
        # ---------------------------------------------------------
        if self._smoothed_midpoint is None or self.base_smoothing >= 0.99:
            smoothed_midpoint = raw_midpoint
            smoothed_dist = raw_dist
            smoothed_angle = raw_angle
            if self._smoothed_midpoint is None:
                midpoint_vel = (0.0, 0.0)
                dist_vel = 0.0
                ang_vel = 0.0
                stability = 1.0
            else:
                midpoint_vel = (
                    (smoothed_midpoint[0] - self._smoothed_midpoint[0]) / dt,
                    (smoothed_midpoint[1] - self._smoothed_midpoint[1]) / dt,
                )
                dist_vel = (smoothed_dist - self._smoothed_distance) / dt
                ang_diff = normalize_angle_diff(smoothed_angle, self._smoothed_angle)
                ang_vel = ang_diff / dt
                stability = 1.0
        else:
            # Velocity measurement
            d_mid = distance_between_points(self._smoothed_midpoint, raw_midpoint)
            adaptive_alpha = min(0.95, max(self.base_smoothing, self.base_smoothing + d_mid * 3.0))

            sm_x = self._smoothed_midpoint[0] + adaptive_alpha * (raw_midpoint[0] - self._smoothed_midpoint[0])
            sm_y = self._smoothed_midpoint[1] + adaptive_alpha * (raw_midpoint[1] - self._smoothed_midpoint[1])
            smoothed_midpoint = (sm_x, sm_y)

            smoothed_dist = self._smoothed_distance + adaptive_alpha * (raw_dist - self._smoothed_distance)
            smoothed_angle = self._smooth_angle(self._smoothed_angle, raw_angle, adaptive_alpha)

            # Velocities
            midpoint_vel = (
                (smoothed_midpoint[0] - self._smoothed_midpoint[0]) / dt,
                (smoothed_midpoint[1] - self._smoothed_midpoint[1]) / dt,
            )
            dist_vel = (smoothed_dist - self._smoothed_distance) / dt
            ang_diff = normalize_angle_diff(smoothed_angle, self._smoothed_angle)
            ang_vel = ang_diff / dt

            stability = float(max(0.0, min(1.0, 1.0 - d_mid * 5.0)))

        # Update smoothed cache
        self._prev_midpoint = self._smoothed_midpoint
        self._prev_distance = self._smoothed_distance
        self._prev_angle = self._smoothed_angle
        self._smoothed_midpoint = smoothed_midpoint
        self._smoothed_distance = smoothed_dist
        self._smoothed_angle = smoothed_angle

        # ---------------------------------------------------------
        # 3. Stabilization Lifecycle State Transitions
        # ---------------------------------------------------------
        if self._status in (TwoHandStatus.NO_HANDS, TwoHandStatus.ONE_HAND, TwoHandStatus.TWO_HAND_RELEASE, TwoHandStatus.COOLDOWN):
            if in_cooldown:
                self._status = TwoHandStatus.COOLDOWN
            else:
                self._candidate_frames += 1
                if self._candidate_frames >= self.stabilization_frames:
                    self._status = TwoHandStatus.TWO_HAND_READY
                else:
                    self._status = TwoHandStatus.TWO_HAND_CANDIDATE
        elif self._status == TwoHandStatus.TWO_HAND_CANDIDATE:
            self._candidate_frames += 1
            if self._candidate_frames >= self.stabilization_frames:
                self._status = TwoHandStatus.TWO_HAND_READY

        # Auto-start transform if ready and requested
        if self._status == TwoHandStatus.TWO_HAND_READY and auto_start_transform and not in_cooldown:
            self.start_transform(
                current_portal_position=current_portal_center,
                current_portal_scale=current_portal_scale,
                current_portal_rotation=current_portal_rotation,
                current_portal_width=current_portal_width,
                current_portal_height=current_portal_height,
                timestamp=timestamp,
            )

        # ---------------------------------------------------------
        # 4. Transform Computation (Relative to Baseline)
        # ---------------------------------------------------------
        transform_result: Optional[TwoHandTransform] = None

        if self._is_transforming and self._baseline is not None:
            # Translation delta: M_current - M_0
            dx = smoothed_midpoint[0] - self._baseline.initial_midpoint[0]
            dy = smoothed_midpoint[1] - self._baseline.initial_midpoint[1]
            raw_target_cx = self._baseline.initial_portal_position[0] + dx
            raw_target_cy = self._baseline.initial_portal_position[1] + dy

            # Viewport safety soft-clamping: keep portal center in [0.05, 0.95]
            clamped_cx = max(self.viewport_padding, min(1.0 - self.viewport_padding, raw_target_cx))
            clamped_cy = max(self.viewport_padding, min(1.0 - self.viewport_padding, raw_target_cy))
            target_center = (clamped_cx, clamped_cy)

            # Scale mapping: D_current / D_0
            raw_scale_ratio = smoothed_dist / max(0.01, self._baseline.initial_distance)
            clamped_scale_multiplier = max(self.min_scale, min(self.max_scale, raw_scale_ratio))

            # Dimensions derived from scaled width/height
            base_w = self._baseline.initial_portal_width
            target_w = max(self.min_width, min(self.max_width, base_w * clamped_scale_multiplier))
            target_h = target_w * self.aspect_ratio

            # Rotation mapping: theta_current - theta_0 (with angle unwrapping)
            delta_angle = normalize_angle_diff(smoothed_angle, self._baseline.initial_angle_deg)
            target_rotation = normalize_angle_deg(self._baseline.initial_portal_rotation + delta_angle)

            # Build target VirtualQuad
            quad = create_virtual_quad(
                center=target_center,
                width=target_w,
                height=target_h,
                rotation_deg=target_rotation,
            )

            transform_result = TwoHandTransform(
                translation=(dx, dy),
                scale=clamped_scale_multiplier,
                rotation_deg=delta_angle,
                portal_center=target_center,
                portal_width=target_w,
                portal_height=target_h,
                portal_rotation=target_rotation,
                portal_quad=quad,
                is_active=True,
            )
            self._frozen_transform = transform_result
        else:
            # Not actively transforming or baseline not set
            if self._frozen_transform is not None:
                transform_result = TwoHandTransform(
                    translation=self._frozen_transform.translation,
                    scale=self._frozen_transform.scale,
                    rotation_deg=self._frozen_transform.rotation_deg,
                    portal_center=self._frozen_transform.portal_center,
                    portal_width=self._frozen_transform.portal_width,
                    portal_height=self._frozen_transform.portal_height,
                    portal_rotation=self._frozen_transform.portal_rotation,
                    portal_quad=self._frozen_transform.portal_quad,
                    is_active=False,
                )

        return TwoHandState(
            left_hand=left_h,
            right_hand=right_h,
            left_tip=left_tip,
            right_tip=right_tip,
            both_visible=True,
            status=self._status,
            midpoint=smoothed_midpoint,
            distance=smoothed_dist,
            angle_deg=smoothed_angle,
            midpoint_velocity=midpoint_vel,
            distance_velocity=dist_vel,
            angular_velocity=ang_vel,
            transform=transform_result,
            baseline=self._baseline,
            confidence=avg_conf,
            stability=stability,
            timestamp=timestamp,
        )
