# Oculens — Phase 10: Spatial Interaction Lab

```md
# Oculens — Phase 10: Spatial Interaction Lab

## Status

Planned

---

# Phase Objective

Phase 10 turns Oculens from a collection of increasingly advanced experiments into a **reusable spatial interaction laboratory**.

Up to Phase 9, Oculens has evolved through:

```text
CAMERA
 ↓
FACE VISION
 ↓
HAND VISION
 ↓
GESTURES
 ↓
VIRTUAL GEOMETRY
 ↓
HAND PORTAL
 ↓
EFFECT ENGINE
 ↓
GESTURE-CONTROLLED UI
 ↓
TWO-HAND TRANSFORMATION
 ↓
VISION-DRIVEN EFFECTS
```

Phase 10 introduces the next architectural layer:

```text
VISION
 ↓
INTERACTION
 ↓
SPATIAL OBJECTS
 ↓
SPATIAL BEHAVIORS
 ↓
INTERACTION RULES
 ↓
EFFECTS
 ↓
RENDERING
```

The goal is to allow Oculens to contain **multiple virtual interactive objects** without rewriting the underlying vision or interaction systems.

---

# 1. Core Idea

Instead of thinking:

```text
HAND
 ↓
ONE PORTAL
 ↓
ONE EFFECT
```

Oculens should begin thinking:

```text
HAND
 ↓
INTERACTION WORLD
 ↓
┌──────────────┐
│ PORTAL       │
├──────────────┤
│ FIELD        │
├──────────────┤
│ CONTROL      │
├──────────────┤
│ PARTICLE     │
└──────────────┘
```

Each object can have:

- position
- size
- rotation
- visibility
- interaction state
- visual appearance
- behavior
- interaction rules

---

# 2. Important Principle

Phase 10 is **not** about building a game engine.

It is about creating a lightweight spatial abstraction specifically for Oculens.

Do NOT introduce:

- Unity
- Unreal
- Godot
- full ECS architecture
- physics engine
- 3D scene graph
- complex scripting language

The system should remain lightweight and Python-native.

---

# 3. Spatial World

Introduce:

```text
SpatialWorld
```

Conceptually:

```python
class SpatialWorld:
    objects
    active_object
    interaction_state
    timestamp
```

The world owns spatial objects.

It does not own:

- camera capture
- hand detection
- gesture recognition
- image processing

---

# 4. Spatial Object

Introduce a standardized object representation.

```python
@dataclass
class SpatialObject:
    id: str
    object_type: str

    position: Point
    size: Size
    rotation_deg: float

    visible: bool
    enabled: bool

    interaction_enabled: bool

    z_index: int

    visual_state: dict
```

The exact model can follow existing Oculens dataclass conventions.

---

# 5. Object Types

Initial object types:

```text
PORTAL
CONTROL
FIELD
PARTICLE_EMITTER
OVERLAY
```

Do not implement every type immediately.

Start with:

```text
PORTAL
CONTROL
```

and expand only when the abstraction is proven useful.

---

# 6. Spatial Object Lifecycle

Each object should support:

```text
CREATE
 ↓
INITIALIZE
 ↓
ACTIVE
 ↓
INTERACTING
 ↓
IDLE
 ↓
HIDDEN / DISABLED
 ↓
DESTROY
```

Objects should not need to know how hands are detected.

---

# 7. Spatial Object Transform

Each object should support:

```text
POSITION
SCALE
ROTATION
```

Conceptually:

```text
Transform
├── position
├── scale
└── rotation
```

This should reuse the existing Phase 8 geometry logic.

Do not duplicate transformation mathematics inside every object.

---

# 8. Spatial Coordinates

The spatial world should use normalized coordinates:

```text
x ∈ [0,1]
y ∈ [0,1]
```

This keeps objects independent from camera resolution.

For example:

```text
(0.5, 0.5)
```

represents the center of the camera regardless of whether the source is:

```text
640×480
1280×720
1920×1080
```

---

# 9. Coordinate Conversion

Centralize:

```text
Normalized
 ↓
Camera Pixel
 ↓
Display Pixel
```

and:

```text
Display Pixel
 ↓
Camera Pixel
 ↓
