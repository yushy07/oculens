# Custom Computer Vision Prototype — Architecture

## 1. Architecture Goal

The architecture should make one thing easy:

> **Capture reality → understand it → transform it → render it in real time.**

The system must remain small enough for a solo developer while being modular enough to support increasingly advanced computer-vision experiments.

The architecture therefore follows a **layered, pipeline-oriented design** rather than a large framework.

---

# 2. High-Level Architecture

```text
┌───────────────────────────────────────────────────────────┐
│                         UI Layer                          │
│          Controls • Preview • Debug • Settings            │
└──────────────────────────────┬────────────────────────────┘
                               │
                               ▼
┌───────────────────────────────────────────────────────────┐
│                    Application Core                       │
│        Lifecycle • State • Experiment Management           │
└──────────────────────────────┬────────────────────────────┘
                               │
                               ▼
┌───────────────────────────────────────────────────────────┐
│                    Vision Pipeline                        │
│ Capture → Detection → Tracking → Scene State → Geometry   │
└──────────────────────────────┬────────────────────────────┘
                               │
                               ▼
┌───────────────────────────────────────────────────────────┐
│                     Effect Engine                         │
│       Effect Selection • Parameters • Processing          │
└──────────────────────────────┬────────────────────────────┘
                               │
                               ▼
┌───────────────────────────────────────────────────────────┐
│                       Renderer                            │
│             Composite • Debug Overlay • Output            │
└───────────────────────────────────────────────────────────┘
```

The UI should control the system but should **not contain computer-vision logic**.

---

# 3. Architectural Layers

## 3.1 UI Layer

Responsible for:

- Live preview
- Controls
- Effect selection
- Settings
- Debug display
- Performance information
- User interaction

The UI does not directly run detection algorithms.

---

## 3.2 Application Core

Responsible for coordinating the application.

Responsibilities:

- Startup/shutdown
- Current application state
- Active experiment
- Camera configuration
- Vision configuration
- Effect configuration
- Communication between UI and pipeline
- Error propagation

The application core acts as the coordinator rather than performing image processing itself.

---

## 3.3 Vision Layer

Responsible for understanding the camera image.

Contains:

- Frame capture
- Preprocessing
- Detection
- Tracking
- Target state
- Geometry
- Motion analysis
- Optional landmarks
- Optional segmentation
- Optional optical flow

The vision layer produces structured information.

---

## 3.4 Effect Engine

Responsible for turning vision information into visual transformations.

It should receive:

```text
Frame
+
Scene State
+
Experiment Parameters
```

and produce a processed frame or visual result.

---

## 3.5 Rendering Layer

Responsible for assembling the final image.

Typical responsibilities:

- Composite processed regions
- Draw debug overlays
- Draw UI-independent visual information
- Convert frames into display format
- Send output to the UI

---

# 4. Core Data Flow

The fundamental data flow is:

```text
Camera
  │
  ▼
Frame
  │
  ▼
Frame Processor
  │
  ▼
Detector
  │
  ▼
Tracker
  │
  ▼
Scene State
  │
  ├───────────────┐
  ▼               ▼
Geometry       Motion
  │               │
  └───────┬───────┘
          ▼
    Effect Context
          │
          ▼
     Effect Engine
          │
          ▼
    Processed Frame
          │
          ▼
       Renderer
          │
          ▼
       UI Preview
```

This is the primary architectural path.

---

# 5. Frame Lifecycle

Every frame should conceptually pass through a controlled lifecycle.

```text
1. CAPTURE
      ↓
2. PREPARE
      ↓
3. DETECT / TRACK
      ↓
4. UPDATE SCENE STATE
      ↓
5. CALCULATE GEOMETRY / MOTION
      ↓
6. RUN ACTIVE EXPERIMENT
      ↓
7. COMPOSITE / RENDER
      ↓
8. DISPLAY
```

The system should avoid unnecessary copies of the frame.

---

# 6. Frame Manager

The Frame Manager is responsible for the camera-frame lifecycle.

### Responsibilities

