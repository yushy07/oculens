# Custom Computer Vision Prototype — Computer Vision

## 1. Purpose of the Vision Layer

The computer-vision layer is the core technical system of the project.

Its job is to turn raw camera frames into structured information that the rest of the application can understand and use.

```text
Raw Pixels
    ↓
Frame Preparation
    ↓
Detection
    ↓
Tracking
    ↓
Scene Representation
    ↓
Geometry / Motion
    ↓
Vision Data
    ↓
Effect Engine
```

The vision layer should remain independent from the visual effect implementation wherever practical.

---

# 2. Vision Pipeline

The pipeline is divided into stages.

```text
Camera Frame
     ↓
Preprocessing
     ↓
Detection
     ↓
Tracking
     ↓
Target State
     ↓
Geometry
     ↓
Motion Analysis
     ↓
Optional Advanced Vision
     ↓
Effect Context
```

Not every frame must perform every operation.

For example, detection can run less frequently while tracking handles the frames between detections.

---

# 3. Frame Lifecycle

Each camera frame should conceptually move through the following lifecycle:

```text
CAPTURE
  ↓
PREPARE
  ↓
ANALYZE
  ↓
UPDATE STATE
  ↓
TRANSFORM
  ↓
RENDER
```

## 3.1 Capture

Acquire the newest available camera frame.

The system should avoid building an unnecessarily large queue of stale frames because latency is more important than processing every frame.

## 3.2 Prepare

Optional operations:

- Resize
- Crop
- Color-space conversion
- Normalization
- Noise reduction

Preprocessing should only be performed when it provides a meaningful benefit.

## 3.3 Analyze

Run the required detection, tracking, or advanced vision operations.

## 3.4 Update State

Convert raw model/tracker output into a consistent internal representation.

## 3.5 Transform

Use vision information to process the frame or target region.

## 3.6 Render

Produce the final image shown to the user.

---

# 4. Detection

## 4.1 Purpose

Detection answers:

> **What target are we currently seeing, and where is it?**

The first implementation should focus on a single clearly defined target.

The system should not attempt to recognize everything at once.

## 4.2 Detection Output

A detection should conceptually provide:

```text
Detection
├── Target ID/type
├── Bounding region
├── Center
├── Confidence
└── Optional orientation/keypoints
```

The exact fields depend on the detection method.

## 4.3 Detection Frequency

Detection does not necessarily need to run on every frame.

A possible strategy:

```text
Frame 1 → Detect
Frame 2 → Track
Frame 3 → Track
Frame 4 → Track
Frame 5 → Detect
...
```

This can reduce processing cost while maintaining responsive tracking.

## 4.4 Detection Failure

If detection fails:

- Do not immediately discard the target.
- Allow tracking to continue briefly if possible.
- Mark the target state appropriately.
- Attempt detection again.
- Reset tracking only after the target is considered lost.

---

# 5. Tracking

## 5.1 Purpose

Tracking answers:

> **Where did the detected target move?**

Tracking provides temporal continuity between detections.

## 5.2 Tracking State

A target should conceptually have a state such as:

```text
UNKNOWN
DETECTED
TRACKING
UNCERTAIN
LOST
```

This prevents the rest of the system from treating every frame as equally reliable.

## 5.3 Tracking Data

Useful information includes:

- Current position
- Previous position
- Velocity estimate
- Bounding region
- Confidence
- Time since last successful detection
- Tracking state

## 5.4 Reacquisition

When a target disappears temporarily:

```text
TRACKING
   ↓
UNCERTAIN
   ↓
Detection attempt
   ↓
┌───────────────┐
│               │
Found         Not Found
│               │
↓               ↓
TRACKING       LOST
```

This is important for preventing visual effects from abruptly jumping or disappearing.

---

# 6. Target / Scene Representation

The rest of the application should not depend directly on detector-specific output.

Instead, the vision system should create a normalized representation.

Conceptually:

```text
TargetState
├── id
├── type
├── position
├── size
├── bounds
├── rotation
├── confidence
├── velocity
├── tracking_state
├── landmarks (optional)
└── mask (optional)
```

Not every field must be available in the MVP.

The important principle is:

> **Effects consume scene information, not raw detector internals.**

---

# 7. Coordinate Systems

Computer vision frequently involves multiple coordinate systems.