Normalized
```

Do not implement separate coordinate conversions inside UI widgets or effects.

---

# 10. Spatial Object Geometry

Each object should be able to provide:

```text
bounds
center
corners
quad
hit region
```

For example:

```text
P0 ───────── P1
│             │
│    OBJECT   │
│             │
P3 ───────── P2
```

The geometry should account for:

- position
- scale
- rotation
- aspect ratio

---

# 11. Spatial Hit Testing

The interaction system needs to determine:

> Is the user's interaction currently targeting this object?

Initially support:

```text
rectangle
rotated rectangle
quad
```

A hand point can then be tested against the object's interaction region.

---

# 12. Object Interaction

Objects can declare:

```python
interaction_enabled = True
```

and optionally:

```text
supports_translate
supports_scale
supports_rotate
supports_grab
supports_pinch
```

Example:

```text
PORTAL
✓ translate
✓ scale
✓ rotate
✓ grab

CONTROL
✓ hover
✓ pinch
✗ rotate
✗ scale
```

---

# 13. Interaction Capabilities

Introduce explicit capabilities rather than hardcoding behavior.

Conceptually:

```python
InteractionCapabilities(
    hover=True,
    grab=True,
    translate=True,
    scale=False,
    rotate=False,
    pinch=True,
)
```

This lets the interaction system determine what an object can do.

---

# 14. Object Ownership

The existing interaction ownership model becomes object-aware.

Instead of:

```text
OWNER = PORTAL
```

use:

```text
OWNER = SpatialObject("portal_01")
```

The interaction system knows:

```text
who owns the interaction
```

and:

```text
what operation is active
```

---

# 15. Interaction Operation

Introduce:

```text
HOVER
GRAB
TRANSLATE
SCALE
ROTATE
PINCH
```

An interaction can therefore be represented as:

```python
InteractionSession(
    owner_id="portal_01",
    operation=TRANSLATE,
    hand_ids=[left, right],
)
```

---

# 16. Interaction Session

The session stores:

```text
owner
operation
hands
initial geometry
current geometry
timestamp
```

This extends the baseline architecture already established in Phase 8.

---

# 17. Interaction Session Lifecycle

```text
NO INTERACTION
      ↓
TARGET DETECTED
      ↓
INTERACTION CANDIDATE
      ↓
INTERACTION START
      ↓
ACTIVE
      ↓
UPDATE
      ↓
RELEASE
      ↓
COOLDOWN
      ↓
IDLE
```

The existing safety mechanisms remain mandatory.

---

# 18. Multiple Objects

The world may contain:

```text
portal_01
portal_02
control_01
field_01
```

The interaction system must determine which object receives input.

Do not allow multiple objects to react to the same hand unintentionally.

---

# 19. Object Priority

Use:

```text
1. Currently owned object
2. Explicitly active object
3. Object under interaction point
4. Highest z-index
5. No target
```

Once an interaction starts, ownership remains locked.

---

# 20. Z-Ordering

Spatial objects need a deterministic visual order.

Example:

```text
background
 ↓
field
 ↓
portal
 ↓
controls
 ↓
debug
```

Use:

```text
z_index
```

for ordering.

Do not rely on dictionary insertion order.

---

# 21. Spatial Layers

Introduce lightweight layers:

```text
BACKGROUND
WORLD
INTERACTION
OVERLAY
DEBUG
```

This provides a clean rendering order.

---

# 22. Rendering Architecture

The rendering flow becomes:

```text
Camera Frame
 ↓
World Objects
 ↓
Object Effects
 ↓
Compositing
 ↓
Interaction Feedback
 ↓
Debug Overlay
 ↓
PySide6 Display
```

The renderer remains responsible for final image construction.

---

# 23. Object Rendering Contract

Each spatial object should expose enough information for rendering without knowing the UI implementation.

Conceptually:

```python
render_state = object.get_render_state()
```

Containing:

```text
geometry
visual properties
opacity
effect state
z-index
```

---

# 24. Object Behavior

Spatial objects can optionally have behavior.

Examples:

```text
Portal
 ↓
renders effect

Particle Emitter
 ↓
creates particles

Field
 ↓
responds to movement

Control
 ↓
changes parameter
```

Behavior should remain modular.

---

# 25. Behavior Interface

Conceptually:

```python
class SpatialBehavior:
    def update(context):
        ...
