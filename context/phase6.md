# `PHASE_6_GESTURE_CONTROLLED_EFFECT_SELECTION.md`

```md
# Oculens — Phase 6: Gesture-Controlled Effect Selection

## Status

Planned

## Phase Objective

Introduce the first layer of **gesture-driven interaction** into Oculens.

Instead of requiring the user to use the traditional desktop effect controls:

[ Original ] [ Grayscale ] [ Edge ] [ Color Map ] [ Region ] [ Signature ]

the user can interact with a virtual effect selector using their hand.

The core interaction becomes:

HAND
 ↓
PINCH
 ↓
VIRTUAL MENU
 ↓
HAND AS POINTER
 ↓
HOVER EFFECT
 ↓
PINCH
 ↓
SELECT EFFECT
 ↓
MENU DISAPPEARS

This is the first phase where Oculens begins to behave like a spatial computer-vision interface rather than a conventional desktop application.

---

# 1. Core Experience

The user performs a deliberate pinch:

```text
🤏
 ↓
MENU ACTIVATES
```

A small floating effect selector appears inside the camera view.

Example:

```text
        ┌──────────────┐
        │   ORIGINAL   │
        │   GRAYSCALE  │
        │   EDGE       │
        │   COLOR MAP  │
        │   REGION     │
        │   SIGNATURE  │
        └──────────────┘
```

The user's hand becomes the pointer.

The user moves the hand over an option:

```text
              🖐
               ↓
          ┌─────────┐
          │  EDGE   │
          └─────────┘
```

The option becomes highlighted.

The user pinches:

```text
🤏
 ↓
EDGE SELECTED
```

The effect changes.

The menu then disappears.

---

# 2. Important Design Principle

Phase 6 is NOT replacing the desktop UI.

The existing physical UI remains available.

The system becomes:

```text
                    OCULENS
                       │
          ┌────────────┴────────────┐
          │                         │
    Traditional UI            Gesture UI
          │                         │
       Mouse                    Hand
          │                         │
          └────────────┬────────────┘
                       ↓
                Effect Engine
```

The gesture interface is an additional interaction layer.

It must never make Oculens unusable if hand tracking is unavailable.

---

# 3. Scope

Phase 6 implements:

- gesture-controlled effect selection
- pinch-triggered menu activation
- virtual effect menu
- hand-as-pointer interaction
- menu item hover detection
- pinch-to-select
- selection confirmation
- menu dismissal
- gesture safety state machine
- pinch hysteresis
- interaction cooldown
- accidental-trigger prevention
- desktop UI fallback
- debug visualization
- interaction telemetry
- automated gesture tests
- manual interaction verification

Phase 6 does NOT implement:

- gesture-controlled effect parameters
- gesture-controlled sliders
- gesture-controlled portal resizing
- complex spatial UI
- multiple simultaneous menus
- gesture-controlled application settings
- hand-controlled window movement
- fully replacing the desktop UI

Those are future interaction phases.

---

# 4. Architecture

The interaction pipeline becomes:

```text
Camera
 ↓
Hand Detection
 ↓
HandState
 ↓
Gesture Recognition
 ↓
Interaction State
 ↓
Virtual Menu
 ↓
Pointer / Hit Testing
 ↓
Effect Selection
 ↓
Effect Engine
 ↓
Portal / Camera Rendering
```

The interaction subsystem remains independent from:

- `tracker.py`
- `motion.py`
- `signature_effect.py`

Do not place gesture logic inside those modules.

---

# 5. Interaction Subsystem

Use the interaction architecture introduced in Phase 0.

Conceptually:

```text
app/
├── interaction/
│   ├── hand_detector.py
│   ├── landmarks.py
│   ├── gestures.py
│   ├── interaction_state.py
│   ├── interaction_geometry.py
│   └── virtual_menu.py
```

The exact project structure should follow the existing Oculens architecture.

---

# 6. Gesture Recognition

Phase 6 uses the gestures already established in earlier phases:

```text
OPEN
PINCH
RELEASE
TWO_HAND_PRESENT
```

The primary gesture for menu interaction is:

```text
PINCH
```

Do not introduce a large gesture vocabulary yet.

---

# 7. Pinch Detection

Pinch is determined using the distance between:

```text
THUMB TIP
INDEX TIP
```

Conceptually:

```text
Thumb ●────● Index
       distance
