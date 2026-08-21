# Oculens — Phase 8: Advanced Two-Hand Spatial Control

```md
# Oculens — Phase 8: Advanced Two-Hand Spatial Control

## Status

Planned

## Phase Objective

Phase 8 expands Oculens from single-hand spatial interaction into a coordinated **two-hand spatial control system**.

Phase 4 established two-hand portal geometry.

Phase 6 established gesture-controlled effect selection.

Phase 7 established single-hand spatial parameter manipulation.

Phase 8 connects these systems into a unified two-hand interaction model:

TWO HANDS
 ↓
SPATIAL RELATIONSHIP
 ↓
PORTAL / CONTROL GEOMETRY
 ↓
GESTURE INTENT
 ↓
MULTI-DIMENSIONAL MANIPULATION
 ↓
EFFECT PARAMETERS
 ↓
EFFECT ENGINE
 ↓
RENDERING

The goal is not simply to add more gestures.

The goal is to make the relationship between the user's two hands become a meaningful control surface.

---

# 1. Core Experience

The user should be able to use both hands together to manipulate Oculens.

For example:

```text
🖐️                 🖐️
 ●─────────────────●
        PORTAL
```

Moving both hands apart:

```text
←──────────────→

PORTAL GROWS
```

Moving them together:

```text
→──────────────←

PORTAL SHRINKS
```

Rotating one hand relative to the other:

```text
🖐️
 \
  \
   🖐️

PORTAL ROTATES
```

Phase 8 extends this concept.

The same two-hand relationship can now influence spatial controls and effect behavior.

---

# 2. Important Design Principle

Two hands should not automatically control everything.

The system must determine **interaction intent** before assigning control.

The interaction must remain predictable.

The hierarchy is:

```text
TWO-HAND GEOMETRY
       ↓
INTERACTION INTENT
       ↓
CONTROL MODE
       ↓
SPATIAL MANIPULATION
```

Do not allow every hand movement to simultaneously modify:

- portal position
- portal scale
- portal rotation
- effect parameters
- menu selection

One interaction must have clear ownership.

---

# 3. Scope

Phase 8 includes:

- two-hand interaction state
- two-hand geometry
- relative hand distance
- relative hand angle
- midpoint calculation
- two-hand translation
- two-hand scaling
- two-hand rotation
- two-hand gesture interpretation
- portal manipulation
- two-hand parameter control foundation
- interaction ownership
- mode locking
- gesture safety
- spatial constraints
- smoothing
- debug visualization
- automated tests
- manual verification

Phase 8 does NOT include:

- full 3D hand tracking
- depth-based manipulation
- eye tracking
- AR headset support
- gesture macros
- multiplayer interaction
- complex physics
- arbitrary gesture programming

---

# 4. Architecture

The interaction architecture becomes:

```text
Camera
 ↓
Hand Detection
 ↓
HandState × 2
 ↓
Gesture Recognition
 ↓
Two-Hand Geometry
 ↓
Interaction Intent
 ↓
Interaction Owner
 ↓
Portal / Spatial Control
 ↓
Effect Engine
 ↓
Renderer
```

The critical new layer is:

```text
Two-Hand Geometry
        ↓
Interaction Intent
```

---

# 5. Two-Hand State

The interaction subsystem should maintain:

```python
@dataclass
class TwoHandState:
    left_hand: Optional[HandState]
    right_hand: Optional[HandState]

    both_visible: bool

    midpoint: Optional[Point]
    distance: float
    angle_deg: float

    distance_velocity: float
    angular_velocity: float

    timestamp: float
```

The exact implementation can follow the existing Oculens data-model conventions.

---

# 6. Hand Pairing

Oculens remains a **single interaction target**, even though two hands are involved.

The system must distinguish:

```text
LEFT HAND
RIGHT HAND
```

using the handedness information from the hand detector.

Do not rely solely on detection order.

Detection order can change between frames.

---

# 7. Two-Hand Availability

The system should distinguish:

```text
NO_HANDS
ONE_HAND
TWO_HANDS
```

Conceptually:

```text
0 hands
 ↓