- Receive frames from the camera
- Timestamp frames
- Maintain current frame
- Handle stale frames
- Provide frame metadata
- Coordinate frame ownership

### Important principle

For a real-time application:

> **The newest frame is usually more valuable than an old frame waiting in a queue.**

The architecture should therefore avoid building an unnecessarily large backlog.

---

# 7. Camera Module

```text
Camera
├── Device discovery
├── Initialization
├── Configuration
├── Frame capture
└── Shutdown
```

The camera module should expose a simple interface to the rest of the application.

The vision system should not need to know the details of the physical camera.

---

# 8. Detector Interface

Detection should be abstracted behind a project-level interface.

```text
                 Detector
                    │
       ┌────────────┼────────────┐
       ▼            ▼            ▼
   OpenCV       MediaPipe     ML Model
```

The rest of the application should consume normalized detection results.

### Detector responsibility

```text
Frame
 ↓
Detect
 ↓
Detection Result
```

It should not:

- Render effects
- Modify the UI
- Decide how the result looks

---

# 9. Tracker Interface

Tracking should be separate from detection.

```text
Detection
    ↓
Tracker
    ↓
Target State
```

### Tracker responsibilities

- Maintain target continuity
- Estimate position
- Handle temporary detection gaps
- Update confidence/state
- Provide movement information

This separation allows different tracking approaches to be tested without rewriting detection.

---

# 10. Target State

The Target State is one of the most important shared data structures.

Conceptually:

```text
TargetState
├── ID
├── Type
├── Bounds
├── Center
├── Size
├── Rotation
├── Confidence
├── Velocity
├── Tracking State
├── Landmarks (optional)
└── Mask (optional)
```

The exact fields can evolve.

The important rule is:

> **Downstream systems consume TargetState rather than detector-specific objects.**

---

# 11. Scene State

When multiple targets or additional vision information are introduced, a Scene State becomes useful.

```text
SceneState
├── Frame metadata
├── Timestamp
├── Targets[]
├── Motion data
├── Global geometry
├── Optional landmarks
├── Optional masks
└── Performance data
```

This gives the effect engine one coherent description of what the vision system currently understands.

---

# 12. Geometry Layer

Geometry should be isolated from detection.

Responsibilities:

- Coordinate conversion
- Center calculations
- Scaling
- Rotation
- Bounding regions
- Point transformations
- Perspective transforms
- Region mapping

```text
Vision Data
    ↓
Geometry
    ↓
Transform
```

This prevents geometric calculations from being duplicated throughout effects.

---

# 13. Motion Layer

Motion analysis consumes tracking history.

```text
Current State
     +
Previous State
     ↓
Motion Analyzer
     ↓
Direction
Speed
Movement State
```

Potential outputs:

- Velocity
- Direction
- Speed
- Acceleration estimate
- Movement state
- Motion history

Motion should be optional so simple experiments do not pay for unnecessary processing.

---

# 14. Effect Engine

The Effect Engine is deliberately separated from computer vision.

```text
Scene State
     +
Frame
     +
Experiment Parameters
     ↓
Effect Engine
     ↓
Processed Result
```

An effect should not need to know whether its target came from OpenCV, MediaPipe, or another model.

---

# 15. Effect Interface

Conceptually, every effect/experiment should have:

```text
Experiment
├── Identity
├── Requirements
├── Parameters
├── Processing
└── Optional debug information
```

### Example

```text
Motion Warp
│
├── Requires
│   ├── Target tracking
│   └── Motion
│
├── Parameters
│   ├── Strength
│   └── Falloff
│
└── Output
    └── Processed frame
```

This makes experiments replaceable.

---

# 16. Experiment Architecture

Experiments should be treated as modular units.

```text
                    Experiment Engine
                           │
          ┌────────────────┼────────────────┐
          ▼                ▼                ▼
     Experiment A     Experiment B     Experiment C
```

Each experiment can request the capabilities it needs.

For example:

```text
Experiment A
Requires: Detection

Experiment B
Requires: Detection + Motion

Experiment C
Requires: Landmarks + Mask
```

The application can initialize only the required vision capabilities where practical.

