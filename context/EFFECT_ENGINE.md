# Custom Computer Vision Prototype — Effect Engine

## 1. Purpose

The Effect Engine is the creative layer of the application.

Its job is to take:

```text
Camera Frame
     +
Computer-Vision Scene Data
     +
Experiment Parameters
     ↓
Effect Engine
     ↓
Visual Result
```

The Computer Vision layer determines **what is happening**.

The Effect Engine determines **what should happen visually because of it**.

The Renderer then presents the final result.

---

# 2. Core Boundary

The three major layers should remain distinct:

```text
┌──────────────────────┐
│  COMPUTER VISION     │
│                      │
│ What is happening?   │
└──────────┬───────────┘
           ↓
      Scene State
           ↓
┌──────────────────────┐
│    EFFECT ENGINE     │
│                      │
│ What should we do?   │
└──────────┬───────────┘
           ↓
     Visual Result
           ↓
┌──────────────────────┐
│      RENDERER        │
│                      │
│ How do we display it?│
└──────────────────────┘
```

The Effect Engine should not:

- Open the camera
- Run object detection
- Own the UI
- Manage application settings
- Directly depend on detector-specific APIs
- Own the final application window

---

# 3. Responsibilities

The Effect Engine is responsible for:

- Selecting the active effect
- Receiving scene information
- Receiving frame data
- Managing effect parameters
- Applying image transformations
- Applying region-based transformations
- Applying geometry-aware effects
- Managing temporal effect state
- Combining multiple effect operations where required
- Producing a visual result
- Exposing effect-specific debug information

---

# 4. Effect Pipeline

A simple effect can follow:

```text
Frame
  ↓
Effect Context
  ↓
Active Effect
  ↓
Processed Frame
```

A vision-aware effect follows:

```text
Frame
  +
Target State
  +
Geometry
  +
Motion
  ↓
Effect Context
  ↓
Effect
  ↓
Processed Result
```

A temporal effect follows:

```text
Previous Frames
       +
Current Frame
       +
Scene State
       ↓
Effect Context
       ↓
Temporal Effect
       ↓
Processed Result
```

---

# 5. Effect Context

Effects should receive a standardized context.

Conceptually:

```text
EffectContext
├── Current Frame
├── Scene State
├── Active Target
├── Geometry
├── Motion
├── Landmarks (optional)
├── Masks (optional)
├── Previous Frame Data (optional)
├── Time Information
└── Effect Parameters
```

Not every field must be available for every effect.

An effect should declare or otherwise communicate what capabilities it needs.

---

# 6. Effect Contract

Every effect should have a predictable lifecycle.

Conceptually:

```text
Initialize
    ↓
Receive Context
    ↓
Process
    ↓
Return Result
    ↓
Repeat
    ↓
Reset / Dispose
```

An effect should conceptually define:

```text
Effect
├── Identity
├── Description
├── Requirements
├── Parameters
├── State
├── Process
├── Reset
└── Debug Information
```

The implementation details can evolve, but this conceptual contract should remain stable.

---

# 7. Effect Categories

Effects should be grouped by what information they need.

```text
Effects
│
├── Full-Frame
│
├── Region-Based
│
├── Geometry-Aware
│
├── Motion-Reactive
│
├── Temporal
│
├── Landmark-Based
│
├── Segmentation-Based
│
└── Experimental / Composite
```

This makes it easier to understand the requirements of each effect.

---

# 8. Full-Frame Effects

These effects do not require a detected target.

```text
Frame
 ↓
Effect
 ↓
Frame
```

Examples:

- Grayscale
- Blur
- Edge detection
- Invert
- Threshold
- Color mapping
- Contrast adjustment

These are the simplest effects and should be part of the first implementation.

---

# 9. Region-Based Effects

These effects operate on a detected region.

```text
Full Frame
    ↓
Target Region
    ↓
Effect
    ↓
Composite
    ↓
Final Frame
```

Examples:

- Target color replacement
- Region blur
- Region edge effect
- Pixelation
- Local color mapping

The effect should use the standardized target state rather than detector-specific data.

---

# 10. Geometry-Aware Effects

These effects use target geometry.

```text
Target Geometry
      ↓
Transform
      ↓
Effect
      ↓
Composite
```

Possible inputs:

