# `PHASE_3_VIRTUAL_GEOMETRY.md`

```md
# Oculens — Phase 3: Virtual Geometry System

## Status

Planned

## Phase Objective

Turn the hand positions understood by Phase 2 into a stable **virtual object that exists only inside the camera view**.

The first virtual object is a two-hand-controlled geometric frame:

```text
VirtualRectangle
        ↓
VirtualQuad
```

The system must derive its position, size, orientation, and scale directly from real hand landmarks.

No visual effect is applied yet.

The purpose of Phase 3 is purely:

> **Hands → Geometry**

---

# 1. Core Concept

The system receives:

```text
LEFT HAND
RIGHT HAND
    ↓
INDEX FINGERTIPS
    ↓
INTERACTION GEOMETRY
    ↓
VIRTUAL QUAD
```

Conceptually:

```text
             Index
               ●
               │
               │
        VIRTUAL OBJECT
               │
               │
               ●
             Index
```

The two index fingertips become the primary interaction anchors.

---

# 2. Scope

Phase 3 implements:

- two-hand geometric interaction
- index-fingertip anchor extraction
- virtual object center
- virtual object width
- virtual object height
- orientation
- scale
- aspect ratio
- normalized coordinates
- virtual rectangle generation
- virtual quadrilateral representation
- stable geometry smoothing
- hand-distance-based scaling
- hand-angle-based rotation
- safe geometry constraints
- debug visualization
- automated geometry tests

Phase 3 does NOT implement:

- portal visual effects
- image transformations
- effect selection
- gesture-controlled menus
- portal rendering
- Signature Effect integration

Those belong to Phase 4 and Phase 5.

---

# 3. Geometry Coordinate System

All interaction geometry should initially use normalized camera coordinates.

```text
Top-left
(0,0)
     ┌───────────────────────┐
     │                       │
     │        CAMERA         │
     │                       │
     │                       │
     └───────────────────────┘
                         (1,1)
```

Therefore:

```text
x = 0.0 → 1.0
y = 0.0 → 1.0
```

This makes virtual geometry independent of the actual camera resolution.

---

# 4. Primary Anchors

Use:

```text
LEFT INDEX TIP
RIGHT INDEX TIP
```

as the primary anchors.

For example:

```text
P_left  = left_hand.index_tip
P_right = right_hand.index_tip
```

Do not use wrist coordinates as the primary portal anchors.

The index fingertips provide the most intuitive control points for the planned interaction.

---

# 5. Virtual Object Center

Calculate the midpoint between the two index fingertips.

Given:

\[
P_L=(x_L,y_L)
\]

and:

\[
P_R=(x_R,y_R)
\]

the center is:

\[
C =
\left(
\frac{x_L+x_R}{2},
\frac{y_L+y_R}{2}
\right)
\]

Conceptually:

```text
          P_L ●────────● P_R
                │
                │
                ● C
```

The center becomes the primary position of the virtual object.

---

# 6. Hand Distance

Calculate:

\[
D =
\sqrt{
(x_R-x_L)^2+
(y_R-y_L)^2
}
\]

This is the primary scale measurement.

```text
P_L ●──────────────● P_R
       distance D
```

When:

```text
D increases
```

the virtual object becomes larger.

When:

```text
D decreases
```

the virtual object becomes smaller.

---

# 7. Orientation

Calculate the interaction axis:

\[
\theta =
atan2(
y_R-y_L,
x_R-x_L
)
\]

Convert to degrees where required.

This produces:

```text
0°     → horizontal
90°    → vertical
180°   → horizontal reversed
270°   → vertical reversed
```

The angle determines the virtual object's orientation.

---

# 8. Width

The base width of the virtual object is derived from:

```text
hand distance × geometry scale
```

Conceptually:

\[
W = D \cdot S
\]

where:

```text
S = configurable geometry scale
```

The scale should be constrained to prevent the virtual object from becoming:

- impossibly small
- excessively large

---

# 9. Height

The initial object should use a configurable aspect ratio.

For example:

```text
aspect_ratio = height / width
```

Then:

\[
H = W \cdot aspect\_ratio
\]

The first implementation can use a stable rectangular aspect ratio.

Later phases may allow the rectangle to become a true perspective quadrilateral.

---

# 10. VirtualRectangle

Before introducing perspective, represent the object as a rotated rectangle.

Conceptually:

```text
       P0 ───────── P1
       │            │
       │   OBJECT   │
       │            │
       P3 ───────── P2