The project should explicitly distinguish between:

### Camera Coordinates

Raw pixel coordinates from the camera frame.

```text
(0,0) ─────────────→ X
  │
  │
  ↓
  Y
```

### Normalized Coordinates

Values represented relative to frame dimensions.

```text
X: 0 → 1
Y: 0 → 1
```

### Region Coordinates

Coordinates relative to a detected/cropped target region.

### Output Coordinates

Coordinates used by the renderer/UI.

Conversions between these systems should be centralized rather than duplicated throughout the project.

---

# 8. Geometry

Geometry converts detection/tracking information into transformations.

## 8.1 Basic Geometry

MVP calculations:

- Center point
- Width/height
- Scale
- Relative position
- Distance between points
- Movement direction

## 8.2 Rotation

When orientation information is available, visual elements can be rotated to match the target.

## 8.3 Scaling

Effects can scale according to target size.

For example:

```text
Small target → small effect
Large target → large effect
```

## 8.4 Perspective

For more advanced transformations, four-point mappings can be used.

```text
Source Rectangle
       ↓
Perspective Transform
       ↓
Target Quadrilateral
```

This is useful when an effect should follow the actual orientation of a region rather than simply following an axis-aligned bounding box.

---

# 9. Region Extraction

A detected target can be converted into a region of interest.

```text
Full Frame
┌─────────────────────────┐
│                         │
│      ┌──────────┐       │
│      │  TARGET  │       │
│      └──────────┘       │
│                         │
└─────────────────────────┘
```

The processing system can then:

1. Extract the region.
2. Apply an effect.
3. Transform it if necessary.
4. Composite it back into the original frame.

## Edge Handling

Regions can extend beyond the frame.

The system must safely clamp or otherwise handle coordinates outside the valid image area.

---

# 10. Image Processing

The initial image-processing layer should use understandable operations.

## MVP Operations

- Grayscale
- Blur
- Threshold
- Edge detection
- Inversion
- Color mapping
- Brightness/contrast changes

These operations provide a foundation for more creative effects.

## Processing Modes

Effects may operate on:

### Full Frame

```text
Camera → Effect → Output
```

### Target Region

```text
Camera
  ↓
Target Region
  ↓
Effect
  ↓
Composite
```

### Geometry-Aware Region

```text
Camera
  ↓
Target Geometry
  ↓
Transform
  ↓
Effect
  ↓
Composite
```

---

# 11. Temporal Processing

Some visual effects need information from previous frames.

Examples:

- Motion trails
- Frame blending
- Ghosting
- Temporal blur
- Motion accumulation

Conceptually:

```text
Frame(t)
   +
Frame(t-1)
   +
Frame(t-2)
   ↓
Temporal Effect
```

The system should manage historical frames carefully so memory usage does not grow without bounds.

---

# 12. Motion Analysis

Tracking data can be converted into meaningful movement.

## Basic Metrics

### Position Change

```text
Δx = current_x - previous_x
Δy = current_y - previous_y
```

### Direction

Determine the approximate direction of movement.

### Speed

Estimate movement magnitude over time.

### Movement State

Possible states:

```text
STATIONARY
MOVING
FAST_MOVEMENT
SUDDEN_CHANGE
```

These values can later become effect parameters.

Example:

```text
Movement speed
      ↓
Effect intensity
```

---

# 13. Advanced Vision Layers

These are not part of the first MVP.

## 13.1 Landmarks

Instead of representing a target with only a bounding box, use meaningful points.

Examples:

- Face landmarks
- Hand landmarks
- Pose landmarks
- Object keypoints

This enables more precise geometry.

---

## 13.2 Segmentation

Segmentation separates a subject from its background.

```text
Camera
  ↓
Segmentation
  ↓
Subject Mask
  ↓
Selective Processing
```

Potential uses:

- Subject-only effects
- Background replacement
- Silhouettes
- Layered compositions

---

## 13.3 Optical Flow

Optical flow estimates movement across image regions.

Potential uses:

- Motion fields
- Directional effects
- Fluid-like distortion
- Advanced motion visualization

---

## 13.4 Depth

Depth information can enable:

- Near/far effects
- Depth-aware compositing
- Layering
- Perspective effects

Depth is a later experimental capability because it introduces additional computational and model complexity.