NO_HANDS

1 hand
 ↓
ONE_HAND

2 hands
 ↓
TWO_HANDS
```

Two-hand controls should only become active after both hands are sufficiently stable.

---

# 8. Two-Hand Activation

Do not immediately enter two-hand manipulation the instant two hands appear.

Use a short stabilization period.

```text
ONE_HAND
 ↓
SECOND_HAND_DETECTED
 ↓
TWO_HAND_CANDIDATE
 ↓
TWO_HAND_READY
```

This prevents accidental activation when another hand briefly enters the camera frame.

---

# 9. Two-Hand Ready State

Once both hands are stable:

```text
TWO_HAND_READY
```

The system can calculate:

```text
midpoint
distance
angle
relative movement
```

but should not modify the portal yet unless the interaction mode is active.

---

# 10. Two-Hand Interaction State Machine

Extend the interaction state system:

```text
NO_HANDS
   ↓
ONE_HAND
   ↓
TWO_HAND_CANDIDATE
   ↓
TWO_HAND_READY
   ↓
TWO_HAND_INTERACTION
   ↓
TWO_HAND_RELEASE
   ↓
COOLDOWN
   ↓
TWO_HAND_READY
```

The exact names may be integrated with the existing interaction states.

Do not duplicate state machines unnecessarily.

---

# 11. Two-Hand Geometry

The primary geometric measurements are:

```text
Left index fingertip
Right index fingertip
```

Let:

```text
P1 = left index tip
P2 = right index tip
```

---

# 12. Midpoint

The midpoint is:

\[
M =
\frac{P_1+P_2}{2}
\]

The midpoint represents the center of the two-hand interaction.

Example:

```text
P1 ●────────────● P2
        ↑
        M
```

Moving both hands together should move the interaction center.

---

# 13. Distance

The distance between the hands is:

\[
D =
\sqrt{
(x_2-x_1)^2+
(y_2-y_1)^2
}
\]

This controls scale.

```text
D increases
 ↓
scale increases
```

and:

```text
D decreases
 ↓
scale decreases
```

---

# 14. Angle

The interaction angle is:

\[
\theta =
atan2(y_2-y_1,x_2-x_1)
\]

This controls rotation.

```text
θ changes
 ↓
portal rotates
```

---

# 15. Relative Motion

Calculate:

```text
midpoint velocity
distance velocity
angle velocity
```

These represent three different types of two-hand motion:

```text
Midpoint movement
    ↓
Translation

Distance movement
    ↓
Scale

Angle movement
    ↓
Rotation
```

This separation is fundamental.

---

# 16. Two-Hand Transform

The combined transform is:

```text
POSITION
+
SCALE
+
ROTATION
```

Conceptually:

```text
Two Hands
   │
   ├── midpoint → position
   ├── distance → scale
   └── angle    → rotation
```

---

# 17. Portal Control

The Phase 4 portal should now become a proper two-hand spatial object.

```text
P0 ───────────── P1
│                 │
│     PORTAL      │
│                 │
P3 ───────────── P2
```

The portal transform is derived from the two-hand interaction.

---

# 18. Portal Translation

Move both hands in the same direction:

```text
Before:

🖐️       🖐️
 ●───────●

After:

      🖐️       🖐️
       ●───────●
```

Expected:

```text
PORTAL MOVES
```

The movement should follow the midpoint.

---

# 19. Portal Scaling

Move hands apart:

```text
←────────→
```

Expected:

```text
PORTAL GROWS
```

Move hands together:

```text
→──────←
```

Expected:

```text
PORTAL SHRINKS
```

Scaling should be relative to the interaction state at the moment manipulation begins.

Do not reset the portal to a default size every time two-hand interaction starts.

---

# 20. Portal Rotation

Rotate the hand axis:

```text
Before:

