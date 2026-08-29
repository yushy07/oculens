"""
Scene and Target representations for Oculens.
Decouples detector-specific details from downstream geometry, motion, effects, and rendering.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from app.core.state import MotionState, TrackingState, VisionStatus


@dataclass
class TargetState:
    """Normalized state representation of a single detected/tracked target."""
    id: int
    target_type: str
    bounds: Tuple[int, int, int, int]                   # (x, y, w, h) in pixels
    normalized_bounds: Tuple[float, float, float, float] # (nx, ny, nw, nh) in range 0.0 - 1.0
    center: Tuple[int, int]                             # (cx, cy) in pixels
    normalized_center: Tuple[float, float]              # (ncx, ncy) in range 0.0 - 1.0
    size: Tuple[int, int]                               # (w, h) in pixels
    confidence: float                                   # 0.0 - 1.0
    tracking_state: TrackingState
    velocity: Tuple[float, float] = (0.0, 0.0)          # (vx, vy) pixels per second
    speed: float = 0.0                                  # pixels per second
    direction_deg: float = 0.0                          # 0.0 - 360.0 degrees
    rotation_deg: float = 0.0                           # Approximate orientation angle
    time_since_detection: float = 0.0                   # Seconds since last positive detector hit
    face_landmarks: Tuple[Tuple[int, int], ...] = ()
    face_mesh_points: Tuple[Tuple[int, int], ...] = ()
    face_mesh_polygons: Tuple[Tuple[int, int, int], ...] = ()


@dataclass
class SceneState:
    """Structured scene representation consumed by the Effect Engine and UI."""
    frame_id: int
    timestamp: float
    target: Optional[TargetState]
    motion_state: MotionState
    vision_status: VisionStatus
    frame_dimensions: Tuple[int, int]                   # (width, height) in pixels
