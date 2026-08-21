"""
Oculens Interaction Subsystem — Hand Vision, Gestures, Geometry, and Spatial Interaction.
"""

from app.interaction.landmarks import (
    Landmark,
    HandLandmarks,
    HandObservation,
    HandState,
    calculate_palm_center,
)
from app.interaction.hand_detector import (
    BaseHandDetector,
    NullHandDetector,
    MediaPipeHandDetector,
)
from app.interaction.interaction_state import (
    HandPresence,
    GestureState,
    InteractionOwner,
    InteractionState,
    InteractionContext,
)
from app.interaction.gestures import (
    GestureRecognizer,
    GestureData,
    GestureEvent,
)
from app.interaction.interaction_geometry import (
    VirtualQuad,
    InteractionGeometry,
    GeometrySolver,
    distance_between_points,
    midpoint,
    angle_between_points,
    quad_center,
    quad_width,
    quad_height,
    quad_rotation,
    create_virtual_quad,
)
from app.interaction.portal_state import (
    PortalState,
    PortalLifecycleManager,
)
from app.interaction.virtual_menu import (
    MenuState,
    MenuItem,
    VirtualMenuData,
    VirtualMenu,
)
from app.interaction.parameter_mapper import (
    ParameterMapper,
)
from app.interaction.spatial_controls import (
    ParameterInteractionState,
    SpatialSlider,
    SpatialControlData,
    SpatialPanel,
)
from app.interaction.two_hand_spatial import (
    TwoHandStatus,
    TwoHandInteractionBaseline,
    TwoHandTransform,
    TwoHandState,
    TwoHandParameterMapper,
    TwoHandSpatialController,
    normalize_angle_deg,
    normalize_angle_diff,
)
from app.interaction.interaction_manager import (
    InteractionStage,
    InteractionEvent,
    InteractionManager,
)

__all__ = [
    "Landmark",
    "HandLandmarks",
    "HandObservation",
    "HandState",
    "calculate_palm_center",
    "BaseHandDetector",
    "NullHandDetector",
    "MediaPipeHandDetector",
    "HandPresence",
    "GestureState",
    "InteractionOwner",
    "InteractionState",
    "InteractionContext",
    "GestureRecognizer",
    "GestureData",
    "GestureEvent",
    "VirtualQuad",
    "InteractionGeometry",
    "GeometrySolver",
    "PortalState",
    "PortalLifecycleManager",
    "MenuState",
    "MenuItem",
    "VirtualMenuData",
    "VirtualMenu",
    "ParameterMapper",
    "ParameterInteractionState",
    "SpatialSlider",
    "SpatialControlData",
    "SpatialPanel",
    "TwoHandStatus",
    "TwoHandInteractionBaseline",
    "TwoHandTransform",
    "TwoHandState",
    "TwoHandParameterMapper",
    "TwoHandSpatialController",
    "normalize_angle_deg",
    "normalize_angle_diff",
    "InteractionStage",
    "InteractionEvent",
    "InteractionManager",
    "distance_between_points",
    "midpoint",
    "angle_between_points",
    "quad_center",
    "quad_width",
    "quad_height",
    "quad_rotation",
    "create_virtual_quad",
]