🖐️ ───────── 🖐️

After:

🖐️
 \
  \
   🖐️
```

Expected:

```text
PORTAL ROTATES
```

Use the change in angle rather than the absolute angle alone.

This prevents sudden portal jumps when interaction begins.

---

# 21. Interaction Baseline

When a two-hand manipulation begins, record:

```python
@dataclass
class TwoHandInteractionBaseline:
    midpoint: Point
    distance: float
    angle_deg: float

    portal_position: Point
    portal_scale: float
    portal_rotation: float
```

Then calculate relative changes:

```text
current midpoint - initial midpoint
current distance / initial distance
current angle - initial angle
```

This provides stable manipulation.

---

# 22. Scale Mapping

Use relative scale:

\[
S =
S_0
\cdot
\frac{D_{current}}
{D_0}
\]

where:

- \(S_0\) = scale when interaction starts
- \(D_0\) = hand distance when interaction starts
- \(D_{current}\) = current hand distance

Clamp the resulting scale to valid limits.

---

# 23. Rotation Mapping

Use:

\[
R =
R_0 +
(\theta_{current}-\theta_0)
\]

where:

- \(R_0\) = initial portal rotation
- \(\theta_0\) = initial hand angle

Normalize angle wrapping correctly.

Avoid jumps such as:

```text
359°
→
0°
```

being interpreted as a 359° rotation.

---

# 24. Translation Mapping

Use:

\[
T =
T_0 +
(M_{current}-M_0)
\]

where:

- \(T_0\) = portal position at interaction start
- \(M_0\) = initial hand midpoint
- \(M_{current}\) = current midpoint

---

# 25. Smoothing

Two-hand geometry can be noisy.

Apply controlled smoothing to:

```text
midpoint
distance
angle
```

Do not independently smooth everything so heavily that the portal feels disconnected from the hands.

The target experience is:

```text
Hands move
 ↓
Portal follows immediately
```

with only enough smoothing to remove jitter.

---

# 26. Velocity-Adaptive Smoothing

Where useful, use the existing velocity-adaptive approach.

Slow movement:

```text
more smoothing
```

Fast movement:

```text
more responsiveness
```

This keeps the portal stable when the user holds their hands still while remaining responsive during deliberate movement.

---

# 27. Spatial Constraints

The portal must remain within reasonable boundaries.

Prevent:

```text
portal completely outside viewport
```

If the user moves the portal toward an edge:

```text
soft clamp
```

rather than allowing it to disappear.

---

# 28. Minimum / Maximum Scale

Define safe limits:

```text
MIN_PORTAL_SCALE
MAX_PORTAL_SCALE
```

The exact values should be configurable.

Prevent:

```text
scale → 0
```

and:

```text
scale → enormous
```

---

# 29. Rotation Limits

Rotation should normally remain continuous.

Do not arbitrarily restrict:

```text
0° → 360°
```

unless the current portal implementation requires a bounded range.

---

# 30. Portal Aspect Ratio

The initial portal can preserve its aspect ratio.

Therefore:

```text
two-hand distance
 ↓
uniform scale
```

rather than allowing width and height to stretch independently.

Future phases can introduce independent corner manipulation.

---

# 31. Two-Hand Gesture Modes

Phase 8 introduces several interaction modes.

### Mode A — Transform

```text
Two hands
 ↓
Portal position / scale / rotation
```

### Mode B — Parameter

```text
Two hands
 ↓
Spatial parameter manipulation
```

### Mode C — Portal + Effect

```text
Two hands
 ↓
Portal transform
+
Active effect
```

Do not allow all modes to operate simultaneously.

---

# 32. Default Mode

The default should remain:

```text
TWO_HAND_TRANSFORM
```

because this is the most intuitive use of two hands.

The user expects:

```text
move
resize
rotate
```

from a two-hand spatial object.

---

# 33. Interaction Mode Selection

Do not require another complicated gesture vocabulary yet.

The system can initially use context.

For example:

```text
Two hands around portal
 ↓
