# Oculens — Phase 9: Advanced Spatial Effects & Vision-Driven Interaction

```md
# Oculens — Phase 9: Advanced Spatial Effects & Vision-Driven Interaction

## Status

Planned

---

# Phase Objective

Phase 9 transforms Oculens from a system where hands manipulate a portal into a system where **vision, hand geometry, motion, and spatial relationships directly drive the visual world**.

Phase 8 established:

```text
TWO HANDS
 ↓
SPATIAL RELATIONSHIP
 ↓
PORTAL TRANSFORM
 ↓
EFFECT
```

Phase 9 expands this into:

```text
CAMERA
 ↓
VISION
 ↓
HANDS
 ↓
GESTURES
 ↓
MOTION
 ↓
SPATIAL GEOMETRY
 ↓
EFFECT PARAMETERS
 ↓
VISUAL FIELD
 ↓
REAL-TIME RESPONSE
```

The objective is not simply to add more visual effects.

The objective is to make the visual system **react meaningfully to what the user is doing**.

---

# 1. Core Experience

The user should feel that the camera view has become an interactive visual environment.

For example:

```text
        🖐️
         │
         │
     ┌───┴───────┐
     │   PORTAL  │
     │           │
     │  ✦ ✦ ✦    │
     │ ✦     ✦   │
     │  ✦ ✦ ✦    │
     └───────────┘
```

Moving the portal:

```text
portal movement
      ↓
particle field follows
```

Moving quickly:

```text
fast hand movement
      ↓
energy increases
      ↓
trail appears
```

Pinching:

```text
🤏
 ↓
interaction intensity
```

Opening the hand:

```text
🖐️
 ↓
effect expands
```

The visual output should continuously respond to real interaction data.

---

# 2. Design Principle

Phase 9 introduces a stronger relationship:

```text
USER ACTION
     ↓
MEASUREMENT
     ↓
INTERPRETATION
     ↓
VISUAL RESPONSE
```

Never:

```text
random animation
     ↓
pretend it is vision-driven
```

Every major reactive behavior must have a measurable input.

Examples:

```text
Hand distance
    ↓
Portal scale

Hand velocity
    ↓
Particle velocity

Portal rotation
    ↓
Field rotation

Gesture state
    ↓
Effect mode

Target confidence
    ↓
Effect opacity

Motion speed
    ↓
Energy intensity
```

---

# 3. Scope

Phase 9 includes:

- Vision-driven effect parameters
- Portal-linked particles
- Motion trails
- Spatial energy fields
- Gesture-reactive effects
- Landmark-driven visual responses
- Portal-aware distortion
- Motion intensity mapping
- Interaction intensity
- Temporal visual state
- Effect parameter bindings
- Visual response smoothing
- Debug telemetry
- Performance controls
- Automated tests

Phase 9 does NOT include:

- true 3D reconstruction
- depth cameras
- full AR
- physics simulation
- GPU-first rewrite
- complex 3D engine
- neural rendering
- multiplayer interaction

---

# 4. Architecture

The architecture becomes:

```text
                  CAMERA
                    │
                    ▼
              VISION SYSTEM
                    │
          ┌─────────┴─────────┐
          │                   │
      FACE STATE          HAND STATE
          │                   │
          └─────────┬─────────┘
                    ▼
             INTERACTION
                    │
                    ▼
            SPATIAL GEOMETRY
                    │
                    ▼
          INTERACTION CONTEXT
                    │
                    ▼
             EFFECT ENGINE
                    │
       ┌────────────┼────────────┐
       ▼            ▼            ▼
    PORTAL       PARTICLES      FIELD
       │            │            │
       └────────────┼────────────┘
                    ▼
                COMPOSITOR
                    │
                    ▼
                 RENDER
```

The important addition is the **Interaction Context**.

---

# 5. Interaction Context

Create a standardized representation that effects can consume.

Conceptually:

```python
@dataclass
class InteractionContext:
    hand_count: int

    left_hand: Optional[HandState]
    right_hand: Optional[HandState]

    gesture_state: GestureState

    two_hand_state: Optional[TwoHandState]

    portal: Optional[PortalState]

    interaction_owner: InteractionOwner

    interaction_intensity: float

    timestamp: float
```

Do not make effects access raw hand detector internals.

---

# 6. Portal State

Create a normalized portal representation.

```python
@dataclass
class PortalState:
    center: Point
    width: float
    height: float

    scale: float
    rotation_deg: float

    quad: np.ndarray

    velocity: Tuple[float, float]
    speed: float

    angular_velocity: float

    active: bool
