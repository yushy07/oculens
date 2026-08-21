# Oculens — Phase 0 Foundation & Architecture

```md
# Oculens — Phase 0: Foundation & Architecture

## Status

Planned

## Phase Objective

Prepare the existing Oculens architecture for **hand-based computer-vision interaction** without breaking, rewriting, or unnecessarily modifying the existing MVP.

Phase 0 is an architectural preparation phase.

It does **not** implement the complete hand-interaction experience.

It establishes the boundaries, data contracts, state model, and integration points required for the following phases:

```text
Phase 0
Foundation
    ↓
Phase 1
Hand Vision
    ↓
Phase 2
Gesture System
    ↓
Phase 3
Virtual Geometry
    ↓
Phase 4
Hand Portal
    ↓
Phase 5
Portal Effects
    ↓
Phase 6
Gesture-Controlled UI
```

The existing Oculens MVP must remain fully functional throughout this phase.

---

# 1. Core Principle

The existing Oculens pipeline is:

```text
CAMERA
   ↓
FACE DETECTION
   ↓
FACE TRACKING
   ↓
SCENE STATE
   ↓
GEOMETRY / MOTION
   ↓
EFFECT ENGINE
   ↓
COMPOSITING
   ↓
RENDERING
   ↓
UI
```

Phase 0 introduces a new, independent interaction branch:

```text
CAMERA
   │
   ├───────────────────────┐
   ↓                       ↓
FACE VISION            HAND VISION
   │                       │
TargetState             HandState
   │                       │
   │                  GestureState
   │                       │
   └───────────┬───────────┘
               ↓
        INTERACTION LAYER
               ↓
       INTERACTION CONTEXT
               ↓
         EFFECT / UI LAYER
```

The hand system must remain independent from the existing face-tracking system.

---

# 2. Non-Goals

Phase 0 must NOT implement:

- complete hand detection
- hand landmark detection
- pinch recognition
- gesture recognition algorithms
- virtual portals
- hand-controlled filters
- gesture-controlled UI
- perspective portal interaction
- particle effects
- new visual effects
- multi-hand interaction behavior
- replacement of the existing desktop UI
- replacement of the existing face tracker

Those belong to later phases.

Phase 0 only creates the foundation required for them.

---

# 3. Existing MVP Must Not Break

This is the highest-priority requirement.

Before Phase 0:

```text
Oculens MVP
    ↓
Working
```

After Phase 0:

```text
Oculens MVP
    ↓
Still working exactly as before
```

The following must continue working:

- camera initialization
- camera selection
- camera start/stop
- face detection
- face tracking
- tracking state machine
- geometry
- motion analysis
- all six effects
- Signature Effect
- compositor
- renderer
- debug mode
- settings
- keyboard shortcuts
- performance measurement
- existing tests

No existing feature should depend on the new interaction subsystem merely because the subsystem exists.

---

# 4. Architectural Rule

## Hand interaction gets its own subsystem

Create:

```text
app/
├── vision/
│   ├── ...
│
├── interaction/
│   ├── __init__.py
│   ├── hand_detector.py
│   ├── landmarks.py
│   ├── gestures.py
│   ├── interaction_state.py
│   └── interaction_geometry.py
│
├── effects/
│   └── ...
│
└── ...
```

Do NOT place hand-interaction logic inside:

```text
app/vision/tracker.py
app/vision/motion.py
app/effects/signature_effect.py
```

These existing modules have established responsibilities.

---

# 5. Why This Separation Exists

Face vision answers:

> What is happening with the tracked face?

Hand interaction answers:

> What are the user's hands doing?

The Effect Engine answers:

> What should happen visually?

The UI answers:

> How should the application present and expose the system?

Keep these responsibilities separate.

The intended dependency direction is:

```text
Camera / Vision
       ↓
Interaction
       ↓
Application / Effect / UI
```

Never:

```text
SignatureEffect
       ↓
hand_detector.py
```

and never:

```text
MainWindow
       ↓
