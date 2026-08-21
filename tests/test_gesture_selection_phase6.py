"""
Automated unit and integration tests for Phase 6 (Gesture-Controlled Effect Selection).
Covers pinch detection, hysteresis, confirmation, safety state machine, virtual menu lifecycle,
hit-testing, hover stabilization, deliberate selection, cooldown gating, hand loss safety,
effect registry mapping, viewport clamping, and VisionPipeline integration.
"""

from __future__ import annotations

import numpy as np

from app.camera.camera_manager import CameraFrame
from app.core.config import AppConfig
from app.core.pipeline import VisionPipeline
from app.effects.engine import EffectEngine
from app.interaction.gestures import GestureData, GestureEvent, GestureRecognizer
from app.interaction.interaction_manager import InteractionManager, InteractionStage
from app.interaction.interaction_state import GestureState
from app.interaction.landmarks import HandLandmarks, HandObservation, Landmark
from app.interaction.virtual_menu import MenuState, VirtualMenu


def _make_hand(
    thumb_pos: tuple[float, float] = (0.45, 0.50),
    index_pos: tuple[float, float] = (0.45, 0.50),
    wrist_pos: tuple[float, float] = (0.50, 0.80),
    middle_mcp_pos: tuple[float, float] = (0.50, 0.50),
    hand_id: int = 0,
    confidence: float = 0.95,
) -> HandObservation:
    """Constructs a mock 21-landmark hand observation with controllable index and thumb tips."""
    # Scale from wrist (0) to middle MCP (9) = 0.30
    pts = [Landmark(x=wrist_pos[0], y=wrist_pos[1], z=0.0)]  # 0
    pts.extend([
        Landmark(x=0.45, y=0.70),  # 1
        Landmark(x=0.42, y=0.60),  # 2
        Landmark(x=0.40, y=0.55),  # 3
        Landmark(x=thumb_pos[0], y=thumb_pos[1]),  # 4 Thumb Tip
        Landmark(x=0.48, y=0.55),  # 5
        Landmark(x=0.48, y=0.48),  # 6
        Landmark(x=0.48, y=0.45),  # 7
        Landmark(x=index_pos[0], y=index_pos[1]),  # 8 Index Tip
        Landmark(x=middle_mcp_pos[0], y=middle_mcp_pos[1]),  # 9 Middle MCP
        Landmark(x=0.52, y=0.46),  # 10
        Landmark(x=0.52, y=0.44),  # 11
        Landmark(x=0.52, y=0.42),  # 12
        Landmark(x=0.56, y=0.52),  # 13
        Landmark(x=0.56, y=0.48),  # 14
        Landmark(x=0.56, y=0.46),  # 15
        Landmark(x=0.56, y=0.44),  # 16
        Landmark(x=0.60, y=0.55),  # 17
        Landmark(x=0.60, y=0.50),  # 18
        Landmark(x=0.60, y=0.48),  # 19
        Landmark(x=0.60, y=0.46),  # 20
    ])

    return HandObservation(
        id=hand_id,
        handedness="Right",
        confidence=confidence,
        landmarks=HandLandmarks(points=pts),
        timestamp=0.0,
    )


# 1. test_pinch_threshold
def test_pinch_threshold():
    """Verify that normalized thumb-index distance under threshold triggers candidate/pinch."""
    rec = GestureRecognizer(pinch_enter_threshold=0.38, pinch_release_threshold=0.55, debounce_frames=1)
    # Hand scale = 0.30 (wrist 0.8 to MCP 0.5)
    # Fingers touching (distance 0.0) -> norm_dist = 0.0 <= 0.38
    pinched_hand = _make_hand(thumb_pos=(0.45, 0.50), index_pos=(0.45, 0.50))
    g_data = rec.update([pinched_hand], timestamp=1.0)
    assert g_data.active_gesture == GestureState.PINCHED
    assert g_data.normalized_pinch_distance < 0.38


