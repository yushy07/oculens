# Custom Computer Vision Prototype — Core Features

## 1. Feature Strategy

The project is built in layers.

The **MVP/Core layer** establishes the computer-vision foundation. Secondary and advanced features build on that foundation, while experimental features are intentionally flexible.

Priority levels:

- **P0 — Core:** Required for the first meaningful prototype.
- **P1 — Secondary:** Important improvements after the core works.
- **P2 — Advanced:** More sophisticated computer-vision capabilities.
- **P3 — Experimental:** Open-ended visual experiments.
- **Out of Scope:** Deliberately excluded from this project.

---

# 2. P0 — MVP / Core Features

## 2.1 Camera Input

**Purpose:** Provide a stable real-time source of frames.

### Features

- Webcam discovery
- Camera initialization
- Live frame capture
- Resolution selection where practical
- Camera start/stop
- Graceful handling of camera errors

### Expected behavior

The application should open the selected camera and continuously provide frames to the vision pipeline.

**Dependencies:** None.

---

## 2.2 Live Preview

**Purpose:** Give immediate visual feedback.

### Features

- Display the raw camera feed
- Display the processed output
- Maintain reasonable aspect ratio
- Avoid unnecessary frame duplication

### Expected behavior

The user should always be able to see what the system is receiving and what it is producing.

**Priority:** P0.

**Dependencies:** Camera Input.

---

## 2.3 Target Detection

**Purpose:** Identify the initial target that the prototype will work with.

The first implementation should focus on **one clearly defined target type** rather than attempting universal object recognition.

### Features

- Detect target in the camera frame
- Return target location
- Return target dimensions
- Report confidence where supported
- Handle target disappearing and reappearing

### Expected output

```text
Target
├── Position
├── Width
├── Height
└── Confidence
```

**Priority:** P0.

**Dependencies:** Camera Input.

---

## 2.4 Target Tracking

**Purpose:** Maintain target information between detection events.

### Features

- Track target movement
- Update target position frame-to-frame
- Handle temporary detection gaps
- Estimate basic movement
- Maintain tracking state

### Expected behavior

The target should remain visually stable even when detection is not recalculated on every frame.

**Priority:** P0.

**Dependencies:** Detection.

---

## 2.5 Bounding / Region Representation

**Purpose:** Provide a standardized representation of the detected target to the rest of the system.

### Data

- X/Y position
- Width
- Height
- Center point
- Rotation when available
- Confidence/state

### Expected behavior

Effects and processing modules should consume standardized scene information rather than accessing detector-specific data directly.

**Priority:** P0.

**Dependencies:** Detection + Tracking.

---

## 2.6 Basic Geometry

**Purpose:** Convert tracking information into useful transformations.

### Features

- Position calculation
- Center-point calculation
- Scaling
- Rotation
- Coordinate conversion
- Region extraction

### Expected behavior

The system should be able to take a detected region and transform another visual element so that it follows that region.

**Priority:** P0.

**Dependencies:** Detection + Tracking.

---

## 2.7 Image Processing

**Purpose:** Transform camera imagery in real time.

### Initial effects

- Original
- Grayscale
- Blur
- Threshold
- Edge detection
- Negative/invert
- Basic color mapping

### Expected behavior

Effects should operate on the whole frame or a selected region.

**Priority:** P0.

**Dependencies:** Live Preview + Frame Processing.

---

## 2.8 Region-Based Processing

**Purpose:** Apply processing only to the detected target or selected region.

### Features

- Crop target region
- Process target region
- Composite processed region back into frame
- Preserve target position
- Handle regions near frame boundaries

### Expected behavior

An effect should remain attached to the target as it moves.

**Priority:** P0.

**Dependencies:** Detection + Tracking + Geometry + Image Processing.

---

## 2.9 Perspective Transformation

**Purpose:** Move beyond simple rectangular overlays and support more interesting geometric effects.

### Features