```

The portal becomes a reusable spatial object.

---

# 7. Vision-to-Effect Mapping

Phase 9 introduces explicit mappings.

Example:

```text
HAND DISTANCE
      ↓
PORTAL SCALE
      ↓
PARTICLE FIELD SCALE
```

Another:

```text
HAND VELOCITY
      ↓
MOTION INTENSITY
      ↓
ENERGY
      ↓
GLOW / TRAILS / PARTICLES
```

Another:

```text
PORTAL ROTATION
      ↓
FIELD ROTATION
```

Another:

```text
PINCH
      ↓
INTERACTION INTENSITY
```

Mappings should be explicit and testable.

---

# 8. Interaction Intensity

Introduce a normalized value:

```text
interaction_intensity ∈ [0, 1]
```

It represents how strongly the user is interacting with the system.

Possible inputs:

```text
hand velocity
gesture state
distance from portal
pinch amount
two-hand activity
```

The value should not jump instantly.

Use smoothing.

---

# 9. Interaction Intensity Formula

A simple initial model:

\[
I =
w_v V +
w_g G +
w_p P
\]

where:

- \(V\) = normalized movement intensity
- \(G\) = gesture contribution
- \(P\) = pinch contribution
- \(w_v+w_g+w_p=1\)

Keep the mapping configurable.

Do not overcomplicate the first implementation.

---

# 10. Motion Intensity

Normalize speed:

\[
V_n =
clamp
\left(
\frac{V}{V_{reference}},
0,1
\right)
\]

Then smooth:

\[
V_s =
\alpha V_n +
(1-\alpha)V_{previous}
\]

This becomes the primary input for motion-reactive effects.

---

# 11. Portal-Linked Particle Field

Introduce the first advanced visual experiment:

# PORTAL PARTICLE FIELD

The portal becomes an emitter.

Conceptually:

```text
       🖐️      🖐️

      ┌──────────┐
      │ PORTAL   │
      │  ✦ ✦ ✦  │
      │ ✦ ✦ ✦ ✦ │
      └──────────┘
          ↓
       particles
```

Particles originate from or around the portal.

---

# 12. Particle Requirements

The particle system should support:

```text
position
velocity
lifetime
age
size
opacity
direction
```

Keep the particle count bounded.

Example:

```text
MAX_PARTICLES
```

must be configurable.

---

# 13. Particle Emission

Emission should depend on interaction.

Low activity:

```text
few particles
```

High activity:

```text
more particles
```

Conceptually:

\[
E =
E_{base}
+
I \cdot E_{max}
\]

where:

```text
I = interaction intensity
```

---

# 14. Particle Origin

Particles should originate from the portal.

Possible emission modes:

```text
PORTAL_CENTER
PORTAL_BORDER
PORTAL_SURFACE
DIRECTIONAL
```

Start with:

```text
PORTAL_BORDER
```

because it visually reinforces the portal geometry.

---

# 15. Particle Direction

Particle direction can be influenced by:

```text
portal rotation
hand velocity
portal velocity
```

Example:

```text
fast movement →
particles trail →
```

The direction should be deterministic enough to remain visually stable.

Avoid purely random behavior every frame.

---

# 16. Particle Lifetime

Each particle has:

```text
birth_time
current_time
lifetime
```

Opacity can follow:

\[
A =
1-\frac{age}{lifetime}
\]

with optional easing.

Expired particles must be removed or recycled.

---

# 17. Particle Pool

Do not continuously allocate large numbers of particle objects.

Prefer a bounded pool.

Conceptually:

```text
ParticlePool
├── active particles
└── reusable particles
```

This helps preserve real-time performance.

---

# 18. Motion Trails

Phase 9 introduces stronger temporal trails.

The system can retain a bounded history of:

```text
portal position
portal rotation
portal scale
```

Example:

```text
Current
   ●
   │
   ●
   │
   ●
   │
Previous
```

The trail should decay over time.

---

# 19. Portal Motion Trail

When the portal moves:

```text
PORTAL
   ↓
previous positions
   ↓
fading visual trail
```

Fast movement produces stronger trails.

Stationary portal:

```text
trail gradually disappears
```

---

# 20. Trail Persistence

Expose:

```text
trail_persistence ∈ [0,1]
```

The trail must use bounded history.

Do not retain unlimited frames.

---

# 21. Spatial Energy Field

Introduce:

# PORTAL ENERGY FIELD

A subtle field surrounds the portal.

Conceptually:

```text
       ╱────────────╲
      │   PORTAL     │
       ╲────────────╱
       ~ ~ ~ ~ ~ ~ ~
