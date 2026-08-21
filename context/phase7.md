# `PHASE_7_SPATIAL_INTERACTION_AND_HAND_CONTROLLED_PARAMETERS.md`

```md
# Oculens — Phase 7: Spatial Interaction & Hand-Controlled Parameters

## Status

Completed

## Phase Objective

Phase 7 expands Oculens from **gesture-controlled effect selection** into a more expressive spatial interaction system.

Phase 6 established:

HAND
 ↓
PINCH
 ↓
VIRTUAL MENU
 ↓
POINT
 ↓
PINCH
 ↓
SELECT EFFECT

Phase 7 extends this into:

HAND
 ↓
GESTURE
 ↓
SPATIAL UI
 ↓
GRAB / DRAG / RELEASE
 ↓
PARAMETER CONTROL
 ↓
EFFECT ENGINE

The goal is to allow the user to manipulate selected effect parameters directly inside the camera view.

The physical desktop UI remains available as a reliable fallback.

---

# 1. Core Experience

The user should be able to control an effect parameter using hand movement.

Example:

```text
SIGNATURE EFFECT
      ↓
HAND DETECTED
      ↓
PINCH
      ↓
PARAMETER HANDLE ACTIVATES
      ↓
MOVE HAND
      ↓
VALUE CHANGES
      ↓
RELEASE
      ↓
VALUE LOCKED
```

For example:

```text
          SIGNATURE

     Glow Intensity

0.0 ─────────●──────── 1.0
             ↑
           🖐️🤏
```

Moving the hand:

```text
←──────────────→
```

changes the parameter continuously.

---

# 2. Important Design Principle

Do not turn the entire Oculens interface into gesture controls.

Phase 7 introduces **spatial parameter manipulation**, not a complete replacement for the desktop UI.

The system remains:

```text
                 OCULENS
                    │
        ┌───────────┴───────────┐
        │                       │
   Desktop UI              Spatial UI
        │                       │
      Mouse                   Hand
        │                       │
        └───────────┬───────────┘
                    ↓
              Effect Engine
```

Both interfaces must modify the same underlying effect parameters.

---

# 3. Scope

Phase 7 includes:

- spatial parameter controls
- pinch-to-grab
- hand-controlled sliders
- parameter handles
- normalized parameter mapping
- drag interaction
- release interaction
- parameter clamping
- interaction smoothing
- parameter visualization
- effect-specific spatial controls
- gesture safety
- interaction feedback
- debug telemetry
- automated tests
- manual verification

Phase 7 does NOT include:

- full spatial desktop replacement
- complex 3D interfaces
- hand-controlled application settings
- arbitrary gesture scripting
- voice interaction
- multi-user interaction
- 3D hand physics
- gesture-controlled operating-system actions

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
Spatial UI
 ↓
Parameter Interaction
 ↓
Parameter Update
 ↓
Effect Engine
 ↓
Renderer
```

The important boundary is:

```text
HAND
 ↓
INTERACTION
 ↓
PARAMETER UPDATE
 ↓
EFFECT ENGINE
```

The effect itself does not detect hands.

---

# 5. New Interaction Components

Extend the Phase 6 interaction subsystem.

Conceptually:

```text
app/
└── interaction/
    ├── hand_detector.py
    ├── landmarks.py
    ├── gestures.py
    ├── interaction_state.py
    ├── interaction_geometry.py
    ├── virtual_menu.py
    ├── spatial_controls.py
    └── parameter_mapper.py
```

Use the existing project conventions if equivalent modules already exist.

Do not create duplicate systems.

---

# 6. Spatial Parameter Control

A spatial parameter control represents one effect parameter visually.

Conceptually:

```text
ParameterControl
├── parameter_id
├── label
├── minimum
├── maximum
├── value
├── position
├── size
├── orientation
├── active
└── interaction_state
```

Example:

```text
Glow Intensity

0.0 ──────────────── 1.0
              ●
             0.72
```

---

# 7. Parameter Mapping

The interaction system must convert hand position into a parameter value.

For a horizontal control:

```text
left edge  → minimum
right edge → maximum
```

Mathematically:

\[
t =
\frac{x-x_{min}}
{x_{max}-x_{min}}
\]

Clamp:

