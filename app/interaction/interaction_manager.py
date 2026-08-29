"""
Interaction Manager and State Machine for Phase 6 & Phase 7 (Gesture Selection & Spatial Parameter Controls).
Coordinates:
- Interaction ownership arbitration (NONE, MENU, PARAMETER, PORTAL)
- In-camera Virtual Menu (Effect Selection)
- In-camera Spatial Parameter Panel (Sliders, Hover, Grab, Drag, Release)
- Hand presence, pointer tracking, temporal hysteresis, and fail-safe hand loss handling.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple, Union

from app.effects.base import EffectParameter
from app.interaction.gestures import GestureData
from app.interaction.interaction_state import (
    GestureState,
    InteractionOwner,
)
from app.interaction.landmarks import HandObservation
from app.interaction.spatial_controls import SpatialPanel
from app.interaction.two_hand_spatial import (
    TwoHandSpatialController,
    TwoHandState,
    TwoHandStatus,
)
from app.interaction.virtual_menu import MenuState, VirtualMenu


class InteractionStage(Enum):
    """Semantic states of the gesture interaction safety state machine."""
    IDLE = "IDLE"
    HAND_DETECTED = "HAND_DETECTED"
    READY = "READY"
    PINCH_CANDIDATE = "PINCH_CANDIDATE"
    PINCHED = "PINCHED"
    SELECTED = "SELECTED"
    GRABBING = "GRABBING"
    RELEASED = "RELEASED"
    COOLDOWN = "COOLDOWN"


@dataclass
class InteractionEvent:
    """Event emitted when a gesture interaction occurs."""
    event_type: str  # "MENU_OPENED", "MENU_DISMISSED", "HOVER_CHANGED", "EFFECT_SELECTED", "PARAMETER_HOVER_CHANGED", "PARAMETER_GRABBED", "PARAMETER_CHANGED", "PARAMETER_RELEASED"
    effect_id: Optional[str] = None
    item_id: Optional[str] = None
    param_name: Optional[str] = None
    param_value: Optional[Union[float, int]] = None
    pointer: Optional[Tuple[float, float]] = None
    timestamp: float = 0.0


class InteractionManager:
    """
    Coordinates hand tracking observations, gesture recognition, virtual menu lifecycle,
    spatial parameter controls, two-hand spatial transforms, ownership arbitration,
    and parameter dispatching.
    """

    def __init__(
        self,
        cooldown_sec: float = 0.30,
        hand_loss_dismiss_timeout: float = 0.8,
        showcase_mode: bool = False,
    ) -> None:
        self.cooldown_sec = cooldown_sec
        self.hand_loss_dismiss_timeout = hand_loss_dismiss_timeout
        self.showcase_mode = showcase_mode

        self.virtual_menu = VirtualMenu()
        self.spatial_panel = SpatialPanel()
        self.two_hand_controller = TwoHandSpatialController()

        self._owner: InteractionOwner = InteractionOwner.NONE
        self._interaction_stage: InteractionStage = InteractionStage.IDLE
        self._last_stage: InteractionStage = InteractionStage.IDLE
        self._pointer_position: Optional[Tuple[float, float]] = None
        self._last_action_time: float = -1.0
        self._hand_lost_time: float = -1.0
        self._must_release_before_action: bool = False
        self._selected_effect_id: Optional[str] = None
        self._last_param_updates: Dict[str, Any] = {}
        self._last_two_hand_status: TwoHandStatus = TwoHandStatus.NO_HANDS
        self._last_two_hand_state: Optional[TwoHandState] = None

    @property
    def stage(self) -> InteractionStage:
        return self._interaction_stage

    @property
    def owner(self) -> InteractionOwner:
        return self._owner

    @property
    def pointer_position(self) -> Optional[Tuple[float, float]]:
        return self._pointer_position

    @property
    def menu_state(self) -> MenuState:
        return self.virtual_menu.state

    @property
    def two_hand_state(self) -> Optional[TwoHandState]:
        return self._last_two_hand_state

    @property
    def last_parameter_updates(self) -> Dict[str, Any]:
        return self._last_param_updates

    def sync_parameters(
        self,
        effect_name: str,
        parameters: List[EffectParameter],
        current_values: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Synchronizes active effect parameters with the spatial control panel."""
        self.spatial_panel.set_parameters(effect_name, parameters, current_values)

    def update_external_parameter(self, param_name: str, value: Any) -> None:
        """Updates a spatial parameter value from desktop UI interaction."""
        self.spatial_panel.update_external_value(param_name, value)

    def reset(self) -> None:
        """Resets the interaction manager, menu, spatial panel, and two-hand controller to initial clean state."""
        self.virtual_menu.reset()
        self.spatial_panel.reset()
        self.two_hand_controller.reset()
        self._owner = InteractionOwner.NONE
        self._interaction_stage = InteractionStage.IDLE
        self._last_stage = InteractionStage.IDLE
        self._pointer_position = None
        self._last_action_time = -1.0
        self._hand_lost_time = -1.0
        self._must_release_before_action = False
        self._selected_effect_id = None
        self._last_param_updates.clear()
        self._last_two_hand_status = TwoHandStatus.NO_HANDS
        self._last_two_hand_state = None

    def update(
        self,
        hands: List[HandObservation],
        gesture_data: GestureData,
        timestamp: float = 0.0,
        portal_active: bool = False,
        portal_center: Tuple[float, float] = (0.5, 0.5),
        portal_scale: float = 1.0,
        portal_rotation: float = 0.0,
        portal_width: float = 0.35,
        portal_height: float = 0.21,
    ) -> Tuple[Optional[str], List[InteractionEvent]]:
        """
        Processes one interaction frame with ownership arbitration.
        Priority Hierarchy:
        1. ACTIVE PARAMETER GRAB (PARAMETER)
        2. ACTIVE MENU INTERACTION (MENU)
        3. ACTIVE TWO-HAND TRANSFORM (TWO_HAND_TRANSFORM)
        4. PORTAL INTERACTION (PORTAL)
        5. GENERAL POINTER (NONE)
        """
        events: List[InteractionEvent] = []
        selected_effect: Optional[str] = None
        self._last_param_updates.clear()

        # Update two-hand spatial controller
        two_hand_state = self.two_hand_controller.update(
            hands=hands,
            timestamp=timestamp,
            auto_start_transform=True,
            current_portal_center=portal_center,
            current_portal_scale=portal_scale,
            current_portal_rotation=portal_rotation,
            current_portal_width=portal_width,
            current_portal_height=portal_height,
        )
        self._last_two_hand_state = two_hand_state

        # Emit two-hand readiness and transform lifecycle events
        if two_hand_state.status != self._last_two_hand_status:
            if two_hand_state.status == TwoHandStatus.TWO_HAND_READY:
                events.append(InteractionEvent(event_type="TWO_HAND_READY", timestamp=timestamp))
            elif two_hand_state.status == TwoHandStatus.TWO_HAND_TRANSFORM:
                events.append(InteractionEvent(event_type="TWO_HAND_TRANSFORM_STARTED", timestamp=timestamp))
            elif two_hand_state.status == TwoHandStatus.TWO_HAND_RELEASE:
                events.append(InteractionEvent(event_type="TWO_HAND_TRANSFORM_RELEASED", timestamp=timestamp))
            elif two_hand_state.status in (TwoHandStatus.NO_HANDS, TwoHandStatus.ONE_HAND) and self._last_two_hand_status == TwoHandStatus.TWO_HAND_TRANSFORM:
                events.append(InteractionEvent(event_type="TWO_HAND_LOST", timestamp=timestamp))

        self._last_two_hand_status = two_hand_state.status

        if self.showcase_mode:
            if hands and len(hands[0].landmarks.points) > 8:
                tip = hands[0].landmarks.points[8]
                self._pointer_position = (tip.x, tip.y)
                self._interaction_stage = InteractionStage.READY
            else:
                self._pointer_position = None
                self._interaction_stage = InteractionStage.IDLE
            self._owner = InteractionOwner.PORTAL if len(hands) >= 2 else InteractionOwner.NONE
            return None, events

        # 1. Check hand presence
        if not hands:
            if self._hand_lost_time < 0.0:
                self._hand_lost_time = timestamp

            if self._interaction_stage == InteractionStage.PINCH_CANDIDATE:
                self._interaction_stage = InteractionStage.IDLE

            # Handle hand loss safety for spatial parameter dragging
            if self.spatial_panel.is_grabbing:
                self.spatial_panel.cancel_grab(timestamp)
                events.append(
                    InteractionEvent(
                        event_type="PARAMETER_RELEASED",
                        timestamp=timestamp,
                    )
                )

            # Handle hand loss safety for virtual menu
            if self.virtual_menu.is_active:
                if (timestamp - self._hand_lost_time) >= self.hand_loss_dismiss_timeout:
                    self.virtual_menu.dismiss(timestamp)
                    events.append(InteractionEvent(event_type="MENU_DISMISSED", timestamp=timestamp))

            self._owner = InteractionOwner.NONE
            self._interaction_stage = InteractionStage.IDLE
            self._pointer_position = None
            self._must_release_before_action = False

            self.virtual_menu.update(timestamp)
            self.spatial_panel.update(timestamp)
            return None, events

        # Hands are present
        self._hand_lost_time = -1.0

        # Activate spatial panel when hands are available
        if not self.spatial_panel.is_active:
            self.spatial_panel.activate(timestamp=timestamp)

        # 2. Extract active pointer position (Index Fingertip of active hand)
        active_hand = None
        if gesture_data.active_hand_id is not None:
            for h in hands:
                if h.id == gesture_data.active_hand_id:
                    active_hand = h
                    break
        if active_hand is None:
            active_hand = hands[0]

        pts = active_hand.landmarks.points
        if len(pts) > 8:
            idx_tip = pts[8]
            self._pointer_position = (idx_tip.x, idx_tip.y)
        else:
            self._pointer_position = None

        # 3. Ownership Arbitration with Phase 8 Priority Hierarchy
        if self.spatial_panel.is_grabbing:
            self._owner = InteractionOwner.PARAMETER
        elif self.virtual_menu.is_active:
            self._owner = InteractionOwner.MENU
        elif two_hand_state.status == TwoHandStatus.TWO_HAND_TRANSFORM or (len(hands) >= 2 and self.two_hand_controller.is_transforming):
            self._owner = InteractionOwner.TWO_HAND_TRANSFORM
        elif len(hands) >= 2 and portal_active:
            self._owner = InteractionOwner.PORTAL
        else:
            self._owner = InteractionOwner.NONE

        in_cooldown = (timestamp - self._last_action_time) < self.cooldown_sec
        active_gesture = gesture_data.active_gesture

        # 4. Process interactions according to owner
        if self._owner == InteractionOwner.PARAMETER:
            # Active parameter grab owns the hand exclusively!
            if active_gesture == GestureState.RELEASED or active_gesture in (GestureState.OPEN_HAND, GestureState.NONE):
                # Release parameter grab
                rel_param = self.spatial_panel.release_grab(timestamp)
                self._owner = InteractionOwner.NONE
                self._interaction_stage = InteractionStage.RELEASED
                self._must_release_before_action = False
                self._last_action_time = timestamp
                events.append(
                    InteractionEvent(
                        event_type="PARAMETER_RELEASED",
                        param_name=rel_param,
                        pointer=self._pointer_position,
                        timestamp=timestamp,
                    )
                )
            else:
                # Dragging parameter
                self._interaction_stage = InteractionStage.GRABBING
                if self._pointer_position is not None:
                    drag_res = self.spatial_panel.update_drag(self._pointer_position, timestamp)
                    if drag_res is not None:
                        p_name, p_val = drag_res
                        self._last_param_updates[p_name] = p_val
                        events.append(
                            InteractionEvent(
                                event_type="PARAMETER_CHANGED",
                                param_name=p_name,
                                param_value=p_val,
                                pointer=self._pointer_position,
                                timestamp=timestamp,
                            )
                        )

        elif self._owner == InteractionOwner.MENU:
            # Menu is active: update menu hover and selection
            prev_hover = self.virtual_menu.hovered_item_id
            curr_hover = self.virtual_menu.update_pointer(self._pointer_position, timestamp)
            if curr_hover != prev_hover:
                events.append(
                    InteractionEvent(
                        event_type="HOVER_CHANGED",
                        item_id=curr_hover,
                        pointer=self._pointer_position,
                        timestamp=timestamp,
                    )
                )

            if active_gesture == GestureState.RELEASED:
                self._interaction_stage = InteractionStage.RELEASED
                self._must_release_before_action = False
            elif active_gesture == GestureState.PINCH_CANDIDATE:
                self._interaction_stage = InteractionStage.PINCH_CANDIDATE
            elif active_gesture == GestureState.PINCHED:
                if not self._must_release_before_action and not in_cooldown:
                    if self.virtual_menu.is_interactive and self.virtual_menu.hovered_item_id is not None:
                        sel_eff = self.virtual_menu.request_selection(timestamp)
                        if sel_eff is not None:
                            self._interaction_stage = InteractionStage.SELECTED
                            self._selected_effect_id = sel_eff
                            selected_effect = sel_eff
                            self._must_release_before_action = True
                            self._last_action_time = timestamp
                            events.append(
                                InteractionEvent(
                                    event_type="EFFECT_SELECTED",
                                    effect_id=sel_eff,
                                    item_id=self.virtual_menu.selected_item_id,
                                    pointer=self._pointer_position,
                                    timestamp=timestamp,
                                )
                            )
                    else:
                        self._interaction_stage = InteractionStage.PINCHED
                else:
                    self._interaction_stage = InteractionStage.COOLDOWN if in_cooldown else InteractionStage.PINCHED
            else:
                if self._interaction_stage == InteractionStage.RELEASED:
                    self._must_release_before_action = False
                self._interaction_stage = InteractionStage.COOLDOWN if in_cooldown else InteractionStage.READY

        elif self._owner == InteractionOwner.TWO_HAND_TRANSFORM:
            # Two hands own the interaction exclusively for portal manipulation
            self._interaction_stage = InteractionStage.READY
            if two_hand_state.transform is not None and two_hand_state.transform.is_active:
                events.append(
                    InteractionEvent(
                        event_type="TWO_HAND_TRANSFORM_UPDATED",
                        pointer=self._pointer_position,
                        timestamp=timestamp,
                    )
                )

        else:
            # Owner is NONE or PORTAL:
            # Hit-test spatial sliders with pointer
            prev_param_hover = self.spatial_panel.hovered_param_name
            curr_param_hover = self.spatial_panel.update_pointer(self._pointer_position, timestamp)
            if curr_param_hover != prev_param_hover:
                events.append(
                    InteractionEvent(
                        event_type="PARAMETER_HOVER_CHANGED",
                        param_name=curr_param_hover,
                        pointer=self._pointer_position,
                        timestamp=timestamp,
                    )
                )

            if active_gesture == GestureState.RELEASED:
                self._interaction_stage = InteractionStage.RELEASED
                self._must_release_before_action = False
            elif active_gesture == GestureState.PINCH_CANDIDATE:
                self._interaction_stage = InteractionStage.PINCH_CANDIDATE
            elif active_gesture == GestureState.PINCHED:
                if not self._must_release_before_action and not in_cooldown:
                    # Pinch action branch:
                    # If hovering over a parameter slider handle -> Grab Parameter!
                    if self.spatial_panel.hovered_param_name is not None and self._pointer_position is not None:
                        grabbed = self.spatial_panel.start_grab(self._pointer_position, timestamp)
                        if grabbed is not None:
                            self._owner = InteractionOwner.PARAMETER
                            self._interaction_stage = InteractionStage.GRABBING
                            self._must_release_before_action = False
                            self._last_action_time = timestamp
                            events.append(
                                InteractionEvent(
                                    event_type="PARAMETER_GRABBED",
                                    param_name=grabbed,
                                    pointer=self._pointer_position,
                                    timestamp=timestamp,
                                )
                            )
                    else:
                        # Not hovering over a slider -> Open Virtual Menu!
                        anchor = self._pointer_position if self._pointer_position is not None else (0.5, 0.5)
                        self.virtual_menu.activate(anchor, timestamp)
                        self._owner = InteractionOwner.MENU
                        self._interaction_stage = InteractionStage.PINCHED
                        self._must_release_before_action = True
                        self._last_action_time = timestamp
                        events.append(
                            InteractionEvent(
                                event_type="MENU_OPENED",
                                pointer=self._pointer_position,
                                timestamp=timestamp,
                            )
                        )
                else:
                    self._interaction_stage = InteractionStage.COOLDOWN if in_cooldown else InteractionStage.PINCHED
            else:
                if self._interaction_stage == InteractionStage.RELEASED:
                    self._must_release_before_action = False
                self._interaction_stage = InteractionStage.COOLDOWN if in_cooldown else InteractionStage.READY

        self.virtual_menu.update(timestamp)
        self.spatial_panel.update(timestamp)

        return selected_effect, events

