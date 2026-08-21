# Custom Computer Vision Prototype — Complete MVP Specification

## 0. Document Purpose

This document is the **single end-to-end source of truth for MVP implementation**.

It turns the previous planning documents into one concrete build target:

> **A local desktop application that reads a live webcam feed, detects and tracks one target, converts the target into structured scene/geometry data, applies a custom visual transformation to that target, and renders the result in real time through a small experimental UI.**

The MVP is intentionally small.

It is **not** a social product, Snapchat clone, cloud AI application, or production AR platform.

---

# 1. MVP Definition

## 1.1 One-Sentence Definition

**Vision Lab MVP is a local real-time computer-vision playground where one detected target can be tracked and visually transformed interactively.**

## 1.2 Core Loop

```text
WEBCAM
  ↓
FRAME CAPTURE
  ↓
TARGET DETECTION
  ↓
TARGET TRACKING
  ↓
TARGET STATE
  ↓
GEOMETRY / MOTION
  ↓
EFFECT ENGINE
  ↓
COMPOSITING
  ↓
RENDER
  ↓
UI
  ↓
USER MOVES / INTERACTS
  ↓
REPEAT
```

## 1.3 MVP Proof

The MVP is successful when this loop works:

```text
A target appears in the camera
        ↓
The system finds it
        ↓
The system follows it as it moves
        ↓
Its position / size / geometry are exposed
        ↓
A visual effect follows that target
        ↓
The user changes the target's movement
        ↓
The visual result responds in real time
```

---

# 2. MVP Scope

## Included

### Input

- Webcam discovery
- Webcam selection
- Camera start/stop
- Basic resolution configuration
- Live frame capture

### Computer Vision

- One target type
- Detection
- Tracking
- Target confidence/state
- Target position
- Target bounds
- Target center
- Basic movement information

### Geometry

- Coordinate conversion
- Region extraction
- Scaling
- Rotation where supported
- Basic perspective transformation

### Effects

- Original
- Grayscale
- Edge detection
- Color mapping
- Region effect
- One signature geometry-aware effect

### UI

- Desktop window
- Live preview
- Experiment selector
- Basic effect controls
- Vision status
- Debug toggle
- FPS display
- Reset

### Performance

- Basic frame timing
- FPS monitoring
- Stale-frame prevention
- Reasonable processing resolution
- Basic profiling data

### Reliability

- Camera errors
- No-target state
- Tracking-loss state
- Effect reset
- Clean application shutdown

---

# 3. Explicit MVP Exclusions

Do **not** add these to the MVP:

- Accounts
- Login
- Backend
- Database
- Cloud APIs
- Social features
- Sharing
- Messaging
- Online functionality
- Mobile app
- 3D engine
- Full AR framework
- Depth estimation
- Optical flow
- Segmentation
- Multiple-object tracking
- Custom ML model training
- GPU-first architecture
- Complex node-based effect graphs
- Large effect marketplace/library

These can exist as future roadmap items.

---

# 4. Recommended MVP Technology

## Required

```text
Python 3.x
OpenCV
NumPy
pytest
Git
Python virtual environment
```

## Recommended UI

```text
PySide6
```

The first proof-of-concept may use a simple OpenCV display window, but the final MVP should use the desktop UI structure described in this specification.

## Optional Vision Dependency

```text
MediaPipe
```

Use it only when the selected target requires landmarks or other supported structured vision capabilities.

The architecture must not hard-code itself around one vendor/model.

---

# 5. High-Level Architecture

```text
┌─────────────────────────────────────────────────────────────┐
│                         UI / UX                             │
│ Preview • Controls • Status • Debug • Settings              │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                     APPLICATION CORE                        │
│ Lifecycle • State • Configuration • Experiment Selection   │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                    VISION PIPELINE                          │
│ Camera → Detect → Track → Scene State → Geometry → Motion   │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                      EFFECT ENGINE                          │
│ Context → Parameters → Effect → Processed Result            │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                        RENDERER                             │
│ Composite → Debug Overlay → Final Display Frame            │
└─────────────────────────────────────────────────────────────┘
```