TRANSFORM MODE
```

while:

```text
one hand over spatial control
 ↓
PARAMETER MODE
```

The architecture should allow explicit mode selection later.

---

# 34. Interaction Ownership

The Phase 7 ownership system now becomes:

```python
InteractionOwner:
    NONE
    MENU
    PARAMETER
    PORTAL
    TWO_HAND_TRANSFORM
```

When:

```text
TWO_HAND_TRANSFORM
```

is active:

```text
portal owns both hands
```

The hands should not simultaneously control a parameter.

---

# 35. Interaction Priority

Use:

```text
1. Active parameter grab
2. Active menu interaction
3. Active two-hand transform
4. Portal interaction
5. General pointer
```

Once an interaction begins, maintain ownership until the interaction is deliberately released or safely cancelled.

---

# 36. Preventing Interaction Conflicts

Do not allow:

```text
Two hands moving
+
Signature parameter changing
+
Menu selecting
```

simultaneously.

Instead:

```text
Interaction starts
 ↓
Owner assigned
 ↓
Other interaction systems temporarily ignored
 ↓
Interaction ends
 ↓
Owner released
```

---

# 37. Two-Hand Parameter Control

Phase 8 establishes the foundation for controlling a parameter with two hands.

Example:

```text
LEFT HAND          RIGHT HAND
    🖐️                🖐️
     ●────────────────●
              ↓
       PARAMETER RANGE
```

Distance can represent a value.

For example:

```text
hands closer
 ↓
0.0

hands farther apart
 ↓
1.0
```

This should initially be experimental.

Do not expose two-hand parameter control for every effect automatically.

---

# 38. First Two-Hand Parameter Experiment

Use:

```text
Signature → Glow Intensity
```

as the first experiment.

Conceptually:

```text
Hands close
      ↓
Glow = low

Hands apart
      ↓
Glow = high
```

Use normalized hand distance.

---

# 39. Two-Hand Parameter Safety

Do not activate two-hand parameter control simply because two hands exist.

Require a deliberate activation condition.

Possible future mechanism:

```text
Two hands visible
 ↓
both index fingers point toward parameter
 ↓
activation
```

For Phase 8 MVP implementation, a simpler explicit mode toggle may be preferable.

Reliability is more important than gesture complexity.

---

# 40. Parameter Mapping

For normalized two-hand distance:

\[
t =
\frac{D-D_{min}}
{D_{max}-D_{min}}
\]

Clamp:

\[
t \in [0,1]
\]

Then:

\[
value =
min+t(max-min)
\]

---

# 41. Portal-Linked Parameters

A more advanced interaction is to link a parameter to portal geometry.

Example:

```text
Portal size
    ↓
Signature geometry scale
```

or:

```text
Portal movement speed
    ↓
Signature motion sensitivity
```

This should be implemented only as explicit experimental mappings.

Do not silently couple unrelated parameters.

---

# 42. Motion-Reactive Interaction

The existing motion system can expose:

```text
two_hand_speed
scale_speed
rotation_speed
translation_speed
```

These can be used for visual feedback.

Example:

```text
Fast portal rotation
 ↓
stronger visual pulse
```

But do not automatically modify effect parameters unless that relationship is explicitly defined.

---

# 43. Effect Integration

The architecture becomes:

```text
Two-Hand Geometry
       ↓
Portal Transform
       ↓
Active Effect
       ↓
Effect Context
       ↓
Rendered Portal
```

The Signature Effect should continue receiving standardized scene/effect context.

Do not put two-hand detection inside `signature_effect.py`.

---

# 44. Signature Effect Interaction

When the portal is active with Signature:

```text
Two hands
 ↓
Portal position
Portal scale
Portal rotation
 ↓