- Position
- Size
- Rotation
- Four-point geometry
- Scale
- Perspective

Examples:

- Perspective overlays
- Rotating regions
- Orientation-aware image replacement
- Warped textures
- Geometry-following shapes

These effects are particularly important for reproducing the type of technical visual behavior that inspired this project.

---

# 11. Motion-Reactive Effects

Motion becomes an input parameter.

```text
Target Movement
       ↓
Motion Data
       ↓
Effect Parameter
       ↓
Visual Response
```

Examples:

```text
Speed
 ↓
Distortion Strength
```

```text
Direction
 ↓
Trail Direction
```

```text
Sudden Movement
 ↓
Visual Burst
```

The effect should not calculate raw tracking itself. It should consume the motion information produced by the vision layer.

---

# 12. Temporal Effects

Temporal effects use information from multiple frames.

Examples:

- Motion trails
- Ghosting
- Frame blending
- Temporal blur
- Feedback effects
- Motion accumulation

Conceptually:

```text
Frame(t)
Frame(t-1)
Frame(t-2)
     ↓
Temporal Effect
     ↓
Current Output
```

Temporal effects require controlled state.

They must also provide a reliable reset mechanism when:

- The experiment changes
- The camera restarts
- Tracking is lost
- The user presses Reset

---

# 13. Landmark-Based Effects

Advanced effects can consume landmarks.

Examples:

- Face landmark distortion
- Hand-driven visual effects
- Pose-driven effects
- Point-to-point geometry
- Landmark-controlled overlays

```text
Landmarks
    ↓
Geometry
    ↓
Effect
```

These should be added only after the basic target/region architecture works.

---

# 14. Segmentation-Based Effects

A segmentation mask can provide more precise subject-aware processing.

```text
Frame
 +
Mask
 ↓
Selective Effect
 ↓
Composite
```

Potential effects:

- Subject-only color processing
- Background manipulation
- Silhouette generation
- Subject glow
- Background distortion

The Effect Engine consumes the mask; it does not create it.

---

# 15. Effect Parameters

Effects should expose parameters without forcing the UI to know how the effect works internally.

Example:

```text
Motion Warp

Parameters
├── Strength
├── Falloff
├── Direction Sensitivity
└── Smoothing
```

A parameter should conceptually define:

```text
Name
Type
Default
Minimum
Maximum
Current Value
```

The UI can then generate controls based on the parameter metadata.

---

# 16. Parameter Flow

```text
UI
 ↓
Application Configuration
 ↓
Effect Parameters
 ↓
Effect Engine
 ↓
Next Frame
 ↓
Visual Result
```

The Effect Engine should not directly manipulate UI widgets.

---

# 17. Parameter Types

Useful initial types:

- Float
- Integer
- Boolean
- Enum
- Color
- 2D vector
- Range

Examples:

```text
Strength → Float
Enabled → Boolean
Mode → Enum
Color → Color
Direction → 2D Vector
```

The initial implementation should keep the parameter system simple.

---

# 18. Compositing

Many effects do not replace the entire frame.

The engine should support:

```text
Original Frame
      +
Processed Region
      ↓
Composite
      ↓
Output
```

Possible compositing operations:

- Replace
- Alpha blend
- Additive blend
- Multiply
- Screen
- Masked composite

Only the operations actually required by experiments should initially be implemented.

---

# 19. Coordinate and Transform Handling

Effects should not each implement their own coordinate conversions.

The Geometry layer should provide standardized transformations.

```text
Vision Coordinates
        ↓
Geometry Layer
        ↓
Effect Coordinates
```

This prevents subtle inconsistencies between effects.

For example:

```text
Target Position
     ↓
Normalized Coordinates
     ↓
Output Coordinates
     ↓
Effect Placement
```

---

# 20. Effect Chaining

The engine may eventually support multiple effects.

```text
Frame
 ↓
Effect A
 ↓
Effect B
 ↓
Effect C
 ↓
Output
```

Example:

```text
Target Region
 ↓
Color Map
 ↓
Edge Detection
 ↓
Glow
 ↓
Composite
```

However, effect chaining should be introduced only when useful.

The MVP should support one active primary effect.

---

# 21. Effect Graph — Future

A more advanced system could represent effects as a graph.