---

# 6. Final MVP Data Flow

```text
Camera
  ↓
Raw Frame
  ↓
Frame Manager
  ↓
Detector
  ↓
Detection Result
  ↓
Tracker
  ↓
Target State
  ↓
Geometry + Motion
  ↓
Scene State
  ↓
Effect Context
  ↓
Active Effect
  ↓
Processed Region / Processed Frame
  ↓
Compositor
  ↓
Debug Overlay
  ↓
Final Frame
  ↓
Qt Display
```

---

# 7. Core Modules

## 7.1 Camera Manager

### Responsibilities

- Discover camera devices
- Open selected camera
- Configure camera
- Read frames
- Timestamp frames
- Stop camera
- Handle camera failure

### Inputs

- Device ID
- Requested resolution

### Outputs

```text
Frame
├── image
├── timestamp
├── width
└── height
```

### Must not do

- Detection
- Tracking
- Effects
- UI rendering

---

# 8. Frame Manager

## Responsibilities

- Hold the newest valid frame
- Prevent stale queue growth
- Provide frame metadata
- Coordinate frame lifecycle

### Key rule

The MVP should prefer:

```text
LATEST FRAME
```

over:

```text
PROCESS EVERY OLD FRAME
```

The application must not accumulate a long frame backlog.

---

# 9. Detector

## Responsibility

Detect the selected target.

### MVP output

```text
Detection
├── target_type
├── bounds
├── center
└── confidence
```

Rotation/keypoints may be included only if the selected detector provides them.

## Detection strategy

Detection does not necessarily need to run every frame.

The MVP may use:

```text
Detect
Track
Track
Track
Detect
...
```

The exact interval should be chosen based on the selected detector's speed and tracking stability.

---

# 10. Tracker

## Responsibility

Maintain temporal continuity.

### Runtime states

```text
NO_TARGET
DETECTED
TRACKING
UNCERTAIN
LOST
```

### Inputs

- Current detection when available
- Previous target state
- Current frame

### Outputs

```text
TargetState
```

### Target State

```text
TargetState
├── id
├── type
├── bounds
├── center
├── size
├── confidence
├── velocity
└── tracking_state
```

Rotation/landmarks are optional.

---

# 11. Geometry Module

## Responsibilities

- Coordinate normalization
- Center calculations
- Region conversion
- Scale calculations
- Rotation calculations
- Perspective mapping
- Coordinate conversion between camera/region/output space

### Example

```text
Camera Space
    ↓
Target Space
    ↓
Effect Space
    ↓
Output Space
```

All important coordinate conversions should pass through a centralized geometry layer.

---

# 12. Motion Module

## MVP Responsibilities

- Position delta
- Direction
- Approximate speed
- Moving/stationary state

Example:

```text
Current Position
      +
Previous Position
      ↓
Movement Vector
      ↓
Speed / Direction
```

Motion is primarily used by the signature effect.

---

# 13. Scene State

The vision pipeline should expose one normalized scene object.

```text
SceneState
├── frame_id
├── timestamp
├── target
├── geometry
├── motion
└── vision_status
```

The effect system receives SceneState instead of detector-specific data.

---

# 14. Effect Engine

## Responsibilities

- Select active effect
- Manage effect lifecycle
- Supply EffectContext
- Apply effect parameters
- Process full frame or target region
- Maintain effect-specific state
- Reset effects
- Report effect timing/debug data

## Effect Context

```text
EffectContext
├── frame
├── scene_state
├── target
├── geometry
├── motion
├── parameters
└── timing
```

---

# 15. MVP Effect Set

## Effect 1 — Original

```text
Input → Output
```

Purpose:

- Baseline
- Camera verification
- Performance comparison

---

## Effect 2 — Grayscale

```text
Frame → Grayscale → Output
```

Purpose:

- First image-processing effect
- Verify effect switching

---

## Effect 3 — Edge