```

The field can respond to:

```text
movement
rotation
scale
gesture
```

---

# 22. Field Behavior

Stationary:

```text
slow pulse
```

Moving:

```text
stronger pulse
```

Fast movement:

```text
compressed waves
+
stronger glow
+
motion trail
```

---

# 23. Energy Pulse

Use a time-based oscillator:

\[
P(t)=
\frac{
\sin(\omega t)+1
}{2}
\]

where:

\[
\omega =
\omega_0 +
V_s\omega_{motion}
\]

The user’s motion therefore changes the pulse rate.

---

# 24. Avoid Random Visual Noise

The visual system must not simply:

```text
random particles
random colors
random movement
```

Instead:

```text
vision input
 ↓
deterministic transformation
 ↓
visual output
```

Controlled variation can still be used for aesthetics.

---

# 25. Gesture-Reactive Effects

Use existing gestures:

```text
OPEN
PINCH
RELEASE
TWO_HAND_PRESENT
```

as meaningful visual states.

---

# 26. Open Hand

When:

```text
OPEN
```

the active visual system can:

```text
increase field radius
increase particle emission
increase portal energy
```

Use a smooth transition.

Do not instantly jump to maximum values.

---

# 27. Pinch

When:

```text
PINCH
```

the system can:

```text
compress field
focus particles
increase portal brightness
```

This should provide visual confirmation that the pinch was recognized.

---

# 28. Release

On:

```text
RELEASE
```

return gradually toward the baseline.

Do not abruptly reset all visual state.

---

# 29. Two-Hand Presence

When:

```text
TWO_HAND_PRESENT
```

the portal can enter an enhanced state.

For example:

```text
single hand
 ↓
normal field

two hands
 ↓
expanded field
```

Again, this should be a deliberate mapping, not an arbitrary animation.

---

# 30. Landmark-Driven Effects

Phase 9 can begin using individual hand landmarks.

Useful landmarks:

```text
wrist
thumb_tip
index_tip
middle_tip
ring_tip
pinky_tip
palm_center
```

Do not use every landmark for every effect.

Start with a small number.

---

# 31. Index Finger Interaction

The index fingertip can control a spatial point.

Example:

```text
INDEX TIP
   ↓
FIELD CENTER
```

Moving the index:

```text
field follows fingertip
```

This can become the foundation for future spatial painting.

---

# 32. Finger Distance

Pinch distance:

\[
d =
||P_{thumb}-P_{index}||
\]

Normalize against hand size.

Then:

```text
small d
 ↓
high pinch amount
```

and:

```text
large d
 ↓
low pinch amount
```

This produces a continuous control signal rather than only a binary gesture.

---

# 33. Continuous Pinch Control

Introduce:

```text
pinch_amount ∈ [0,1]
```

This is different from:

```text
PINCHED
RELEASED
```

Example:

```text
open hand
    0.0
     │
     │
     0.5
     │
     │
pinched
    1.0
```

This allows smooth visual parameter control.

---

# 34. First Continuous Pinch Experiment

Use:

```text
pinch_amount
      ↓
portal energy concentration
```

Example:

```text
low pinch
 ↓
wide soft field

high pinch
 ↓
tight concentrated field
```

---

# 35. Portal Distortion

Introduce a subtle portal distortion effect.

The portal can distort the underlying camera region using:

```text
radial displacement
perspective displacement
wave displacement
```

Start with a lightweight radial/perspective transformation.

Do not build a full shader system.

---

# 36. Motion-Driven Distortion

Use portal speed:

```text
low speed
 ↓
minimal distortion

high speed
 ↓
stronger distortion
```

Clamp the maximum amount.

The distortion must remain visually readable.

---

# 37. Rotation-Driven Field

Use portal rotation:

\[
F_{angle}=R_{portal}
\]

The surrounding energy field rotates with the portal.

This creates a direct connection between:

```text
hand rotation
 ↓
portal rotation
 ↓
visual field rotation
```

---

# 38. Scale-Driven Field

Use:

```text
portal scale
 ↓
field radius
```

When the user expands the portal:

```text
portal grows
 ↓
field grows
 ↓
particle region grows
```

---

# 39. Spatial Effect Context

Extend `EffectContext` carefully.

Conceptually:

```python
@dataclass
class EffectContext:
    frame
    scene_state
    target
    geometry
    motion
    parameters
    timing

    interaction
    portal
    hand_states
    gesture_state