Signature effect
 ↓
Perspective grid
Motion field
Glow
Trails
```

The visual transformation should remain anchored to the portal.

---

# 45. Portal + Signature Example

```text
🖐️                 🖐️
 ●─────────────────●
 │ ╲           ╱   │
 │   ╲  GRID  ╱    │
 │     ╲────╱      │
 │      PORTAL      │
 └──────────────────┘
```

Move hands:

```text
Portal follows
```

Move apart:

```text
Grid expands
```

Rotate:

```text
Perspective field rotates
```

---

# 46. Hand Loss

If one hand disappears during two-hand manipulation:

```text
TWO_HAND_TRANSFORM
 ↓
ONE_HAND
```

Do not abruptly move the portal.

Instead:

```text
freeze current transform
 ↓
release ownership
```

Then allow the user to start a new interaction.

---

# 47. Reacquisition

When the second hand returns:

```text
ONE_HAND
 ↓
TWO_HAND_CANDIDATE
 ↓
TWO_HAND_READY
```

The previous interaction baseline must not automatically resume.

Require a fresh interaction.

---

# 48. Occlusion Handling

If one hand temporarily becomes unreliable:

```text
confidence ↓
```

the system should:

```text
hold current transform briefly
```

rather than immediately jumping.

If the hand remains unreliable beyond the configured timeout:

```text
cancel interaction safely
```

---

# 49. Hand Identity Stability

Left and right hand identity must remain stable.

If detection temporarily changes ordering:

```text
hand[0]
hand[1]
```

do not allow the portal geometry to flip.

Use handedness and temporal association.

---

# 50. Crossing Hands

The system must handle hands crossing spatially.

Do not assume:

```text
left hand is always visually left
right hand is always visually right
```

Use handedness identity.

The geometry calculation can still use:

```text
P_left
P_right
```

regardless of their screen positions.

---

# 51. Angle Handling During Crossing

When the hands cross, the interaction angle may jump by approximately 180° if interpreted naively.

Handle angle unwrapping carefully.

The system must avoid:

```text
small movement
 ↓
180° rotation
```

caused solely by coordinate ordering.

---

# 52. Debug Visualization

Debug mode should display:

```text
LEFT HAND ●
RIGHT HAND ●

MIDPOINT +
DISTANCE ─────
ANGLE ↗ 32°

TRANSLATION
dx: 0.02
dy: -0.01

SCALE
1.18×

ROTATION
+14.2°

OWNER
TWO_HAND_TRANSFORM
```

Also draw:

```text
left index
right index
connecting line
midpoint
portal bounds
```

---

# 53. Two-Hand Connection Line

In debug mode:

```text
●────────────────●
L                R
        +
        M
```

The line should make the geometric relationship obvious.

---

# 54. Clean Mode

Clean mode should not display technical telemetry.

The user should see:

```text
hands
 ↓
portal
 ↓
effect
```

with only subtle interaction feedback.

Avoid turning the camera into a debug dashboard.

---

# 55. Spatial UI Integration

If a spatial parameter panel is active:

```text
two-hand transform
```

should not accidentally grab its controls.

The portal interaction should have clear visual boundaries.

---

# 56. Portal Hit Region

Define a clear interaction region for the portal.

Conceptually:

```text
portal bounds
+
interaction padding
```

This allows the system to determine whether the user's hands are interacting with the portal or merely passing through the scene.

---

# 57. Interaction Lock

Once the two-hand portal interaction starts:

```text
portal owns both hands
```

Keep this lock until:

```text
both hands released
```

or:

```text
interaction safely cancelled
```

This prevents mode switching halfway through a transform.

---

# 58. Two-Hand Release

The interaction ends when:

```text
hands released
```

or:

```text
one/both hands lost
```

Then:

```text
TWO_HAND_RELEASE
 ↓
COOLDOWN
 ↓
READY
```

---

# 59. Cooldown

Use a short cooldown to prevent:

```text
release
 ↓
