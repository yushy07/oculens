# `PHASE_1_HAND_VISION.md`

```md
# Oculens — Phase 1: Hand Vision

## Status

Planned

## Phase Objective

Teach Oculens to understand human hands in real time.

Phase 1 introduces the first actual hand-computer-vision implementation on top of the architectural foundation created in Phase 0.

The goal is:

```text
CAMERA
   ↓
HAND DETECTION
   ↓
HAND LANDMARKS
   ↓
LEFT / RIGHT HAND IDENTIFICATION
   ↓
NORMALIZED HAND STATE
   ↓
DEBUG HAND VIEW
```

The phase is successful when Oculens can reliably detect and track up to two hands and expose their landmarks as structured data.

No gesture-controlled effects are implemented in this phase.

---

# 1. Scope

Phase 1 implements:

- real-time hand detection
- hand landmark detection
- support for up to two hands
- left/right handedness
- hand confidence
- landmark coordinates
- normalized coordinates
- hand bounding boxes
- wrist position
- palm center
- thumb tip
- index tip
- middle fingertip
- ring fingertip
- pinky fingertip
- temporal hand identity continuity where supported
- debug visualization
- performance measurement
- hand-vision tests

Phase 1 does NOT implement:

- pinch recognition
- open-hand recognition
- two-hand gesture recognition
- virtual portals
- hand-controlled effects
- gesture-controlled menus
- gesture-based experiment switching

Those belong to Phase 2 and later.

---

# 2. Core Principle

The computer vision system should convert:

```text
RAW CAMERA FRAME
        ↓
HAND OBSERVATION
        ↓
STRUCTURED HAND STATE
```

The rest of Oculens should not need to know which hand-vision library produced the landmarks.

The abstraction is:

```text
Hand Vision Implementation
        ↓
HandObservation
        ↓
HandState
        ↓
Future Gesture System
```

---

# 3. Target

The initial target is:

> Human hands, with a maximum of two simultaneously tracked hands.

The system should support:

```text
NO HANDS
```

```text
ONE HAND
```

```text
TWO HANDS
```

It should not attempt unlimited-hand tracking.

---

# 4. Hand Detection Technology

Use the hand-vision implementation selected during Phase 1 implementation based on:

- local/offline operation
- landmark quality
- CPU performance
- Python compatibility
- two-hand support
- installation reliability
- maintainability

Do not add unnecessary vision dependencies.

The detector must provide real landmarks from the camera.

Do not fake landmark coordinates.

Do not animate synthetic hands.

Do not hardcode hand positions.

---

# 5. Detector Architecture

Use the interface created during Phase 0.

Conceptually:

```python
class BaseHandDetector:
    def detect(self, frame) -> list[HandObservation]:
        ...
```

The concrete implementation should remain replaceable.

For example:

```text
BaseHandDetector
       │
       └── ConcreteHandDetector
```

The rest of Oculens must depend on the abstraction rather than the specific library.

---

# 6. HandObservation

Each detection should produce a standardized observation.

Conceptually:

```python
@dataclass
class HandObservation:
    id: int | None
    handedness: str | None
    confidence: float
    landmarks: HandLandmarks
    bounds: tuple[float, float, float, float] | None
    timestamp: float
```

Where:

```text
bounds
=
(x, y, width, height)
```

using normalized coordinates unless explicitly converted for rendering.

---

# 7. Landmark System

Represent the detected landmarks independently of the underlying vision library.

Conceptually:

```python
@dataclass
class Landmark:
    x: float
    y: float
    z: float | None = None
    visibility: float | None = None
```

The primary coordinate system is normalized:

```text
x = 0.0 → 1.0
y = 0.0 → 1.0
```

This allows the hand system to remain independent of camera resolution.

---

# 8. Required Semantic Landmarks

Expose convenient access to at least:

```text
WRIST

THUMB_TIP

INDEX_TIP

MIDDLE_TIP

RING_TIP