- Four-point region mapping
- Perspective warp
- Transform visual elements into target space
- Reverse transformation where required

### Expected behavior

A visual element can be mapped to a detected region while respecting its geometry.

**Priority:** P0/P1 boundary.

**Dependencies:** Geometry + Region Processing.

---

## 2.10 Effect Switching

**Purpose:** Allow experiments to be compared without restarting the application.

### Features

- Effect list
- Enable/disable effect
- Switch active effect
- Return to original camera feed

### Expected behavior

Changing an effect should not require modifying the vision pipeline.

**Priority:** P0.

**Dependencies:** Effect Engine.

---

# 3. P1 — Secondary Features

## 3.1 Multiple Targets

Support tracking more than one target at a time.

### Examples

```text
Target A → Effect A
Target B → Effect B
Target C → Effect C
```

**Priority:** P1.

**Dependencies:** Stable single-target tracking.

---

## 3.2 Motion Analysis

Extract more information from target movement.

### Features

- Direction
- Approximate speed
- Movement history
- Sudden movement detection
- Stationary/moving state

This information can drive visual effects.

**Priority:** P1.

**Dependencies:** Tracking.

---

## 3.3 Rotation / Orientation

Estimate how the target is oriented where the selected detection method supports it.

### Uses

- Rotate overlays
- Rotate processing regions
- Control effect parameters
- Create orientation-dependent visual responses

**Priority:** P1.

**Dependencies:** Geometry + suitable target landmarks/detection data.

---

## 3.4 Temporal Effects

Use previous frames rather than processing only the current frame.

### Examples

- Motion trails
- Ghost frames
- Frame blending
- Temporal blur
- Movement history visualization

**Priority:** P1.

**Dependencies:** Frame management + motion analysis.

---

## 3.5 Debug Overlay

Provide a development mode showing what the vision system believes.

### Display options

- Bounding boxes
- Center points
- Tracking state
- Confidence
- Motion vector
- FPS
- Processing time
- Current effect
- Camera resolution

The debug layer should be toggleable.

**Priority:** P1.

---

## 3.6 Basic Controls

Provide controls for:

- Camera selection
- Resolution
- Effect selection
- Debug mode
- Processing enable/disable
- Reset

**Priority:** P1.

---

# 4. P2 — Advanced Computer Vision Features

These features should only be added after the basic pipeline is stable.

## 4.1 Landmark Detection

Detect meaningful points instead of only a bounding box.

Examples:

- Face landmarks
- Hand landmarks
- Pose landmarks
- Object keypoints

### Potential uses

- More accurate overlays
- Landmark-driven distortion
- Gesture interaction
- Pose-controlled effects

**Priority:** P2.

---

## 4.2 Segmentation

Separate the target from its surrounding background.

### Uses

- Replace background
- Apply effects only to the subject
- Subject silhouettes
- Layered visual compositions

**Priority:** P2.

---

## 4.3 Optical Flow

Estimate pixel-level or feature-level movement between frames.

### Uses

- Motion visualization
- Fluid-looking trails
- Direction-sensitive effects
- Motion-driven distortion

**Priority:** P2.

---

## 4.4 Depth Awareness

Experiment with estimating relative depth.

### Uses

- Depth-dependent effects
- Near/far visual changes
- Layering
- Depth-aware transformations

**Priority:** P2.

---

## 4.5 Advanced Tracking

Explore more robust tracking approaches.

Possible capabilities:

- Track multiple objects
- Re-identify targets
- Track through partial occlusion
- Combine detection and tracking
- Track features rather than only bounding boxes

**Priority:** P2.

---

# 5. P3 — Experimental Features

The experimental layer exists specifically so the project can become creative rather than just technically correct.

## 5.1 Object-to-Visual Transformation

Transform the detected target into something visually different.

Examples:

```text
Target
  ↓
Particles
  ↓
Motion field
  ↓
Geometric shape
  ↓
Abstract visual
```

---

## 5.2 Motion-Reactive Effects