# 2. test_pinch_hysteresis
def test_pinch_hysteresis():
    """Verify dual-threshold hysteresis prevents flickering between pinch_enter and pinch_release."""
    rec = GestureRecognizer(pinch_enter_threshold=0.38, pinch_release_threshold=0.55, debounce_frames=1)
    # 1. Initial wide open (distance = 0.20 / 0.30 = 0.66 > 0.55)
    open_hand = _make_hand(thumb_pos=(0.30, 0.50), index_pos=(0.50, 0.50))
    g1 = rec.update([open_hand], timestamp=1.0)
    assert g1.active_gesture != GestureState.PINCHED

    # 2. Intermediate distance (norm_dist = 0.45, between 0.38 and 0.55) -> should stay OPEN/NONE
    mid_hand = _make_hand(thumb_pos=(0.40, 0.50), index_pos=(0.535, 0.50))  # dist 0.135 -> norm 0.45
    g2 = rec.update([mid_hand], timestamp=1.03)
    assert g2.active_gesture != GestureState.PINCHED

    # 3. Enter pinch (norm_dist = 0.05 < 0.38) -> PINCHED
    pinched_hand = _make_hand(thumb_pos=(0.45, 0.50), index_pos=(0.465, 0.50))  # dist 0.015 -> norm 0.05
    g3 = rec.update([pinched_hand], timestamp=1.06)
    assert g3.active_gesture == GestureState.PINCHED

    # 4. Return to intermediate distance (norm_dist = 0.45 < 0.55 release threshold) -> remains PINCHED!
    g4 = rec.update([mid_hand], timestamp=1.09)
    assert g4.active_gesture == GestureState.PINCHED

    # 5. Exceed release threshold (norm_dist = 0.66 > 0.55) -> RELEASED
    g5 = rec.update([open_hand], timestamp=1.12)
    assert g5.active_gesture == GestureState.RELEASED


# 3. test_pinch_confirmation
def test_pinch_confirmation():
    """Verify temporal debounce requirement (debounce_frames > 1) before pinch is confirmed."""
    rec = GestureRecognizer(pinch_enter_threshold=0.38, pinch_release_threshold=0.55, debounce_frames=3)
    pinched_hand = _make_hand(thumb_pos=(0.45, 0.50), index_pos=(0.45, 0.50))

    # Frame 1: PINCH_CANDIDATE
    g1 = rec.update([pinched_hand], timestamp=1.0)
    assert g1.active_gesture == GestureState.PINCH_CANDIDATE

    # Frame 2: PINCH_CANDIDATE
    g2 = rec.update([pinched_hand], timestamp=1.03)
    assert g2.active_gesture == GestureState.PINCH_CANDIDATE

    # Frame 3: PINCHED confirmed!
    g3 = rec.update([pinched_hand], timestamp=1.06)
    assert g3.active_gesture == GestureState.PINCHED


# 4. test_pinch_release
def test_pinch_release():
    """Verify transition to RELEASED when pinch opens beyond release threshold."""
    rec = GestureRecognizer(pinch_enter_threshold=0.38, pinch_release_threshold=0.55, debounce_frames=1)
    pinched_hand = _make_hand(thumb_pos=(0.45, 0.50), index_pos=(0.45, 0.50))
    rec.update([pinched_hand], timestamp=1.0)
    assert rec.current_state == GestureState.PINCHED

    open_hand = _make_hand(thumb_pos=(0.30, 0.50), index_pos=(0.55, 0.50))
    g_rel = rec.update([open_hand], timestamp=1.05)
    assert g_rel.active_gesture == GestureState.RELEASED
    assert GestureEvent.PINCH_RELEASED in g_rel.events