\[
t = \max(0,\min(1,t))
\]

Then:

\[
value =
min+t(max-min)
\]

The mapping must be independent of camera resolution.

---

# 8. Normalized Coordinates

Spatial controls should operate primarily in normalized coordinates:

```text
x = 0.0 → 1.0
y = 0.0 → 1.0
```

This allows the same interaction layout to work across:

- 640×480
- 1280×720
- 1920×1080
- different preview sizes

Do not hardcode camera-pixel positions.

---

# 9. Parameter Types

Phase 7 should support the parameter types already used by the Effect Engine:

```text
FLOAT
INTEGER
BOOLEAN
ENUM
```

However, spatial manipulation should initially focus on:

```text
FLOAT
INTEGER
```

Boolean and enum controls require different interaction patterns and should be introduced carefully.

---

# 10. First Spatial Control — Slider

The first control should be a slider.

Example:

```text
┌──────────────────────────────────┐
│ Glow Intensity                   │
│                                  │
│ 0.0 ─────────●────────────── 1.0 │
│              0.72                │
└──────────────────────────────────┘
```

The hand interacts with the slider handle.

---

# 11. Slider Interaction

The interaction sequence:

```text
READY
 ↓
HAND POINTER
 ↓
MOVE OVER HANDLE
 ↓
PINCH
 ↓
GRABBED
 ↓
MOVE HAND
 ↓
PARAMETER UPDATES
 ↓
RELEASE
 ↓
RELEASED
```

The parameter must not change simply because the hand is nearby.

A deliberate grab is required.

---

# 12. Grab State

Introduce:

```text
PARAMETER_HOVER
PARAMETER_CANDIDATE
PARAMETER_GRABBED
PARAMETER_DRAGGING
PARAMETER_RELEASED
```

The exact state names may be integrated into the existing interaction state machine.

The important behavior is:

```text
Hover
 ↓
Pinch
 ↓
Grab
 ↓
Move
 ↓
Release
```

---

# 13. Parameter Hover

When the index fingertip enters the interactive handle area:

```text
NORMAL
 ↓
HOVER
```

The handle should visually indicate that it can be grabbed.

Example:

```text
0.0 ──────── ◉ ───────── 1.0
             ↑
           HOVER
```

---

# 14. Grab Confirmation

A single noisy pinch must not grab the control.

Use the Phase 6 pinch confirmation system:

```text
PINCH_CANDIDATE
 ↓
temporal confirmation
 ↓
PINCHED
```

Then:

```text
PINCHED + HANDLE_HOVER
 ↓
GRABBED
```

---

# 15. Dragging

Once grabbed, the hand becomes attached to the parameter handle.

Important:

The system should use **relative interaction** where appropriate rather than causing sudden jumps.

For example:

```text
Handle value = 0.50

User grabs handle at:
0.52

Then moves hand:
0.60

Parameter follows:
0.58
```

Do not immediately jump the parameter to an unrelated value because of a small coordinate mismatch.

---

# 16. Release

When the pinch ends:

```text
DRAGGING
 ↓
RELEASED
```

The parameter remains at its latest value.

No automatic reset.

---

# 17. Parameter Clamping

Every parameter update must respect the Effect Engine's declared range.

Example:

```text
Glow:
0.0 → 1.0
```

If the hand moves beyond the slider:

```text
x < minimum
```

then:

```text
value = minimum
```

If:

```text
x > maximum
```

then:

```text
value = maximum
```

Never allow invalid parameter values to reach an effect.

---

# 18. Parameter Smoothing

Hand landmarks naturally contain small amounts of noise.

Therefore parameter movement should be smoothed.

Conceptually:

\[
V_{smooth}
=
\alpha V_{new}
+
(1-\alpha)V_{previous}
\]

The smoothing should be responsive enough that the control does not feel delayed.

Avoid excessive smoothing.

The interaction should feel:

```text
HAND MOVES
 ↓
CONTROL MOVES
 ↓
PARAMETER CHANGES
```

almost immediately.

---

# 19. Dead Zone

A small dead zone can prevent micro-movements from constantly changing the value.

Example:

```text
Tiny hand movement
       ↓
ignored
```

But:

```text
Intentional movement
       ↓
parameter updates
```