```text
Frame → Edge Detection → Output
```

Purpose:

- Verify processing pipeline

---

## Effect 4 — Color Map

```text
Frame → Color Transformation → Output
```

Purpose:

- More visually obvious processing

---

## Effect 5 — Target Region Effect

```text
Frame
  ↓
Target Region
  ↓
Color / Blur / Edge
  ↓
Composite
```

Purpose:

- Prove target-aware processing

---

# 16. MVP Signature Experiment

This is the most important experiment.

It should combine:

```text
Detection
+
Tracking
+
Geometry
+
Region Processing
+
Visual Transformation
```

## Desired Behavior

```text
Target moves
     ↓
System follows target
     ↓
Target geometry updates
     ↓
Visual region stays attached
     ↓
Transformation changes with target
```

The signature experiment should demonstrate the **technical idea behind the entire project**.

## Suggested behavior

A detected region receives a custom visual treatment that:

- Follows the target
- Scales with the target
- Moves with the target
- Optionally rotates when orientation is available
- Uses movement to affect the visual intensity

The exact artistic appearance can be refined during implementation.

---

# 17. Compositing

The MVP needs both:

### Full-frame effects

```text
Frame
 ↓
Effect
 ↓
Output
```

and:

### Region effects

```text
Frame
 ↓
Target Region
 ↓
Effect
 ↓
Composite
 ↓
Output
```

The compositor must correctly handle regions touching the image boundary.

---

# 18. UI Layout

## Main Window

```text
┌────────────────────────────────────────────────────────────┐
│ VISION LAB                         ● LIVE      60 FPS       │
├──────────────────────────────────────┬─────────────────────┤
│                                      │ VISION              │
│                                      │                     │
│                                      │ Target     ●        │
│           LIVE CAMERA                │ Tracking   ●        │
│                                      │ Confidence 94%      │
│                                      │                     │
│                                      │ Motion      →       │
│                                      │ Position             │
│                                      │ Size                 │
│                                      │                     │
│                                      │ PERFORMANCE         │
│                                      │ Frame 16.8 ms       │
│                                      │ Vision 4.4 ms       │
│                                      │ Effect 5.0 ms       │
├──────────────────────────────────────┴─────────────────────┤
│ EXPERIMENT                                                 │
│ [ Original ▼ ]                                              │
│                                                            │
│ Strength        ─────────●──────                            │
│                                                            │
│ [ Debug ]  [ Reset ]  [ Settings ]                         │
└────────────────────────────────────────────────────────────┘
```

---

# 19. UI Components Required

## Top Bar

- App name
- Camera status
- FPS

## Main Canvas

- Live camera output

## Vision Panel

- Target status
- Tracking state
- Confidence
- Position
- Motion

## Effect Controls

- Effect selector
- Parameter controls
- Reset button

## Debug

- Toggleable

## Settings

- Camera selection
- Resolution
- Processing resolution

---

# 20. UI States

## Startup

```text
Initializing camera...
```

## Ready

```text
Camera Ready
```

## Running

```text
● LIVE
Target detected
```

## No Target

```text
Camera active
No target detected
```

## Tracking Uncertain

```text
△ Tracking uncertain
```

## Camera Error

```text
× Camera unavailable
[ Retry ]
```

The live preview should remain available whenever possible.

---

# 21. UI Interaction Model

Basic loop:

```text
Choose experiment
      ↓
Move in front of camera
      ↓
Observe result
      ↓
Adjust parameter
      ↓
Result updates immediately
```

Keyboard shortcuts are optional for MVP, but the architecture should allow them.

---

# 22. Debug Mode

Debug should be toggleable.

### Clean

```text
Camera output only
```

### Debug

```text
FPS
Target box
Center
Confidence
Tracking state
Motion
Processing times
```

Debug data should not become a permanent visual distraction.

---

# 23. Performance Requirements

## Minimum Practical Target

```text
~30 FPS
```

## Preferred

```text
45–60 FPS
```

The actual target depends on hardware and chosen detector.