PINKY_TIP
```

The complete landmark set should also be retained where the selected detector provides it.

The architecture should not throw away landmarks simply because Phase 1 only uses a few of them.

---

# 9. HandState

Create a normalized runtime representation.

Conceptually:

```python
@dataclass
class HandState:
    id: int | None
    handedness: str | None
    confidence: float
    landmarks: HandLandmarks
    wrist: Landmark
    palm_center: Landmark
    index_tip: Landmark
    thumb_tip: Landmark
    middle_tip: Landmark
    ring_tip: Landmark
    pinky_tip: Landmark
    bounding_box: tuple[float, float, float, float] | None
    timestamp: float
```

The exact internal representation may differ if there is a strong architectural reason, but the semantic information must remain available.

---

# 10. Palm Center

Calculate a stable palm-center representation from appropriate palm landmarks.

The palm center should not simply be a hardcoded point.

It should be derived from actual detected landmarks.

The purpose is to provide a stable reference point for future interaction geometry.

---

# 11. Handedness

When supported by the selected hand-vision implementation, expose:

```text
LEFT
RIGHT
UNKNOWN
```

Do not assume that the first detected hand is always the left hand.

Do not use list position as handedness.

---

# 12. Confidence

Every hand observation should expose a confidence/reliability value where the underlying detector provides one.

Normalize it to:

```text
0.0 → 1.0
```

The confidence value will later be used by:

- gesture recognition
- interaction activation
- gesture stability
- UI feedback

Do not fabricate confidence values if the detector does not provide them.

If the selected detector has no direct confidence value, document the chosen reliability proxy rather than silently presenting an invented probability.

---

# 13. Bounding Box

Derive a bounding box from actual landmarks where required.

The box must:

- contain the detected hand
- remain inside frame bounds
- use normalized coordinates internally
- be convertible to pixel coordinates for rendering

Conceptually:

```text
      ┌───────────────┐
      │       ●       │
      │   ●       ●   │
      │       ●       │
      │  ●         ●  │
      └───────────────┘
```

---

# 14. Two-Hand Support

When two hands are visible:

```text
LEFT HAND                    RIGHT HAND

   ●                              ●
  /|\                            /|\
 / | \                          / | \
   |                              |
```

The system should expose both independently.

Conceptually:

```python
hands = [
    left_hand,
    right_hand,
]
```

Do not merge them into one hand representation.

---

# 15. Hand Identity

The system should preserve hand identity between frames when possible.

For example:

```text
Frame 1
LEFT  → ID 0
RIGHT → ID 1

Frame 2
LEFT  → ID 0
RIGHT → ID 1
```

Identity should not randomly swap merely because detection ordering changes.

Use handedness and/or spatial association as appropriate.

Keep this simple.

The goal is stable interaction, not a complex multi-object tracking framework.

---

# 16. Temporal Stability

Raw landmarks may jitter.

Phase 1 should provide lightweight temporal stabilization where needed.

Potentially smooth:

```text
wrist
palm center
thumb tip
index tip
```

The smoothing must not introduce excessive latency.

The purpose is:

```text
RAW LANDMARK
     ↓
SMOOTH LANDMARK
```

not:

```text
RAW LANDMARK
     ↓
HEAVILY DELAYED LANDMARK
```

Keep the raw observation available if debugging or future processing requires it.

---

# 17. Frame Lifecycle

Integrate hand vision into the existing pipeline without disrupting face vision.

Conceptually:

```text
Camera Frame
      ↓
Frame Preparation
      ↓
Face Vision
      │
      ├───────────────┐
      ↓               ↓
Face State       Hand Detection
                      ↓
                 Hand State
                      ↓
                 Scene / Runtime
```

The exact orchestration should respect the existing Oculens architecture.

Do not duplicate camera capture for the hand detector.

The hand detector should consume the existing frame.

---

# 18. Processing Resolution

Hand detection may use a processing-resolution copy of the frame.

For example:

```text
Camera
1280 × 720
     ↓
Processing frame
640 × 360
     ↓
Hand detection
     ↓
Normalized landmarks
     ↓
