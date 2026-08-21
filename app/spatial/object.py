"""
Spatial Object base model and lifecycle representation for Phase 10 Spatial Interaction Lab.
Defines standardized object properties, transforms, z-indexing, layers, hit-testing,
serialization, and rendering contracts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Any, Dict, List, Tuple

from app.interaction.interaction_geometry import VirtualQuad
from app.spatial.capabilities import InteractionCapabilities
from app.spatial.context import SpatialContext
from app.spatial.hit_testing import point_in_rotated_rect
from app.spatial.transform import SpatialTransform


class SpatialObjectType(str, Enum):
    """Core spatial object categories."""
    PORTAL = "PORTAL"
    CONTROL = "CONTROL"
    FIELD = "FIELD"
    PARTICLE_EMITTER = "PARTICLE_EMITTER"
    OVERLAY = "OVERLAY"


class SpatialLayer(IntEnum):
    """Rendering and compositing layer hierarchy."""
    BACKGROUND = 0
    WORLD = 10
    INTERACTION = 20
    OVERLAY = 30
    DEBUG = 40


@dataclass
class SpatialObject:
    """
    Standardized interactive virtual object in normalized coordinate space.
    All spatial objects inherit or extend this model.
    """
    id: str
    object_type: str = SpatialObjectType.PORTAL.value
    name: str = ""
    transform: SpatialTransform = field(default_factory=SpatialTransform)

    visible: bool = True
    enabled: bool = True
    interaction_enabled: bool = True
    capabilities: InteractionCapabilities = field(default_factory=InteractionCapabilities)

    z_index: int = 0
    layer: SpatialLayer = SpatialLayer.WORLD
    opacity: float = 1.0

    selected: bool = False
    hovered: bool = False
    grabbed: bool = False
    active: bool = True

    visual_state: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name:
            self.name = f"{self.object_type.capitalize()}_{self.id}"

    # Transform convenience properties
    @property
    def position(self) -> Tuple[float, float]:
        return self.transform.position

    @position.setter
    def position(self, val: Tuple[float, float]) -> None:
        self.transform.position = val

    @property
    def size(self) -> Tuple[float, float]:
        return self.transform.size

    @size.setter
    def size(self, val: Tuple[float, float]) -> None:
        self.transform.size = val

    @property
    def scale(self) -> float:
        return self.transform.scale

    @scale.setter
    def scale(self, val: float) -> None:
        self.transform.scale = val

    @property
    def rotation_deg(self) -> float:
        return self.transform.rotation_deg

    @rotation_deg.setter
    def rotation_deg(self, val: float) -> None:
        self.transform.rotation_deg = val

    def get_transform(self) -> SpatialTransform:
        """Returns reference to spatial transform."""
        return self.transform

    def get_corners(self) -> List[Tuple[float, float]]:
        """Returns 4 rotated corners in normalized space."""
        return self.transform.get_corners()

    def get_bounds(self) -> Tuple[float, float, float, float]:
        """Returns axis-aligned bounding box (min_x, min_y, w, h)."""
        return self.transform.get_bounds()

    def get_quad(self) -> VirtualQuad:
        """Returns standard VirtualQuad."""
        return self.transform.to_quad()

    def contains_point(self, point: Tuple[float, float], tolerance: float = 0.0) -> bool:
        """
        Hit-tests point against this object's rotated bounding box.
        """
        if not self.visible or not self.enabled:
            return False
        return point_in_rotated_rect(
            point=point,
            center=self.transform.position,
            size=self.transform.effective_size,
            rotation_deg=self.transform.rotation_deg,
            tolerance=tolerance,
        )

    def initialize(self) -> None:
        """Initializes internal object resources upon addition to world."""
        pass

    def update(self, context: SpatialContext) -> None:
        """Updates internal object state based on current spatial context."""
        pass

    def destroy(self) -> None:
        """Cleans up internal resources upon removal from world."""
        pass

    def get_render_state(self) -> Dict[str, Any]:
        """
        Produces rendering descriptor payload consumed by renderer/compositor.
        """
        return {
            "id": self.id,
            "object_type": self.object_type,
            "name": self.name,
            "transform": self.transform,
            "corners": self.get_corners(),
            "bounds": self.get_bounds(),
            "quad": self.get_quad(),
            "visible": self.visible,
            "opacity": self.opacity,
            "selected": self.selected,
            "hovered": self.hovered,
            "grabbed": self.grabbed,
            "z_index": self.z_index,
            "layer": self.layer,
            "visual_state": dict(self.visual_state),
        }

    def to_dict(self) -> Dict[str, Any]:
        """Serializes persistent object configuration to a dictionary."""
        return {
            "id": self.id,
            "object_type": self.object_type,
            "name": self.name,
            "position": list(self.transform.position),
            "size": list(self.transform.size),
            "scale": self.transform.scale,
            "rotation_deg": self.transform.rotation_deg,
            "visible": self.visible,
            "enabled": self.enabled,
            "interaction_enabled": self.interaction_enabled,
            "capabilities": self.capabilities.to_dict(),
            "z_index": self.z_index,
            "layer": int(self.layer),
            "opacity": self.opacity,
            "visual_state": dict(self.visual_state),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> SpatialObject:
        """Deserializes a spatial object from a dictionary."""
        pos = tuple(data.get("position", [0.5, 0.5]))
        sz = tuple(data.get("size", [0.35, 0.21]))
        scale = float(data.get("scale", 1.0))
        rot = float(data.get("rotation_deg", 0.0))

        tf = SpatialTransform(
            position=(float(pos[0]), float(pos[1])),
            size=(float(sz[0]), float(sz[1])),
            scale=scale,
            rotation_deg=rot,
        )

        caps = InteractionCapabilities.from_dict(data.get("capabilities", {}))
        layer_val = data.get("layer", int(SpatialLayer.WORLD))

        return cls(
            id=str(data.get("id", "obj")),
            object_type=str(data.get("object_type", SpatialObjectType.PORTAL.value)),
            name=str(data.get("name", "")),
            transform=tf,
            visible=bool(data.get("visible", True)),
            enabled=bool(data.get("enabled", True)),
            interaction_enabled=bool(data.get("interaction_enabled", True)),
            capabilities=caps,
            z_index=int(data.get("z_index", 0)),
            layer=SpatialLayer(layer_val),
            opacity=float(data.get("opacity", 1.0)),
            visual_state=dict(data.get("visual_state", {})),
        )