immediate reactivation
 ↓
release
 ↓
reactivation
```

The exact duration should be configurable and validated through real testing.

---

# 60. Performance

Two-hand interaction must preserve Oculens's real-time architecture.

Priorities remain:

```text
1. Low latency
2. Fresh frames
3. Stable interaction
4. Bounded memory
5. Measured performance
```

Do not introduce large frame queues.

---

# 61. Memory

Two-hand interaction history should remain bounded.

Store only the information needed for:

- smoothing
- velocity
- angle history
- interaction baseline

Do not retain full-resolution frames inside the interaction subsystem.

---

# 62. No Full-Frame Processing in Interaction

The interaction layer should operate on:

```text
HandState
Landmarks
Geometry
```

not raw image pixels.

The vision subsystem owns image processing.

---

# 63. Testing

Add automated tests for:

```text
test_two_hand_detection_state
test_two_hand_stabilization
test_midpoint
test_hand_distance
test_hand_angle
test_translation_mapping
test_scale_mapping
test_rotation_mapping
test_angle_unwrapping
test_two_hand_baseline
test_two_hand_transform
test_two_hand_clamping
test_two_hand_release
test_hand_loss_during_transform
test_hand_reacquisition
test_left_right_identity
test_crossing_hands
test_interaction_owner_lock
test_two_hand_parameter_mapping
```

---

# 64. Geometry Tests

Verify:

```text
P1 = (0.2, 0.5)
P2 = (0.8, 0.5)
```

produces:

```text
midpoint = (0.5, 0.5)
```

and:

```text
distance = 0.6
```

Also test rotated configurations.

---

# 65. Scale Tests

Given:

```text
initial distance = 0.4
current distance = 0.8
initial scale = 1.0
```

expected:

```text
scale = 2.0
```

subject to configured limits.

---

# 66. Rotation Tests

Test:

```text
initial angle = 0°
current angle = 30°
```

Expected:

```text
rotation delta = +30°
```

Also test:

```text
359° → 1°
```

Expected:

```text
+2°
```

rather than:

```text
-358°
```

depending on the chosen convention.

---

# 67. Translation Tests

Test:

```text
initial midpoint = (0.4, 0.5)
current midpoint = (0.5, 0.6)
```

Expected:

```text
dx = +0.1
dy = +0.1
```

---

# 68. Manual Verification

Launch:

```bash
python main.py
```

Enable hand interaction.

---

## Test 1 — Two Hands

Place both hands in frame.

Expected:

```text
TWO HANDS READY
```

No portal movement should occur until the interaction is established.

---

## Test 2 — Translation

Move both hands together to the right.

Expected:

```text
PORTAL MOVES RIGHT
```

---

## Test 3 — Translation Left

Move both hands together left.

Expected:

```text
PORTAL MOVES LEFT
```

---

## Test 4 — Scale Up

Move hands apart.

Expected:

```text
PORTAL GROWS
```

---

## Test 5 — Scale Down

Move hands together.

Expected:

```text
PORTAL SHRINKS
```

---

## Test 6 — Rotation

Rotate the hand axis.

Expected:

```text
PORTAL ROTATES
```

---

## Test 7 — Combined Transform

Move, rotate, and scale simultaneously.

Expected:

```text
PORTAL
=
TRANSLATION
+
SCALE
+
ROTATION
```

without instability.

---

## Test 8 — Hand Loss

Remove one hand.

Expected:

```text
PORTAL FREEZES
 ↓
INTERACTION RELEASES
```

No sudden jump.

---

## Test 9 — Reacquisition

Return the second hand.

Expected:

```text
TWO_HAND_READY
```

but no automatic transform until a new interaction begins.

---

# 69. Phase 6 + 7 + 8 Integration

The interaction hierarchy should now be:

```text
                 OCULENS
                    │
          ┌─────────┴─────────┐
          │                   │
       One Hand            Two Hands
          │                   │
          ↓                   ↓
      Gesture UI         Portal Geometry
          │                   │
          ↓                   ↓
    Effect Selection      Transform
          │                   │
          ↓                   ↓
    Spatial Controls     Active Effect
          │                   │
          └─────────┬─────────┘
                    ↓
               Effect Engine