hand landmark mathematics
```

---

# 6. New Interaction Package

Create:

```text
app/interaction/
├── __init__.py
├── hand_detector.py
├── landmarks.py
├── gestures.py
├── interaction_state.py
└── interaction_geometry.py
```

The modules should initially contain the architectural contracts and minimal safe implementations required by Phase 0.

Do not implement unnecessary algorithms yet.

---

# 7. `hand_detector.py`

## Responsibility

Define the interface through which future hand-detection implementations will provide hand observations.

The detector should eventually be responsible for:

```text
camera frame
    ↓
hand detection
    ↓
hand observations
```

Phase 0 only establishes the interface.

---

## Required abstraction

Create a detector abstraction equivalent to:

```python
class BaseHandDetector:
    def detect(self, frame) -> list[HandObservation]:
        ...
```

The exact implementation may use an appropriate hand-landmark technology in Phase 1.

Do not hardcode the future implementation into the architecture.

---

## Detector Requirements

The interface must support:

- zero hands
- one hand
- two hands
- confidence information
- normalized coordinates
- timestamps/frame identity where appropriate

Do not implement multi-user or unlimited-hand tracking.

The initial interaction roadmap is designed around:

```text
0–2 hands
```

---

# 8. `landmarks.py`

## Responsibility

Define normalized representations of hand landmarks.

Create a data representation equivalent to:

```python
@dataclass
class Landmark:
    x: float
    y: float
    z: float | None = None
    visibility: float | None = None
```

Coordinates should use normalized camera-space conventions:

```text
x: 0.0 → 1.0
y: 0.0 → 1.0
```

Do not couple the landmark representation to a specific computer-vision library.

---

## Hand Landmark Representation

Create a structure equivalent to:

```python
@dataclass
class HandLandmarks:
    points: list[Landmark]
```

The system should eventually provide semantic access to important landmarks such as:

```text
WRIST
THUMB_TIP
INDEX_TIP
MIDDLE_TIP
RING_TIP
PINKY_TIP
```

Phase 0 does not require the actual detector to populate these values.

---

# 9. `HandObservation`

Create a standardized representation equivalent to:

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

The purpose is to ensure that later hand-detection implementations can be replaced without changing the gesture system.

---

# 10. `interaction_state.py`

This module defines the state shared by the interaction subsystem.

Create the following conceptual states.

## Hand Presence

```text
NO_HAND
ONE_HAND
TWO_HANDS
```

This is about how many usable hands are currently available.

---

## Gesture State

Phase 0 should define the future gesture vocabulary without implementing the recognition algorithms.

Initial states:

```text
NONE
OPEN_HAND
PINCH_CANDIDATE
PINCHED
RELEASED
TWO_HAND_INTERACTION
```

Future phases may extend this.

Do not add dozens of gestures at this stage.

---

# 11. InteractionState

Create a standardized runtime representation equivalent to:

```python
@dataclass
class InteractionState:
    hand_presence: HandPresence
    gesture: GestureState
    hands: list[HandObservation]
    active_hand_id: int | None
    confidence: float
    timestamp: float
```

The state must be safe when:

```text
hands = []
```

and when:

```text
hands = [one_hand]
```

and when:

```text
hands = [left_hand, right_hand]
```

---

# 12. Gesture State Must Be Temporal

Do not design gestures as simple one-frame booleans.

Avoid:

```python
if pinch:
    select()
```

Instead, the future gesture system should support a state transition model:

```text
NONE
 ↓
PINCH_CANDIDATE
 ↓
PINCHED
 ↓
RELEASED
 ↓
NONE
```

This allows later phases to implement:

- debounce
- hysteresis
- cooldown
- gesture duration
- gesture confidence

without rewriting the interaction architecture.

---

# 13. `gestures.py`

## Responsibility

This module will eventually convert hand observations into semantic gestures.

Phase 0 should define the abstraction only.

Create an interface equivalent to:

```python
class GestureRecognizer:
    def update(
        self,
        hands: list[HandObservation],
        timestamp: float,
    ) -> GestureState:
        ...