```

The behavior receives:

```text
time
object state
interaction state
vision state
```

and updates the object's visual/interaction state.

---

# 26. Do Not Mix Behavior With Detection

A spatial behavior must NOT call:

```text
cv2.VideoCapture
FaceDetector
HandDetector
```

Vision produces information.

Spatial behavior consumes information.

---

# 27. Spatial Context

Introduce:

```python
SpatialContext
```

containing:

```text
scene_state
hand_state
gesture_state
interaction_state
world_state
timestamp
delta_time
```

This becomes the common input to spatial behaviors.

---

# 28. Spatial Events

Introduce lightweight events:

```text
OBJECT_HOVERED
OBJECT_ENTERED
OBJECT_EXITED
OBJECT_GRABBED
OBJECT_RELEASED
PINCH_STARTED
PINCH_RELEASED
GESTURE_CHANGED
```

Events should be one-shot notifications.

Do not turn them into a complicated event framework.

---

# 29. Event Flow

Example:

```text
Hand enters portal
 ↓
OBJECT_HOVERED

Pinch begins
 ↓
OBJECT_GRABBED

Hand moves
 ↓
OBJECT_TRANSFORMED

Pinch released
 ↓
OBJECT_RELEASED
```

---

# 30. Portal as First Spatial Object

Convert the existing portal into:

```text
SpatialObject(
    id="portal_01",
    object_type="PORTAL"
)
```

The portal should retain all Phase 4–9 functionality.

This is a refactor, not a redesign.

---

# 31. Existing Portal Features That Must Survive

The new spatial abstraction must preserve:

- two-hand translation
- two-hand scaling
- two-hand rotation
- perspective quad
- Signature Effect
- Portal Field
- Particle Field
- Motion Trail
- Gesture response
- spatial constraints
- debug visualization

Nothing should regress.

---

# 32. Spatial Controls

Introduce a reusable:

# SPATIAL CONTROL

Example:

```text
┌───────────────────┐
│ GLOW              │
│                   │
│ ●─────────────●   │
└───────────────────┘
```

A user can interact with the control using a hand.

---

# 33. Control Interaction

Initial interaction:

```text
Index fingertip
 ↓
hover

Pinch
 ↓
grab

Move finger
 ↓
change value

Release
 ↓
commit
```

This reuses the Phase 7 interaction model.

---

# 34. Control Value

Each control exposes:

```python
value
min_value
max_value
```

and maps spatial position to the parameter.

For example:

```text
left edge  → 0
center     → 0.5
right edge → 1
```

---

# 35. Control Binding

A spatial control can bind to an effect parameter.

Example:

```text
SpatialControl
     ↓
"signature.glow_intensity"
     ↓
EffectEngine
```

The control should not directly modify effect implementation internals.

---

# 36. Parameter Binding Architecture

The complete flow becomes:

```text
HAND
 ↓
INTERACTION
 ↓
SPATIAL CONTROL
 ↓
PARAMETER BINDING
 ↓
EFFECT ENGINE
```

This keeps the systems decoupled.

---

# 37. Virtual UI

Phase 10 introduces the first real spatial UI layer.

Instead of:

```text
desktop slider
```

the camera can contain:

```text
        ┌───────────────┐
        │ GLOW          │
        │ ●─────────●   │
        └───────────────┘
```

The physical desktop UI remains available.

---

# 38. Physical UI Remains the Fallback

Do NOT remove the existing PySide6 controls.

Both interfaces should coexist:

```text
Physical UI
     +
Spatial UI
```

The user can always fall back to mouse/keyboard controls.

---

# 39. Spatial UI Visibility

The spatial UI should be:

```text
OFF
AUTO
ON
```

Initially default to:

```text
AUTO
```

where spatial controls appear only when the relevant interaction mode is active.

---

# 40. Spatial UI Safety

Virtual controls must not activate from accidental hand movement.

Use:

```text
hover
 ↓
candidate
 ↓
pinch
 ↓
grab
 ↓
active
```

with hysteresis and cooldown.

---

# 41. Spatial Control Feedback

When hovering:

```text
subtle highlight
```

When grabbing:

```text
stronger highlight
```

When changing:

```text
value feedback
```

When released:

```text
return to normal
```

Feedback should be immediate but not visually excessive.

---

# 42. Object Selection

If multiple spatial objects are present:

```text
hand
 ↓
hit testing
 ↓
candidate objects
 ↓
priority
 ↓
