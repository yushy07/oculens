"""
Interaction state models, presence enums, gesture states, ownership, and contexts for Oculens.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple, TYPE_CHECKING

from app.interaction.landmarks import HandObservation, HandState
from app.interaction.interaction_geometry import InteractionGeometry
from app.interaction.virtual_menu import MenuState, VirtualMenuData
from app.interaction.two_hand_spatial import TwoHandState

if TYPE_CHECKING:
    from app.interaction.gestures import GestureData
    from app.interaction.spatial_controls import SpatialControlData
    from app.interaction.portal_state import PortalState


class HandPresence(Enum):
    """Enumeration of active hand availability."""
    NO_HAND = "No Hand"
    ONE_HAND = "One Hand"
    TWO_HANDS = "Two Hands"


class GestureState(Enum):
    """Vocabulary of semantic hand gestures."""
    NONE = "None"
    OPEN_HAND = "Open Hand"
    PINCH_CANDIDATE = "Pinch Candidate"
    PINCHED = "Pinched"
    RELEASED = "Released"
    TWO_HAND_PRESENT = "Two Hand Present"
    TWO_HAND_INTERACTION = "Two Hand Interaction"


class InteractionOwner(Enum):
    """Subsystem holding exclusive ownership of active hand interaction."""
    NONE = "None"
    MENU = "Menu"
    PARAMETER = "Parameter"
    PORTAL = "Portal"
    TWO_HAND_TRANSFORM = "Two Hand Transform"


class ParameterInteractionState(Enum):
    """Lifecycle states of spatial parameter interaction."""
    NORMAL = "Normal"
    HOVER = "Hover"
    PINCH_CANDIDATE = "Pinch Candidate"
    GRABBED = "Grabbed"
    DRAGGING = "Dragging"
    RELEASED = "Released"


@dataclass
class InteractionState:
    """Standardized runtime state of the interaction subsystem."""
    hand_presence: HandPresence = HandPresence.NO_HAND
    gesture: GestureState = GestureState.NONE
    hands: List[HandObservation] = field(default_factory=list)
    hand_states: List[HandState] = field(default_factory=list)
    active_hand_id: Optional[int] = None
    confidence: float = 0.0
    gesture_data: Optional[GestureData] = None
    geometry: Optional[InteractionGeometry] = None
    # Phase 6 additions:
    menu_state: MenuState = MenuState.HIDDEN
    pointer_position: Optional[Tuple[float, float]] = None
    hovered_item: Optional[str] = None
    selected_item: Optional[str] = None
    menu_data: Optional[VirtualMenuData] = None
    # Phase 7 additions:
    owner: InteractionOwner = InteractionOwner.NONE
    spatial_controls: Optional[SpatialControlData] = None
    active_parameter_id: Optional[str] = None
    active_parameter_value: Optional[float] = None
    parameter_state: Optional[ParameterInteractionState] = None
    # Phase 8 additions:
    two_hand_state: Optional[TwoHandState] = None
    timestamp: float = 0.0

    @classmethod
    def from_observations(
        cls,
        hands: List[HandObservation],
        gesture: GestureState = GestureState.NONE,
        active_hand_id: Optional[int] = None,
        gesture_data: Optional[GestureData] = None,
        geometry: Optional[InteractionGeometry] = None,
        menu_state: MenuState = MenuState.HIDDEN,
        pointer_position: Optional[Tuple[float, float]] = None,
        hovered_item: Optional[str] = None,
        selected_item: Optional[str] = None,
        menu_data: Optional[VirtualMenuData] = None,
        owner: InteractionOwner = InteractionOwner.NONE,
        spatial_controls: Optional[SpatialControlData] = None,
        active_parameter_id: Optional[str] = None,
        active_parameter_value: Optional[float] = None,
        parameter_state: Optional[ParameterInteractionState] = None,
        two_hand_state: Optional[TwoHandState] = None,
        timestamp: float = 0.0,
    ) -> InteractionState:
        """Helper to construct InteractionState from observations, menu, spatial parameters, and two-hand telemetry."""
        count = len(hands)
        if count == 0:
            presence = HandPresence.NO_HAND
            conf = 0.0
        elif count == 1:
            presence = HandPresence.ONE_HAND
            conf = hands[0].confidence
        else:
            presence = HandPresence.TWO_HANDS
            conf = sum(h.confidence for h in hands[:2]) / 2.0

        states = [HandState.from_observation(h) for h in hands]

        return cls(
            hand_presence=presence,
            gesture=gesture,
            hands=hands,
            hand_states=states,
            active_hand_id=active_hand_id,
            confidence=conf,
            gesture_data=gesture_data,
            geometry=geometry,
            menu_state=menu_state,
            pointer_position=pointer_position,
            hovered_item=hovered_item,
            selected_item=selected_item,
            menu_data=menu_data,
            owner=owner,
            spatial_controls=spatial_controls,
            active_parameter_id=active_parameter_id,
            active_parameter_value=active_parameter_value,
            parameter_state=parameter_state,
            two_hand_state=two_hand_state,
            timestamp=timestamp,
        )


@dataclass
class InteractionContext:
    """
    Standardized context passed to spatial, geometry, and effect systems (Phase 9 standard).
    Enables effects to consume rich vision-driven signals without touching raw detector internals.
    """
    hand_count: int = 0
    left_hand: Optional[HandObservation] = None
    right_hand: Optional[HandObservation] = None
    gesture_state: GestureState = GestureState.NONE
    two_hand_state: Optional[TwoHandState] = None
    portal: Optional[Any] = None  # PortalState
    interaction_owner: InteractionOwner = InteractionOwner.NONE
    interaction_intensity: float = 0.0
    motion_intensity: float = 0.0
    pinch_amount: float = 0.0
    pointer_position: Optional[Tuple[float, float]] = None

    # Backward compatibility attributes
    state: Optional[InteractionState] = None
    geometry: Optional[InteractionGeometry] = None
    primary_hand: Optional[HandState] = None
    secondary_hand: Optional[HandState] = None
    gesture: GestureState = GestureState.NONE
    menu_state: MenuState = MenuState.HIDDEN
    hovered_item: Optional[str] = None
    selected_item: Optional[str] = None
    owner: InteractionOwner = InteractionOwner.NONE
    spatial_controls: Optional[SpatialControlData] = None
    parameter_id: Optional[str] = None
    parameter_value: Optional[float] = None
    parameter_state: Optional[str] = None
    timestamp: float = 0.0