---

# 14. Confidence and Reliability

Computer-vision output is not always correct.

The application should represent uncertainty rather than pretending the system is always accurate.

For example:

```text
Confidence
   ↓
High       → Normal effect
Medium     → Continue carefully
Low        → Stabilize / reduce effect
Lost       → Hide or reset effect
```

This is especially important for visual effects that would otherwise jump around when detection becomes unstable.

---

# 15. Smoothing and Stabilization

Raw tracking data can contain jitter.

A visual system should therefore support optional smoothing.

Conceptually:

```text
Raw Position
     ↓
Smoothing
     ↓
Stable Position
```

Possible future approaches include:

- Moving averages
- Exponential smoothing
- Kalman filtering
- Tracker-specific stabilization

The first version should use the simplest approach that produces acceptable visual stability.

---

# 16. Vision-to-Effect Interface

The effect engine should receive a clean context object rather than directly accessing the detector.

Conceptually:

```text
EffectContext
├── Frame
├── Targets
├── Active Target
├── Position
├── Geometry
├── Motion
├── Confidence
├── Landmarks
├── Masks
└── Timing
```

Optional fields can be absent when the selected experiment does not require them.

This creates a clean separation:

```text
Computer Vision
      ↓
  Scene Data
      ↓
 Effect Engine
```

The vision system answers **what is happening**.

The effect system decides **what to do about it visually**.

---

# 17. Performance Model

Real-time computer vision is constrained by time.

A useful conceptual frame budget is:

```text
Capture
  +
Vision
  +
Processing
  +
Rendering
  =
Total Frame Time
```

Higher FPS means less time available per frame.

The system should therefore prioritize:

1. Low latency
2. Stable tracking
3. Necessary processing
4. Visual quality

rather than performing every possible operation on every frame.

## Important Metrics

- FPS
- Frame time
- Detection time
- Tracking time
- Effect processing time
- Rendering time
- Dropped/stale frames

---

# 18. Failure Handling

The vision system should gracefully handle:

### Camera Failure

Show a clear error and avoid crashing the application.

### No Target

Return to a no-target state.

### Temporary Detection Failure

Allow tracking/reacquisition where possible.

### Tracking Loss

Stop or fade target-dependent effects rather than leaving stale data indefinitely.

### Invalid Geometry

Reject invalid transformations instead of producing corrupted output.

### Performance Drop

Prefer dropping stale work over building an increasingly delayed frame queue.

---

# 19. MVP Vision Pipeline

The first implementation should prove this exact loop:

```text
Webcam
  ↓
Capture Frame
  ↓
Detect One Target
  ↓
Track Target
  ↓
Create TargetState
  ↓
Calculate Position / Size
  ↓
Extract Region
  ↓
Apply Effect
  ↓
Composite Into Frame
  ↓
Render
```

The first goal is not sophisticated AI.

The first goal is **stable, understandable, real-time visual feedback**.

---

# 20. Advanced Vision Pipeline

Once the MVP is stable:

```text
Camera
  ↓
Preprocessing
  ↓
Detection
  ↓
Tracking
  ↓
Landmarks / Segmentation / Optical Flow
  ↓
Scene Reconstruction
  ↓
Geometry + Motion
  ↓
Effect Context
  ↓
Advanced Effect
  ↓
Renderer
```

This creates the foundation for the more experimental visual systems planned later.

---

# 21. Vision Layer Principles

### 1. Separate Detection From Tracking

They solve different problems and should remain conceptually distinct.

### 2. Normalize Vision Data

Effects should not care which detector produced the data.

### 3. Treat Uncertainty as Data

Confidence and tracking state should influence downstream behavior.

### 4. Prefer Temporal Stability

A slightly delayed/stable result is often visually better than a highly responsive but jittery result.

### 5. Keep the MVP Small

One target + reliable tracking + geometry + one interesting transformation is enough to prove the architecture.

### 6. Add Complexity Only When It Creates New Capabilities

Do not add segmentation, depth, optical flow, or heavy models simply because they are available.

---

# 22. Final Vision Objective

The computer-vision layer should ultimately provide one powerful abstraction:

> **A continuously updated understanding of what the camera sees and how that scene is changing over time.**

That information becomes the foundation for every visual experiment built on top of the project.