selected object
```

The selection must be deterministic.

---

# 43. Multi-Portal Experiment

The first multi-object experiment should be:

# MULTI PORTAL LAB

Create:

```text
PORTAL 01
PORTAL 02
```

Each portal can have:

```text
position
scale
rotation
effect
```

Initially they can share the same effect engine architecture.

---

# 44. Multi-Portal Interaction

Do not immediately support two simultaneous hand interactions.

Start with:

```text
one active portal at a time
```

The user can select:

```text
Portal 01
```

then manipulate it.

Then select:

```text
Portal 02
```

This keeps interaction reliable.

---

# 45. Portal Selection

Possible mechanism:

```text
index fingertip
 ↓
hover portal
 ↓
pinch
 ↓
portal selected
```

Selected portal receives a visual outline.

---

# 46. Portal Selection Feedback

Selected:

```text
┌──────────────┐
│   PORTAL     │
│              │
└──────────────┘
```

with a subtle active indicator.

Do not cover the camera with large UI.

---

# 47. Multi-Portal Effect Independence

Each portal may have its own effect configuration.

Example:

```text
Portal 01 → Signature
Portal 02 → Color Map
```

The effect engine should process them independently where practical.

---

# 48. Resource Limits

Multiple portals increase processing cost.

Define:

```text
MAX_ACTIVE_PORTALS
```

Start conservatively.

The system must remain within the real-time performance budget.

---

# 49. Object Lifecycle

A future object may be created through:

```text
CREATE
 ↓
CONFIGURE
 ↓
ACTIVE
 ↓
INTERACT
 ↓
DISABLE
 ↓
DESTROY
```

Phase 10 only needs to prove the lifecycle with a small number of object types.

---

# 50. Experimental Lab Mode

Introduce:

# LAB MODE

Lab Mode provides a controlled environment for testing spatial objects.

Conceptually:

```text
┌──────────────────────────────────────┐
│              LAB MODE                │
│                                      │
│      PORTAL         CONTROL          │
│        ◇              ─────          │
│                                      │
│              HAND                    │
│                                      │
└──────────────────────────────────────┘
```

It is not a separate application.

It is an Oculens experiment.

---

# 51. Lab Object Palette

Initially:

```text
Portal
Control
Field
```

The palette can be desktop-based first.

Do not build a fully gesture-controlled object editor yet.

---

# 52. Create Object

The desktop UI can provide:

```text
+ Portal
+ Control
+ Field
```

The object appears in the spatial world.

This is the first step toward a reusable experimentation environment.

---

# 53. Delete Object

Provide a safe desktop action:

```text
Delete Selected
```

Do not make deletion gesture-controlled initially.

Destructive interactions should remain explicit.

---

# 54. Reset World

Provide:

```text
Reset Lab
```

which removes experimental objects and returns to the default state.

The core Oculens application remains unaffected.

---

# 55. Save / Load Spatial Layout

Phase 10 may introduce lightweight local JSON persistence.

Example:

```json
{
  "objects": [
    {
      "id": "portal_01",
      "type": "portal",
      "position": [0.5, 0.5],
      "scale": 1.0,
      "rotation": 0
    }
  ]
}
```

No database is required.

---

# 56. Persistence Scope

Only save:

```text
object definitions
transforms
effect selection
supported parameters
```

Do NOT save:

- camera frames
- hand landmarks
- temporal buffers
- particles
- tracking history

Those are runtime state.

---

# 57. Layout Presets

Allow simple presets:

```text
DEFAULT
PORTAL LAB
DUAL PORTAL
EFFECT LAB
```

These are local JSON configurations.

---

# 58. Spatial Debug Mode

Debug mode should now show:

```text
WORLD OBJECTS
ACTIVE OBJECT
INTERACTION OWNER
INTERACTION OPERATION
OBJECT ID
OBJECT TYPE
```

Example:

```text
OBJECT: portal_01
TYPE: PORTAL
OWNER: TWO_HAND_TRANSFORM
OPERATION: SCALE
```

---

# 59. Object Telemetry

For the active object:

```text
Position
Scale
Rotation
Velocity
State
Effect
```

This should be available in the technical debug panel.

---

# 60. Performance Architecture

The spatial world must not introduce unnecessary processing.

Prefer:

```text
Vision
 ↓
State
 ↓
Spatial Update
 ↓