```

---

# 70. Example Complete Workflow

The intended user experience:

```text
Two Hands
    ↓
Create Portal
    ↓
Move Portal
    ↓
Resize Portal
    ↓
Rotate Portal
    ↓
Pinch
    ↓
Effect Menu
    ↓
Select Signature
    ↓
Release
    ↓
Portal + Signature
    ↓
One Hand
    ↓
Open Spatial Controls
    ↓
Grab Glow
    ↓
Adjust Glow
    ↓
Release
    ↓
Two Hands
    ↓
Transform Portal Again
```

The interaction systems should feel like parts of one coherent environment.

---

# 71. Interaction Priority Summary

The system should use the following priority:

```text
ACTIVE PARAMETER GRAB
        ↓
MENU INTERACTION
        ↓
ACTIVE TWO-HAND TRANSFORM
        ↓
PORTAL INTERACTION
        ↓
GENERAL POINTER
```

Once an owner is established:

```text
OWNER LOCKED
```

until release/cancellation.

---

# 72. Explicit Out-of-Scope

Do NOT implement:

- true 3D hand/depth manipulation
- skeletal physics
- hand collision simulation
- eye tracking
- voice commands
- AR headset support
- multi-user interaction
- gesture recording
- gesture macros
- custom user-defined gestures
- full spatial operating-system UI
- arbitrary object manipulation
- hand-controlled application windows
- GPU rewrite solely for Phase 8
- complex 3D rendering engine

---

# 73. Definition of Done

Phase 8 is complete when:

- [ ] Two hands are reliably identified.
- [ ] Left/right identity remains stable.
- [ ] Two-hand readiness is temporally stabilized.
- [ ] Midpoint is calculated correctly.
- [ ] Hand distance is calculated correctly.
- [ ] Hand angle is calculated correctly.
- [ ] Two-hand translation controls portal position.
- [ ] Two-hand distance controls portal scale.
- [ ] Two-hand angle controls portal rotation.
- [ ] Combined translation + scale + rotation works.
- [ ] Interaction baseline prevents jumps.
- [ ] Smoothing removes visible jitter without excessive lag.
- [ ] Scale is safely clamped.
- [ ] Portal remains within reasonable bounds.
- [ ] Angle wrapping is handled correctly.
- [ ] Crossing hands does not cause identity flips.
- [ ] Interaction ownership prevents conflicts.
- [ ] Hand loss safely freezes/releases the portal.
- [ ] Reacquisition requires a fresh interaction.
- [ ] Two-hand parameter foundation exists.
- [ ] Signature Effect responds correctly to transformed portal geometry.
- [ ] Existing Phase 6 gesture menu continues working.
- [ ] Existing Phase 7 spatial parameters continue working.
- [ ] Desktop UI remains functional.
- [ ] Debug telemetry displays two-hand geometry.
- [ ] Automated tests pass.
- [ ] Real-camera manual verification succeeds.

---

# 74. Exit Condition

At the end of Phase 8, Oculens evolves from:

```text
HAND
 ↓
GESTURE
 ↓
SELECT
```

into:

```text
TWO HANDS
 ↓
UNDERSTAND RELATIONSHIP
 ↓
INTERPRET MOTION
 ↓
CONTROL VIRTUAL GEOMETRY
 ↓
CONTROL EFFECT
 ↓
RENDER
```

The two hands now act as a spatial control system.

The user can:

```text
MOVE
RESIZE
ROTATE
SELECT
GRAB
MANIPULATE
```

while Oculens continuously converts hand geometry into meaningful visual behavior.

---

