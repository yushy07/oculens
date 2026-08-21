"""
Spatial Events System for Phase 10 Spatial Interaction Lab.
Provides one-shot notifications for spatial object lifecycle, interaction changes,
and parameter updates.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple



class SpatialEventType(Enum):
    """Enumeration of one-shot spatial interaction events."""
    OBJECT_HOVERED = "object_hovered"
    OBJECT_ENTERED = "object_entered"
    OBJECT_EXITED = "object_exited"
    OBJECT_GRABBED = "object_grabbed"
    OBJECT_RELEASED = "object_released"
    OBJECT_TRANSFORMED = "object_transformed"
    PINCH_STARTED = "pinch_started"
    PINCH_RELEASED = "pinch_released"
    GESTURE_CHANGED = "gesture_changed"
    VALUE_CHANGED = "value_changed"
    OBJECT_SELECTED = "object_selected"
    OBJECT_CREATED = "object_created"
    OBJECT_DESTROYED = "object_destroyed"


@dataclass
class SpatialEvent:
    """Standardized representation of a spatial event."""
    event_type: SpatialEventType
    target_id: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)
    payload: Dict[str, Any] = field(default_factory=dict)
    pointer_position: Optional[Tuple[float, float]] = None
    timestamp: float = 0.0

    def __init__(
        self,
        event_type: SpatialEventType,
        target_id: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        payload: Optional[Dict[str, Any]] = None,
        pointer_position: Optional[Tuple[float, float]] = None,
        timestamp: float = 0.0,
    ) -> None:
        self.event_type = event_type
        self.target_id = target_id
        d = payload if payload is not None else (data or {})
        self.data = d
        self.payload = d
        self.pointer_position = pointer_position
        self.timestamp = timestamp


class SpatialEventQueue:
    """Lightweight FIFO queue for spatial events within a frame cycle."""

    def __init__(self, max_capacity: int = 128) -> None:
        self.max_capacity = max_capacity
        self._events: List[SpatialEvent] = []

    def __len__(self) -> int:
        return len(self._events)

    def emit(self, event: SpatialEvent) -> None:
        """Appends an event to the queue, discarding oldest if full."""
        if len(self._events) >= self.max_capacity:
            self._events.pop(0)
        self._events.append(event)

    def push(self, event: SpatialEvent) -> None:
        """Alias for emit."""
        self.emit(event)

    def emit_event(
        self,
        event_type: SpatialEventType,
        target_id: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        payload: Optional[Dict[str, Any]] = None,
        pointer_position: Optional[Tuple[float, float]] = None,
        timestamp: float = 0.0,
    ) -> None:
        """Convenience method to construct and append an event."""
        self.emit(
            SpatialEvent(
                event_type=event_type,
                target_id=target_id,
                data=data,
                payload=payload,
                pointer_position=pointer_position,
                timestamp=timestamp,
            )
        )

    def poll(self) -> List[SpatialEvent]:
        """Drains and returns all queued events."""
        events = list(self._events)
        self._events.clear()
        return events

    def drain(self) -> List[SpatialEvent]:
        """Alias for poll."""
        return self.poll()

    def peek(self) -> List[SpatialEvent]:
        """Returns shallow copy of queued events without clearing."""
        return list(self._events)

    def clear(self) -> None:
        """Clears all queued events."""
        self._events.clear()