Full-resolution rendering
```

Do not unnecessarily process the full-resolution frame if performance profiling shows it is wasteful.

All coordinates must be correctly mapped back into the normalized/full-frame coordinate system.

---

# 19. Performance

Phase 1 must preserve Oculens's real-time philosophy.

Measure:

```text
hand_detection_ms
hand_processing_ms
```

where appropriate.

The existing metrics must continue to work.

Do not allow:

```text
camera
 ↓
face detection
 ↓
hand detection
 ↓
effect
```

to create stale frame buildup.

Always prefer current frame data.

---

# 20. Debug Hand View

The first visible Phase 1 experiment is:

# DEBUG HAND VIEW

It should visualize the actual detected hand landmarks.

For one hand:

```text
       ●
      / \
     ●   ●
      \ /
       ●
      /|\
     / | \
    ●  ●  ●
```

The exact visual appearance can be polished later.

---

# 21. Debug Information

When debug mode is enabled, show useful information such as:

```text
HANDS: 2

LEFT
Confidence: 94%
Wrist: 0.42, 0.71
Index: 0.48, 0.43

RIGHT
Confidence: 91%
Wrist: 0.67, 0.70
Index: 0.61, 0.42
```

Only display values derived from the actual vision system.

---

# 22. Clean Mode

When debug mode is disabled:

```text
NO HAND LANDMARKS
NO DEBUG TEXT
NO TECHNICAL OVERLAY
```

The existing Oculens clean visual experience must remain clean.

---

# 23. Failure Handling

Handle:

### No hands

```text
hands = []
```

This is a normal state.

Do not treat it as an error.

### One hand

Continue normally.

### Two hands

Track both.

### Low confidence

Expose the confidence and allow future interaction layers to decide whether the observation is usable.

### Detector failure

Do not crash Oculens.

Return an appropriate empty/unavailable state and preserve the camera pipeline.

### Camera failure

Use the existing camera error handling.

Do not duplicate camera error logic inside hand vision.

---

# 24. Interaction Boundary

Phase 1 ends at:

```text
HAND VISION
      ↓
HAND STATE
```

It does not decide:

```text
"this is a pinch"
```

or:

```text
"the user wants to select Edge"
```

Those belong to Phase 2.

---

# 25. Testing

Create automated tests covering:

## Landmark Tests

- normalized coordinate creation
- semantic landmark access
- optional Z coordinate
- confidence handling
- invalid coordinate handling

## Hand State Tests

- zero hands
- one hand
- two hands
- left/right identification
- state construction
- timestamps

## Geometry Tests

- bounding-box derivation
- palm-center calculation
- coordinate normalization
- coordinate conversion

## Detector Tests

Where possible, use static/synthetic test frames.

Do not require a physical webcam for unit tests.

---

# 26. Manual Verification

Run:

```bash
python main.py
```

Then verify:

1. Oculens launches.
2. Existing face vision continues working.
3. Hand detection activates when enabled.
4. One hand is detected.
5. Two hands are detected.
6. Left/right identity is stable.
7. Landmark positions follow actual movement.
8. Wrist and fingertips are correctly located.
9. Hand bounding boxes follow the hand.
10. Debug visualization matches actual landmarks.
11. Removing the hands produces a normal no-hand state.
12. Rapid hand movement does not crash the system.
13. Camera errors remain handled correctly.
14. Existing effects remain functional.

---

# 27. Definition of Done

Phase 1 is complete when:

- [ ] Real hand detection works.
- [ ] Up to two hands are supported.
- [ ] Landmarks are exposed.
- [ ] Left/right handedness is available.
- [ ] Confidence is available.
- [ ] Wrist is available.
- [ ] Palm center is available.
- [ ] Thumb tip is available.
- [ ] Index tip is available.
- [ ] Middle tip is available.
- [ ] Ring tip is available.
- [ ] Pinky tip is available.
- [ ] Bounding boxes work.
- [ ] Normalized coordinates work.
- [ ] Hand identity is stable where possible.
- [ ] Basic temporal smoothing works where necessary.
- [ ] Debug Hand View works.
- [ ] No-hand state works.
- [ ] One-hand state works.
- [ ] Two-hand state works.
- [ ] Performance is measured.
- [ ] Existing Oculens functionality remains intact.
- [ ] Automated tests pass.

---

# 28. Exit Condition

The final Phase 1 state is:

```text
CAMERA
   ↓
