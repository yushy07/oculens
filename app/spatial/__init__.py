"""
Spatial Interaction Lab package for Oculens (Phase 10).
Provides standardized virtual object representations, spatial transforms,
hit-testing, capabilities, object-aware interaction sessions, events,
and persistence.
"""

from app.spatial.capabilities import InteractionCapabilities
from app.spatial.context import SpatialContext
from app.spatial.control import SpatialControl
from app.spatial.events import SpatialEvent, SpatialEventQueue, SpatialEventType
from app.spatial.hit_testing import (
    hit_test_spatial_object,
    point_in_polygon,
    point_in_quad,
    point_in_rect,
    point_in_rotated_rect,
)
from app.spatial.object import SpatialLayer, SpatialObject, SpatialObjectType
from app.spatial.persistence import (
    apply_preset,
    get_available_presets,
    get_preset_layout,
    load_layout_from_dict,
    load_layout_from_file,
    save_layout_to_dict,
    save_layout_to_file,
)
from app.spatial.portal import SpatialPortal
from app.spatial.transform import (
    SpatialTransform,
    normalize_angle_deg,
    normalize_angle_diff,
    normalized_to_pixel,
    pixel_to_normalized,
)
from app.spatial.world import InteractionOperation, InteractionSession, SpatialOperation, SpatialWorld

__all__ = [
    "InteractionCapabilities",
    "InteractionOperation",
    "InteractionSession",
    "SpatialContext",
    "SpatialControl",
    "SpatialEvent",
    "SpatialEventQueue",
    "SpatialEventType",
    "SpatialLayer",
    "SpatialObject",
    "SpatialObjectType",
    "SpatialOperation",
    "SpatialPortal",
    "SpatialTransform",
    "SpatialWorld",
    "apply_preset",
    "get_available_presets",
    "get_preset_layout",
    "hit_test_spatial_object",
    "load_layout_from_dict",
    "load_layout_from_file",
    "normalize_angle_deg",
    "normalize_angle_diff",
    "normalized_to_pixel",
    "pixel_to_normalized",
    "point_in_polygon",
    "point_in_quad",
    "point_in_rect",
    "point_in_rotated_rect",
    "save_layout_to_dict",
    "save_layout_to_file",
]