```text
             ┌─────────────┐
Frame ──────→│ Color Effect│
             └──────┬──────┘
                    ↓
             ┌─────────────┐
             │ Distortion  │
             └──────┬──────┘
                    ↓
             ┌─────────────┐
             │    Glow     │
             └──────┬──────┘
                    ↓
                  Output
```

This is a future capability, not an MVP requirement.

---

# 22. Stateful Effects

Some effects need internal state.

Examples:

- Particle systems
- Motion trails
- Temporal feedback
- Accumulation effects
- Animated distortions

A stateful effect should conceptually contain:

```text
Effect State
├── Current internal data
├── Previous-frame information
└── Reset behavior
```

State must be explicitly reset when the experiment is restarted.

---

# 23. Experiment Lifecycle

An experiment should have a predictable lifecycle:

```text
NOT ACTIVE
    ↓
LOAD
    ↓
INITIALIZE
    ↓
RUNNING
    ↓
PAUSED / DISABLED
    ↓
RESET
    ↓
DISPOSE
```

Changing experiments should not leave stale state from the previous experiment.

---

# 24. Effect Requirements

An effect should be able to communicate what it needs.

Example:

```text
Perspective Warp

Requires:
✓ Target
✓ Geometry

Does not require:
✗ Motion
✗ Landmarks
✗ Segmentation
```

Another:

```text
Hand Particle Field

Requires:
✓ Hand landmarks
✓ Motion

Optional:
○ Segmentation
```

This creates a clean bridge between the Effect Engine and Vision Pipeline.

---

# 25. Vision Capability Requests

Conceptually:

```text
Effect
  ↓
Required Capabilities
  ↓
Vision Pipeline
```

Possible capabilities:

```text
Detection
Tracking
Motion
Landmarks
Segmentation
Optical Flow
Depth
```

The application can use this information to initialize only the necessary vision components where practical.

---

# 26. Debug Hooks

Effects should optionally expose useful debug information.

Example:

```text
Motion Warp

Strength        0.72
Target Speed    0.41
Warp Amount     0.53
Processing      4.8 ms
```

The debug UI can display this information without requiring the effect to know anything about the UI.

---

# 27. Performance

Effect processing is part of the real-time frame budget.

```text
Capture
  +
Vision
  +
Effect
  +
Render
  =
Total Frame Time
```

Effects should therefore:

- Avoid unnecessary frame copies
- Avoid repeated calculations
- Process only required regions where possible
- Reuse reusable data
- Avoid expensive operations when parameters are unchanged
- Expose processing timing for profiling

---

# 28. Caching

Caching can be introduced when an effect repeatedly performs expensive calculations.

Examples:

- Precomputed kernels
- Static textures
- Lookup tables
- Reusable geometry
- Effect resources

The first version should not add complicated caching unless profiling shows a real benefit.

---

# 29. Failure Handling

An effect should fail gracefully.

Possible conditions:

### No Target

Target-dependent effect can:

- Hide
- Fade
- Hold briefly
- Return to original frame

### Missing Capability

If required vision data is unavailable:

```text
Effect unavailable
Required capability not active
```

### Invalid Geometry

The effect should skip invalid transformations rather than producing corrupted output.

### Processing Error

A single effect should not crash the entire application.

The engine should be able to disable or reset the problematic effect.

---

# 30. Effect Quality vs Performance

Effects should be able to trade quality for speed.

For example:

```text
QUALITY

Low
Medium
High
```

or internally:

```text
Full Resolution
     ↓
Half Resolution
     ↓
Quarter Resolution
```

This should be introduced only for effects where it provides a meaningful performance benefit.

---

# 31. MVP Effect Set

The initial effect library should be small.

## Full Frame

1. Original
2. Grayscale
3. Edge Detection
4. Color Map
5. Invert

## Region-Based

6. Region Color Effect
7. Region Blur
8. Region Edge Effect

## Geometry

9. Perspective Warp
10. Rotating Overlay

The purpose is to prove the engine architecture, not to create a huge filter library.

---

# 32. First Signature Experiment

The first genuinely interesting experiment should combine:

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

Conceptually:

```text
Camera
  ↓
Target Detection
  ↓
Target Tracking
  ↓
Target Geometry
  ↓
Perspective / Region Transform
  ↓
Custom Visual Effect
  ↓
Composite
  ↓
Live Output
```

This is the core experience the project is ultimately trying to enable.

