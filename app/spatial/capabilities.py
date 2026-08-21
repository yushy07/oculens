"""
Interaction capabilities definition for Phase 10 Spatial Interaction Lab.
Declares explicit interactive operations supported by a spatial object.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class InteractionCapabilities:
    """
    Explicit capability declarations for spatial objects.
    Enables interaction managers to query supported actions dynamically.
    """
    hover: bool = True
    grab: bool = True
    translate: bool = True
    scale: bool = True
    rotate: bool = True
    pinch: bool = True

    @property
    def can_hover(self) -> bool:
        return self.hover

    @property
    def can_grab(self) -> bool:
        return self.grab

    @property
    def can_translate(self) -> bool:
        return self.translate

    @property
    def can_scale(self) -> bool:
        return self.scale

    @property
    def can_rotate(self) -> bool:
        return self.rotate

    @property
    def can_pinch(self) -> bool:
        return self.pinch


    @classmethod
    def for_portal(cls) -> InteractionCapabilities:
        """Standard capabilities for a spatial portal (full 2-hand manipulation)."""
        return cls(
            hover=True,
            grab=True,
            translate=True,
            scale=True,
            rotate=True,
            pinch=True,
        )

    @classmethod
    def for_control(cls) -> InteractionCapabilities:
        """Standard capabilities for a spatial parameter slider / button."""
        return cls(
            hover=True,
            grab=True,
            translate=False,
            scale=False,
            rotate=False,
            pinch=True,
        )

    @classmethod
    def for_field(cls) -> InteractionCapabilities:
        """Standard capabilities for a spatial reactive field."""
        return cls(
            hover=True,
            grab=False,
            translate=True,
            scale=True,
            rotate=False,
            pinch=False,
        )

    @classmethod
    def none(cls) -> InteractionCapabilities:
        """Non-interactive object capabilities."""
        return cls(
            hover=False,
            grab=False,
            translate=False,
            scale=False,
            rotate=False,
            pinch=False,
        )

    def to_dict(self) -> Dict[str, bool]:
        return {
            "hover": self.hover,
            "grab": self.grab,
            "translate": self.translate,
            "scale": self.scale,
            "rotate": self.rotate,
            "pinch": self.pinch,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> InteractionCapabilities:
        return cls(
            hover=bool(data.get("hover", True)),
            grab=bool(data.get("grab", True)),
            translate=bool(data.get("translate", True)),
            scale=bool(data.get("scale", True)),
            rotate=bool(data.get("rotate", True)),
            pinch=bool(data.get("pinch", True)),
        )