The dead zone should be small and configurable.

---

# 20. Interaction Feedback

While grabbing a parameter:

```text
┌──────────────────────────────┐
│ Glow Intensity               │
│                              │
│ 0.0 ─────────●────────── 1.0 │
│              0.73            │
│                              │
│          GRABBED             │
└──────────────────────────────┘
```

The control should visually communicate:

- hover
- grabbed
- dragging
- release

---

# 21. Parameter Value Display

Always show the current value.

Examples:

```text
Glow Intensity
0.73
```

or:

```text
Grid Density
6
```

The value should update in real time.

This is important because the user needs visual confirmation that the gesture is actually controlling the parameter.

---

# 22. Effect-Specific Controls

Do not expose every possible parameter simultaneously.

Show only parameters belonging to the active effect.

Example:

```text
SIGNATURE
────────────────────────

Motion Sensitivity
0.0 ─────●──────── 3.0

Geometry Scale
0.5 ───────●────── 2.0

Grid Density
2 ─────────●────── 12

Glow
0.0 ─────────●──── 1.0
```

---

# 23. Signature Effect Controls

Phase 7 should support spatial control of the existing Signature parameters:

```text
motion_sensitivity
geometry_scale
grid_density
glow_intensity
trail_persistence
```

Do not add unrelated Signature parameters merely to make the UI larger.

---

# 24. Region Effect Controls

Support the numeric parameters:

```text
pixel_size
feather_radius
```

where those parameters already exist.

For enum modes:

```text
Pixelate
Invert
Edge
Color Pop
```

do not use a continuous slider.

Use the Phase 6 virtual menu or another deliberate selection mechanism.

---

# 25. Edge Effect Controls

Numeric parameters may include:

```text
threshold1
threshold2
```

Map them to spatial sliders.

For example:

```text
Threshold 1
10 ─────────●──────── 200

Threshold 2
50 ─────────────●──── 300
```

---

# 26. Grayscale Effect Controls

Support:

```text
intensity
```

as a spatial slider.

Example:

```text
Intensity

0.0 ───────────●──── 1.0
```

Tint remains an enum selection and should continue using the virtual selection interface.

---

# 27. Color Map Controls

Support:

```text
blend
brightness
contrast
```

as numeric controls if those parameters exist in the current implementation.

Colormap selection remains an enum interaction.

---

# 28. Spatial Control Layout

The first implementation should use a compact floating panel.

Example:

```text
                 CAMERA

          ┌─────────────────────┐
          │ SIGNATURE           │
          │                     │
          │ Glow                │
          │ 0 ───────●──── 1    │
          │                     │
          │ Motion              │
          │ 0 ───●───────── 3   │
          │                     │
          │ Scale               │
          │ 0.5 ─────●──── 2.0  │
          └─────────────────────┘

                     🖐
```

Do not build a full virtual desktop.

---

# 29. Spatial Panel Placement

The panel may initially appear:

- near the active hand
- near the selected portal
- or in a stable predefined region

The choice should prioritize:

1. Visibility
2. Accessibility
3. Not covering the target
4. Not blocking the main visual output

If dynamic placement becomes unstable, prefer a stable anchored location.

---

# 30. Two-Hand Interaction

Phase 7 should preserve the two-hand portal interaction.

The systems become independent:

```text
Two Hands
 ↓
Portal Geometry
```

while:

```text
One Hand
 ↓
Gesture Interaction
 ↓
Parameter Control
```

The systems must not fight over the same landmarks unnecessarily.

---

# 31. Interaction Priority

When multiple interactions are possible, use a clear priority order.

Recommended:

```text
1. Active parameter grab
2. Active menu selection
3. Portal manipulation
4. General pointer movement
```

Once a parameter has been grabbed:

```text
parameter interaction owns the pointer
```

until release.

This prevents the same hand movement from simultaneously:

- changing a parameter
- moving a portal
- selecting a menu item

---

# 32. Interaction Ownership

Represent which subsystem currently owns the hand.

Conceptually:

```python
InteractionOwner:
    NONE
    MENU
    PARAMETER
    PORTAL
```

Example:

```text
PARAMETER
 ↓
hand movement
 ↓
parameter only
```