Effects
```

rather than re-running vision for every object.

---

# 61. Object Update Frequency

Spatial objects can update every frame using already-computed state.

Do not run:

```text
detector per object
```

or:

```text
hand detector per object
```

Vision remains centralized.

---

# 62. Rendering Optimization

Render objects in layers.

Batch compatible operations where possible.

Keep:

```text
camera
 ↓
world
 ↓
overlay
```

efficient.

Do not create a new full-resolution image unnecessarily for every object.

---

# 63. Memory

Spatial object state should remain lightweight.

Avoid storing:

```text
full frames
```

inside objects.

Only temporal visual effects should retain bounded visual history.

---

# 64. Testing

Add tests for:

```text
test_spatial_object_creation
test_spatial_object_transform
test_spatial_object_bounds
test_spatial_hit_testing
test_interaction_capabilities
test_interaction_session
test_object_ownership
test_object_priority
test_z_order
test_spatial_context
test_spatial_events
test_portal_as_spatial_object
test_control_parameter_mapping
test_control_grab_release
test_multi_object_selection
test_multi_portal_state
test_world_reset
test_layout_save
test_layout_load
```

---

# 65. Geometry Tests

Verify rotated-object hit testing.

Example:

```text
object center = (0.5, 0.5)
rotation = 45°
```

Test points:

```text
inside
outside
edge
```

The result must remain deterministic.

---

# 66. Persistence Tests

Verify:

```text
save
 ↓
JSON
 ↓
load
 ↓
same object state
```

Do not persist runtime-only fields.

---

# 67. Manual Verification

Launch:

```bash
python main.py
```

---

## Test 1 — Portal Object

Create a portal.

Expected:

```text
portal appears in world
```

---

## Test 2 — Portal Interaction

Use two hands.

Expected:

```text
portal translates
portal scales
portal rotates
```

Existing Phase 8 behavior must remain intact.

---

## Test 3 — Spatial Control

Create a control.

Hover:

```text
highlight
```

Pinch:

```text
grab
```

Move:

```text
value changes
```

Release:

```text
control released
```

---

## Test 4 — Parameter Binding

Bind control to:

```text
Signature Glow
```

Move control.

Expected:

```text
Signature glow changes
```

---

## Test 5 — Multiple Objects

Create:

```text
Portal 01
Portal 02
```

Hover/select one.

Expected:

```text
only selected object responds
```

---

## Test 6 — Object Switching

Select Portal 01.

Manipulate.

Then select Portal 02.

Expected:

```text
Portal 01 stops responding
Portal 02 becomes active
```

---

## Test 7 — Save

Create objects.

Save layout.

Restart.

Load layout.

Expected:

```text
objects return to saved positions
```

---

## Test 8 — Reset

Use:

```text
Reset Lab
```

Expected:

```text
experimental objects disappear
```

Core application remains functional.

---

# 68. Regression Testing

Phase 10 must preserve every previous phase.

Verify:

```text
Phase 1
Hand tracking
```

```text
Phase 2
Gestures
```

```text
Phase 3
Virtual geometry
```

```text
Phase 4
Hand Portal
```

```text
Phase 5
Portal Effects
```

```text
Phase 6
Gesture Effect Selection
```

```text
Phase 7
Spatial Parameters
```

```text
Phase 8
Two-Hand Spatial Control
```

```text
Phase 9
Vision-Driven Effects
```

Nothing should regress.

---

# 69. Explicit Architecture Boundaries

Do NOT put spatial world logic into:

```text
hand_detector.py
tracker.py
motion.py
signature_effect.py
main_window.py
```

The intended structure becomes:

```text
app/
├── vision/
│   ├── face/
│   ├── hand/
│   └── ...
│
├── interaction/
│   ├── gestures/
│   ├── sessions/
│   ├── ownership/
│   └── ...
│
├── spatial/
│   ├── world.py
│   ├── object.py
│   ├── transform.py
│   ├── hit_testing.py
│   ├── capabilities.py
│   ├── events.py
│   ├── context.py
│   ├── portal.py
│   ├── control.py
│   └── persistence.py
│
├── effects/
│   └── ...
│
├── rendering/
│   └── ...
│
└── ui/
    └── ...