```

The actual pinch mathematics belongs to Phase 2.

---

# 14. Gesture Recognition Rules

Phase 0 must establish these principles:

### Rule 1 — No single-frame gesture triggers

A gesture should eventually require temporal confirmation.

### Rule 2 — Pinch requires hysteresis

Future implementation should distinguish:

```text
PINCH_ENTER_THRESHOLD
PINCH_RELEASE_THRESHOLD
```

rather than using one threshold.

### Rule 3 — Gesture cooldown

After a completed interaction:

```text
PINCH
 ↓
ACTION
 ↓
COOLDOWN
 ↓
READY
```

This prevents accidental repeated actions.

### Rule 4 — Confidence matters

Low-confidence hand observations should not automatically trigger interaction events.

---

# 15. `interaction_geometry.py`

## Responsibility

Provide mathematical utilities for converting hand landmarks into future virtual interaction geometry.

This is deliberately separate from:

```text
app/vision/geometry.py
```

because the existing geometry module describes scene/target geometry, while this module will eventually describe **interaction-generated virtual geometry**.

---

# 16. Future Interaction Geometry

The first intended virtual object is:

```text
VirtualQuad
```

represented conceptually as:

```text
P0 ───────────── P1
│                 │
│                 │
│                 │
P3 ───────────── P2
```

Phase 0 should define the data structure.

For example:

```python
@dataclass
class VirtualQuad:
    p0: tuple[float, float]
    p1: tuple[float, float]
    p2: tuple[float, float]
    p3: tuple[float, float]
```

Coordinates should initially use normalized camera coordinates.

---

# 17. Interaction Geometry Utilities

Prepare interfaces for future calculations such as:

```text
distance_between_points()
midpoint()
angle_between_points()
quad_center()
quad_width()
quad_height()
quad_rotation()
```

Do not implement complicated perspective interaction yet.

Phase 3 will expand this system.

---

# 18. InteractionContext

Create a standardized context that later systems can consume.

Conceptually:

```python
@dataclass
class InteractionContext:
    state: InteractionState
    geometry: VirtualQuad | None
    timestamp: float
```

Future versions may add:

```text
gesture event
selected object
active interaction
pointer position
interaction confidence
```

Do not add fields simply because they might be useful someday.

---

# 19. Vision → Interaction Boundary

The relationship should be:

```text
Camera Frame
      ↓
Vision Systems
      ↓
Hand Observations
      ↓
Interaction System
      ↓
InteractionState
```

The interaction system should not directly access:

```text
cv2.VideoCapture
```

or the camera manager.

It receives vision data.

---

# 20. Interaction → Effect Boundary

The Effect Engine must NOT directly inspect hand landmarks.

Avoid:

```python
signature_effect.py

if thumb_index_distance < threshold:
    ...
```

Instead:

```text
Hand Vision
    ↓
Gesture Recognition
    ↓
InteractionState / InteractionContext
    ↓
Effect / Application
```

This keeps effects independent of the hand-detection implementation.

---

# 21. Interaction → UI Boundary

The desktop UI should also remain independent from hand-landmark mathematics.

The future relationship should be:

```text
Interaction System
        ↓
Semantic interaction event/state
        ↓
Application Controller
        ↓
UI
```

For example:

```text
PINCH_SELECTED
```

rather than:

```text
thumb.x = 0.431
index.x = 0.437
distance = 0.006
```

The UI should never need to understand the raw mathematics.

---

# 22. Application Core Integration

The existing:

```text
app/core/pipeline.py
```

should remain responsible for coordinating the overall pipeline.

Eventually the flow can become:

```text
Frame
 ↓
Face Vision
 ↓
Hand Vision
 ↓
Scene State
 ↓
Interaction State
 ↓
Geometry / Motion
 ↓
Effect Context
 ↓
Effect
 ↓
Renderer
```

However, Phase 0 does not require hand processing to be active in the production pipeline.

---

# 23. Optional Interaction Processing

The architecture should support interaction being disabled.

Conceptually:

```text
interaction_enabled = False
```

When disabled:

```text
Camera
 ↓