REAL HAND DETECTOR
   ↓
LEFT / RIGHT HANDS
   ↓
LANDMARKS
   ↓
NORMALIZED HAND STATE
   ↓
DEBUG HAND VIEW
```

No visual effect depends on the hands yet.

Oculens now genuinely understands where the user's hands are.

This becomes the input foundation for:

# PHASE 2 — GESTURE SYSTEM
```

---

# `PHASE_2_GESTURE_SYSTEM.md`

```md
# Oculens — Phase 2: Gesture System

## Status

Planned

## Phase Objective

Convert the hand geometry produced by Phase 1 into a small, reliable set of semantic gestures.

Phase 2 introduces:

```text
HAND LANDMARKS
      ↓
GEOMETRIC FEATURES
      ↓
TEMPORAL GESTURE RECOGNITION
      ↓
SEMANTIC GESTURE STATE
```

The goal is not to build a huge gesture-recognition framework.

The goal is to make three fundamental interactions reliable:

```text
OPEN HAND
PINCH
TWO-HAND INTERACTION
```

with:

```text
RELEASE
```

as an important temporal transition.

---

# 1. Scope

Phase 2 implements:

- hand presence interpretation
- open-hand recognition
- pinch recognition
- pinch release recognition
- two-hand presence recognition
- two-hand interaction state
- temporal gesture state machine
- pinch hysteresis
- gesture confidence
- gesture debounce
- gesture cooldown
- gesture stability
- gesture debug visualization
- automated gesture tests

Phase 2 does NOT implement:

- effect switching
- virtual portal creation
- virtual buttons
- gesture-controlled menus
- gesture-driven Signature Effect
- hand-controlled rendering
- spatial UI

Those belong to later phases.

---

# 2. Input

Phase 2 consumes the output of Phase 1:

```text
HandState
```

or the equivalent standardized hand observations.

It must not directly access:

```text
cv2.VideoCapture
```

or camera hardware.

It must not contain camera-management logic.

---

# 3. Output

The gesture system produces semantic interaction information.

Conceptually:

```text
HandState
    ↓
GestureRecognizer
    ↓
GestureState
```

The rest of the application should be able to ask:

```text
What gesture is currently active?
```

without calculating fingertip distances itself.

---

# 4. Initial Gesture Vocabulary

Keep the initial vocabulary intentionally small.

```text
1. OPEN_HAND
2. PINCH
3. RELEASE
4. TWO_HAND_PRESENT
```

`TWO_HAND_INTERACTION` may be represented as an active two-hand interaction state when the appropriate conditions are satisfied.

Do not add:

- thumbs up
- fist
- swipe
- pointing
- peace sign
- wave
- finger counting
- rotation gestures

until the basic interaction model is reliable.

---

# 5. Gesture State Machine

The gesture system must be temporal.

Do not treat gestures as simple frame-level booleans.

Conceptually:

```text
                    ┌──────────────┐
                    │     NONE     │
                    └──────┬───────┘
                           │
                     Hand detected
                           ↓
                    ┌──────────────┐
                    │  HAND READY  │
                    └──────┬───────┘
                           │
                    Pinch candidate
                           ↓
                  ┌──────────────────┐
                  │ PINCH_CANDIDATE  │
                  └────────┬─────────┘
                           │
                   Stable threshold
                           ↓
                    ┌──────────────┐
                    │    PINCHED   │
                    └──────┬───────┘
                           │
                    Distance increases
                           ↓
                    ┌──────────────┐
                    │   RELEASED   │
                    └──────┬───────┘
                           │
                         Reset
                           ↓
                    ┌──────────────┐
                    │     NONE     │
                    └──────────────┘