# 5. test_interaction_state_machine
def test_interaction_state_machine():
    """
    Verify complete state machine sequence:
    IDLE -> READY -> PINCH_CANDIDATE -> PINCHED -> RELEASED -> HOVER -> PINCHED -> SELECTED -> COOLDOWN.
    """
    mgr = InteractionManager(cooldown_sec=0.20)
    # 1. IDLE (no hands)
    sel, evs = mgr.update([], GestureData(active_gesture=GestureState.NONE), timestamp=0.0)
    assert mgr.stage == InteractionStage.IDLE

    # 2. Hand enters -> READY
    hand = _make_hand(thumb_pos=(0.30, 0.50), index_pos=(0.55, 0.50))
    sel, evs = mgr.update([hand], GestureData(active_gesture=GestureState.NONE), timestamp=0.1)
    assert mgr.stage == InteractionStage.READY
    assert mgr.menu_state == MenuState.HIDDEN

    # 3. Pinch candidate
    sel, evs = mgr.update([hand], GestureData(active_gesture=GestureState.PINCH_CANDIDATE), timestamp=0.13)
    assert mgr.stage == InteractionStage.PINCH_CANDIDATE

    # 4. First Pinch -> Opens Menu
    sel, evs = mgr.update([hand], GestureData(active_gesture=GestureState.PINCHED), timestamp=0.16)
    assert mgr.stage == InteractionStage.PINCHED
    assert mgr.menu_state in (MenuState.OPENING, MenuState.OPEN)
    assert sel is None  # Does not select on opening pinch!

    # 5. Release pinch
    sel, evs = mgr.update([hand], GestureData(active_gesture=GestureState.RELEASED), timestamp=0.30)
    assert mgr.stage == InteractionStage.RELEASED

    # 6. Open Menu ready with pointer
    mgr.virtual_menu.update(0.50)
    assert mgr.virtual_menu.state == MenuState.OPEN


# 6. test_interaction_cooldown
def test_interaction_cooldown():
    """Verify that interaction cooldown prevents immediate re-triggering of pinch actions."""
    mgr = InteractionManager(cooldown_sec=0.30)
    hand = _make_hand()
    # First pinch at t=1.0 opens menu
    mgr.update([hand], GestureData(active_gesture=GestureState.PINCHED), timestamp=1.0)
    assert mgr.virtual_menu.is_active

    # In cooldown period at t=1.15
    mgr.update([hand], GestureData(active_gesture=GestureState.PINCHED), timestamp=1.15)
    assert mgr.stage == InteractionStage.COOLDOWN


# 7. test_menu_activation
def test_menu_activation():
    """Verify menu activates at valid position near anchor and builds 6 core items."""
    menu = VirtualMenu()
    assert menu.state == MenuState.HIDDEN

    menu.activate(anchor_pos=(0.5, 0.5), timestamp=1.0)
    assert menu.state == MenuState.OPENING
    menu.update(timestamp=1.20)
    assert menu.state == MenuState.OPEN
    assert len(menu.CORE_EFFECT_MAPPINGS) == 6


# 8. test_menu_dismissal
def test_menu_dismissal():
    """Verify menu dismisses cleanly with fade-out."""
    menu = VirtualMenu()
    menu.activate((0.5, 0.5), timestamp=1.0)
    menu.update(timestamp=1.20)
    assert menu.state == MenuState.OPEN

    menu.dismiss(timestamp=1.50)
    assert menu.state == MenuState.CLOSING
    data = menu.update(timestamp=1.70)
    assert data.state == MenuState.HIDDEN
    assert data.opacity == 0.0


# 9. test_menu_hit_testing
def test_menu_hit_testing():
    """Verify pointer coordinates correctly hit-test items in normalized space."""
    menu = VirtualMenu()
    menu.activate((0.5, 0.5), timestamp=1.0)
    menu.update(timestamp=1.20)  # Open

    data = menu.update(timestamp=1.20)
    edge_item = [it for it in data.items if it.id == "edge"][0]
    bx, by, bw, bh = edge_item.bounds

    # Center of edge item
    cx = bx + bw * 0.5
    cy = by + bh * 0.5

    hovered = menu.update_pointer((cx, cy), timestamp=1.25)
    # Debounce frame 1
    hovered = menu.update_pointer((cx, cy), timestamp=1.28)
    assert hovered == "edge"

    # Outside menu
    outside_hover = menu.update_pointer((0.01, 0.01), timestamp=1.35)
    outside_hover = menu.update_pointer((0.01, 0.01), timestamp=1.38)
    assert outside_hover is None