Do not allow competing interactions during an active grab.

---

# 33. Interaction Context Extension

Extend `InteractionContext`:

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

    parameter_id: Optional[str]
    parameter_value: Optional[float]
    parameter_state: Optional[str]

    owner: InteractionOwner

    timestamp: float
```

Keep the context lightweight.

---

# 34. Parameter Update Interface

The interaction subsystem should not directly modify internal effect fields.

Use a clean interface:

```text
Interaction
 ↓
Parameter Update Request
 ↓
Effect Engine
 ↓
Effect Parameter
```

Conceptually:

```python
effect_engine.set_parameter(
    effect_id,
    parameter_id,
    value
)
```

The Effect Engine remains responsible for:

- validation
- clamping
- type conversion
- notifying the active effect

---

# 35. Desktop UI Synchronization

This is critical.

If the user changes:

```text
Glow = 0.75
```

with the hand, the physical desktop slider must also show:

```text
0.75
```

If the user changes it with the mouse:

```text
Glow = 0.40
```

the spatial control must update to:

```text
0.40
```

There must be **one source of truth** for parameter values.

Do not create separate gesture and desktop parameter stores.

---

# 36. Parameter Source

The Effect Engine remains the authoritative source.

```text
                 ┌──────────────┐
Mouse ──────────→│              │
                 │ Effect Engine│
Hand ───────────→│              │
                 └──────┬───────┘
                        ↓
                  Current Value
                        ↓
              ┌─────────┴─────────┐
              ↓                   ↓
        Desktop Slider       Spatial Slider
```

---

# 37. Interaction Modes

The user should be able to use:

### Desktop Mode

```text
Mouse + Keyboard
```

### Gesture Mode

```text
Hand
```

### Hybrid Mode

```text
Mouse + Hand
```

Hybrid mode is the default.

Do not force the user into gesture-only operation.

---

# 38. Gesture Enable / Disable

Add an interaction setting:

```text
Hand Interaction
[ ON ]
```

If disabled:

```text
No gesture processing
```

but normal camera/effect functionality continues.

This is useful for:

- performance
- debugging
- users who prefer mouse interaction

---

# 39. Performance

Hand tracking can be computationally expensive.

Phase 7 must maintain the performance philosophy of Oculens:

```text
Fresh frames
Low latency
Bounded memory
No stale queues
Measured performance
```

Do not process unnecessary frames.

---

# 40. Interaction Processing Frequency

Where appropriate:

```text
Hand Detection
 ↓
Interaction Update
 ↓
Parameter Mapping
```

can run at a controlled frequency.

However, parameter dragging should remain responsive.

Do not reduce update frequency so far that the control feels laggy.

---

# 41. No Full-Frame Copies

Spatial controls are UI overlays.

Do not create unnecessary full-resolution copies of the camera frame merely to draw a slider.

Use the existing rendering/UI architecture.

---

# 42. Clean Mode

In clean mode:

- spatial controls should be subtle
- avoid excessive debug information
- only show the controls required for the current interaction
- do not permanently cover the camera view

The user should still feel that the camera output is the primary visual.

---

# 43. Debug Mode

Debug mode should expose:

```text
INTERACTION

Owner:
PARAMETER

Parameter:
glow_intensity

Value:
0.73

Pointer:
0.62, 0.41

Pinch:
PINCHED

Grab:
ACTIVE

Mapping:
0.0 → 1.0
```

This makes parameter interaction failures diagnosable.

---

# 44. Visual Feedback States

Use distinct visual states:

```text
NORMAL
HOVER
PINCH CANDIDATE
GRABBED
DRAGGING
RELEASED
```

Do not rely exclusively on color.

Use combinations of:

- glow
- border
- size
- pointer indicator
- value display

---

# 45. Prevent Accidental Parameter Changes

Parameter manipulation should require:

```text
HAND
+
POINTER OVER CONTROL
+
CONFIRMED PINCH
```

Simply moving the hand over the slider must not modify the value.

---

# 46. Prevent Accidental Selection During Drag

While:

```text
owner == PARAMETER
```

the effect-selection menu must not activate.

Likewise:

```text
owner == MENU
```

parameter controls must not react.

This prevents interaction conflicts.

---

# 47. Release Safety

If the hand disappears while dragging:

```text
HAND LOST
 ↓