```

Do not blindly create every file if the current implementation can represent the abstraction cleanly with fewer modules.

The architecture should remain understandable.

---

# 70. No Over-Engineering

Do NOT turn Spatial Lab into:

```text
Unity
```

or:

```text
Blender
```

or:

```text
game engine
```

The purpose is experimentation.

The minimum useful abstraction is:

```text
OBJECT
+
TRANSFORM
+
INTERACTION
+
BEHAVIOR
+
RENDER
```

---

# 71. Performance Targets

Maintain:

```text
≥ 30 FPS minimum
45–60 FPS preferred
```

under normal MVP/lab conditions.

Measure:

```text
Vision
Interaction
Spatial Update
Effect
Composite
Render
Total
```

---

# 72. Adaptive Object Limits

If too many spatial objects reduce performance:

```text
FPS ↓
 ↓
reduce active effects
 ↓
reduce particles
 ↓
reduce visual quality
```

Do not allow arbitrary object creation to destroy real-time performance.

---

# 73. Clean Mode

Clean mode should show only the spatial experience.

No:

```text
object IDs
coordinates
debug boxes
performance numbers
```

unless explicitly requested.

---

# 74. Debug Mode

Debug mode should expose:

```text
World Objects: N
Active Object: portal_01
Interaction Owner: portal_01
Operation: SCALE

Position
Scale
Rotation

Hand Count
Gesture
Pinch

Effect
FPS
Frame Time
```

---

# 75. Phase 10 Experiments

Phase 10 should provide a small experimental collection.

### Experiment 1 — Spatial Portal

```text
portal
+
two-hand manipulation
+
effect
```

### Experiment 2 — Spatial Control

```text
control
+
pinch
+
parameter binding
```

### Experiment 3 — Multi Portal

```text
portal 01
portal 02
+
selection
```

### Experiment 4 — Portal Field

```text
portal
+
vision-driven field
```

### Experiment 5 — Lab Layout

```text
multiple spatial objects
+
save/load
```

---

# 76. Definition of Done

Phase 10 is complete when:

- [ ] SpatialWorld exists.
- [ ] SpatialObject exists.
- [ ] Transform is reusable.
- [ ] Normalized spatial coordinates are standardized.
- [ ] Hit testing works.
- [ ] Interaction capabilities are explicit.
- [ ] Interaction sessions are object-aware.
- [ ] Ownership is object-aware.
- [ ] Spatial events work.
- [ ] Portal has been migrated into the spatial abstraction.
- [ ] Existing portal behavior remains functional.
- [ ] Spatial controls exist.
- [ ] Spatial controls can bind to effect parameters.
- [ ] Virtual UI works as an optional interaction layer.
- [ ] Multiple spatial objects can coexist.
- [ ] Object selection works.
- [ ] Z-order is deterministic.
- [ ] Multi-portal experiment works.
- [ ] Lab Mode exists.
- [ ] Objects can be created/deleted through reliable desktop controls.
- [ ] Lab state can be saved locally.
- [ ] Lab state can be loaded.
- [ ] Reset Lab works.
- [ ] Debug telemetry exposes spatial state.
- [ ] Performance remains within acceptable limits.
- [ ] Automated tests pass.
- [ ] All previous phases pass regression testing.

---

# 77. Exit Condition

At the end of Phase 10, Oculens evolves from:

```text
HAND
 ↓
CONTROL
 ↓
PORTAL
 ↓
EFFECT
```

into:

```text
VISION
 ↓
INTERACTION
 ↓
SPATIAL WORLD
 ↓
OBJECTS
 ↓
BEHAVIORS
 ↓
EFFECTS
 ↓
RENDERING
```

The key architectural change is that **the portal is no longer a special one-off feature**.

It becomes the first reusable spatial object inside Oculens.

That means future experiments can build on:

```text
SpatialObject
Transform
InteractionSession
SpatialContext
EffectEngine
Renderer
```

instead of creating another custom implementation from scratch.

---

# 78. Long-Term Direction

Phase 10 establishes the foundation for a future:

# OCULENS SPATIAL LAB

where experiments can combine:

```text
FACE
HAND
GESTURE
MOTION
PORTAL
OBJECTS
PARAMETERS
PARTICLES
FIELDS
EFFECTS
```

through the common spatial interaction system.

The long-term loop becomes:

```text
SEE
 ↓
UNDERSTAND
 ↓
INTERACT
 ↓
CREATE
 ↓
MANIPULATE
 ↓
TRANSFORM
 ↓
RESPOND
 ↓
EXPERIMENT
```

The system should remain a **computer-vision laboratory first**, not become a generic game engine or application framework.
```