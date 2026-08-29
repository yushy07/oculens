"""Gesture-driven carousel for the camera-first showcase."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Sequence, Tuple


@dataclass(frozen=True)
class CarouselAction:
    direction: str
    effect_name: str


class FilterCarousel:
    """Cycles a fixed effect sequence using one-shot left/right pinch events."""

    def __init__(
        self,
        effects: Sequence[str],
        cooldown_sec: float = 0.22,
        message_duration_sec: float = 0.55,
    ) -> None:
        if not effects:
            raise ValueError("FilterCarousel requires at least one effect")
        self.effects = list(effects)
        self.cooldown_sec = cooldown_sec
        self.message_duration_sec = message_duration_sec
        self.index = 0
        self._last_action_time = -1.0
        self._message_until = -1.0

    @property
    def current_effect(self) -> str:
        return self.effects[self.index]

    def set_current(self, effect_name: str) -> bool:
        if effect_name in self.effects:
            self.index = self.effects.index(effect_name)
            return True
        return False

    def update(
        self,
        pinch_started_hands: Iterable[Tuple[int, str]],
        timestamp: float,
    ) -> Optional[CarouselAction]:
        events = list(pinch_started_hands)
        if not events or timestamp - self._last_action_time < self.cooldown_sec:
            return None

        sides = {side.lower() for _, side in events}
        if len(sides) != 1:
            return None

        side = next(iter(sides))
        if side == "right":
            self.index = (self.index + 1) % len(self.effects)
            direction = "next"
        elif side == "left":
            self.index = (self.index - 1) % len(self.effects)
            direction = "previous"
        else:
            return None

        self._last_action_time = timestamp
        self._message_until = timestamp + self.message_duration_sec
        return CarouselAction(direction=direction, effect_name=self.current_effect)

    def message(self, timestamp: float) -> Optional[str]:
        if timestamp <= self._message_until:
            return self.current_effect.removeprefix("Portal ")
        return None