CANCEL ACTIVE GRAB
```

The current parameter value remains at its last valid value.

Do not reset the parameter.

Do not create a second action.

---

# 48. Hand Reacquisition

When the hand returns:

```text
HAND LOST
 ↓
HAND DETECTED
 ↓
READY
```

The previous parameter must not automatically become grabbed.

The user must perform a new deliberate pinch.

---

# 49. Parameter History

Do not implement undo/redo yet.

Phase 7 only needs:

```text
Current Value
```

Future versions may introduce:

```text
Undo
Redo
Presets
Parameter Snapshots
```

---

# 50. Presets

Do not build a preset system in Phase 7.

Spatial controls modify the currently active effect.

---

# 51. Boolean Parameters

Boolean parameters should not be controlled by continuous dragging.

If needed, use:

```text
PINCH
 ↓
TOGGLE
```

Example:

```text
Overlay
[ OFF ]

Pinch
 ↓

Overlay
[ ON ]
```

This should be implemented only where a real MVP effect parameter requires it.

---

# 52. Enum Parameters

Enums continue to use discrete selection.

For example:

```text
Colormap:
Inferno
Viridis
Ocean
Jet
```

Use:

```text
Virtual Menu
 ↓
Hover
 ↓
Pinch
 ↓
Select
```

Do not map an enum to an arbitrary slider.

---

# 53. Spatial UI Composition

The spatial interface should visually integrate with the existing Oculens aesthetic:

- dark translucent panels
- restrained cyan/green accent
- subtle glow
- crisp typography
- clear active state
- minimal clutter

Avoid:

- oversized UI
- excessive neon
- unnecessary animations
- visual noise

The camera content remains the hero.

---

# 54. Animation

Parameter interaction can use subtle animation:

```text
Hover
 ↓
soft highlight
```

```text
Grab
 ↓
slight glow increase
```

```text
Release
 ↓
short confirmation pulse
```

Animations must never introduce meaningful interaction latency.

---

# 55. Parameter Control Position Smoothing

If the spatial panel follows the hand, smooth its movement.

Use:

\[
P_{smooth}
=
\alpha P_{new}
+
(1-\alpha)P_{previous}
\]

Prevent the panel from jumping due to one noisy landmark frame.

---

# 56. Parameter Handle Position

The visual handle should always correspond to the actual parameter value.

If:

```text
value = 0.75
```

then:

```text
handle_position = 75%
```

This remains true regardless of whether the value was changed through:

- mouse
- keyboard
- hand

---

# 57. Parameter Mapping Tests

Test:

```text
x = minimum
→ minimum value

x = midpoint
→ midpoint value

x = maximum
→ maximum value

x < minimum
→ clamped minimum

x > maximum
→ clamped maximum
```

Also test reversed orientation if the control supports vertical sliders.

---

# 58. Interaction Tests

Add tests for:

```text
test_parameter_hover
test_parameter_grab
test_parameter_drag
test_parameter_release
test_parameter_clamping
test_parameter_mapping
test_parameter_smoothing
test_parameter_owner_lock
test_hand_loss_during_drag
test_no_change_without_pinch
test_single_drag_per_pinch
```

---

# 59. Synchronization Tests

Test:

```text
Mouse changes value
 ↓
Spatial control updates
```

and:

```text
Hand changes value
 ↓
Desktop control updates
```

The final values must match.

---

# 60. Effect Integration Tests

For each numeric parameter:

```text
Spatial Input
 ↓
EffectEngine
 ↓
Parameter
 ↓
Effect Output
```

Verify that changing the parameter produces an actual visual change.

Do not merely test that the UI label changed.

---

# 61. Manual Verification

Launch:

```bash
python main.py
```

Select:

```text
Signature
```

---

## Test 1 — Spatial Controls

Open the spatial control panel.

Expected:

```text
Signature
Glow
Motion
Scale
Grid
Trail
```

Only parameters actually available in the implementation should appear.

---

## Test 2 — Hover

Move the index fingertip over:

```text
Glow
```

Expected:

```text
Glow control highlights
```

Value must not change.

---

## Test 3 — Grab

Pinch while hovering Glow.

Expected:

```text
Glow = GRABBED
```

---

## Test 4 — Drag

Move the hand horizontally.

Expected:

```text
Hand moves
 ↓
