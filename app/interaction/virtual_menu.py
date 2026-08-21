"""
Virtual Menu Subsystem for Phase 6 (Gesture-Controlled Effect Selection).
Handles floating menu layout, anchoring, boundary safety clamping, hand-as-pointer
hit-testing, temporal hover stabilization, selection confirmation animations, and dismissal.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Tuple


class MenuState(Enum):
    """Lifecycle states of the virtual effect selector menu."""
    HIDDEN = "Hidden"
    OPENING = "Opening"
    OPEN = "Open"
    SELECTING = "Selecting"
    CLOSING = "Closing"


@dataclass
class MenuItem:
    """Standardized representation of an effect selection menu item."""
    id: str
    label: str
    effect_id: str
    bounds: Tuple[float, float, float, float]  # Normalized (x, y, width, height)
    enabled: bool = True
    hovered: bool = False

    def contains_point(self, px: float, py: float) -> bool:
        """Check if normalized point (px, py) is inside item bounds."""
        bx, by, bw, bh = self.bounds
        return bx <= px <= (bx + bw) and by <= py <= (by + bh)


@dataclass
class VirtualMenuData:
    """Telemetry and rendering snapshot of the virtual menu."""
    state: MenuState = MenuState.HIDDEN
    position: Tuple[float, float] = (0.5, 0.5)  # Normalized top-left (x, y)
    size: Tuple[float, float] = (0.28, 0.38)     # Normalized (width, height)
    items: List[MenuItem] = field(default_factory=list)
    hovered_item_id: Optional[str] = None
    selected_item_id: Optional[str] = None
    opacity: float = 0.0
    selection_progress: float = 0.0  # 0.0 to 1.0 during SELECTING pulse
    timestamp: float = 0.0


class VirtualMenu:
    """
    Virtual floating effect menu.
    Contains the 6 core Oculens visual experiments:
    Original, Grayscale, Edge, Color Map, Region, Signature.
    """

    CORE_EFFECT_MAPPINGS = [
        ("original", "Original", "Original"),
        ("grayscale", "Grayscale", "Grayscale"),
        ("edge", "Edge", "Edge"),
        ("color_map", "Color Map", "Color Map"),
        ("region", "Region", "Region Effect"),
        ("signature", "Signature", "Signature Effect"),
    ]


    def __init__(
        self,
        width: float = 0.28,
        item_height: float = 0.046,
        item_spacing: float = 0.008,
        header_height: float = 0.040,
        margin: float = 0.012,
        hover_debounce_frames: int = 2,
        selection_confirm_sec: float = 0.25,
        fade_duration_sec: float = 0.15,
        auto_dismiss_timeout_sec: float = 6.0,
    ) -> None:
        self.width = width
        self.item_height = item_height
        self.item_spacing = item_spacing
        self.header_height = header_height
        self.margin = margin
        self.hover_debounce_frames = hover_debounce_frames
        self.selection_confirm_sec = selection_confirm_sec
        self.fade_duration_sec = fade_duration_sec
        self.auto_dismiss_timeout_sec = auto_dismiss_timeout_sec

        # Total menu height calculated from items + header + padding
        num_items = len(self.CORE_EFFECT_MAPPINGS)
        self.total_height = (
            self.header_height
            + self.margin * 2
            + num_items * self.item_height
            + (num_items - 1) * self.item_spacing
        )

        self._state: MenuState = MenuState.HIDDEN
        self._position: Tuple[float, float] = (0.36, 0.30)  # Normalized top-left (x, y)
        self._items: List[MenuItem] = []
        self._hovered_item_id: Optional[str] = None
        self._candidate_hover_id: Optional[str] = None
        self._hover_candidate_frames: int = 0
        self._selected_item_id: Optional[str] = None
        self._opacity: float = 0.0
        self._state_start_time: float = 0.0
        self._last_interaction_time: float = 0.0
        self._last_update_time: float = -1.0

        self._build_items()

    @property
    def state(self) -> MenuState:
        return self._state

    @property
    def is_active(self) -> bool:
        return self._state in (MenuState.OPENING, MenuState.OPEN, MenuState.SELECTING)

    @property
    def is_interactive(self) -> bool:
        return self._state == MenuState.OPEN

    @property
    def hovered_item_id(self) -> Optional[str]:
        return self._hovered_item_id

    @property
    def selected_item_id(self) -> Optional[str]:
        return self._selected_item_id

    @property
    def opacity(self) -> float:
        return self._opacity

    @property
    def position(self) -> Tuple[float, float]:
        return self._position

    def _build_items(self) -> None:
        """Constructs or recalculates normalized bounding boxes for all items."""
        self._items.clear()
        start_x = self._position[0] + self.margin
        start_y = self._position[1] + self.header_height + self.margin
        item_w = self.width - (self.margin * 2)

        for i, (item_id, label, eff_id) in enumerate(self.CORE_EFFECT_MAPPINGS):
            iy = start_y + i * (self.item_height + self.item_spacing)
            is_hovered = (item_id == self._hovered_item_id)
            self._items.append(
                MenuItem(
                    id=item_id,
                    label=label,
                    effect_id=eff_id,
                    bounds=(start_x, iy, item_w, self.item_height),
                    enabled=True,
                    hovered=is_hovered,
                )
            )

    def _clamp_position(self, x: float, y: float) -> Tuple[float, float]:
        """Clamps normalized menu position so it stays fully inside viewport [0.03, 0.97]."""
        min_x = 0.03
        max_x = max(min_x, 0.97 - self.width)
        min_y = 0.03
        max_y = max(min_y, 0.97 - self.total_height)

        clamped_x = min(max_x, max(min_x, x))
        clamped_y = min(max_y, max(min_y, y))
        return (clamped_x, clamped_y)

    def activate(self, anchor_pos: Tuple[float, float], timestamp: float = 0.0) -> None:
        """
        Activates menu positioned relative to hand anchor (e.g. index tip or hand interaction point).
        Offsets slightly to avoid occluding the hand directly.
        """
        # Position menu slightly to the right or centered above anchor
        target_x = anchor_pos[0] - self.width * 0.5
        target_y = anchor_pos[1] - self.total_height * 0.5

        # If too low, place above pointer; if too high, place below
        if target_y + self.total_height > 0.95:
            target_y = anchor_pos[1] - self.total_height - 0.05
        elif target_y < 0.05:
            target_y = anchor_pos[1] + 0.05

        self._position = self._clamp_position(target_x, target_y)
        self._build_items()

        self._state = MenuState.OPENING
        self._state_start_time = timestamp
        self._last_interaction_time = timestamp
        self._last_update_time = timestamp
        self._hovered_item_id = None
        self._candidate_hover_id = None
        self._hover_candidate_frames = 0
        self._selected_item_id = None
        self._opacity = 0.0

    def dismiss(self, timestamp: float = 0.0) -> None:
        """Dismisses menu with smooth fade-out."""
        if self._state == MenuState.HIDDEN:
            return
        self._state = MenuState.CLOSING
        self._state_start_time = timestamp
        self._last_update_time = timestamp
        self._hovered_item_id = None
        self._candidate_hover_id = None
        self._hover_candidate_frames = 0


    def reset(self) -> None:
        """Instantly resets menu to hidden state."""
        self._state = MenuState.HIDDEN
        self._opacity = 0.0
        self._hovered_item_id = None
        self._candidate_hover_id = None
        self._hover_candidate_frames = 0
        self._selected_item_id = None
        self._last_update_time = -1.0

    def update_pointer(
        self,
        pointer_pos: Optional[Tuple[float, float]],
        timestamp: float = 0.0,
    ) -> Optional[str]:
        """
        Performs hit-testing with normalized index fingertip pointer (px, py).
        Applies temporal stabilization debouncing to avoid hover flickering.
        Returns currently hovered item id or None.
        """
        if self._state != MenuState.OPEN:
            return self._hovered_item_id

        self._last_interaction_time = timestamp

        hit_id: Optional[str] = None
        if pointer_pos is not None:
            px, py = pointer_pos
            for item in self._items:
                if item.contains_point(px, py):
                    hit_id = item.id
                    break

        # Temporal hover stabilization
        if hit_id == self._hovered_item_id:
            # Maintained existing hover
            self._candidate_hover_id = None
            self._hover_candidate_frames = 0
        elif hit_id == self._candidate_hover_id:
            # Confirming candidate
            self._hover_candidate_frames += 1
            if self._hover_candidate_frames >= self.hover_debounce_frames:
                self._hovered_item_id = hit_id
                self._candidate_hover_id = None
                self._hover_candidate_frames = 0
        else:
            # New candidate
            self._candidate_hover_id = hit_id
            self._hover_candidate_frames = 1
            if self.hover_debounce_frames <= 1:
                self._hovered_item_id = hit_id
                self._candidate_hover_id = None
                self._hover_candidate_frames = 0

        # Update hovered flag in items
        for item in self._items:
            item.hovered = (item.id == self._hovered_item_id)

        return self._hovered_item_id

    def request_selection(self, timestamp: float = 0.0) -> Optional[str]:
        """
        Attempts to select the currently hovered item upon confirmed pinch.
        Returns effect_id if successful, or None if no valid hovered item.
        """
        if self._state != MenuState.OPEN:
            return None

        if self._hovered_item_id is None:
            return None

        # Find selected item
        selected_item: Optional[MenuItem] = None
        for item in self._items:
            if item.id == self._hovered_item_id and item.enabled:
                selected_item = item
                break

        if selected_item is None:
            return None

        # Trigger SELECTING state with confirmation animation
        self._state = MenuState.SELECTING
        self._state_start_time = timestamp
        self._selected_item_id = selected_item.id
        return selected_item.effect_id

    def update(self, timestamp: float = 0.0) -> VirtualMenuData:
        """
        Advances animation timers, opacity fading, selection pulses, and auto-dismissal.
        """
        if self._last_update_time < 0.0:
            dt = 0.016
        else:
            dt = max(0.0001, min(1.0, timestamp - self._last_update_time))
        self._last_update_time = timestamp

        selection_progress = 0.0

        if self._state == MenuState.OPENING:
            fade_step = dt / max(0.01, self.fade_duration_sec)
            self._opacity = min(1.0, self._opacity + fade_step)
            if self._opacity >= 1.0:
                self._opacity = 1.0
                self._state = MenuState.OPEN
                self._state_start_time = timestamp

        elif self._state == MenuState.OPEN:
            self._opacity = 1.0
            # Auto-dismiss if inactive for too long
            if (timestamp - self._last_interaction_time) > self.auto_dismiss_timeout_sec:
                self.dismiss(timestamp)

        elif self._state == MenuState.SELECTING:
            self._opacity = 1.0
            elapsed = timestamp - self._state_start_time
            selection_progress = min(1.0, max(0.0, elapsed / max(0.01, self.selection_confirm_sec)))
            if elapsed >= self.selection_confirm_sec:
                # Dismiss after confirmation pulse
                self.dismiss(timestamp)

        elif self._state == MenuState.CLOSING:
            fade_step = dt / max(0.01, self.fade_duration_sec)
            self._opacity = max(0.0, self._opacity - fade_step)
            if self._opacity <= 0.0:
                self._opacity = 0.0
                self._state = MenuState.HIDDEN
                self._hovered_item_id = None
                self._selected_item_id = None

        elif self._state == MenuState.HIDDEN:
            self._opacity = 0.0

        return VirtualMenuData(
            state=self._state,
            position=self._position,
            size=(self.width, self.total_height),
            items=[
                MenuItem(
                    id=it.id,
                    label=it.label,
                    effect_id=it.effect_id,
                    bounds=it.bounds,
                    enabled=it.enabled,
                    hovered=it.hovered,
                )
                for it in self._items
            ],
            hovered_item_id=self._hovered_item_id,
            selected_item_id=self._selected_item_id,
            opacity=self._opacity,
            selection_progress=selection_progress,
            timestamp=timestamp,
        )