```

Calculate:

\[
d =
\sqrt{
(x_{thumb}-x_{index})^2+
(y_{thumb}-y_{index})^2
}
\]

The distance must be normalized against an appropriate hand-size measurement so pinch detection is not strongly dependent on how close the hand is to the camera.

---

# 8. Pinch Hysteresis

Do not use a single threshold.

Use separate thresholds:

```text
PINCH_THRESHOLD
RELEASE_THRESHOLD
```

with:

```text
PINCH_THRESHOLD < RELEASE_THRESHOLD
```

Example:

```text
distance
   │
   │
   ├── RELEASE_THRESHOLD
   │
   │
   ├── PINCH_THRESHOLD
   │
   ↓
```

This prevents:

```text
PINCH
RELEASE
PINCH
RELEASE
```

from rapidly flickering when the fingers are near the boundary.

---

# 9. Gesture Confidence

Pinch should not trigger solely because one frame happens to satisfy the distance threshold.

Use temporal confirmation.

Conceptually:

```text
Frame 1 → pinch candidate
Frame 2 → pinch candidate
Frame 3 → pinch confirmed
```

The exact number of frames should be configurable.

This prevents accidental menu activation from noisy landmark detection.

---

# 10. Interaction State Machine

The required state machine is:

```text
IDLE
 ↓
HAND_DETECTED
 ↓
READY
 ↓
PINCH_CANDIDATE
 ↓
PINCHED
 ↓
SELECTED
 ↓
RELEASED
 ↓
COOLDOWN
 ↓
READY
```

---

# 11. IDLE

No usable hand is currently available.

```text
Hands:
0

Gesture:
NONE

Menu:
INACTIVE
```

The system should perform minimal interaction processing.

The normal Oculens application continues running.

---

# 12. HAND_DETECTED

A valid hand has entered the camera view.

```text
IDLE
 ↓
HAND_DETECTED
```

The system begins tracking the hand's interaction landmarks.

Do not immediately activate the menu.

---

# 13. READY

The hand has remained stable enough for interaction.

```text
HAND_DETECTED
 ↓
READY
```

At this point the user can perform a deliberate pinch.

The menu remains hidden.

---

# 14. PINCH_CANDIDATE

The thumb/index distance enters the pinch threshold.

```text
READY
 ↓
distance < pinch_threshold
 ↓
PINCH_CANDIDATE
```

The system waits for temporal confirmation.

If the fingers separate again before confirmation:

```text
PINCH_CANDIDATE
 ↓
READY
```

No action is triggered.

---

# 15. PINCHED

After sufficient confirmation:

```text
PINCH_CANDIDATE
 ↓
PINCHED
```

This becomes a confirmed interaction event.

For Phase 6:

```text
PINCHED
+
menu inactive
=
ACTIVATE MENU
```

---

# 16. Menu Activation

When a deliberate pinch is confirmed while the menu is inactive:

```text
PINCHED
 ↓
MENU ACTIVATES
```

The menu should appear near a suitable hand position without covering the user's primary interaction area unnecessarily.

The menu should not appear at an arbitrary fixed screen coordinate.

---

# 17. Menu Position

The initial menu position can be anchored to:

```text
index fingertip
```

or:

```text
hand interaction point
```

Use normalized camera coordinates.

Conceptually:

```text
             MENU
        ┌──────────────┐
        │ ORIGINAL     │
        │ GRAYSCALE    │
        │ EDGE         │
        │ COLOR MAP    │
        │ REGION       │
        │ SIGNATURE    │
        └──────────────┘
               ↑
               │
              🖐
```

The menu position should be smoothed to prevent jitter.

---

# 18. Menu Layout

The first implementation should use a simple vertical list.

```text
┌──────────────────┐
│     ORIGINAL     │
├──────────────────┤
│    GRAYSCALE     │
├──────────────────┤
│       EDGE       │
├──────────────────┤
│    COLOR MAP     │
├──────────────────┤
│      REGION      │
├──────────────────┤
│    SIGNATURE     │
└──────────────────┘
```

Do not build a complex radial menu yet.

The objective is reliable interaction, not maximum visual complexity.

---

# 19. Menu Items

The menu contains:

```text
Original
Grayscale
Edge
Color Map
Region
Signature
```

These correspond to the existing Oculens Effect Engine experiments.

Do not create duplicate effects.

---

# 20. Menu Item Representation

Create a standardized representation equivalent to:

```python
@dataclass
class MenuItem:
    id: str
    label: str
    effect_id: str
    bounds: Rect
    enabled: bool
    hovered: bool