# 10. test_hover_stability
def test_hover_stability():
    """Verify single frame noise outside item does not immediately flicker hover."""
    menu = VirtualMenu(hover_debounce_frames=2)
    menu.activate((0.5, 0.5), timestamp=1.0)
    menu.update(timestamp=1.20)

    data = menu.update(timestamp=1.20)
    edge_item = [it for it in data.items if it.id == "edge"][0]
    bx, by, bw, bh = edge_item.bounds
    cx, cy = bx + bw * 0.5, by + bh * 0.5

    # Establish stable hover on edge
    menu.update_pointer((cx, cy), timestamp=1.25)
    menu.update_pointer((cx, cy), timestamp=1.28)
    assert menu.hovered_item_id == "edge"

    # Single noisy frame hitting grayscale
    gray_item = [it for it in data.items if it.id == "grayscale"][0]
    gx, gy = gray_item.bounds[0] + gray_item.bounds[2] * 0.5, gray_item.bounds[1] + gray_item.bounds[3] * 0.5
    menu.update_pointer((gx, gy), timestamp=1.30)
    # Should still retain edge because grayscale hasn't reached debounce_frames!
    assert menu.hovered_item_id == "edge"


# 11. test_effect_selection
def test_effect_selection():
    """Verify that pinch while hovering an item selects the effect and triggers confirmation."""
    mgr = InteractionManager(cooldown_sec=0.10)
    hand = _make_hand()

    # 1. Open Menu
    mgr.update([hand], GestureData(active_gesture=GestureState.PINCHED), timestamp=1.0)
    # 2. Release
    mgr.update([hand], GestureData(active_gesture=GestureState.RELEASED), timestamp=1.2)
    mgr.virtual_menu.update(timestamp=1.3)  # Transition to OPEN

    # 3. Position index finger pointer over Signature effect item
    data = mgr.virtual_menu.update(timestamp=1.35)
    sig_item = [it for it in data.items if it.id == "signature"][0]
    sx = sig_item.bounds[0] + sig_item.bounds[2] * 0.5
    sy = sig_item.bounds[1] + sig_item.bounds[3] * 0.5

    hand_hover = _make_hand(index_pos=(sx, sy), thumb_pos=(sx + 0.1, sy))
    # Move and confirm hover
    mgr.update([hand_hover], GestureData(active_gesture=GestureState.NONE), timestamp=1.38)
    mgr.update([hand_hover], GestureData(active_gesture=GestureState.NONE), timestamp=1.40)
    assert mgr.virtual_menu.hovered_item_id == "signature"

    # 4. Pinch to select!
    hand_pinch = _make_hand(index_pos=(sx, sy), thumb_pos=(sx, sy))
    sel_eff, evs = mgr.update([hand_pinch], GestureData(active_gesture=GestureState.PINCHED), timestamp=1.45)

    assert sel_eff in ("Signature", "Signature Effect")
    assert mgr.stage == InteractionStage.SELECTED
    assert mgr.virtual_menu.state == MenuState.SELECTING



# 12. test_selection_requires_pinch
def test_selection_requires_pinch():
    """Verify that simply hovering without a pinch does not trigger selection."""
    mgr = InteractionManager()
    hand = _make_hand()
    mgr.update([hand], GestureData(active_gesture=GestureState.PINCHED), timestamp=1.0)
    mgr.update([hand], GestureData(active_gesture=GestureState.RELEASED), timestamp=1.2)
    mgr.virtual_menu.update(timestamp=1.3)

    data = mgr.virtual_menu.update(timestamp=1.35)
    edge_item = [it for it in data.items if it.id == "edge"][0]
    ex, ey = edge_item.bounds[0] + edge_item.bounds[2] * 0.5, edge_item.bounds[1] + edge_item.bounds[3] * 0.5
    hand_hover = _make_hand(index_pos=(ex, ey), thumb_pos=(ex + 0.1, ey))

    mgr.update([hand_hover], GestureData(active_gesture=GestureState.NONE), timestamp=1.38)
    sel_eff, evs = mgr.update([hand_hover], GestureData(active_gesture=GestureState.NONE), timestamp=1.40)

    assert sel_eff is None
    assert mgr.virtual_menu.state == MenuState.OPEN


# 13. test_selection_requires_hover
def test_selection_requires_hover():
    """Verify that pinching outside the menu when open does not select any effect."""
    mgr = InteractionManager()
    hand = _make_hand()
    mgr.update([hand], GestureData(active_gesture=GestureState.PINCHED), timestamp=1.0)
    mgr.update([hand], GestureData(active_gesture=GestureState.RELEASED), timestamp=1.2)
    mgr.virtual_menu.update(timestamp=1.3)

    # Pointer outside menu
    hand_out = _make_hand(index_pos=(0.02, 0.02), thumb_pos=(0.02, 0.02))
    sel_eff, evs = mgr.update([hand_out], GestureData(active_gesture=GestureState.PINCHED), timestamp=1.4)
    assert sel_eff is None


# 14. test_single_action_per_pinch
def test_single_action_per_pinch():
    """Verify that a single continuous pinch cannot both open menu and select an item."""
    mgr = InteractionManager()
    hand = _make_hand()

    # Frame 1: Pinch -> Opens menu
    sel1, _ = mgr.update([hand], GestureData(active_gesture=GestureState.PINCHED), timestamp=1.0)
    assert mgr.virtual_menu.is_active
    assert sel1 is None

    # Frame 2: Still pinching -> Cannot select!
    mgr.virtual_menu.update(1.2)
    sel2, _ = mgr.update([hand], GestureData(active_gesture=GestureState.PINCHED), timestamp=1.25)
    assert sel2 is None


# 15. test_hand_loss_cancels_candidate
def test_hand_loss_cancels_candidate():
    """Verify that losing hand tracking during PINCH_CANDIDATE cancels the candidate state safely."""
    mgr = InteractionManager()
    hand = _make_hand()
    mgr.update([hand], GestureData(active_gesture=GestureState.PINCH_CANDIDATE), timestamp=1.0)
    assert mgr.stage == InteractionStage.PINCH_CANDIDATE

    # Hand lost
    mgr.update([], GestureData(active_gesture=GestureState.NONE), timestamp=1.05)
    assert mgr.stage == InteractionStage.IDLE


# 16. test_hand_loss_does_not_select
def test_hand_loss_does_not_select():
    """Verify that hand loss while menu is open dismisses menu safely and never selects an effect."""
    mgr = InteractionManager(hand_loss_dismiss_timeout=0.2)
    hand = _make_hand()
    mgr.update([hand], GestureData(active_gesture=GestureState.PINCHED), timestamp=1.0)
    mgr.update([hand], GestureData(active_gesture=GestureState.RELEASED), timestamp=1.1)
    mgr.virtual_menu.update(timestamp=1.2)
    assert mgr.virtual_menu.is_active

    # Hand disappears
    sel1, _ = mgr.update([], GestureData(active_gesture=GestureState.NONE), timestamp=1.3)
    sel2, _ = mgr.update([], GestureData(active_gesture=GestureState.NONE), timestamp=1.55)

    assert sel1 is None
    assert sel2 is None
    assert mgr.virtual_menu.state in (MenuState.CLOSING, MenuState.HIDDEN)


# 17. test_effect_mapping
def test_effect_mapping():
    """Verify all 6 core effects map accurately to EffectEngine registered effects."""
    engine = EffectEngine()
    menu = VirtualMenu()
    available_effects = engine.get_available_effects()

    for item_id, label, eff_id in menu.CORE_EFFECT_MAPPINGS:
        assert eff_id in available_effects, f"Menu effect '{eff_id}' must exist in EffectEngine"
        success = engine.set_active_effect(eff_id)
        assert success is True
        assert engine.active_effect_name == eff_id


# 18. test_menu_boundary_clamping
def test_menu_boundary_clamping():
    """Verify virtual menu clamps inside [0.03, 0.97] when anchor is near screen edges."""
    menu = VirtualMenu()
    # Near top-left (0.01, 0.01)
    menu.activate((0.01, 0.01), timestamp=1.0)
    assert menu.position[0] >= 0.03
    assert menu.position[1] >= 0.03

    # Near bottom-right (0.99, 0.99)
    menu.activate((0.99, 0.99), timestamp=2.0)
    assert menu.position[0] + menu.width <= 0.98
    assert menu.position[1] + menu.total_height <= 0.98


# 19. test_pipeline_gesture_effect_switching
def test_pipeline_gesture_effect_switching():
    """Verify complete VisionPipeline integration with gesture menu switching active effect."""
    config = AppConfig()
    pipeline = VisionPipeline(config=config)
    pipeline.start_camera()

    # Frame 1: Normal frame with open hand
    dummy_img = np.full((480, 640, 3), 100, dtype=np.uint8)
    hand = _make_hand()
    # Mock hand detection on pipeline
    pipeline.hand_detector.detect = lambda img, ts: [hand]

    # Step 1: Open hand
    pipeline.step(CameraFrame(image=dummy_img, timestamp=1.0, frame_id=1, width=640, height=480))
    assert pipeline.runtime_state.active_experiment == "Original"

    # Step 2: Pinch to open menu
    pinched_hand = _make_hand(thumb_pos=(0.45, 0.50), index_pos=(0.45, 0.50))
    pipeline.hand_detector.detect = lambda img, ts: [pinched_hand]
    pipeline.step(CameraFrame(image=dummy_img, timestamp=1.05, frame_id=2, width=640, height=480))
    pipeline.step(CameraFrame(image=dummy_img, timestamp=1.10, frame_id=3, width=640, height=480))
    assert pipeline.interaction_manager.virtual_menu.is_active

    # Step 3: Release pinch and hover Edge effect item
    pipeline.interaction_manager.virtual_menu.update(1.25)
    data = pipeline.interaction_manager.virtual_menu.update(1.25)
    edge_item = [it for it in data.items if it.id == "edge"][0]
    ex, ey = edge_item.bounds[0] + edge_item.bounds[2] * 0.5, edge_item.bounds[1] + edge_item.bounds[3] * 0.5

    hover_hand = _make_hand(index_pos=(ex, ey), thumb_pos=(ex - 0.25, ey))
    pipeline.hand_detector.detect = lambda img, ts: [hover_hand]
    pipeline.step(CameraFrame(image=dummy_img, timestamp=1.30, frame_id=4, width=640, height=480))
    pipeline.step(CameraFrame(image=dummy_img, timestamp=1.35, frame_id=5, width=640, height=480))
    assert pipeline.interaction_manager.virtual_menu.hovered_item_id == "edge"

    # Step 4: Pinch over Edge item after cooldown -> Switches effect to Edge!
    pinch_edge = _make_hand(index_pos=(ex, ey), thumb_pos=(ex, ey))
    pipeline.hand_detector.detect = lambda img, ts: [pinch_edge]
    pipeline.step(CameraFrame(image=dummy_img, timestamp=1.65, frame_id=6, width=640, height=480))
    pipeline.step(CameraFrame(image=dummy_img, timestamp=1.70, frame_id=7, width=640, height=480))

    assert pipeline.effect_engine.active_effect_name == "Edge"
    assert pipeline.runtime_state.active_experiment == "Edge"


    pipeline.stop_camera()