```

Two-hand interaction exists alongside this state system.

---

# 6. Open Hand

## Purpose

Open-hand detection establishes:

```text
HAND_VISIBLE
```

It also provides a natural ready state for future interaction.

Conceptually:

```text
🖐
```

The recognizer should use actual hand geometry rather than a single arbitrary landmark distance.

Potential geometric indicators include:

- fingertip extension
- finger joint relationships
- distance from fingertips to palm
- finger spread

The exact mathematical method should be selected during implementation based on the available Phase 1 landmarks.

Do not over-engineer it.

---

# 7. Open-Hand Reliability

An open hand should not flicker rapidly:

```text
OPEN
CLOSED
OPEN
CLOSED
OPEN
```

because of minor landmark noise.

Use temporal stability.

For example:

```text
candidate
   ↓
stable for N frames
   ↓
OPEN_HAND
```

The exact frame count should be configurable and validated through testing.

---

# 8. Pinch

## Definition

The primary pinch gesture is:

```text
THUMB TIP
     ●
      \
       \
        ●
     INDEX TIP
```

The fundamental measurement is:

\[
d = ||P_{thumb}-P_{index}||
\]

where:

```text
Pthumb = thumb-tip position
Pindex = index-tip position
```

---

# 9. Normalize Pinch Distance

Do NOT use only raw pixel distance.

A hand that is close to the camera naturally has larger pixel distances.

Instead normalize the thumb-index distance using a scale reference derived from the hand.

For example:

\[
d_{normalized} =
\frac{d_{thumb,index}}
{S_{hand}}
\]

where `S_hand` is a suitable hand-size reference.

Possible reference measurements include a palm dimension or another stable landmark distance.

The exact reference should be chosen based on Phase 1's landmark quality.

The objective is:

```text
Same physical pinch
    ↓
Similar normalized value
```

even when the hand moves toward or away from the camera.

---

# 10. Pinch Thresholds

Use two thresholds.

Do NOT use:

```text
if distance < threshold:
    PINCH
else:
    RELEASE
```

Instead use hysteresis:

```text
PINCH_ENTER_THRESHOLD
```

and:

```text
PINCH_RELEASE_THRESHOLD
```

with:

```text
PINCH_ENTER_THRESHOLD
<
PINCH_RELEASE_THRESHOLD
```

Conceptually:

```text
distance
   │
   │       RELEASE
   │───────────────
   │
   │
   │       PINCH
   │───────────────
   │
   └──────────────────→
```

This prevents rapid state oscillation near the threshold.

---

# 11. Pinch State

Use at least:

```text
NONE
PINCH_CANDIDATE
PINCHED
RELEASED
```

The transition should be:

```text
NONE
 ↓
distance approaches pinch threshold
 ↓
PINCH_CANDIDATE
 ↓
stable pinch condition
 ↓
PINCHED
```

Then:

```text
PINCHED
 ↓
distance exceeds release threshold
 ↓
RELEASED
 ↓
NONE
```

---

# 12. Pinch Debouncing

A single frame should not normally activate a pinch action.

Use temporal confirmation.

Conceptually:

```text
Frame 1   pinch candidate
Frame 2   pinch candidate
Frame 3   pinch candidate
Frame 4   stable pinch
              ↓
           PINCHED
```

The exact required duration should be configurable.

The purpose is to reject:

- landmark noise
- one-frame detection errors
- motion blur
- accidental threshold crossings

---

# 13. Pinch Release

Release is an important semantic event.

When:

```text
thumb-index distance
```

moves beyond the release threshold for a stable period:

```text
PINCHED
   ↓
RELEASED
```

The released state should be observable as an event/state transition.

This will later be used for:

```text
select
drop
confirm
finish interaction
```

---

# 14. Gesture Cooldown

After a pinch completes:

```text
PINCHED
 ↓
RELEASED
 ↓
COOLDOWN
```

During cooldown, the same physical gesture should not immediately retrigger an action.

Conceptually:

```text
PINCH
 ↓
ACTION
 ↓
COOLDOWN
 ↓