```

The rectangle is defined by:

```text
center
width
height
rotation
```

This gives a clean intermediate geometry representation.

---

# 11. VirtualQuad

The final Phase 3 representation should be a four-corner object:

```text
P0 ───────────── P1
│                 │
│                 │
│                 │
P3 ───────────── P2
```

Represent it conceptually as:

```python
@dataclass
class VirtualQuad:
    p0: tuple[float, float]
    p1: tuple[float, float]
    p2: tuple[float, float]
    p3: tuple[float, float]
```

All points initially use normalized camera coordinates.

---

# 12. Corner Ordering

The quad must always maintain a consistent corner order:

```text
P0 = top-left
P1 = top-right
P2 = bottom-right
P3 = bottom-left
```

Do not allow corner ordering to randomly change when the hands rotate.

This is critical for future perspective transformation.

---

# 13. Rectangle → Quad Conversion

Initially:

```text
two fingertips
     ↓
center + width + height + rotation
     ↓
rotated rectangle
     ↓
VirtualQuad
```

This provides the first stable geometry representation.

---

# 14. Rotation Mathematics

Given:

```text
center C
corner offset v
angle θ
```

rotate the offset using:

\[
x' = x\cos\theta-y\sin\theta
\]

\[
y' = x\sin\theta+y\cos\theta
\]

Then:

```text
corner = center + rotated_offset
```

This generates the four rectangle corners.

---

# 15. Geometry Scale

Expose a configurable scale:

```text
geometry_scale
```

Conceptually:

```text
0.5
 ↓
small virtual object

1.0
 ↓
normal virtual object

2.0
 ↓
large virtual object
```

The exact allowed range should be bounded.

Do not allow unbounded scaling.

---

# 16. Aspect Ratio

The initial virtual object should maintain a stable aspect ratio.

For example:

```text
width
  ↓
┌────────────────┐
│                │
│                │
└────────────────┘
```

The aspect ratio must remain stable during:

- movement
- rotation
- resizing

unless a later phase explicitly introduces free-form deformation.

---

# 17. Geometry Smoothing

Raw fingertip positions may jitter.

Do not directly use every raw coordinate to render the virtual object.

Use lightweight temporal smoothing.

Conceptually:

```text
Raw hand position
       ↓
Temporal filter
       ↓
Stable interaction point
       ↓
Virtual geometry
```

The smoothing must preserve responsiveness.

Avoid excessive smoothing that makes the virtual object feel delayed.

---

# 18. Velocity-Aware Geometry

The geometry system may optionally use hand movement velocity to adjust smoothing.

Conceptually:

```text
Slow movement
    ↓
more smoothing
    ↓
stable geometry
```

and:

```text
Fast movement
    ↓
less smoothing
    ↓
responsive geometry
```

This should remain bounded and predictable.

Do not introduce complicated predictive tracking in Phase 3.

---

# 19. Position Constraints

The virtual object should remain safely within the camera view where possible.

If the center approaches an edge:

```text
┌───────────────┐
│       ┌───────┤
│       │ OBJECT│
│       └───────┤
└───────────────┘
```

the geometry system should safely clamp or constrain the object.

Do not allow invalid coordinates to reach the renderer.

---

# 20. Hand Distance Constraints

If the hands become extremely close:

```text
● ●
```

the geometry can become too small.

Use:

```text
MIN_DISTANCE
```

or an equivalent minimum geometry size.

If the hands move extremely far apart:

```text
●────────────────────────●
```

limit the maximum virtual object size.

---

# 21. Hand Loss

If one or both index fingertips become unavailable:

```text
LEFT INDEX
    +
RIGHT INDEX
```

are no longer both valid.

The virtual geometry should enter a safe state.

Possible behavior:

```text
ACTIVE
  ↓
TEMPORARILY LOST
  ↓
FADE / HOLD
  ↓