---

# 17. Renderer

The renderer takes the processed result and prepares the final display.

```text
Original Frame
      +
Processed Regions
      +
Debug Overlay
      ↓
Final Frame
```

Responsibilities:

- Compositing
- Overlay drawing
- Final resizing
- Display conversion
- Output presentation

The renderer should not perform detection.

---

# 18. Debug Layer

Debug information should be an independent layer.

Possible overlays:

```text
FPS
Frame time
Bounding boxes
Target IDs
Confidence
Tracking state
Motion vectors
Landmarks
Current experiment
Processing timings
```

Conceptually:

```text
Processed Frame
      +
Debug Data
      ↓
Debug Renderer
      ↓
Display Frame
```

Debug mode should be removable without changing the core pipeline.

---

# 19. UI Architecture

The UI should communicate with the application core.

```text
User
 ↓
UI
 ↓
Application Controller
 ↓
Vision / Experiment Configuration
```

The UI should not directly call:

```text
Detector.detect()
Tracker.update()
```

as part of UI event handling.

Instead, UI actions should update application state/configuration, and the application coordinates the pipeline.

This keeps the interface replaceable.

---

# 20. Configuration Architecture

Configuration should be centralized.

```text
Configuration
├── Camera
├── Vision
├── Tracking
├── Experiment
├── Rendering
└── Debug
```

Runtime configuration should flow into the appropriate modules.

Modules should not independently search for configuration files.

---

# 21. Performance Architecture

Real-time processing introduces an important distinction:

```text
Capture
   ↓
Vision Processing
   ↓
Effect Processing
   ↓
Rendering
```

Each stage consumes part of the frame budget.

The architecture should make timing measurable.

### Metrics

- Capture time
- Detection time
- Tracking time
- Geometry time
- Effect time
- Rendering time
- Total frame time
- FPS

This allows optimization based on evidence.

---

# 22. Processing Strategy

The first version can remain mostly sequential:

```text
Capture
  ↓
Vision
  ↓
Effects
  ↓
Render
```

This is simpler and easier to debug.

If performance later requires concurrency, individual stages can be separated.

Possible future model:

```text
Camera Thread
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

The project should **not introduce multithreading simply because it sounds advanced**.

---

# 23. State Management

The application should distinguish between:

### Configuration State

What the user has selected.

Examples:

- Camera
- Active experiment
- Effect parameters
- Debug mode

### Runtime State

What the system currently knows.

Examples:

- Current target
- Tracking state
- FPS
- Current frame
- Detection confidence

### Persistent State

Only information that actually needs to survive application restarts.

The MVP should keep persistent state minimal.

---

# 24. Error Handling

Errors should be handled at the appropriate layer.

```text
Camera Error
     ↓
Camera Layer
     ↓
Application Error State
     ↓
UI Message
```

A detector failure should not crash the renderer.

A missing target should not be treated as an application error.

The architecture should distinguish:

- Expected vision conditions
- Recoverable runtime errors
- Fatal application errors

---

# 25. Testing Boundaries

Testing should follow module boundaries.

```text
Geometry
   ↓
Unit Tests

State Machine
   ↓
Unit Tests

Motion Analysis
   ↓
Unit Tests

Effect Logic
   ↓
Unit Tests

Vision Pipeline
   ↓
Frame-based Integration Tests

Full Application
   ↓
Manual / End-to-End Testing
```

Live webcam input should not be a requirement for every automated test.

Recorded frames should be used where practical.

---

# 26. Project Structure

A practical starting structure:

```text
vision-lab/
│
├── app/
│   ├── core/
│   │   ├── application
│   │   ├── state
│   │   └── configuration
│   │
│   ├── camera/
│   │   └── camera_manager
│   │
│   ├── vision/
│   │   ├── detectors/
│   │   ├── trackers/
│   │   ├── scene/
│   │   ├── geometry/
│   │   └── motion/
│   │
│   ├── effects/
│   │   ├── engine/
│   │   └── effects/
│   │
│   ├── rendering/
│   │
│   └── ui/
│
├── experiments/
│   ├── experiment_01/
│   ├── experiment_02/
│   └── ...
│
├── assets/
├── tests/
├── config/
├── docs/
│
├── main.py
├── requirements.txt
└── README.md
```

File naming and exact module boundaries can be refined during implementation.

---

# 27. Dependency Direction

A major architectural rule is that dependencies should generally point downward toward infrastructure.

```text
UI
 ↓