Stable performance is more important than a benchmark number.

---

# 24. Performance Model

Track:

```text
Capture
Detection
Tracking
Geometry
Effect
Compositing
Rendering
Total
```

Example:

```text
FPS            59.3
Frame          16.9 ms
Detection       3.2 ms
Tracking        1.1 ms
Geometry        0.2 ms
Effect          5.2 ms
Composite       1.5 ms
Render          2.4 ms
```

These values are illustrative.

---

# 25. Processing Resolution

The MVP should allow capture and processing resolutions to differ.

Example:

```text
Camera      1280×720
Processing   960×540
Display     1280×720
```

This can reduce CV cost without making the UI physically smaller.

---

# 26. Threading Strategy

Start simple.

```text
Capture
 ↓
Vision
 ↓
Effect
 ↓
Render
```

Do not add a multithreaded architecture unless profiling demonstrates a need.

If necessary later:

```text
Camera
 ↓
Latest Frame
 ↓
Vision Worker
 ↓
Scene State
 ↓
Effect / Render
 ↓
UI
```

---

# 27. Memory Rules

Never allow unlimited growth of:

- Frame queues
- Frame history
- Tracking history
- Temporary images
- Debug logs

Temporal effects should use bounded history.

---

# 28. Error Handling

## Camera unavailable

Show UI error and allow retry/device selection.

## No target

Normal application state.

## Detection failure

Attempt tracking/reacquisition.

## Tracking loss

Mark target LOST.

Dependent effects should reset, hide, or gracefully fade.

## Invalid geometry

Skip transformation safely.

## Effect failure

Disable/reset the effect rather than crashing the application.

---

# 29. Experiment Requirements

Each experiment should communicate:

```text
Name
Description
Required vision capabilities
Parameters
Reset behavior
```

Example:

```text
Perspective Warp

Requires:
- Detection
- Tracking
- Geometry

Parameters:
- Strength
- Scale
- Rotation
```

---

# 30. Application State

Separate:

## Configuration

```text
Camera
Resolution
Active experiment
Effect parameters
Debug enabled
```

## Runtime State

```text
Current frame
Target state
Tracking state
FPS
Processing time
```

The MVP does not need a database.

---

# 31. Recommended Project Structure

```text
vision-lab/
│
├── app/
│   ├── core/
│   │   ├── application.py
│   │   ├── state.py
│   │   └── config.py
│   │
│   ├── camera/
│   │   └── camera_manager.py
│   │
│   ├── vision/
│   │   ├── detector.py
│   │   ├── tracker.py
│   │   ├── scene.py
│   │   ├── geometry.py
│   │   └── motion.py
│   │
│   ├── effects/
│   │   ├── base.py
│   │   ├── engine.py
│   │   ├── original.py
│   │   ├── grayscale.py
│   │   ├── edges.py
│   │   ├── color_map.py
│   │   ├── region_effect.py
│   │   └── signature_effect.py
│   │
│   ├── rendering/
│   │   ├── compositor.py
│   │   └── renderer.py
│   │
│   └── ui/
│       ├── main_window.py
│       ├── preview.py
│       ├── controls.py
│       ├── status_panel.py
│       └── debug_panel.py
│
├── assets/
├── tests/
│   ├── test_geometry.py
│   ├── test_motion.py
│   ├── test_state.py
│   └── test_effects.py
│
├── config/
├── docs/
│
├── main.py
├── requirements.txt
├── README.md
└── .gitignore
```

The exact file names can change during implementation.

---

# 32. Module Boundaries

## Camera

Owns:

- Device
- Frame capture

## Vision

Owns:

- Detection
- Tracking
- Scene state
- Geometry
- Motion

## Effects

Owns:

- Visual transformation
- Parameters
- Effect state

## Renderer

Owns:

- Compositing
- Debug overlay rendering
- Final output

## UI

Owns:

- User controls
- Display
- Settings
- Status presentation

No layer should casually reach into another layer's internals.

---