```

The `effect_id` must map directly to the existing Effect Engine registry.

For example:

```text
SIGNATURE
    ↓
signature
    ↓
EffectEngine
```

---

# 21. Hand as Pointer

While the menu is active:

```text
INDEX TIP
    ↓
POINTER
```

The index fingertip becomes the pointer.

The pointer position is normalized:

```text
x = 0.0 → 1.0
y = 0.0 → 1.0
```

Convert it to menu-space coordinates only during hit testing.

---

# 22. Hit Testing

For every menu item:

```text
Pointer Position
       ↓
Is point inside item bounds?
       ↓
YES → HOVER
NO  → NORMAL
```

Only one menu item should normally be hovered.

If the pointer lies exactly between items:

```text
NO SELECTION
```

Do not randomly select the nearest item.

---

# 23. Hover State

When the pointer enters an item:

```text
NORMAL
 ↓
HOVERED
```

The item should receive a clear visual highlight.

For example:

```text
┌──────────────────┐
│       EDGE       │
└──────────────────┘
        ↑
      hovered
```

The highlight should be visually obvious but restrained.

---

# 24. Hover Stability

Do not instantly change selection because of a single noisy pointer frame.

Use a small temporal stabilization window.

Conceptually:

```text
Frame 1 → EDGE
Frame 2 → EDGE
Frame 3 → EDGE
      ↓
Stable Hover
```

If the pointer briefly moves across another item:

```text
EDGE
 ↓
uncertain
 ↓
EDGE
```

avoid flickering the UI excessively.

---

# 25. Selection

A hovered item becomes selectable when the user performs a deliberate pinch.

```text
HOVER
 ↓
PINCH
 ↓
SELECT
```

For example:

```text
             🖐
              ↓
        ┌───────────┐
        │   EDGE    │
        └───────────┘

              🤏
               ↓

         EDGE SELECTED
```

---

# 26. Selection Rules

A selection is valid only when:

```text
menu active
+
valid pointer
+
stable hover
+
confirmed pinch
```

If any condition is false:

```text
NO SELECTION
```

This is important for preventing accidental effect changes.

---

# 27. Effect Selection

Once an item is selected:

```text
MenuItem.effect_id
        ↓
EffectEngine.set_active_effect()
        ↓
New Effect
```

The existing Effect Engine remains responsible for the actual effect.

The interaction layer only requests the change.

---

# 28. Selection Feedback

When selected, provide a brief visual confirmation.

Example:

```text
EDGE
✓ SELECTED
```

or a short highlight pulse.

The confirmation should be brief.

Do not leave the menu permanently open after selection.

---

# 29. Menu Dismissal

After selection:

```text
SELECTED
 ↓
MENU DISAPPEARS
```

The portal/effect remains active with the newly selected effect.

The user can continue manipulating the portal normally.

---

# 30. Release State

After selection, the user should release the pinch.

```text
PINCHED
 ↓
RELEASED
```

Release is determined using the release threshold from the hysteresis system.

Do not immediately allow another selection during the same pinch.

---

# 31. Cooldown

After a selection:

```text
RELEASED
 ↓
COOLDOWN
```

During cooldown:

```text
PINCH
PINCH
PINCH
```

must not trigger another action.

After the cooldown:

```text
COOLDOWN
 ↓
READY
```

The system can accept a new interaction.

---

# 32. Why Cooldown Exists

Without cooldown:

```text
🤏
 ↓
SELECT
 ↓
still pinched
 ↓
SELECT AGAIN
 ↓
SELECT AGAIN
```

This could cause repeated unintended effect changes.

Cooldown guarantees:

```text
ONE DELIBERATE PINCH
=
ONE INTERACTION
```

---

# 33. Menu Lifecycle

The complete lifecycle is:

```text
MENU INACTIVE
      ↓
