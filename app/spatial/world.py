"""
Spatial World subsystem for Phase 10 Spatial Interaction Lab.
Central container managing multi-object co-existence, deterministic z-ordering,
deterministic selection priority, interaction sessions, event dispatch, and preset layouts.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from app.interaction.interaction_geometry import InteractionGeometry
from app.interaction.interaction_state import GestureState
from app.spatial.context import SpatialContext
from app.spatial.control import SpatialControl
from app.spatial.events import SpatialEventQueue, SpatialEventType
from app.spatial.object import SpatialObject, SpatialObjectType
from app.spatial.persistence import (
    get_preset_layout,
    load_layout_from_file,
    save_layout_to_file,
)
from app.spatial.portal import SpatialPortal
from app.spatial.transform import SpatialTransform

logger = logging.getLogger(__name__)


class InteractionOperation(Enum):
    """Active interaction operation types."""
    NONE = "None"
    HOVER = "Hover"
    GRAB = "Grab"
    DRAG = "Drag"
    TRANSLATE = "Translate"
    SCALE = "Scale"
    ROTATE = "Rotate"
    PINCH = "Pinch"


SpatialOperation = InteractionOperation


@dataclass
class InteractionSession:
    """
    Object-aware interaction session tracking owner, operation, geometry, and hands.
    """
    target_object_id: str = ""
    owner_id: str = ""
    operation: InteractionOperation = InteractionOperation.NONE
    hand_ids: List[int] = field(default_factory=list)
    initial_geometry: Optional[InteractionGeometry] = None
    current_geometry: Optional[InteractionGeometry] = None
    initial_pointer: Optional[Tuple[float, float]] = None
    current_pointer: Optional[Tuple[float, float]] = None
    initial_object_transform: Optional[SpatialTransform] = None
    start_time: float = 0.0
    last_time: float = 0.0
    timestamp: float = 0.0
    is_active: bool = True

    def __post_init__(self) -> None:
        if not self.target_object_id and self.owner_id:
            self.target_object_id = self.owner_id
        if not self.owner_id and self.target_object_id:
            self.owner_id = self.target_object_id
        if self.start_time == 0.0 and self.timestamp != 0.0:
            self.start_time = self.timestamp
            self.last_time = self.timestamp

    def update(self, timestamp: float) -> None:
        self.last_time = timestamp
        self.timestamp = timestamp

    def duration(self, timestamp: Optional[float] = None) -> float:
        t = timestamp if timestamp is not None else self.last_time
        return max(0.0, t - self.start_time)

    def end(self) -> None:
        self.is_active = False



class SpatialWorld:
    """
    Core Spatial Interaction Laboratory World.
    Owns spatial objects, enforces resource limits, routes hand interactions,
    and manages deterministic object priority.
    """

    MAX_ACTIVE_OBJECTS = 10
    MAX_ACTIVE_PORTALS = 4

    def __init__(self, populate_default: bool = False) -> None:
        self._objects: Dict[str, SpatialObject] = {}
        self._active_object_id: Optional[str] = None
        self._session: Optional[InteractionSession] = None
        self._event_queue = SpatialEventQueue()
        self._last_parameter_updates: Dict[str, Any] = {}

        if populate_default:
            self.load_preset("DEFAULT")


    @property
    def objects(self) -> Dict[str, SpatialObject]:
        return self._objects

    @property
    def active_object_id(self) -> Optional[str]:
        return self._active_object_id

    @property
    def active_object(self) -> Optional[SpatialObject]:
        if self._active_object_id and self._active_object_id in self._objects:
            return self._objects[self._active_object_id]
        return None

    @property
    def current_session(self) -> Optional[InteractionSession]:
        return self._session

    @property
    def event_queue(self) -> SpatialEventQueue:
        return self._event_queue

    @property
    def last_parameter_updates(self) -> Dict[str, Any]:
        return dict(self._last_parameter_updates)

    def add_object(self, obj: SpatialObject) -> bool:
        """
        Adds a spatial object to the world if within resource limits.
        Returns True if added successfully.
        """
        if len(self._objects) >= self.MAX_ACTIVE_OBJECTS:
            logger.warning(f"Cannot add object '{obj.id}': Maximum object limit ({self.MAX_ACTIVE_OBJECTS}) reached.")
            return False

        if obj.object_type == SpatialObjectType.PORTAL.value:
            portal_count = sum(1 for o in self._objects.values() if o.object_type == SpatialObjectType.PORTAL.value)
            if portal_count >= self.MAX_ACTIVE_PORTALS:
                logger.warning(f"Cannot add portal '{obj.id}': Maximum portal limit ({self.MAX_ACTIVE_PORTALS}) reached.")
                return False

        self._objects[obj.id] = obj
        obj.initialize()

        if self._active_object_id is None:
            self._active_object_id = obj.id
            obj.selected = True

        self._event_queue.emit_event(
            event_type=SpatialEventType.OBJECT_CREATED,
            target_id=obj.id,
            data={"object_type": obj.object_type, "name": obj.name},
        )
        return True

    def remove_object(self, object_id: str) -> Optional[SpatialObject]:
        """Removes a spatial object from the world."""
        if object_id not in self._objects:
            return None

        obj = self._objects.pop(object_id)
        obj.destroy()

        if self._active_object_id == object_id:
            self._active_object_id = next(iter(self._objects.keys())) if self._objects else None
            if self._active_object_id:
                self._objects[self._active_object_id].selected = True

        if self._session and self._session.owner_id == object_id:
            self._session = None

        self._event_queue.emit_event(
            event_type=SpatialEventType.OBJECT_DESTROYED,
            target_id=object_id,
        )
        return obj

    def get_object(self, object_id: str) -> Optional[SpatialObject]:
        """Retrieves a spatial object by ID."""
        return self._objects.get(object_id)

    def set_active_object(self, object_id: Optional[str]) -> bool:
        """Explicitly selects an active spatial object."""
        if object_id is not None and object_id not in self._objects:
            return False

        for oid, obj in self._objects.items():
            obj.selected = (oid == object_id)

        self._active_object_id = object_id
        if object_id is not None:
            self._event_queue.emit_event(
                event_type=SpatialEventType.OBJECT_SELECTED,
                target_id=object_id,
            )
        return True

    def get_objects_by_type(self, obj_type: str) -> List[SpatialObject]:
        """Returns all spatial objects matching the given object type."""
        t = obj_type.upper()
        return [o for o in self._objects.values() if o.object_type.upper() == t]

    def get_sorted_objects(self) -> List[SpatialObject]:
        """
        Returns all spatial objects sorted deterministically by layer and z_index.
        """
        return sorted(
            self._objects.values(),
            key=lambda o: (int(o.layer), o.z_index, o.id),
        )

    def hit_test(
        self,
        point: Tuple[float, float],
        tolerance: float = 0.02,
    ) -> Optional[SpatialObject]:
        """
        Tests a point against all objects and returns the highest-priority hit object.
        Priority:
        1. Currently locked session owner (if any)
        2. Objects under point ordered by layer & z-index (highest first, active object as tie-breaker)
        """
        # 1. Active locked session owner
        if self._session and self._session.is_active:
            owner = self.get_object(self._session.owner_id)
            if owner is not None:
                return owner

        # 2. Check all objects in reverse z-order with selection tie-breaker
        sorted_objs = sorted(
            self._objects.values(),
            key=lambda o: (int(o.layer), o.z_index, 1 if o.selected else 0),
            reverse=True,
        )
        for obj in sorted_objs:
            if obj.contains_point(point, tolerance=tolerance):
                return obj

        return None


    def select_object(self, object_id: Optional[str]) -> bool:
        """Alias for set_active_object."""
        return self.set_active_object(object_id)

    def start_session(
        self,
        target_or_owner_id: Optional[str] = None,
        owner_or_op: Any = None,
        operation: Optional[InteractionOperation] = None,
        target_id: Optional[str] = None,
        owner_id: Optional[str] = None,
        now: float = 0.0,
        hand_ids: Optional[List[int]] = None,
        initial_pointer: Optional[Tuple[float, float]] = None,
        initial_geometry: Optional[InteractionGeometry] = None,
        timestamp: float = 0.0,
    ) -> bool:
        """
        Starts an exclusive object-aware interaction session.
        Supports both positional and keyword argument variations.
        """
        # Resolve target_id and owner_id
        if target_id is not None:
            t_id = target_id
            o_id = owner_id or target_id
            op = operation or (owner_or_op if isinstance(owner_or_op, InteractionOperation) else InteractionOperation.GRAB)
        elif owner_id is not None:
            t_id = owner_id
            o_id = owner_id
            op = operation or (owner_or_op if isinstance(owner_or_op, InteractionOperation) else InteractionOperation.GRAB)
        elif target_or_owner_id is not None:
            if isinstance(owner_or_op, (InteractionOperation, str)) and operation is None:
                t_id = target_or_owner_id
                o_id = target_or_owner_id
                op = owner_or_op if isinstance(owner_or_op, InteractionOperation) else InteractionOperation(owner_or_op)
            else:
                t_id = target_or_owner_id
                o_id = str(owner_or_op) if owner_or_op is not None else target_or_owner_id
                op = operation if operation is not None else InteractionOperation.GRAB
        else:
            return False

        t = now if now != 0.0 else timestamp
        obj = self.get_object(t_id)
        if obj is None or not obj.interaction_enabled:
            return False

        self.set_active_object(t_id)
        obj.grabbed = True

        self._session = InteractionSession(
            target_object_id=t_id,
            owner_id=o_id,
            operation=op,
            hand_ids=hand_ids or [],
            initial_geometry=initial_geometry,
            current_geometry=initial_geometry,
            initial_pointer=initial_pointer,
            current_pointer=initial_pointer,
            initial_object_transform=SpatialTransform(
                position=obj.position,
                size=obj.size,
                scale=obj.scale,
                rotation_deg=obj.rotation_deg,
            ),
            start_time=t,
            last_time=t,
            timestamp=t,
            is_active=True,
        )

        self._event_queue.emit_event(
            event_type=SpatialEventType.OBJECT_GRABBED,
            target_id=t_id,
            data={"operation": op.value, "owner_id": o_id},
            timestamp=t,
        )
        return True


    def release_session(self, timestamp: float = 0.0, now: float = 0.0) -> None:
        """Releases the active interaction session."""
        t = now if now != 0.0 else timestamp
        if self._session is not None:
            target_id = self._session.target_object_id or self._session.owner_id
            owner = self.get_object(target_id)
            if owner is not None:
                owner.grabbed = False
                if isinstance(owner, SpatialControl):
                    owner.release_drag()

            self._event_queue.emit_event(
                event_type=SpatialEventType.OBJECT_RELEASED,
                target_id=target_id,
                timestamp=t,
            )
            self._session.end()
            self._session = None

    def end_session(self, now: float = 0.0, timestamp: float = 0.0) -> None:
        """Alias for release_session."""
        self.release_session(timestamp=timestamp, now=now)


    def update(self, context: SpatialContext) -> None:
        """
        Advances the spatial world simulation for the current frame:
        - Resolves hit testing and hover states.
        - Manages object selection and interaction sessions.
        - Routes two-hand transforms to active portals.
        - Updates spatial controls and parameter updates.
        """
        now = context.timestamp
        self._last_parameter_updates.clear()
        ptr = context.pointer_position
        two_hand = getattr(context.interaction_state, "two_hand_state", None) if context.interaction_state else None
        is_pinched = context.gesture_state in (GestureState.PINCHED, GestureState.PINCH_CANDIDATE)

        # 1. Update Hover States
        hover_hit = self.hit_test(ptr, tolerance=0.03) if ptr is not None else None
        for obj in self._objects.values():
            was_hovered = obj.hovered
            obj.hovered = (hover_hit is not None and obj.id == hover_hit.id)
            if not was_hovered and obj.hovered:
                self._event_queue.emit_event(
                    event_type=SpatialEventType.OBJECT_ENTERED,
                    target_id=obj.id,
                    timestamp=now,
                )
            elif was_hovered and not obj.hovered:
                self._event_queue.emit_event(
                    event_type=SpatialEventType.OBJECT_EXITED,
                    target_id=obj.id,
                    timestamp=now,
                )

        # 2. Handle Spatial Controls (Sliders) Interaction
        if self._session and self._session.is_active:
            # Active session update
            owner = self.get_object(self._session.owner_id)
            if owner is not None:
                if isinstance(owner, SpatialControl) and ptr is not None:
                    if is_pinched:
                        new_val = owner.update_drag(ptr[0])
                        self._last_parameter_updates[owner.parameter_name] = new_val
                        self._event_queue.emit_event(
                            event_type=SpatialEventType.VALUE_CHANGED,
                            target_id=owner.id,
                            data={"parameter": owner.parameter_name, "value": new_val},
                            timestamp=now,
                        )
                    else:
                        self.release_session(timestamp=now)
                elif isinstance(owner, SpatialPortal):
                    # Portal session update handled via geometry
                    if not is_pinched and (two_hand is None or not two_hand.both_visible):
                        self.release_session(timestamp=now)
        else:
            # Check for new interaction start (e.g. pinch on hovered control or portal)
            if is_pinched and hover_hit is not None:
                if isinstance(hover_hit, SpatialControl) and ptr is not None:
                    hover_hit.start_drag(ptr[0])
                    self.start_session(
                        owner_id=hover_hit.id,
                        operation=InteractionOperation.GRAB,
                        initial_pointer=ptr,
                        timestamp=now,
                    )
                elif isinstance(hover_hit, SpatialPortal):
                    self.set_active_object(hover_hit.id)

        # 3. Route Two-Hand Transforms to Active Portal
        active_p = self.active_object
        if active_p is not None and isinstance(active_p, SpatialPortal):
            geom = context.interaction_state.geometry if context.interaction_state else None
            active_p.update_from_geometry(geom, timestamp=now)

        # 4. Update all objects
        for obj in self._objects.values():
            obj.update(context)

    def load_preset(self, preset_name: str) -> None:
        """Loads a laboratory preset layout."""
        self.clear()
        objs = get_preset_layout(preset_name)
        for obj in objs:
            self.add_object(obj)

    def reset(self) -> None:
        """Resets the world: releases sessions, clears objects, active state, and events."""
        self.clear()


    def clear(self) -> None:
        """Clears all objects and active sessions."""
        self.release_session()
        for obj in list(self._objects.values()):
            obj.destroy()
        self._objects.clear()
        self._active_object_id = None
        self._last_parameter_updates.clear()
        self._event_queue.clear()

    def save_to_file(self, filepath: str) -> bool:
        """Saves current world layout to local JSON file."""
        return save_layout_to_file(list(self._objects.values()), filepath)

    def load_from_file(self, filepath: str) -> bool:
        """Loads world layout from local JSON file."""
        objs = load_layout_from_file(filepath)
        if not objs:
            return False
        self.clear()
        for obj in objs:
            self.add_object(obj)
        return True