# 33. Dependency Direction

Preferred:

```text
UI
 ↓
Application Core
 ↓
Vision / Effects
 ↓
Infrastructure
```

Avoid:

```text
Detector → UI
Effect → Camera internals
Geometry → Qt widgets
UI → detector internals
```

---

# 34. Testing Plan

## Unit Tests

Test deterministic logic:

- Coordinate conversions
- Geometry
- Motion
- State transitions
- Effect parameters
- Effect reset

## Frame Tests

Use static or recorded frames for:

- Detection
- Region extraction
- Effect processing
- Compositing

## Manual End-to-End Test

Use the real webcam for:

```text
Camera
 ↓
Detection
 ↓
Tracking
 ↓
Effect
 ↓
UI
```

---

# 35. MVP Acceptance Criteria

The MVP should not be considered complete until all of the following work:

### Camera

- [ ] Camera can be opened
- [ ] Camera can be stopped
- [ ] Camera failure is handled
- [ ] Live preview works

### Detection

- [ ] One target can be detected
- [ ] Confidence/state is available
- [ ] No-target state works

### Tracking

- [ ] Target follows movement
- [ ] Tracking survives small detection gaps
- [ ] Lost state works
- [ ] Reacquisition works

### Geometry

- [ ] Target bounds are correct
- [ ] Center is correct
- [ ] Region extraction works
- [ ] Transform follows target

### Effects

- [ ] Effects can be switched
- [ ] Region effect works
- [ ] Signature effect works
- [ ] Effect reset works

### UI

- [ ] Live preview is dominant
- [ ] Experiment selector works
- [ ] Vision status is visible
- [ ] Debug can be toggled
- [ ] Settings work

### Performance

- [ ] FPS displayed
- [ ] Basic timings available
- [ ] No persistent stale-frame backlog
- [ ] Memory remains stable during a normal session
- [ ] UI stays responsive

### Reliability

- [ ] Camera errors do not crash the application
- [ ] Target loss does not crash effects
- [ ] Invalid transforms are handled
- [ ] Application exits cleanly

---

# 36. MVP Build Order

The build should proceed in this order.

## Phase 1 — Project Foundation

```text
Create repository
Set up Python environment
Install dependencies
Create folder structure
Create basic application entry point
```

**Exit condition:** Application starts successfully.

---

## Phase 2 — Camera

```text
Open webcam
Read frames
Display frames
Add stop/start
Handle failure
```

**Exit condition:** Stable live preview.

---

## Phase 3 — Basic Vision

```text
Add detector
Return detection
Draw target bounds
Add confidence
```

**Exit condition:** Target is visibly detected.

---

## Phase 4 — Tracking

```text
Add tracker
Maintain target state
Handle detection gaps
Add lost/reacquire states
```

**Exit condition:** Target stays attached while moving.

---

## Phase 5 — Scene + Geometry

```text
Create TargetState
Create SceneState
Add coordinate conversion
Add region extraction
Add motion
```

**Exit condition:** Vision information is structured and reusable.

---

## Phase 6 — First Effects

```text
Original
Grayscale
Edges
Color Map
```

**Exit condition:** Effect switching works.

---

## Phase 7 — Region Effect

```text
Extract target
Process region
Composite region
```

**Exit condition:** Effect visibly follows target.

---

## Phase 8 — Signature Experiment

```text
Detection
Tracking
Geometry
Motion
Custom transformation
```

**Exit condition:** The project produces the distinctive interactive visual behavior that motivated it.

---

## Phase 9 — Desktop UI

```text
PySide6 shell
Live preview
Effect selector
Vision status
Controls
Debug
```

**Exit condition:** Proper usable desktop application.

---

## Phase 10 — Performance Pass

```text
Measure
Identify bottlenecks
Reduce unnecessary work
Tune detection frequency
Tune processing resolution
```

**Exit condition:** Consistent interactive performance.

---

## Phase 11 — Testing + Cleanup

```text
Unit tests
Frame tests
Error handling
Code cleanup
Documentation
README
```