---

# 33. Advanced Effects Roadmap

After the MVP:

### Stage 1 — Geometry

- Perspective warp
- Rotation-aware overlays
- Local distortion

### Stage 2 — Motion

- Motion trails
- Motion-driven distortion
- Direction effects

### Stage 3 — Landmarks

- Landmark overlays
- Landmark deformation
- Gesture-driven effects

### Stage 4 — Segmentation

- Subject isolation
- Background effects
- Mask-driven effects

### Stage 5 — Optical Flow

- Motion fields
- Fluid distortion
- Flow visualization

### Stage 6 — Particles / Simulation

- Object-to-particles
- Motion particles
- Interactive visual fields

### Stage 7 — GPU

- Shader effects
- GPU compositing
- Advanced real-time rendering

---

# 34. GPU / Shader Integration

GPU processing should be treated as an extension of the Effect Engine.

Future architecture:

```text
Effect Engine
      │
      ├── CPU Effects
      │
      └── GPU Effects
             ↓
         Shader / GPU
```

The higher-level effect interface should remain similar regardless of where the processing occurs.

This allows CPU experiments to remain simple while advanced effects use GPU resources.

---

# 35. Testing Strategy

Effects should be testable independently from the camera.

## Unit Tests

Test:

- Parameter validation
- Geometry mapping
- State transitions
- Reset behavior
- Mathematical transformations

## Frame Tests

Use known input images/frames.

```text
Input Frame
    ↓
Effect
    ↓
Expected Properties
```

Tests do not necessarily need exact pixel equality for every visual effect.

Useful checks can include:

- Output dimensions
- Valid pixel ranges
- Expected region changed
- No output corruption
- Stable behavior for known inputs

---

# 36. Effect Folder Structure

A practical structure:

```text
app/
└── effects/
    ├── engine/
    │   ├── effect_manager
    │   ├── effect_context
    │   ├── effect_parameters
    │   └── effect_requirements
    │
    └── effects/
        ├── original/
        ├── grayscale/
        ├── edges/
        ├── region/
        ├── perspective/
        └── motion/
```

Experimental effects can also live under:

```text
experiments/
```

when they become large enough to deserve their own module.

---

# 37. Effect Engine Data Flow

```text
                 Scene State
                     │
                     ▼
Frame ───────→ Effect Context
                     │
                     ▼
              Active Effect
                     │
              ┌──────┴──────┐
              │             │
         Parameters      Internal State
              │             │
              └──────┬──────┘
                     ↓
                 Processing
                     ↓
               Visual Result
                     ↓
                 Renderer
```

---

# 38. What Belongs Where?

| Responsibility | Computer Vision | Effect Engine | Renderer | UI |
|---|---:|---:|---:|---:|
| Camera capture | ✓ | | | |
| Detection | ✓ | | | |
| Tracking | ✓ | | | |
| Motion analysis | ✓ | | | |
| Landmarks | ✓ | | | |
| Segmentation | ✓ | | | |
| Geometry calculations | ✓ | | | |
| Visual transformation | | ✓ | | |
| Effect parameters | | ✓ | | |
| Effect state | | ✓ | | |
| Compositing | | ✓ / shared | ✓ | |
| Final display | | | ✓ | |
| Controls | | | | ✓ |
| Debug presentation | | Data | ✓ | ✓ |

The exact boundary for compositing can evolve, but the principle should remain clear.

---

# 39. Architectural Principles

### 1. Vision Describes

The vision system describes the scene.

### 2. Effects Interpret

The Effect Engine decides how that information becomes visual behavior.

### 3. Rendering Presents

The Renderer turns the result into something the user sees.

### 4. Effects Should Be Replaceable

Switching an effect should not require changing the detector.

### 5. Experiments Should Be Cheap to Add

A new experiment should use existing infrastructure wherever possible.

### 6. Start Simple

One effect, one target, one clear transformation is enough to prove the architecture.

### 7. Optimize Based on Measurement

Do not introduce GPU pipelines, effect graphs, or complicated caching before a real need exists.

---

# 40. Final Effect Engine Principle

> **The Effect Engine is where the system stops merely seeing the world and starts doing something creative with what it sees.**

It should turn structured vision data into modular, interactive, real-time visual behavior while remaining independent from the specific detector, camera, and UI implementation.