Application Core
 ↓
Vision / Effects
 ↓
Infrastructure
```

The following should be avoided:

```text
Detector → UI
Effect → Camera implementation
Geometry → PySide6 widget
UI → OpenCV detector internals
```

This keeps the system modular.

---

# 28. Core Architectural Principle

The most important boundary is:

```text
             WHAT IS HAPPENING?
                     │
                     ▼
              VISION SYSTEM
                     │
                     ▼
              SCENE STATE
                     │
                     ▼
             WHAT SHOULD IT LOOK LIKE?
                     │
                     ▼
              EFFECT SYSTEM
```

Computer vision should describe the scene.

Effects should interpret that description creatively.

---

# 29. MVP Architecture

The first implementation should be significantly simpler than the final architecture.

```text
┌─────────────┐
│   Camera    │
└──────┬──────┘
       ↓
┌─────────────┐
│  Detector   │
└──────┬──────┘
       ↓
┌─────────────┐
│   Tracker   │
└──────┬──────┘
       ↓
┌─────────────┐
│ TargetState │
└──────┬──────┘
       ↓
┌─────────────┐
│   Effect    │
└──────┬──────┘
       ↓
┌─────────────┐
│   Renderer  │
└──────┬──────┘
       ↓
┌─────────────┐
│     UI      │
└─────────────┘
```

This is enough to prove the core idea.

---

# 30. Evolution Path

The architecture should evolve approximately like this:

```text
MVP
 │
 ├── Camera
 ├── Detection
 ├── Tracking
 ├── Target State
 ├── Basic Effect
 └── Display
       │
       ▼
Phase 2
 │
 ├── Geometry
 ├── Motion
 ├── Multiple Effects
 └── Debug System
       │
       ▼
Phase 3
 │
 ├── Proper UI
 ├── Experiment System
 └── Configuration
       │
       ▼
Phase 4
 │
 ├── Landmarks
 ├── Segmentation
 ├── Optical Flow
 └── Advanced Tracking
       │
       ▼
Phase 5
 │
 ├── GPU
 ├── Shaders
 ├── Advanced Rendering
 └── Experimental Visual Systems
```

---

# 31. Architecture Decisions

## Decision 1 — Local-first

No backend is required for the core experience.

**Reason:** The prototype's value is in local real-time vision.

## Decision 2 — Modular vision

Detection, tracking, geometry, and effects remain separate.

**Reason:** Different experiments will require different combinations.

## Decision 3 — Scene State abstraction

Effects consume normalized scene information.

**Reason:** This prevents vendor/model-specific dependencies from spreading throughout the project.

## Decision 4 — Simple MVP

Start sequentially.

**Reason:** Easier debugging and lower cognitive overhead.

## Decision 5 — Performance based on measurement

Optimize only after profiling.

**Reason:** Premature concurrency/GPU architecture would make the project harder without proving a benefit.

---

# 32. What This Architecture Enables

With this architecture, the same foundation can support experiments such as:

```text
Experiment
   ↓
Needs Detection
   ↓
Uses Target Position
   ↓
Applies Perspective Warp
```

or:

```text
Experiment
   ↓
Needs Landmarks
   ↓
Uses Hand Movement
   ↓
Controls Particle System
```

or:

```text
Experiment
   ↓
Needs Optical Flow
   ↓
Extracts Motion Field
   ↓
Creates Distortion
```

The underlying application does not need to be rewritten for every experiment.

---

# 33. Final Architecture Principle

> **Keep the camera, vision, scene understanding, effects, rendering, and UI separate enough that each can evolve independently—but simple enough that one person can still understand the whole system.**

The architecture exists to make experimentation easier, not to create enterprise-level complexity.