READY
```

This becomes especially important in Phase 6 when pinch may select UI elements.

---

# 15. Two-Hand Presence

When two valid hands are visible:

```text
🖐️       🖐️
```

the system should expose:

```text
TWO_HAND_PRESENT
```

This does not automatically mean that the user is performing a two-hand gesture.

It simply establishes that two usable hands are available.

---

# 16. Two-Hand Interaction

For future virtual geometry, a stronger state may be useful:

```text
TWO_HAND_INTERACTION
```

This should require stable observations from both hands.

Conceptually:

```text
LEFT HAND VALID
      +
RIGHT HAND VALID
      ↓
TWO-HAND READY
      ↓
INTERACTION
```

Do not create the portal yet.

Phase 2 only establishes the semantic interaction state.

---

# 17. Active Hand

For one-hand gestures, maintain:

```text
active_hand_id
```

This prevents the interaction system from randomly switching between hands.

For example:

```text
LEFT = active
RIGHT = ignored for one-hand gesture
```

When the active hand disappears, the system may reacquire another valid hand according to a clear policy.

---

# 18. Gesture Confidence

Expose a gesture confidence value:

```text
0.0 → 1.0
```

It should be derived from actual input quality and gesture stability.

Possible contributing factors:

- hand confidence
- geometric confidence
- temporal stability
- threshold distance
- landmark consistency

Do not present an arbitrary fixed number.

---

# 19. Gesture Events

Separate persistent state from one-shot events.

Persistent:

```text
PINCHED
```

Event:

```text
PINCH_STARTED
```

Event:

```text
PINCH_RELEASED
```

This distinction is important.

A future UI should be able to respond once:

```text
PINCH_STARTED
```

rather than firing every frame while:

```text
PINCHED
```

remains true.

---

# 20. Recommended Interaction Data

The gesture subsystem should eventually expose information equivalent to:

```python
@dataclass
class GestureState:
    active_gesture: GestureType
    previous_gesture: GestureType
    confidence: float
    active_hand_id: int | None
    two_hand_present: bool
    pinch_distance: float | None
    normalized_pinch_distance: float | None
    timestamp: float
```

And one-shot events such as:

```text
PINCH_STARTED
PINCH_RELEASED
GESTURE_ENTERED
GESTURE_EXITED
```

Do not force every future event into the first implementation.

---

# 21. Interaction State Flow

The combined system becomes:

```text
CAMERA
   ↓
HAND DETECTION
   ↓
LANDMARKS
   ↓
HAND STATE
   ↓
GEOMETRIC FEATURES
   ↓
GESTURE RECOGNIZER
   ↓
GESTURE STATE
   ↓
INTERACTION CONTEXT
```

At the end of Phase 2:

```text
Effect Engine
```

still does not need to know anything about gestures.

---

# 22. Debug Gesture View

Extend the Phase 1 debug view.

Example:

```text
HANDS
  2

LEFT
  94%

RIGHT
  91%

GESTURE
  TWO-HAND PRESENT

PINCH
  OPEN

PINCH DISTANCE
  0.183
```

When pinching:

```text
GESTURE
  PINCHED

PINCH DISTANCE
  0.042
```

When releasing:

```text
EVENT
  PINCH RELEASED
```

Only show this in debug mode.

---

# 23. Visual Gesture Indicators

The debug visualization may highlight the relevant landmarks.

For pinch:

```text
Thumb ●────● Index
        ↑
     PINCH POINT