CONFIRMED PINCH
      ↓
MENU APPEARS
      ↓
HAND POINTER
      ↓
HOVER
      ↓
CONFIRMED PINCH
      ↓
EFFECT SELECTED
      ↓
MENU DISAPPEARS
      ↓
RELEASE
      ↓
COOLDOWN
      ↓
READY
```

---

# 34. Menu Activation vs Selection Pinch

The first pinch and second pinch have different purposes.

### First pinch

```text
PINCH
 ↓
ACTIVATE MENU
```

### Second pinch

```text
HOVER ITEM
 ↓
PINCH
 ↓
SELECT EFFECT
```

This distinction is critical.

A single continuous pinch must not:

```text
activate menu
AND
select an item
```

in the same interaction.

---

# 35. Pinch Release Requirement

After activating the menu, the user must release before another pinch can select an effect.

Therefore:

```text
PINCH
 ↓
MENU OPEN
 ↓
RELEASE
 ↓
MOVE POINTER
 ↓
PINCH
 ↓
SELECT
```

This makes the interaction deliberate.

---

# 36. Menu Open State

Create a separate menu state:

```python
class MenuState(Enum):
    HIDDEN = ...
    OPENING = ...
    OPEN = ...
    SELECTING = ...
    CLOSING = ...
```

The exact implementation can be simpler if the existing architecture favors fewer states.

Do not create unnecessary state complexity.

---

# 37. Interaction Context

The interaction system should expose a standardized context.

Conceptually:

```python
@dataclass
class InteractionContext:
    primary_hand: Optional[HandState]
    secondary_hand: Optional[HandState]
    gesture: GestureState
    pointer_position: Optional[tuple[float, float]]
    menu_state: MenuState
    hovered_item: Optional[str]
    selected_item: Optional[str]
    timestamp: float
```

Effects should not need to access this context directly unless a future experiment explicitly requires it.

---

# 38. Interaction → Effect Boundary

The boundary should remain:

```text
Hand
 ↓
Gesture
 ↓
Interaction
 ↓
Effect Selection Request
 ↓
Effect Engine
```

Do not make:

```text
SignatureEffect
 ↓
read hand landmarks
```

or:

```text
EffectEngine
 ↓
detect pinch
```

The interaction subsystem owns gesture interpretation.

---

# 39. Desktop UI Fallback

The existing desktop effect selector must remain functional.

If:

```text
no hand detected
```

the user can still use:

```text
[ Original ]
[ Grayscale ]
[ Edge ]
[ Color Map ]
[ Region ]
[ Signature ]
```

with the mouse.

If hand tracking fails:

```text
Gesture UI unavailable
```

but the application continues working normally.

---

# 40. Interaction Availability Indicator

The UI can expose:

```text
INTERACTION
● HAND READY
```

or:

```text
INTERACTION
○ HAND NOT DETECTED
```

Do not block the main application when hand interaction is unavailable.

---

# 41. Virtual Menu Appearance

The menu should visually belong to Oculens.

Use the existing visual language:

- dark translucent surface
- thin border
- subtle accent glow
- clear typography
- rounded but restrained geometry
- active/hover state
- enough contrast against camera content

Avoid making the menu look like a generic desktop popup.

---

# 42. Menu Placement Safety

The menu must remain visible.

If placing it near the pointer would cause it to extend beyond the camera viewport:

```text
menu near edge
      ↓
reposition / clamp
```

Never allow:

```text
menu partially outside frame
```

unless deliberately supported.

---

# 43. Menu Scale

The menu should remain usable at different camera resolutions.

Use normalized or resolution-independent dimensions.

Do not hardcode:

```text
200 × 400 pixels
```

as the only supported size.

---

# 44. High-DPI Considerations

The menu must remain crisp on high-DPI displays.

Keep:

- text readable
- hitboxes larger than visual glyphs
- UI scaling consistent

The interaction hitbox can be slightly larger than the visual item.

---

# 45. Pointer Visualization

In debug mode show:

```text
          +
         / \
        /   \
       pointer
```

or a simple cursor marker.

Also show:

```text
Pointer
X: 0.62
Y: 0.41

Hover:
EDGE