INACTIVE
```

The exact visual behavior belongs to Phase 4.

Phase 3 only needs to expose the geometry validity state.

---

# 22. Geometry State

Create a representation equivalent to:

```python
@dataclass
class InteractionGeometry:
    center: tuple[float, float]
    width: float
    height: float
    rotation_deg: float
    scale: float
    aspect_ratio: float
    quad: VirtualQuad
    valid: bool
    timestamp: float
```

This becomes the standard geometry consumed by Phase 4.

---

# 23. Interaction Geometry Pipeline

The complete Phase 3 pipeline becomes:

```text
LEFT INDEX TIP
       │
       ├──────────────┐
       │              │
       ↓              ↓
RIGHT INDEX TIP   Distance
       │              │
       └──────┬───────┘
              ↓
           CENTER
              ↓
         ORIENTATION
              ↓
            SCALE
              ↓
          RECTANGLE
              ↓
            QUAD
```

---

# 24. Debug Visualization

Add a Phase 3 debug visualization.

When two hands are detected:

```text
             ●
             │
       ┌─────┼─────┐
       │           │
       │   QUAD    │
       │           │
       └─────┼─────┘
             │
             ●
```

Show:

- left index point
- right index point
- center
- quad corners
- connecting line
- width
- rotation
- scale

Example telemetry:

```text
INTERACTION GEOMETRY

Center       0.51, 0.47
Width        0.42
Height       0.24
Rotation     12.4°
Scale        1.00
Valid        YES
```

Only display technical geometry information in debug mode.

---

# 25. No Effect Processing

This phase must not modify the camera image.

The only visible output is the optional debug geometry overlay.

The clean camera image should remain unchanged.

This keeps Phase 3 easy to validate.

---

# 26. Testing

Create deterministic geometry tests.

### Center

Verify midpoint calculations.

### Distance

Verify:

\[
D=\sqrt{dx^2+dy^2}
\]

### Rotation

Verify horizontal, vertical, and diagonal hand positions.

### Scale

Verify distance changes produce proportional size changes.

### Aspect Ratio

Verify:

\[
H=W\cdot aspect\_ratio
\]

### Quad

Verify four corners are generated correctly.

### Corner Ordering

Verify:

```text
P0 → P1 → P2 → P3
```

remains consistent.

### Bounds

Verify geometry remains within valid normalized limits.

### Minimum / Maximum

Verify extreme hand distances are safely constrained.

### Missing Hand

Verify invalid geometry is produced safely.

### Smoothing

Verify temporal smoothing reduces jitter without introducing invalid values.

---

# 27. Manual Verification

Run:

```bash
python main.py
```

Enable Phase 3 interaction geometry debug mode.

Test:

### Move

Move both index fingers together.

Expected:

```text
virtual object moves with them
```

### Resize

Move hands apart.

Expected:

```text
object grows
```

Move hands together.

Expected:

```text
object shrinks
```

### Rotate

Move one hand relative to the other.

Expected:

```text
object rotates
```

### Camera Distance

Move hands toward/away from camera.

Expected:

```text
normalized geometry remains stable
```

### Edge

Move hands near frame boundaries.

Expected:

```text
no crashes
no invalid geometry
```

---

# 28. Definition of Done

Phase 3 is complete when:

- [ ] Two index fingertips are used as anchors.
- [ ] Center is calculated.
- [ ] Distance is calculated.
- [ ] Width is derived from distance.
- [ ] Height is derived from aspect ratio.
- [ ] Orientation is calculated.
- [ ] Scale is calculated.
- [ ] Virtual rectangle is generated.
- [ ] Virtual quad is generated.
- [ ] Corner ordering is stable.
- [ ] Geometry uses normalized coordinates.
- [ ] Geometry is temporally stabilized.
- [ ] Size is constrained.
- [ ] Position is constrained.
- [ ] Missing-hand states are safe.
- [ ] Debug geometry visualization works.
- [ ] Automated tests pass.
- [ ] Existing Oculens tests pass.
- [ ] Existing effects remain untouched.
- [ ] No visual effect depends on this phase yet.

---

# 29. Exit Condition

At the end of Phase 3:

```text
LEFT INDEX
     +