Existing Oculens Pipeline
```

When enabled in a future phase:

```text
Camera
 ↓
Existing Vision
 +
Interaction Vision
```

This ensures the new subsystem cannot accidentally degrade the normal MVP.

---

# 24. Configuration

Extend configuration only where necessary.

Add a dedicated configuration section equivalent to:

```json
{
  "interaction": {
    "enabled": false,
    "max_hands": 2
  }
}
```

Do not enable it automatically in Phase 0.

The default behavior must remain the current Oculens MVP.

---

# 25. Runtime Performance Requirements

The new architecture must not reduce existing Oculens performance merely because the interaction subsystem exists.

When:

```text
interaction.enabled = false
```

there should be effectively no hand-processing overhead.

When enabled in future phases:

- processing must be measured
- frame freshness must be preserved
- no unbounded queues may be introduced
- hand processing must not block the UI unnecessarily
- stale hand observations must not accumulate

The existing performance-first philosophy remains unchanged.

---

# 26. Debug Integration

Prepare the debug system for future interaction telemetry.

Do not clutter the existing clean mode.

Future debug information may include:

```text
HANDS
  2

LEFT
  Confidence: 94%

RIGHT
  Confidence: 91%

GESTURE
  PINCHED

INTERACTION
  ACTIVE
```

Phase 0 only establishes the data path.

Do not implement the complete visual HUD yet.

---

# 27. Testing Requirements

Add architectural tests for the new subsystem.

At minimum:

### `tests/test_interaction_state.py`

Test:

- no hands
- one hand
- two hands
- default gesture state
- state construction
- timestamp propagation

### `tests/test_landmarks.py`

Test:

- normalized landmark creation
- landmark bounds
- semantic landmark access
- invalid coordinate handling where applicable

### `tests/test_interaction_geometry.py`

Test:

- midpoint
- distance
- angle
- virtual quad construction
- normalized coordinates

### `tests/test_gestures.py`

Phase 0 should test the interface/state model rather than real gesture detection.

Do not write fake tests claiming that pinch recognition works before Phase 2 implements it.

---

# 28. Regression Testing

Before completing Phase 0:

```bash
python -m pytest tests/ -v
```

All existing Oculens tests must continue to pass.

The expected result should be:

```text
Existing tests
    ↓
PASS

New Phase 0 tests
    ↓
PASS
```

No existing test should need to be weakened or removed merely to accommodate the new architecture.

---

# 29. Manual Verification

Launch:

```bash
python main.py
```

Verify:

1. Oculens launches normally.
2. Camera works.
3. Face detection works.
4. Tracking works.
5. All six effects work.
6. Signature Effect works.
7. Debug mode works.
8. Settings work.
9. Existing keyboard shortcuts work.
10. Performance remains normal.
11. No hand subsystem visibly changes the application when interaction is disabled.
12. Application shuts down cleanly.

---

# 30. Repository Structure After Phase 0

The resulting structure should resemble:

```text
oculens/
│
├── app/
│   │
│   ├── core/
│   │   ├── application.py
│   │   ├── config.py
│   │   ├── pipeline.py
│   │   └── state.py
│   │
│   ├── camera/
│   │   └── ...
│   │
│   ├── vision/
│   │   ├── detector.py
│   │   ├── tracker.py
│   │   ├── scene.py
│   │   ├── geometry.py
│   │   └── motion.py
│   │
│   ├── interaction/
│   │   ├── __init__.py
│   │   ├── hand_detector.py
│   │   ├── landmarks.py
│   │   ├── gestures.py
│   │   ├── interaction_state.py
│   │   └── interaction_geometry.py
│   │
│   ├── effects/
│   │   └── ...
│   │
│   ├── rendering/
│   │   └── ...
│   │
│   └── ui/
│       └── ...
│
├── tests/
│   ├── test_interaction_state.py
│   ├── test_landmarks.py
│   ├── test_gestures.py
│   ├── test_interaction_geometry.py
│   └── existing tests...
│
├── config/
│   └── default_config.json
│
├── main.py
└── README.md
```

---

# 31. Implementation Order

Implement Phase 0 in this exact order:

```text
1. Inspect current Oculens repository
        ↓