```

When the pinch is active, visually indicate that the two landmarks satisfy the active pinch condition.

Do not turn this into a polished user-facing UI yet.

---

# 24. Performance

Gesture recognition must be lightweight.

The system should operate primarily on already-produced landmarks.

Do not run a second heavy vision model merely to recognize:

```text
PINCH
OPEN HAND
TWO HANDS
```

Use geometric calculations on Phase 1 landmarks.

This keeps:

```text
Hand Detection
```

as the expensive vision stage and:

```text
Gesture Recognition
```

as a lightweight interpretation stage.

---

# 25. Failure Handling

### No hands

```text
Gesture = NONE
```

### One hand

Recognize:

```text
OPEN_HAND
PINCH
RELEASE
```

where valid.

### Two hands

Expose:

```text
TWO_HAND_PRESENT
```

and future interaction readiness.

### Low confidence

Do not trigger high-confidence interactions.

### Landmark loss

Temporarily maintain state only according to a bounded timeout.

Do not allow a stale pinch state to remain active indefinitely.

### Hand disappears while pinched

The system must safely terminate the interaction rather than remaining permanently in:

```text
PINCHED
```

---

# 26. Testing

Create comprehensive deterministic tests.

## Pinch Geometry

Test:

- thumb/index distance
- normalized distance
- hand-scale normalization
- near-threshold values

## Hysteresis

Test:

```text
below enter threshold
→ PINCHED
```

and:

```text
between enter/release thresholds
→ remain PINCHED
```

and:

```text
above release threshold
→ RELEASED
```

## Debounce

Test that one-frame pinch candidates do not activate a pinch.

## Release

Test:

```text
PINCHED → RELEASED
```

## Open Hand

Test representative landmark configurations.

## Two Hands

Test:

```text
0 hands → NONE
1 hand → ONE_HAND
2 hands → TWO_HAND_PRESENT
```

## State Transitions

Test the complete gesture lifecycle.

## Cooldown

Test that repeated pinch signals during cooldown do not create duplicate activation events.

---

# 27. Manual Verification

Run:

```bash
python main.py
```

Enable interaction/gesture debug mode.

Verify:

### Open Hand

Show:

```text
🖐
```

Expected:

```text
OPEN_HAND
```

### Pinch

Move thumb and index together:

```text
🤏
```

Expected:

```text
PINCH_CANDIDATE
→
PINCHED
```

### Release

Separate them.

Expected:

```text
PINCHED
→
RELEASED
→
NONE
```

### Two Hands

Show both hands.

Expected:

```text
TWO_HAND_PRESENT
```

### Movement

Move the hand around.

Expected:

```text
Gesture remains stable
```

rather than randomly changing because of camera position.

---

# 28. Stability Tests

Specifically test:

- hand moving toward camera
- hand moving away from camera
- rapid hand movement
- partially occluded fingers
- low light
- hand near frame boundary
- temporary landmark loss
- one hand disappearing
- switching active hand
- two hands crossing
- pinch while moving
- pinch while hand is close to camera

The goal is robust interaction, not perfect recognition under every condition.

---

# 29. Definition of Done

Phase 2 is complete when:

- [ ] Open hand is recognized.
- [ ] Pinch candidate state exists.
- [ ] Pinch is recognized using real landmark geometry.
- [ ] Pinch distance is normalized against hand scale.
- [ ] Pinch hysteresis works.
- [ ] Pinch debounce works.
- [ ] Pinch release works.
- [ ] Two-hand presence is recognized.
- [ ] Two-hand interaction state is available.
- [ ] Gesture confidence is available.
- [ ] Active hand identity is stable.
- [ ] One-shot pinch events exist.
- [ ] Gesture cooldown exists.
- [ ] Gesture debug view works.
- [ ] No-hand behavior is safe.
- [ ] Landmark-loss behavior is safe.
- [ ] Automated gesture tests pass.
- [ ] Existing Oculens tests still pass.
- [ ] Existing face/effect functionality remains intact.
- [ ] Performance remains real-time.

---

# 30. Exit Condition

At the end of Phase 2, Oculens should be able to genuinely understand:

```text
                 CAMERA
                    ↓
               HAND VISION
                    ↓
              LANDMARKS
                    ↓
              HAND STATE
                    ↓
           GESTURE RECOGNITION
                    ↓
        ┌───────────┼───────────┐
        ↓           ↓           ↓
   OPEN HAND      PINCH     TWO HANDS
                    ↓
                 RELEASE
```

No visual effects need to respond to these gestures yet.

The output of Phase 2 becomes the control language for the next stage:

