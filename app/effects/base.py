"""
Base Effect and EffectContext definitions for Oculens.
Establishes standardized contract for all visual experiments and spatial effects.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import numpy as np

from app.vision.scene import SceneState, TargetState


@dataclass
class EffectParameter:
    """Descriptor for an interactive parameter exposed by an effect to the UI."""
    name: str
    label: str
    param_type: str  # "float", "int", "bool", "enum"
    default: Any
    min_val: Optional[float] = None
    max_val: Optional[float] = None
    options: Optional[List[str]] = None
    current_value: Any = None

    def __post_init__(self) -> None:
        if self.current_value is None:
            self.current_value = self.default


@dataclass
class EffectContext:
    """Standardized input passed to every effect during frame processing."""
    frame: np.ndarray
    scene_state: SceneState
    target: Optional[TargetState]
    parameters: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = 0.0
    interaction_state: Optional[Any] = None
    portal_state: Optional[Any] = None
    # Phase 9 additions:
    interaction: Optional[Any] = None
    hand_states: List[Any] = field(default_factory=list)
    gesture_state: Any = None
    motion_intensity: float = 0.0
    interaction_intensity: float = 0.0
    quality_level: str = "MEDIUM"
    # Phase 10 Spatial World additions:
    spatial_world: Optional[Any] = None



@dataclass
class FrameResult:
    """Output from an effect containing the processed frame and optional metadata."""
    image: np.ndarray
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseEffect(abc.ABC):
    """Abstract base class for all visual effects."""

    @property
    @abc.abstractmethod
    def name(self) -> str:
        """User-facing unique name of the effect."""
        pass

    @property
    @abc.abstractmethod
    def description(self) -> str:
        """Short description of the effect's behavior."""
        pass

    def get_parameters(self) -> List[EffectParameter]:
        """Returns list of parameters exposed to the UI."""
        return []

    def initialize(self) -> None:
        """Initializes internal state or resources if needed."""
        pass

    @abc.abstractmethod
    def process(self, context: EffectContext) -> FrameResult:
        """Processes the frame using vision data and returns a FrameResult."""
        pass

    def reset(self) -> None:
        """Resets any internal temporal state."""
        pass