RIGHT INDEX
     ↓
CENTER
     +
DISTANCE
     +
ANGLE
     ↓
VIRTUAL RECTANGLE
     ↓
VIRTUAL QUAD
```

The user can physically manipulate a stable virtual geometric object using their hands.

Nothing has been placed inside the object yet.

That is the purpose of:

# PHASE 4 — HAND-CONTROLLED PORTAL
```

---

# `PHASE_4_HAND_CONTROLLED_PORTAL.md`

```md
# Oculens — Phase 4: Hand-Controlled Portal

## Status

Planned

## Phase Objective

Turn the virtual geometry created in Phase 3 into Oculens's first major hand-interaction experiment:

# HAND PORTAL

The user controls a virtual portal using both hands.

The portal exists entirely inside the live camera view.

The interaction is:

```text
HAND
 ↓
VIRTUAL GEOMETRY
 ↓
PORTAL
 ↓
LIVE VISUAL CONTENT
```

This is the first phase where hand interaction directly affects the rendered output.

---

# 1. Core Experience

The user sees:

```text
LIVE CAMERA
      +
VIRTUAL PORTAL
```

Conceptually:

```text
        🖐️                         🖐️
         ●────────────────────────●
         │                        │
         │                        │
         │        PORTAL          │
         │                        │
         │                        │
         ●────────────────────────●
```

The portal follows the user's hands.

---

# 2. Scope

Phase 4 implements:

- Hand Portal experiment
- portal visualization
- portal position control
- portal scale control
- portal rotation control
- portal lifecycle
- portal activation/deactivation
- target geometry integration
- live camera region extraction
- portal compositing
- clean portal rendering
- debug portal rendering
- hand-loss handling
- smooth portal transitions
- performance measurement
- automated portal tests

Phase 4 does NOT implement:

- gesture-controlled effect selection
- pinch-controlled menus
- multiple portals
- advanced portal distortion
- complex particle systems
- Signature Effect integration beyond basic compatibility
- spatial UI

Those belong to later phases.

---

# 3. Portal Architecture

The pipeline becomes:

```text
CAMERA
   ↓
HAND VISION
   ↓
GESTURE / HAND STATE
   ↓
INTERACTION GEOMETRY
   ↓
PORTAL
   ↓
SOURCE REGION
   ↓
TRANSFORMATION
   ↓
COMPOSITING
   ↓
RENDER
```

The portal should not contain hand-detection logic.

---

# 4. Portal Data Model

Create a standardized portal representation equivalent to:

```python
@dataclass
class PortalState:
    active: bool
    geometry: InteractionGeometry
    opacity: float
    stability: float
    timestamp: float
```

Future versions may add:

```text
effect
source
transition
```

but Phase 4 should keep the model focused.

---

# 5. Portal Activation

The portal should become active when valid two-hand geometry exists.

Conceptually:

```text
NO TWO-HAND GEOMETRY
        ↓
PORTAL INACTIVE
```

and:

```text
VALID TWO-HAND GEOMETRY
        ↓
PORTAL ACTIVATING
        ↓
PORTAL ACTIVE
```

Avoid abrupt popping if the geometry becomes valid.

Use a short smooth activation transition.

---

# 6. Portal Deactivation

When the user loses one or both hands:

```text
PORTAL ACTIVE
      ↓
HAND LOST
      ↓
PORTAL FADING
      ↓
PORTAL INACTIVE
```

Do not immediately destroy the visual state on a single missed frame.

Use a short bounded grace period.

---

# 7. Portal Position

Portal position is controlled by the midpoint of the two index fingertips.

```text
LEFT INDEX ●──────● RIGHT INDEX
                 ↓
               CENTER
                 ↓
             PORTAL CENTER
```

When both hands move:

```text
portal moves with them
```

The movement should feel stable and responsive.

---

# 8. Portal Scale

Portal scale is controlled by the distance between the two index fingertips.

```text
●────────────●
```

Large distance:

```text
LARGE PORTAL
```

Small distance:

```text
SMALL PORTAL
```

The relationship should be continuous.

Do not use discrete size steps.

---

# 9. Portal Rotation

Portal rotation is derived from the line connecting the two index fingertips.

```text
●────────●
```

becomes:

```text
●
 \
  \
   ●
