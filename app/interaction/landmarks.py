"""
Hand landmark data representations and semantic accessors for Oculens.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple


@dataclass
class Landmark:
    """Normalized 2D/3D hand landmark coordinate."""
    x: float
    y: float
    z: Optional[float] = None
    visibility: Optional[float] = None

    @property
    def is_valid(self) -> bool:
        return 0.0 <= self.x <= 1.0 and 0.0 <= self.y <= 1.0

    def as_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)

    def to_pixel_coords(self, width: int, height: int) -> Tuple[int, int]:
        px = int(round(self.x * width))
        py = int(round(self.y * height))
        return (max(0, min(width - 1, px)), max(0, min(height - 1, py)))


@dataclass
class HandLandmarks:
    """Container for a collection of landmarks representing a single hand."""
    points: List[Landmark] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.points)

    def __getitem__(self, index: int) -> Landmark:
        return self.points[index]

    @property
    def wrist(self) -> Optional[Landmark]:
        return self.points[0] if len(self.points) > 0 else None

    @property
    def thumb_tip(self) -> Optional[Landmark]:
        return self.points[4] if len(self.points) > 4 else None

    @property
    def index_tip(self) -> Optional[Landmark]:
        return self.points[8] if len(self.points) > 8 else None

    @property
    def middle_tip(self) -> Optional[Landmark]:
        return self.points[12] if len(self.points) > 12 else None

    @property
    def ring_tip(self) -> Optional[Landmark]:
        return self.points[16] if len(self.points) > 16 else None

    @property
    def pinky_tip(self) -> Optional[Landmark]:
        return self.points[20] if len(self.points) > 20 else None

    def get_landmark(self, name_or_index: str | int) -> Optional[Landmark]:
        if isinstance(name_or_index, int):
            if 0 <= name_or_index < len(self.points):
                return self.points[name_or_index]
            return None
        
        name_map = {
            "wrist": self.wrist,
            "thumb_tip": self.thumb_tip,
            "index_tip": self.index_tip,
            "middle_tip": self.middle_tip,
            "ring_tip": self.ring_tip,
            "pinky_tip": self.pinky_tip,
        }
        return name_map.get(name_or_index.lower())

    def bounds(self) -> Optional[Tuple[float, float, float, float]]:
        """Calculate normalized bounding box (x, y, width, height) from landmarks."""
        if not self.points:
            return None
        xs = [p.x for p in self.points]
        ys = [p.y for p in self.points]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        return (min_x, min_y, max(0.0, max_x - min_x), max(0.0, max_y - min_y))


@dataclass
class HandObservation:
    """Standardized observation of a detected hand."""
    id: Optional[int] = None
    handedness: Optional[str] = None  # "Left", "Right", or None
    confidence: float = 0.0
    landmarks: HandLandmarks = field(default_factory=HandLandmarks)
    bounds: Optional[Tuple[float, float, float, float]] = None
    timestamp: float = 0.0


def calculate_palm_center(landmarks: HandLandmarks) -> Landmark:
    """
    Derive a stable palm center from palm perimeter landmarks.
    Indices: 0 (wrist), 5 (index MCP), 9 (middle MCP), 13 (ring MCP), 17 (pinky MCP).
    """
    if len(landmarks) == 0:
        return Landmark(x=0.5, y=0.5, z=0.0)

    palm_indices = [0, 5, 9, 13, 17]
    available_indices = [idx for idx in palm_indices if idx < len(landmarks)]
    if not available_indices:
        available_indices = list(range(len(landmarks)))

    avg_x = sum(landmarks[i].x for i in available_indices) / len(available_indices)
    avg_y = sum(landmarks[i].y for i in available_indices) / len(available_indices)
    avg_z = (
        sum(landmarks[i].z or 0.0 for i in available_indices) / len(available_indices)
        if any(landmarks[i].z is not None for i in available_indices)
        else None
    )
    return Landmark(x=avg_x, y=avg_y, z=avg_z)


@dataclass
class HandState:
    """
    Normalized runtime representation of a detected hand with convenient semantic landmarks.
    """
    id: Optional[int]
    handedness: Optional[str]
    confidence: float
    landmarks: HandLandmarks
    wrist: Landmark
    palm_center: Landmark
    index_tip: Landmark
    thumb_tip: Landmark
    middle_tip: Landmark
    ring_tip: Landmark
    pinky_tip: Landmark
    bounding_box: Optional[Tuple[float, float, float, float]] = None
    timestamp: float = 0.0

    @classmethod
    def from_observation(cls, obs: HandObservation) -> HandState:
        lm = obs.landmarks
        palm_c = calculate_palm_center(lm)
        fallback = Landmark(x=0.5, y=0.5, z=0.0)

        wrist = lm.wrist or palm_c or fallback
        thumb = lm.thumb_tip or palm_c or fallback
        index = lm.index_tip or palm_c or fallback
        middle = lm.middle_tip or palm_c or fallback
        ring = lm.ring_tip or palm_c or fallback
        pinky = lm.pinky_tip or palm_c or fallback
        bounds = obs.bounds or lm.bounds()

        return cls(
            id=obs.id,
            handedness=obs.handedness,
            confidence=obs.confidence,
            landmarks=lm,
            wrist=wrist,
            palm_center=palm_c,
            index_tip=index,
            thumb_tip=thumb,
            middle_tip=middle,
            ring_tip=ring,
            pinky_tip=pinky,
            bounding_box=bounds,
            timestamp=obs.timestamp,
        )