Gesture:
PINCH
```

Clean mode should use a minimal pointer or no pointer depending on the visual design.

---

# 46. Debug Telemetry

Debug mode should show:

```text
INTERACTION

Hand          RIGHT
Gesture       PINCHED
Menu          OPEN
Pointer       0.61, 0.43
Hover         EDGE
Selection     NONE
Cooldown      0 ms
```

This makes gesture failures diagnosable.

---

# 47. Interaction Timing

Track useful timings where appropriate:

```text
gesture_detection_ms
interaction_update_ms
menu_hit_test_ms
```

Do not create excessive telemetry overhead.

---

# 48. Performance

Gesture interaction must not significantly reduce Oculens responsiveness.

Avoid:

- unnecessary image copies
- Python loops over every pixel
- repeated menu allocations every frame
- expensive redraws when menu state has not changed

The menu should be represented as lightweight geometry and UI state.

---

# 49. No Gesture-Controlled Parameters

Do not implement:

```text
pinch + move
 ↓
change slider
```

yet.

Do not make:

```text
thumb/index distance
```

control effect parameters in Phase 6.

Pinch has one clear meaning:

```text
ACTION / SELECT
```

This keeps interaction predictable.

---

# 50. No Gesture-Based Portal Control Changes

Phase 6 must not alter the Phase 4 portal controls.

Two-hand geometry continues to control:

```text
position
scale
rotation
```

Gesture selection is an additional interaction mechanism.

---

# 51. Gesture Safety Rules

The following rules are mandatory.

### Rule 1

One confirmed pinch produces one action.

### Rule 2

A continuous pinch cannot produce repeated actions.

### Rule 3

Pinch must be temporally confirmed.

### Rule 4

Pinch/release hysteresis must be used.

### Rule 5

Selection requires stable hover.

### Rule 6

A selection requires the menu to be open.

### Rule 7

The user must release before another selection.

### Rule 8

Cooldown prevents immediate retriggering.

### Rule 9

Loss of hand tracking must not trigger a selection.

### Rule 10

Desktop controls remain available.

---

# 52. State Machine Verification

Test the following sequence:

```text
IDLE
 ↓
HAND_DETECTED
 ↓
READY
 ↓
PINCH_CANDIDATE
 ↓
PINCHED
 ↓
MENU OPEN
 ↓
RELEASED
 ↓
READY
 ↓
HOVER EDGE
 ↓
PINCH_CANDIDATE
 ↓
PINCHED
 ↓
EDGE SELECTED
 ↓
MENU CLOSED
 ↓
RELEASED
 ↓
COOLDOWN
 ↓
READY
```

---

# 53. False Trigger Tests

Test:

### Fast finger movement

Should not activate the menu accidentally.

### Brief pinch

Below confirmation duration:

```text
NO ACTION
```

### Threshold jitter

Should not flicker between:

```text
PINCHED
RELEASED
```

### Hand disappears during candidate state

Expected:

```text
CANCEL
```

### Hand disappears while menu is open

Expected:

```text
MENU MAY CLOSE SAFELY
```

No effect change.

---

# 54. Menu Selection Tests

Test:

```text
Hover Original
 ↓
Pinch
 ↓
Original selected
```

Then:

```text
Hover Grayscale
 ↓
Pinch
 ↓
Grayscale selected
```

Repeat for:

```text
Edge
Color Map
Region
Signature
```

---

# 55. Effect Engine Tests

Verify that selection maps correctly:

```text
"original"
    ↓
OriginalEffect

"grayscale"
    ↓
GrayscaleEffect

"edge"
    ↓
EdgeEffect

"color_map"
    ↓
ColorMapEffect

"region"
    ↓
RegionEffect

"signature"
    ↓
SignatureEffect
```

Do not duplicate effects inside the interaction subsystem.

---

# 56. Manual Verification

Launch:

```bash
python main.py
```

Enable hand interaction.

---

## Test 1 — Hand Detection

Place one hand in frame.

Expected:

```text
HAND READY
```

No menu should appear automatically.

---

## Test 2 — Pinch

Perform a deliberate pinch.

Expected:

```text
MENU APPEARS
```

No effect should change yet.

---

## Test 3 — Release

Release the pinch.

Expected:

```text
MENU REMAINS OPEN
```

The user can now move the pointer.

---

## Test 4 — Hover

Move index fingertip over:

```text
EDGE
```

Expected:

```text
EDGE HIGHLIGHTED
```

No effect change yet.

---

## Test 5 — Select

Pinch while hovering Edge.

Expected:

```text
EDGE SELECTED
MENU DISAPPEARS
```

---

## Test 6 — Cooldown

Immediately pinch again.

Expected:

```text
NO SECOND ACTION
```

---

## Test 7 — New Selection

Release and wait for cooldown.

Then:

```text
PINCH
 ↓