```

Do not make these fields mandatory if an effect does not need them.

---

# 40. Effect Requirements

Effects should declare what information they require.

Example:

```text
Original
 → FRAME

Grayscale
 → FRAME

Region
 → FRAME + TARGET

Portal Particle Field
 → FRAME + PORTAL + INTERACTION

Gesture Field
 → FRAME + HAND + GESTURE

Signature Portal
 → FRAME + TARGET + PORTAL + MOTION
```

This keeps the effect system modular.

---

# 41. Effect Parameter Binding

Introduce a lightweight parameter binding concept.

Example:

```python
ParameterBinding(
    source="portal.speed",
    target="signature.glow_intensity",
    input_range=(0, 500),
    output_range=(0.2, 1.0)
)
```

The binding layer converts measurements into effect parameters.

---

# 42. Parameter Binding Pipeline

```text
VISION
 ↓
MEASUREMENT
 ↓
NORMALIZATION
 ↓
MAPPING
 ↓
EFFECT PARAMETER
```

Example:

```text
hand speed
 ↓
normalize 0–1
 ↓
map 0.2–1.0
 ↓
glow intensity
```

---

# 43. Parameter Binding Safety

Bindings must:

- clamp values
- smooth values
- handle missing input
- handle lost hands
- avoid NaN/Infinity
- avoid abrupt jumps

---

# 44. Missing Vision Data

If an effect requires hands but no hands are available:

```text
hand data missing
 ↓
effect uses safe fallback
```

Do not crash.

Do not invent fake coordinates.

Possible behavior:

```text
fade toward baseline
```

---

# 45. Tracking Confidence

Use confidence as a reliability signal.

For example:

```text
high confidence
 ↓
full visual response
```

```text
low confidence
 ↓
reduced response
```

This prevents noisy tracking from producing aggressive visual changes.

---

# 46. Confidence Mapping

Conceptually:

\[
A =
A_{min}
+
C(A_{max}-A_{min})
\]

where:

```text
C = confidence
```

The exact mapping should be configurable.

---

# 47. Temporal Visual State

Advanced effects may maintain state across frames.

Examples:

```text
particle system
trail history
energy pulse phase
previous portal state
```

All state must have explicit lifecycle methods:

```text
initialize()
process()
reset()
dispose()
```

---

# 48. Effect Reset

When the user changes effects:

```text
OLD EFFECT
 ↓
reset/dispose
 ↓
NEW EFFECT
```

Temporal buffers must not accidentally leak between effects.

---

# 49. Effect Switching

Switching between:

```text
Original
Grayscale
Edge
Color Map
Region
Signature
Portal Field
```

must remain safe.

No stale particle/trail state should appear in unrelated effects.

---

# 50. New Experimental Effects

Phase 9 may introduce these as experimental effects:

### Portal Field

```text
Portal
+
Energy field
```

### Particle Portal

```text
Portal
+
Particles
```

### Motion Portal

```text
Portal
+
Motion trails
```

### Gesture Field

```text
Hand gesture
+
Reactive visual field
```

### Spatial Warp

```text
Portal
+
Camera distortion
```

### Vision Field

```text
Hand / face movement
+
Reactive environment
```

These should remain clearly marked as experimental.

---

# 51. First Priority

Do not implement all six experimental effects simultaneously.

Build in this order:

```text
1. Portal Field
2. Particle Portal
3. Motion Trail
4. Gesture Field
5. Spatial Warp
6. Combined Vision Field
```

Each stage must be validated before the next.

---

# 52. Portal Field — Exit Condition

The portal field is complete when:

- field follows portal
- field scales with portal
- field rotates with portal
- field reacts to portal velocity
- field fades when portal becomes inactive
- no frame-rate-dependent instability occurs

---

# 53. Particle Portal — Exit Condition

Complete when:

- particles originate from portal
- emission responds to interaction
- particles have bounded lifetime
- particles are bounded in count
- particles follow portal movement
- particles do not cause major FPS degradation

---

# 54. Motion Trail — Exit Condition

Complete when:

- trail follows portal history
- fast movement creates stronger trails
- stationary portal fades trail
- trail memory is bounded
- trail remains stable at different FPS

---

# 55. Gesture Field — Exit Condition

Complete when:

```text
OPEN
PINCH
RELEASE
TWO_HAND_PRESENT
```

produce distinct, intentional visual responses.

No accidental rapid switching.

---

# 56. Spatial Warp — Exit Condition

Complete when:

- warp is confined to portal region
- warp follows portal geometry
- distortion responds to movement
- boundaries remain safe
- no visible frame corruption occurs

---

# 57. Combined Vision Field

The final Phase 9 experiment combines:

```text
HANDS
+
PORTAL
+
MOTION
+
GESTURE
+
EFFECT
```

Conceptually:

```text
             🖐️       🖐️
              \       /
               \     /
             ┌─────────┐
             │ PORTAL  │
             │ ✦ ~ ✦  │
             │ ~ ✦ ~  │
             └─────────┘
                ╱│╲
              ✦ ✦ ✦
            motion field
