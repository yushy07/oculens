"""
Application runtime state definitions and enums for Oculens.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class CameraStatus(Enum):
    DISCONNECTED = "Disconnected"
    CONNECTING = "Connecting"
    LIVE = "Live"
    PAUSED = "Paused"
    ERROR = "Error"


class TrackingState(Enum):
    NO_TARGET = "No Target"
    DETECTED = "Detected"
    TRACKING = "Tracking"
    UNCERTAIN = "Uncertain"
    LOST = "Lost"


class VisionStatus(Enum):
    IDLE = "Idle"
    LIVE = "Live"
    PROCESSING = "Processing"
    TARGET_NOT_FOUND = "Target Not Found"
    TRACKING_UNCERTAIN = "Tracking Uncertain"
    CAMERA_ERROR = "Camera Error"


class MotionState(Enum):
    STATIONARY = "Stationary"
    MOVING = "Moving"
    FAST_MOVEMENT = "Fast Movement"


@dataclass
class StageTimings:
    capture_ms: float = 0.0
    detection_ms: float = 0.0
    tracking_ms: float = 0.0
    geometry_ms: float = 0.0
    hand_detection_ms: float = 0.0
    gesture_ms: float = 0.0
    portal_geometry_ms: float = 0.0
    interaction_ms: float = 0.0
    spatial_update_ms: float = 0.0
    effect_ms: float = 0.0
    composite_ms: float = 0.0
    render_ms: float = 0.0
    total_frame_ms: float = 0.0

    def to_dict(self) -> Dict[str, float]:
        res = {
            "capture_ms": round(self.capture_ms, 2),
            "detection_ms": round(self.detection_ms, 2),
            "tracking_ms": round(self.tracking_ms, 2),
            "geometry_ms": round(self.geometry_ms, 2),
        }
        if self.hand_detection_ms > 0.0:
            res["hand_detection_ms"] = round(self.hand_detection_ms, 2)
        if self.gesture_ms > 0.0:
            res["gesture_ms"] = round(self.gesture_ms, 2)
        if self.portal_geometry_ms > 0.0:
            res["portal_geometry_ms"] = round(self.portal_geometry_ms, 2)
        if self.interaction_ms > 0.0:
            res["interaction_ms"] = round(self.interaction_ms, 2)
        if self.spatial_update_ms > 0.0:
            res["spatial_update_ms"] = round(self.spatial_update_ms, 2)
        res.update({
            "effect_ms": round(self.effect_ms, 2),
            "composite_ms": round(self.composite_ms, 2),
            "render_ms": round(self.render_ms, 2),
            "total_frame_ms": round(self.total_frame_ms, 2),
        })
        return res


@dataclass
class RuntimeState:
    camera_status: CameraStatus = CameraStatus.DISCONNECTED
    vision_status: VisionStatus = VisionStatus.IDLE
    tracking_state: TrackingState = TrackingState.NO_TARGET
    motion_state: MotionState = MotionState.STATIONARY
    measured_fps: float = 0.0
    target_confidence: float = 0.0
    target_detected: bool = False
    active_experiment: str = "Original"
    timings: StageTimings = field(default_factory=StageTimings)
    error_message: Optional[str] = None
    frame_count: int = 0
    interaction_state: Optional[Any] = None
    portal_state: Optional[Any] = None
    # Phase 9 telemetry additions:
    interaction_context: Optional[Any] = None
    interaction_intensity: float = 0.0
    motion_intensity: float = 0.0
    pinch_amount: float = 0.0
    particle_count: int = 0
    trail_length: int = 0
    # Phase 10 Spatial World additions:
    spatial_world: Optional[Any] = None
    spatial_object_count: int = 0
    active_spatial_object_id: Optional[str] = None
    spatial_owner_id: Optional[str] = None
    spatial_operation: Optional[str] = None