Slider moves
 ↓
Value changes
 ↓
Signature visual changes
```

---

## Test 5 — Release

Release pinch.

Expected:

```text
Parameter stops changing
```

The value remains where it was left.

---

## Test 6 — Desktop Synchronization

Move the physical mouse slider.

Expected:

```text
Spatial slider updates
```

---

## Test 7 — Hand Synchronization

Move the spatial control again.

Expected:

```text
Desktop slider updates
```

---

# 62. Interaction With Phase 6 Menu

Phase 6 remains intact.

Example:

```text
PINCH
 ↓
MENU
 ↓
HOVER SIGNATURE
 ↓
PINCH
 ↓
SIGNATURE SELECTED
 ↓
MENU CLOSES
 ↓
SPATIAL PARAMETERS AVAILABLE
```

The two systems form one interaction flow.

---

# 63. Complete Phase 7 Experience

The intended interaction becomes:

```text
Two Hands
    ↓
Portal
    ↓
Pinch
    ↓
Effect Menu
    ↓
Select Signature
    ↓
Spatial Controls
    ↓
Point at Glow
    ↓
Pinch
    ↓
Grab
    ↓
Move Hand
    ↓
Glow Changes
    ↓
Release
    ↓
Pinch another control
    ↓
Modify Motion Sensitivity
```

This creates a true hand-driven visual laboratory workflow.

---

# 64. Future Extension

Phase 7 establishes the foundation for future:

- gesture-controlled parameters
- spatial sliders
- spatial toggles
- spatial color selection
- gesture presets
- parameter gestures
- two-hand parameter manipulation
- gesture macros
- spatial effect graphs

Do not implement those prematurely.

---

# 65. Explicit Out-of-Scope

Do NOT implement:

- full spatial operating system
- gesture-controlled windows
- gesture-controlled OS mouse
- voice control
- eye tracking
- 3D UI
- AR headset support
- multiplayer
- cloud processing
- gesture recording
- gesture macros
- custom gesture creation
- complex spatial menus
- physics-based UI

---

# 66. Definition of Done

Phase 7 is complete when:

- [x] Spatial parameter controls exist.
- [x] Numeric effect parameters can be manipulated by hand.
- [x] Pinch-to-grab works reliably.
- [x] Dragging changes parameters in real time.
- [x] Release locks the value.
- [x] Parameters remain within valid ranges.
- [x] Parameter movement is smoothed.
- [x] No parameter changes occur without deliberate grab.
- [x] Active parameter interaction owns the hand.
- [x] Menu interaction cannot conflict with parameter dragging.
- [x] Hand loss safely releases the interaction.
- [x] Desktop and spatial controls stay synchronized.
- [x] Effect Engine remains the single source of truth.
- [x] Signature parameters can be manipulated spatially.
- [x] Region/Edge/Grayscale/Color Map numeric parameters are supported where applicable.
- [x] Enum parameters continue using discrete selection.
- [x] Existing portal interaction remains functional.
- [x] Clean mode remains visually usable.
- [x] Debug mode exposes interaction telemetry.
- [x] Automated tests pass.
- [x] Real-camera manual testing succeeds.

---

# 67. Exit Condition

At the end of Phase 7, Oculens can perform:

```text
SEE
 ↓
UNDERSTAND
 ↓
GESTURE
 ↓
SELECT
 ↓
GRAB
 ↓
MANIPULATE
 ↓
TRANSFORM
 ↓
RESPOND
```

The user is no longer limited to choosing an effect with a gesture.

They can now **directly manipulate the visual system itself using their hands**.

The desktop UI remains available as the reliable control surface.

---

# NEXT

## PHASE 8 — ADVANCED TWO-HAND SPATIAL CONTROL

Potential direction:

```text
Two Hands
 ↓
Portal
 ↓
Pinch / Grab
 ↓
Spatial Manipulation
 ↓
Effect Parameters
 ↓
Multi-dimensional Interaction
```

Potential capabilities include two-hand parameter control, portal-linked controls, gesture-based transformations, and richer spatial interaction.
```