```

---

# 58. Performance Requirements

Phase 9 must preserve Oculens's real-time philosophy.

Targets:

```text
≥ 30 FPS minimum
45–60 FPS preferred
```

Advanced effects must not silently destroy responsiveness.

---

# 59. Adaptive Quality

If performance drops:

```text
FPS ↓
 ↓
reduce particle count
 ↓
reduce trail length
 ↓
reduce field resolution
 ↓
reduce distortion quality
```

Do not sacrifice the entire application.

---

# 60. Quality Levels

Provide:

```text
LOW
MEDIUM
HIGH
```

for experimental effects.

Example:

### LOW

```text
low particles
short trails
simple field
```

### MEDIUM

```text
moderate particles
moderate trails
normal field
```

### HIGH

```text
higher particles
longer trails
stronger visual processing
```

Defaults should prioritize stable performance.

---

# 61. Performance Telemetry

Debug mode should show:

```text
FPS
Frame Time
Vision Time
Interaction Time
Effect Time
Composite Time
Render Time
Particle Count
Trail Length
Interaction Intensity
Portal Speed
```

---

# 62. Debug Visualization

Debug mode should optionally display:

```text
LEFT HAND
RIGHT HAND

INDEX TIP
THUMB TIP

PORTAL QUAD

PORTAL CENTER

PORTAL VELOCITY

INTERACTION INTENSITY

PINCH AMOUNT

GESTURE

ACTIVE EFFECT

PARTICLE COUNT
```

---

# 63. Clean Mode

Clean mode should remain visually minimal.

Do not show:

```text
coordinates
FPS
particle count
debug vectors
```

unless explicitly enabled.

---

# 64. Testing

Add tests for:

```text
test_interaction_intensity
test_speed_normalization
test_pinch_amount
test_parameter_binding
test_parameter_binding_clamping
test_parameter_binding_smoothing
test_portal_state
test_portal_velocity
test_particle_lifetime
test_particle_pool
test_particle_emission
test_trail_decay
test_gesture_visual_mapping
test_confidence_mapping
test_missing_hand_fallback
test_effect_requirements
test_effect_state_reset
test_spatial_warp_bounds
```

---

# 65. Deterministic Testing

Randomized visual systems should support deterministic tests.

Use:

```text
seeded random generator
```

for particle behavior where reproducibility is required.

Do not rely on uncontrolled randomness in automated tests.

---

# 66. Performance Tests

Measure:

```text
particle processing time
trail processing time
field processing time
warp processing time
combined effect processing time
```

Verify the application remains within acceptable frame budgets.

---

# 67. Manual Verification

Launch:

```bash
python main.py
```

---

## Test 1 — Portal Field

Create portal.

Expected:

```text
field appears around portal
```

Move portal.

Expected:

```text
field follows
```

---

## Test 2 — Scale

Move hands apart.

Expected:

```text
portal grows
field grows
```

Move together.

Expected:

```text
portal shrinks
field shrinks
```

---

## Test 3 — Rotation

Rotate hands.

Expected:

```text
portal rotates
field rotates
```

---

## Test 4 — Motion

Move portal slowly.

Expected:

```text
small visual response
```

Move quickly.

Expected:

```text
stronger field
stronger trail
```

---

## Test 5 — Pinch

Pinch.

Expected:

```text
field becomes concentrated
```

Release.

Expected:

```text
field returns smoothly
```

---

## Test 6 — Particle Emission

Move hands.

Expected:

```text
particle emission increases
```

Stop.

Expected:

```text
particles gradually decrease
```

---

## Test 7 — Hand Loss

Remove one hand.

Expected:

```text
visual state stabilizes
```

No sudden explosion of particles.

---

## Test 8 — Performance

Run combined effect.

Expected:

```text
stable frame delivery
```

No persistent frame backlog.

---

# 68. Phase 6 + 7 + 8 + 9 Integration

The system now becomes:

```text
                    OCULENS
                       │
              ┌────────┴────────┐
              │                 │
           VISION             HANDS
              │                 │
              └────────┬────────┘
                       ↓
                  INTERACTION
                       ↓
              ┌────────┴────────┐
              │                 │
           GESTURE          TWO-HAND
              │              GEOMETRY
              │                 │
              └────────┬────────┘
                       ↓
                  PORTAL STATE
                       ↓
                VISION MAPPINGS
                       ↓
                 EFFECT ENGINE
                       ↓
           ┌───────────┼───────────┐
           ↓           ↓           ↓
        PORTAL      PARTICLES     FIELD
           │           │           │
           └───────────┼───────────┘
                       ↓
                  COMPOSITOR
                       ↓
                    RENDER