MENU
 ↓
HOVER SIGNATURE
 ↓
PINCH
```

Expected:

```text
SIGNATURE SELECTED
```

---

# 57. Interaction With Hand Portal

Phase 6 must work together with Phase 4 and Phase 5.

The complete experience becomes:

```text
Two Hands
    ↓
Portal
    ↓
One Hand Pinch
    ↓
Effect Menu
    ↓
Index Pointer
    ↓
Effect Hover
    ↓
Pinch
    ↓
Effect Selection
    ↓
Portal Updates
```

The portal remains active while the effect is selected.

---

# 58. Example Final Interaction

The intended experience:

```text
🖐️                 🖐️
 ●─────────────────●
 │                 │
 │     PORTAL      │
 │                 │
 └─────────────────┘
          +
         🤏
          ↓
   ┌──────────────┐
   │ ORIGINAL     │
   │ GRAYSCALE    │
   │ EDGE         │
   │ COLOR MAP    │
   │ REGION       │
   │ SIGNATURE    │
   └──────────────┘
          ↑
         🖐
          ↓
        EDGE
          ↓
         🤏
          ↓
    EDGE SELECTED
          ↓
       MENU CLOSE
          ↓
      PORTAL = EDGE
```

This is the first complete gesture-driven interaction loop.

---

# 59. Automated Tests

Add tests for:

```text
test_pinch_threshold
test_pinch_hysteresis
test_pinch_confirmation
test_pinch_release
test_interaction_state_machine
test_interaction_cooldown
test_menu_activation
test_menu_dismissal
test_menu_hit_testing
test_hover_stability
test_effect_selection
test_selection_requires_pinch
test_selection_requires_hover
test_single_action_per_pinch
test_hand_loss_cancels_candidate
test_hand_loss_does_not_select
test_effect_mapping
```

All existing Oculens tests must continue passing.

---

# 60. Definition of Done

Phase 6 is complete when:

- [ ] Pinch detection is reliable.
- [ ] Pinch hysteresis works.
- [ ] Pinch confirmation works.
- [ ] Interaction state machine works.
- [ ] Menu activates from a deliberate pinch.
- [ ] Menu does not activate accidentally.
- [ ] Menu contains all six existing effects.
- [ ] Hand acts as pointer.
- [ ] Pointer uses normalized coordinates.
- [ ] Menu hit testing works.
- [ ] Hover highlighting works.
- [ ] Hover is temporally stable.
- [ ] Pinch selects the hovered effect.
- [ ] Continuous pinch cannot repeatedly select.
- [ ] Release is required before another selection.
- [ ] Cooldown works.
- [ ] Menu disappears after selection.
- [ ] Effect Engine receives the correct effect selection request.
- [ ] Existing effects remain unchanged.
- [ ] Portal remains active during effect selection.
- [ ] Desktop controls remain functional.
- [ ] Hand tracking failure does not crash the application.
- [ ] Debug interaction telemetry works.
- [ ] Clean mode remains visually clean.
- [ ] Automated tests pass.
- [ ] Real-camera manual testing succeeds.

---

# 61. Exit Condition

At the end of Phase 6, Oculens supports:

```text
HAND
 ↓
PINCH
 ↓
MENU
 ↓
POINT
 ↓
HOVER
 ↓
PINCH
 ↓
SELECT
 ↓
EFFECT ENGINE
 ↓
PORTAL
```

The user no longer needs to reach for the desktop effect selector for basic experiment switching.

The traditional UI remains available as the reliable fallback.

The key achievement is:

> **Oculens can now interpret a deliberate hand gesture as an actual computer interaction.**

This establishes the foundation for future spatial interaction without prematurely replacing the reliable desktop interface.

