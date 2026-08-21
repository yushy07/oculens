"""
Spatial Persistence and Preset Layout System for Phase 10 Spatial Interaction Lab.
Provides JSON serialization, local file saving/loading, and built-in laboratory presets.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.spatial.control import SpatialControl
from app.spatial.object import SpatialObject, SpatialObjectType
from app.spatial.portal import SpatialPortal
from app.spatial.transform import SpatialTransform

logger = logging.getLogger(__name__)


def object_from_dict(data: Dict[str, Any]) -> SpatialObject:
    """Factory creating appropriate SpatialObject subclass from dict payload."""
    obj_type = data.get("object_type", SpatialObjectType.PORTAL.value).upper()
    if obj_type == SpatialObjectType.PORTAL.value:
        return SpatialPortal.from_dict(data)
    elif obj_type == SpatialObjectType.CONTROL.value:
        return SpatialControl.from_dict(data)
    else:
        return SpatialObject.from_dict(data)


def save_layout_to_dict(objects: Any) -> Dict[str, Any]:
    """Serializes a list of spatial objects or a SpatialWorld to a dictionary structure."""
    if hasattr(objects, "objects"):
        obj_list = list(objects.objects.values())
    elif isinstance(objects, list):
        obj_list = objects
    else:
        obj_list = []
    return {
        "version": "1.0",
        "objects": [obj.to_dict() for obj in obj_list],
    }


def load_layout_from_dict(data: Dict[str, Any]) -> List[SpatialObject]:
    """Instantiates a list of spatial objects from a serialized dictionary structure."""
    objs_data = data.get("objects", [])
    result: List[SpatialObject] = []
    for item in objs_data:
        try:
            result.append(object_from_dict(item))
        except Exception as e:
            logger.warning(f"Could not load spatial object from dict: {e}")
    return result


def save_layout_to_file(target: Any, filepath: str) -> bool:
    """Saves spatial layout (list or SpatialWorld) to a local JSON file."""
    try:
        p = Path(filepath)
        p.parent.mkdir(parents=True, exist_ok=True)
        data = save_layout_to_dict(target)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return True
    except Exception as e:
        logger.error(f"Failed to save spatial layout to {filepath}: {e}")
        return False


def load_layout_from_file(target_or_path: Any, filepath: Optional[str] = None) -> Any:
    """
    Loads spatial layout from a local JSON file.
    If called with (SpatialWorld, filepath), loads objects directly into world and returns bool.
    If called with (filepath), returns List[SpatialObject].
    """
    if filepath is not None:
        # (world, filepath) signature
        world = target_or_path
        actual_path = filepath
        try:
            p = Path(actual_path)
            if not p.exists():
                return False
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            objs = load_layout_from_dict(data)
            world.reset()
            for obj in objs:
                world.add_object(obj)
            return True
        except Exception as e:
            logger.error(f"Failed to load layout into world from {actual_path}: {e}")
            return False
    else:
        # (filepath) signature
        actual_path = target_or_path
        try:
            p = Path(actual_path)
            if not p.exists():
                logger.warning(f"Spatial layout file does not exist: {actual_path}")
                return []
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            return load_layout_from_dict(data)
        except Exception as e:
            logger.error(f"Failed to load spatial layout from {actual_path}: {e}")
            return []


def get_available_presets() -> List[str]:
    """Returns list of all available preset layout names."""
    return ["DEFAULT", "PORTAL LAB", "DUAL PORTAL", "EFFECT LAB"]


def apply_preset(world: Any, preset_name: str) -> bool:
    """Applies a preset layout directly to a SpatialWorld instance."""
    objs = get_preset_layout(preset_name)
    world.reset()
    for obj in objs:
        world.add_object(obj)
    return True



def get_preset_layout(preset_name: str) -> List[SpatialObject]:
    """
    Returns built-in laboratory presets:
    - DEFAULT: Standard single portal
    - PORTAL LAB: Single portal + Glow control slider
    - DUAL PORTAL: Two independent portals
    - EFFECT LAB: Portal + multiple parameter sliders
    - CONTROL LAB: Three parameter controls
    """
    preset = preset_name.upper()

    if preset == "DUAL PORTAL":
        p1 = SpatialPortal(
            id="portal_01",
            name="Portal Alpha",
            transform=SpatialTransform(
                position=(0.30, 0.50),
                size=(0.28, 0.18),
                scale=1.0,
                rotation_deg=0.0,
            ),
            effect_name="Signature Portal",
            z_index=1,
        )
        p2 = SpatialPortal(
            id="portal_02",
            name="Portal Beta",
            transform=SpatialTransform(
                position=(0.70, 0.50),
                size=(0.28, 0.18),
                scale=1.0,
                rotation_deg=0.0,
            ),
            effect_name="Color Map Portal",
            z_index=2,
        )
        return [p1, p2]

    elif preset in ("PORTAL LAB", "SPATIAL LAB"):
        p = SpatialPortal(
            id="portal_01",
            name="Lab Portal",
            transform=SpatialTransform(
                position=(0.45, 0.50),
                size=(0.35, 0.21),
                scale=1.0,
                rotation_deg=0.0,
            ),
            effect_name="Signature Portal",
            z_index=1,
        )
        c = SpatialControl(
            id="control_glow",
            name="Glow Slider",
            transform=SpatialTransform(
                position=(0.85, 0.35),
                size=(0.22, 0.06),
                scale=1.0,
                rotation_deg=0.0,
            ),
            parameter_name="glow_intensity",
            target_effect="Signature",
            label="Glow",
            min_value=0.0,
            max_value=1.0,
            current_value=0.6,
            z_index=10,
        )
        return [p, c]

    elif preset == "EFFECT LAB":
        p = SpatialPortal(
            id="portal_01",
            name="Lab Portal",
            transform=SpatialTransform(
                position=(0.45, 0.50),
                size=(0.35, 0.21),
                scale=1.0,
                rotation_deg=0.0,
            ),
            effect_name="Signature Portal",
            z_index=1,
        )
        c1 = SpatialControl(
            id="control_glow",
            name="Glow Slider",
            transform=SpatialTransform(
                position=(0.85, 0.30),
                size=(0.22, 0.05),
                scale=1.0,
                rotation_deg=0.0,
            ),
            parameter_name="glow_intensity",
            target_effect="Signature",
            label="Glow",
            min_value=0.0,
            max_value=1.0,
            current_value=0.7,
            z_index=10,
        )
        c2 = SpatialControl(
            id="control_radius",
            name="Radius Slider",
            transform=SpatialTransform(
                position=(0.85, 0.42),
                size=(0.22, 0.05),
                scale=1.0,
                rotation_deg=0.0,
            ),
            parameter_name="warp_intensity",
            target_effect="Signature",
            label="Warp",
            min_value=0.0,
            max_value=1.0,
            current_value=0.4,
            z_index=11,
        )
        return [p, c1, c2]

    # DEFAULT preset
    p = SpatialPortal(
        id="portal_01",
        name="Portal 01",
        transform=SpatialTransform(
            position=(0.50, 0.50),
            size=(0.35, 0.21),
            scale=1.0,
            rotation_deg=0.0,
        ),
        effect_name="Signature Portal",
        z_index=1,
    )
    return [p]