```

---

# 69. Example Complete Interaction

A complete session could look like:

```text
Open Oculens
      ↓
Hands detected
      ↓
Two-hand ready
      ↓
Create portal
      ↓
Move portal
      ↓
Resize portal
      ↓
Rotate portal
      ↓
Portal field appears
      ↓
Move quickly
      ↓
Particles + trail increase
      ↓
Pinch
      ↓
Energy concentrates
      ↓
Release
      ↓
Energy relaxes
      ↓
Select Signature
      ↓
Signature reacts to portal
      ↓
Move again
      ↓
Visual field responds
```

The system should feel continuous rather than like a collection of unrelated demos.

---

# 70. Architecture Rules

Do NOT put:

```text
particle logic
gesture recognition
portal logic
hand detection
```

inside:

```text
signature_effect.py
```

Keep responsibilities separated.

The intended separation is:

```text
vision/
    hand detection
    landmarks

interaction/
    gestures
    two-hand geometry
    interaction ownership
    portal state

effects/
    visual transformations
    particles
    fields
    distortion

rendering/
    compositing
    display
```

---

# 71. No Monolithic Effect

Do not create:

```text
mega_effect.py
```

containing:

- hand tracking
- gesture recognition
- particles
- portal geometry
- rendering
- UI

Each subsystem must remain independently testable.

---

# 72. Explicit Out-of-Scope

Do NOT implement:

- full 3D reconstruction
- depth estimation
- volumetric effects
- true physics simulation
- GPU rewrite
- OpenGL renderer replacement
- AR headset integration
- eye tracking
- voice interaction
- multi-user tracking
- multiplayer effects
- neural rendering
- custom model training
- unlimited particle systems
- unrestricted effect graphs

These can be future directions.

---

# 73. Definition of Done

Phase 9 is complete when:

- [ ] Interaction Context exists.
- [ ] Portal State is standardized.
- [ ] Vision measurements can drive effect parameters.
- [ ] Interaction intensity is normalized and smoothed.
- [ ] Motion intensity is normalized.
- [ ] Portal Field works.
- [ ] Particle Portal works.
- [ ] Motion Trail works.
- [ ] Gesture Field works.
- [ ] Spatial Warp works.
- [ ] Combined Vision Field works.
- [ ] Gesture responses are intentional.
- [ ] Pinch amount can be used continuously.
- [ ] Portal movement affects visual output.
- [ ] Portal scale affects visual output.
- [ ] Portal rotation affects visual output.
- [ ] Portal velocity affects visual output.
- [ ] Tracking confidence affects visual stability.
- [ ] Missing hand data is handled safely.
- [ ] Effect state resets correctly.
- [ ] Particle memory is bounded.
- [ ] Trail memory is bounded.
- [ ] Performance telemetry is available.
- [ ] Clean mode remains clean.
- [ ] Debug mode exposes the new measurements.
- [ ] Automated tests pass.
- [ ] Manual real-camera testing succeeds.

---

# 74. Exit Condition

At the end of Phase 9, Oculens should no longer feel like:

```text
CAMERA
+
FILTERS
+
HAND CONTROLS
```

It should feel like:

```text
CAMERA
   ↓
UNDERSTANDING
   ↓
INTERACTION
   ↓
SPATIAL WORLD
   ↓
VISUAL RESPONSE
```

The user's movements become inputs to a continuously responding visual environment.

The core loop becomes:

```text
SEE
 ↓
UNDERSTAND
 ↓
INTERACT
 ↓
TRANSFORM
 ↓
RESPOND
 ↓
SEE AGAIN
```

That loop is the foundation for the next stage of Oculens.
```