```

The portal rotates correspondingly.

Use the Phase 3 orientation calculation.

Do not duplicate the angle mathematics inside the portal renderer.

---

# 10. Portal Appearance

The initial portal should have a clear visual boundary.

Possible visual structure:

```text
┌─────────────────────┐
│ ╲                 ╱ │
│   ───────────────   │
│                     │
│      PORTAL         │
│                     │
│   ───────────────   │
│ ╱                 ╲ │
└─────────────────────┘
```

The visual style should remain consistent with Oculens's dark visual-laboratory aesthetic.

Use:

- thin geometric border
- subtle glow
- corner indicators
- restrained visual treatment

Do not overload the first portal implementation with effects.

---

# 11. Portal Source

The first portal should display a region of the live camera feed.

Conceptually:

```text
LIVE CAMERA
     ↓
PORTAL REGION
     ↓
TRANSFORM
     ↓
PORTAL OUTPUT
```

The portal does not need a completely separate video source.

It can use the current camera frame.

---

# 12. Portal Region

The portal should use the virtual quad from Phase 3.

Conceptually:

```text
Camera frame
┌────────────────────────────┐
│                            │
│       ┌────────────┐       │
│       │   PORTAL   │       │
│       │            │       │
│       └────────────┘       │
│                            │
└────────────────────────────┘
```

The source region should be safely extracted.

Do not assume the portal always remains perfectly inside the frame.

---

# 13. Perspective Mapping

The portal should support mapping the source image into the virtual quad.

Conceptually:

```text
SOURCE RECTANGLE
┌──────────────┐
│              │
│    IMAGE     │
│              │
└──────────────┘
       ↓
PERSPECTIVE
TRANSFORM
       ↓
VIRTUAL QUAD
```

Use the existing Oculens geometry/compositing infrastructure wherever possible.

Do not duplicate existing perspective transformation code.

---

# 14. Portal Border

Render the portal boundary separately from its content.

This allows:

```text
Portal Content
      +
Portal Border
```

rather than baking the border into the transformed source image.

---

# 15. Portal Glow

A subtle glow may be generated from the portal boundary.

The glow should:

- remain anchored to the portal
- scale with portal size
- rotate with the portal
- remain bounded
- avoid excessive CPU cost

Do not introduce a GPU rendering system solely for the glow.

---

# 16. Portal Stability

The portal must not shake excessively when the user's fingers jitter.

Use the smoothed geometry from Phase 3.

Do not introduce a second unrelated smoothing system unless profiling or testing demonstrates a real need.

---

# 17. Portal Activation Animation

When the portal first appears:

```text
opacity
0
 ↓
0.25
 ↓
0.5
 ↓
1.0
```

Keep the transition short.

When it disappears:

```text
1.0
 ↓
0.5
 ↓
0
```

The portal should never remain permanently visible after the interaction ends.

---

# 18. Portal Interaction Feedback

The portal should provide visual feedback for:

### Stable

Normal appearance.

### Moving

Subtle glow/motion response.

### Resizing

Border responds smoothly.

### Rotating

Geometry follows continuously.

### Lost

Portal enters graceful fade.

Do not create complex effects yet.

---

# 19. Debug Mode

When debug mode is enabled, show:

```text
PORTAL
  ACTIVE

CENTER
  0.52, 0.48

WIDTH
  0.41

HEIGHT
  0.25

ROTATION
  13.2°

SCALE
  1.04

STABILITY
  0.92
```

Also display:

- index anchor points
- center
- quad corners
- portal bounds
- source mapping

---

# 20. Clean Mode

Clean mode should show only the intended portal experience.

Do not show:

- landmark numbers
- debug coordinates
- FPS tables
- raw hand telemetry
- technical state labels

unless the user explicitly enables debug mode.

---

# 21. Hand Loss Handling

If one hand disappears for a short period:

```text
ACTIVE
 ↓
TEMPORARILY UNCERTAIN
 ↓
GRACE PERIOD
```

If the hand returns:

```text
CONTINUE
```

If it does not:

```text
FADE
 ↓