Use movement to control an effect.

Examples:

- Faster movement → stronger distortion
- Direction → effect direction
- Speed → particle emission
- Rotation → visual rotation
- Sudden movement → visual burst

---

## 5.3 Spatial Distortion

Experiment with:

- Warping
- Ripple effects
- Local displacement
- Lens-like distortion
- Stretching
- Perspective manipulation

---

## 5.4 Multi-Object Interaction

Allow detected objects to influence one another.

Example:

```text
Object A ─────┐
              ├──→ Combined visual effect
Object B ─────┘
```

Possible interactions:

- Attraction
- Repulsion
- Connecting lines
- Shared particles
- Collision-like effects

---

## 5.5 Custom Shader Experiments

Eventually move selected visual processing to GPU-based rendering.

Potential experiments:

- Real-time distortion
- Particle effects
- Procedural visuals
- GPU color processing
- Feedback effects

This should come **after** the CPU-based pipeline is understood and working.

---

# 6. Effect Engine Requirements

The effect system should be designed as a separate layer.

Conceptually:

```text
Vision Data
    ↓
Effect Context
    ↓
Selected Effect
    ↓
Processed Frame
```

An effect may receive:

- Current frame
- Target region
- Position
- Scale
- Rotation
- Motion
- Landmarks
- Previous-frame information
- User parameters

This prevents individual effects from becoming tightly coupled to the camera or detector.

---

# 7. Experiment Management

The application should eventually treat visual experiments as independent modules.

Each experiment should ideally define:

- Name
- Description
- Required vision capabilities
- Parameters
- Processing logic
- Rendering behavior
- Debug information

Example:

```text
Experiment: Motion Warp

Requires:
- Target tracking
- Motion analysis

Parameters:
- Strength
- Falloff
- Direction sensitivity
```

This allows new experiments to be added without rewriting the application architecture.

---

# 8. Performance & Observability

Real-time performance is a feature, not just an optimization task.

The system should eventually expose:

- Current FPS
- Frame processing time
- Detection time
- Tracking time
- Effect processing time
- Rendering time
- Resolution
- CPU/GPU utilization where available

This information is primarily for development and optimization.

---

# 9. Configuration & Settings

Eventually support configuration for:

- Camera
- Resolution
- Target detector
- Tracking mode
- Active experiment
- Effect parameters
- Debug mode
- Performance settings

Settings should remain simple in the first version.

---

# 10. Out-of-Scope Features

The following are intentionally excluded from the core project:

- User accounts
- Social profiles
- Messaging
- Followers/friends
- Cloud synchronization
- Social sharing
- Online multiplayer
- Public effect marketplace
- Advertising
- Backend infrastructure
- Mobile app conversion during the initial prototype
- Large-scale AI model training

These would distract from the central objective: **building and understanding the computer-vision system.**

---

# 11. Feature Dependency Chain

The major dependency progression is:

```text
Camera Input
     ↓
Live Preview
     ↓
Detection
     ↓
Tracking
     ↓
Scene / Geometry Data
     ↓
Region Processing
     ↓
Effect Engine
     ↓
Interactive Effects
     ↓
Advanced Vision
     ↓
Experimental Visual Systems
```

This order should guide implementation.

---

# 12. MVP Definition

The first MVP is complete when the following loop works reliably:

```text
Webcam
  ↓
Detect Target
  ↓
Track Target
  ↓
Calculate Position / Geometry
  ↓
Process Target Region
  ↓
Apply Custom Effect
  ↓
Place Result Back Into Live Frame
  ↓
Target Moves
  ↓
Effect Follows
```

The MVP does **not** need:

- Advanced AI
- 3D rendering
- Multiple-object tracking
- Depth estimation
- Complex UI
- Cloud services
- Dozens of effects

The goal is to prove the fundamental idea:

> **The computer sees a target, tracks it, understands its movement/geometry, and uses that information to produce a real-time visual result.**