**Exit condition:** Clean reproducible MVP.

---

# 37. Definition of Done

The project is DONE at MVP when a new user can:

```text
1. Launch Vision Lab
2. Select/open the webcam
3. See the live camera feed
4. Appear in front of the camera
5. Be detected
6. Move around
7. Watch the system track the target
8. Select an effect
9. See the effect follow the target
10. Adjust its parameters
11. Toggle debug information
12. Reset the experiment
13. Close the application without errors
```

---

# 38. What "Done" Does Not Mean

MVP completion does **not** mean:

- Perfect detection
- Perfect tracking under every condition
- 60 FPS on every computer
- Dozens of effects
- 3D graphics
- AI training
- Commercial-level polish
- Mobile deployment

MVP completion means the **core vision → understanding → transformation loop is real and reliable enough to experiment with.**

---

# 39. Future Expansion After MVP

Once the MVP is stable:

```text
MVP
 ↓
Multiple Targets
 ↓
Landmarks
 ↓
Segmentation
 ↓
Optical Flow
 ↓
Depth
 ↓
Advanced Motion
 ↓
Particles
 ↓
GPU Effects
 ↓
Shader Rendering
 ↓
Advanced Experiment System
```

Each new capability should plug into the existing architecture rather than replacing it.

---

# 40. Final Project Philosophy

The project should remain guided by one idea:

```text
SEE
 ↓
UNDERSTAND
 ↓
TRANSFORM
 ↓
RESPOND
```

The computer sees something.

The vision system turns that perception into structured information.

The Effect Engine interprets that information visually.

The Renderer makes the result immediate and interactive.

That is the entire reason the architecture exists.

---

# 41. Final MVP Checklist

## Foundation

- [ ] Repository created
- [ ] Environment created
- [ ] Dependencies installed
- [ ] Structure created
- [ ] README started

## Camera

- [ ] Device selection
- [ ] Frame capture
- [ ] Preview
- [ ] Start/stop
- [ ] Error handling

## Vision

- [ ] Detector
- [ ] TargetState
- [ ] Tracker
- [ ] Confidence
- [ ] Lost/reacquire logic

## Geometry

- [ ] Coordinates
- [ ] Bounds
- [ ] Region extraction
- [ ] Scaling
- [ ] Rotation if available
- [ ] Perspective transform

## Motion

- [ ] Previous position
- [ ] Delta
- [ ] Direction
- [ ] Speed
- [ ] Movement state

## Effects

- [ ] Effect interface
- [ ] Effect context
- [ ] Original
- [ ] Grayscale
- [ ] Edges
- [ ] Color map
- [ ] Region effect
- [ ] Signature experiment
- [ ] Reset

## Rendering

- [ ] Compositor
- [ ] Debug overlay
- [ ] Final frame output

## UI

- [ ] Main window
- [ ] Live preview
- [ ] Experiment selector
- [ ] Parameter controls
- [ ] Vision status
- [ ] Debug toggle
- [ ] FPS
- [ ] Settings
- [ ] Error states

## Performance

- [ ] FPS measurement
- [ ] Stage timings
- [ ] Bounded frame flow
- [ ] Sensible processing resolution
- [ ] Memory stability
- [ ] No UI blocking

## Testing

- [ ] Geometry tests
- [ ] Motion tests
- [ ] State tests
- [ ] Effect tests
- [ ] Static-frame tests
- [ ] Manual webcam test

## Finalization

- [ ] README completed
- [ ] Setup instructions verified
- [ ] Screenshots/demo captured
- [ ] Debug mode works
- [ ] Clean shutdown
- [ ] Git history clean
- [ ] MVP tagged

---

# 42. Final MVP Statement

> **Vision Lab MVP is a local desktop computer-vision playground that proves a complete real-time loop: the camera captures reality, the system detects and tracks a target, the vision layer describes its state, the effect engine transforms that target using the information, and the UI presents the result immediately and interactively.**

Everything beyond that is expansion.