INACTIVE
```

Do not snap the portal to:

```text
(0, 0)
```

or another arbitrary position.

---

# 22. Reacquisition

When both hands return:

```text
NO PORTAL
      ↓
VALID TWO-HAND GEOMETRY
      ↓
PORTAL REACTIVATES
```

The new portal position should derive from the current hand positions.

Do not use stale hand coordinates indefinitely.

---

# 23. Portal Rendering Order

Use a predictable rendering sequence:

```text
1. Base camera frame
        ↓
2. Portal source region
        ↓
3. Perspective transformation
        ↓
4. Portal content composite
        ↓
5. Portal border
        ↓
6. Portal glow
        ↓
7. Optional debug overlay
```

This prevents the border and debug information from being distorted by the perspective transformation.

---

# 24. Compositing

Use the existing compositor.

Conceptually:

\[
I_{out}
=
\alpha I_{portal}
+
(1-\alpha)I_{base}
\]

Use safe boundaries.

Avoid hard rectangular artifacts.

---

# 25. Performance

Portal rendering must remain real-time.

Measure:

```text
portal_geometry_ms
portal_transform_ms
portal_composite_ms
```

where appropriate.

Do not create large temporary arrays unnecessarily.

Avoid processing the entire camera frame if only the portal region requires transformation.

---

# 26. No Multi-Portal Support

Phase 4 is strictly:

```text
ONE USER
+
ONE PORTAL
```

Do not implement:

```text
portal #1
portal #2
portal #3
```

yet.

Multiple portals are a future experimental feature.

---

# 27. Testing

Create tests for:

### Portal activation

Valid geometry activates the portal.

### Portal deactivation

Invalid geometry eventually deactivates it.

### Position

Center follows interaction geometry.

### Scale

Distance changes affect portal size.

### Rotation

Angle changes affect portal orientation.

### Bounds

Portal geometry remains valid near frame edges.

### Hand loss

Temporary loss does not immediately destroy state.

### Fade

Activation/deactivation opacity stays within:

```text
0.0 → 1.0
```

### Perspective

Source image can be mapped into the portal quad.

### Compositing

Portal content blends correctly with the base frame.

---

# 28. Manual Verification

Run:

```bash
python main.py
```

Activate Hand Portal.

Test:

### Move

Move both hands together.

Expected:

```text
portal follows them
```

### Resize

Move hands apart.

Expected:

```text
portal grows
```

Move hands together.

Expected:

```text
portal shrinks
```

### Rotate

Move one hand around the other.

Expected:

```text
portal rotates
```

### Move Quickly

Move hands quickly.

Expected:

```text
portal remains stable and responsive
```

### Release

Remove one hand.

Expected:

```text
portal gracefully fades
```

### Return

Bring both hands back.

Expected:

```text
portal reappears at current hand position
```

---

# 29. Definition of Done

Phase 4 is complete when:

- [ ] Hand Portal exists as a selectable experiment.
- [ ] Portal activates with valid two-hand geometry.
- [ ] Portal follows hand midpoint.
- [ ] Portal scales with hand distance.
- [ ] Portal rotates with hand orientation.
- [ ] Portal uses Phase 3 geometry.
- [ ] Portal displays live camera content.
- [ ] Perspective mapping works.
- [ ] Portal border works.
- [ ] Portal glow works.
- [ ] Activation transition works.
- [ ] Deactivation transition works.
- [ ] Temporary hand loss is handled.
- [ ] Reacquisition works.
- [ ] Clean mode works.
- [ ] Debug mode works.
- [ ] Performance remains real-time.
- [ ] Automated tests pass.
- [ ] Existing six Oculens effects remain functional.
- [ ] Existing face vision remains functional.

---

# 30. Exit Condition

At the end of Phase 4:

```text
             🖐️                     🖐️
              ●─────────────────────●
              │                     │
              │                     │
              │       PORTAL        │
              │                     │
              │                     │
              ●─────────────────────●
```

The user can physically manipulate a virtual portal using both hands.

The portal:

```text
MOVES
RESIZES
ROTATES
ACTIVATES
FADES
```

in response to real computer-vision data.