2. Do not modify working MVP unnecessarily
        ↓
3. Create app/interaction/
        ↓
4. Create landmark data structures
        ↓
5. Create HandObservation
        ↓
6. Create InteractionState
        ↓
7. Define GestureState
        ↓
8. Define GestureRecognizer interface
        ↓
9. Define BaseHandDetector interface
        ↓
10. Create interaction geometry primitives
        ↓
11. Create InteractionContext
        ↓
12. Add disabled interaction configuration
        ↓
13. Add unit tests
        ↓
14. Run complete regression suite
        ↓
15. Run Oculens manually
        ↓
16. Verify existing MVP is unchanged
```

---

# 32. What NOT to Do During Implementation

Do not:

- rewrite `vision/tracker.py`
- rewrite `vision/motion.py`
- rewrite `effects/signature_effect.py`
- replace the existing Effect Engine
- replace the existing UI
- add a new rendering engine
- add a database
- add cloud services
- add networking
- add authentication
- add multi-user support
- add multi-object tracking
- implement the Hand Portal yet
- implement pinch recognition yet
- implement gesture-controlled effect switching yet
- add unnecessary dependencies
- change the existing camera pipeline unnecessarily

Phase 0 is architecture preparation.

---

# 33. Dependency Policy

Do not add a hand-vision dependency merely to create empty architecture.

The actual hand-detection technology will be selected/implemented in Phase 1.

Phase 0 should remain lightweight.

When Phase 1 begins, evaluate the appropriate hand-landmark solution based on:

- accuracy
- CPU performance
- local/offline operation
- Python compatibility
- landmark quality
- number of hands supported
- installation complexity
- licensing
- maintainability

The decision should be made before introducing the dependency.

---

# 34. Definition of Done

Phase 0 is complete when all of the following are true:

### Architecture

- [ ] `app/interaction/` exists.
- [ ] Hand interaction is separated from face vision.
- [ ] Hand detection has a clear interface.
- [ ] Landmark representation is standardized.
- [ ] Gesture state is standardized.
- [ ] Interaction state is standardized.
- [ ] Interaction geometry has a clear abstraction.
- [ ] InteractionContext exists.
- [ ] Vision → Interaction boundary is clear.
- [ ] Interaction → Effect boundary is clear.
- [ ] Interaction → UI boundary is clear.

### Configuration

- [ ] Interaction can be disabled.
- [ ] Interaction is disabled by default.
- [ ] Existing configuration continues to work.

### Testing

- [ ] Phase 0 unit tests pass.
- [ ] Existing Oculens tests still pass.
- [ ] No tests were weakened or removed to hide regressions.

### Existing MVP

- [ ] Camera still works.
- [ ] Face detection still works.
- [ ] Face tracking still works.
- [ ] Geometry still works.
- [ ] Motion still works.
- [ ] All six effects still work.
- [ ] Signature Effect still works.
- [ ] UI still works.
- [ ] Debug mode still works.
- [ ] Performance remains within the refined baseline.
- [ ] Clean shutdown still works.

---

# 35. Phase 0 Exit Condition

The final test is simple:

```text
Launch Oculens
      ↓
Interaction subsystem exists
      ↓
Interaction is disabled
      ↓
Existing Oculens MVP behaves exactly as before
      ↓
All tests pass
      ↓
Phase 0 COMPLETE
```

At this point, Oculens has a clean foundation for:

```text
PHASE 1
Hand Vision
```

without prematurely implementing the hand-controlled experience.

---

# 36. Phase 0 Philosophy

The objective is not to make Oculens visibly different yet.

The objective is to make Oculens **architecturally ready** for a new form of interaction.

Current Oculens:

```text
SEE
 ↓
UNDERSTAND
 ↓
TRANSFORM
```

After the interaction roadmap:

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
```

Phase 0 creates the foundation for the new:

```text
INTERACT
```

layer while preserving everything that already works.
```