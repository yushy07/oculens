"""
Centralized Configuration for Oculens.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict


@dataclass
class CameraConfig:
    device_index: int = 0
    width: int = 1280
    height: int = 720
    target_fps: int = 60
    use_synthetic_fallback: bool = False


@dataclass
class VisionConfig:
    detector_type: str = "face_haar"
    detection_interval: int = 3  # Detect every N frames, track in between
    min_confidence: float = 0.4
    smoothing_factor: float = 0.7  # EMA smoothing factor (0.0 to 1.0)
    reacquire_timeout_sec: float = 1.5
    process_width: int = 640
    process_height: int = 480


@dataclass
class EffectConfig:
    active_effect: str = "Original"
    parameters: Dict[str, Dict[str, Any]] = field(default_factory=dict)


@dataclass
class DebugConfig:
    enabled: bool = False
    show_fps: bool = True
    show_bounds: bool = True
    show_center: bool = True
    show_motion: bool = True
    show_timings: bool = True
    show_geometry: bool = True


@dataclass
class InteractionConfig:
    enabled: bool = True
    max_hands: int = 2


@dataclass
class AppConfig:
    camera: CameraConfig = field(default_factory=CameraConfig)
    vision: VisionConfig = field(default_factory=VisionConfig)
    effects: EffectConfig = field(default_factory=EffectConfig)
    debug: DebugConfig = field(default_factory=DebugConfig)
    interaction: InteractionConfig = field(default_factory=InteractionConfig)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> AppConfig:
        camera = CameraConfig(**data.get("camera", {}))
        vision = VisionConfig(**data.get("vision", {}))
        effects = EffectConfig(**data.get("effects", {}))
        debug = DebugConfig(**data.get("debug", {}))
        interaction = InteractionConfig(**data.get("interaction", {}))
        return cls(
            camera=camera,
            vision=vision,
            effects=effects,
            debug=debug,
            interaction=interaction,
        )

    def save(self, filepath: str | Path) -> None:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load(cls, filepath: str | Path) -> AppConfig:
        path = Path(filepath)
        if not path.exists():
            return cls()
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls.from_dict(data)
        except Exception:
            return cls()
