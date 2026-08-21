"""
Spatial Context for Phase 10 Spatial Interaction Lab.
Provides unified, decoupled frame context to spatial objects and behaviors.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple


@dataclass
class SpatialContext:
    """
    Standardized context payload supplied to spatial objects during each update cycle.
    Decouples spatial behaviors from raw camera capture and detector implementations.
    """
    scene_state: Optional[Any] = None
    hand_observations: List[Any] = field(default_factory=list)
    gesture_state: Any = None
    gesture_data: Optional[Any] = None
    interaction_state: Optional[Any] = None
    interaction_context: Optional[Any] = None
    pointer_position: Optional[Tuple[float, float]] = None
    timestamp: float = 0.0
    delta_time: float = 0.016
    frame_dimensions: Tuple[int, int] = (640, 480)
    world_state: Optional[Any] = None
