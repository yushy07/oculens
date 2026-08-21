# Custom Computer Vision Prototype — Tech Stack

## 1. Stack Philosophy

The project should use a **small, practical, local-first stack**.

The goal is not to collect frameworks. Every dependency should solve a clear problem in the pipeline.

Primary priorities:

1. Real-time performance
2. Easy experimentation
3. Clear architecture
4. Low setup complexity
5. Local execution
6. Extensibility
7. Understandable tooling

The default stack should be enough to build the MVP without requiring cloud services or a complicated frontend/backend architecture.

---

# 2. Recommended MVP Stack

| Layer | Technology | Role |
|---|---|---|
| Language | **Python 3.x** | Main development language |
| Camera / CV | **OpenCV** | Camera capture, image processing, geometry |
| Numerical processing | **NumPy** | Arrays, mathematical operations, frame manipulation |
| Detection / landmarks | **MediaPipe or task-specific CV model** | Optional structured vision capabilities |
| UI | **PySide6** | Desktop application UI |
| Initial rendering | **OpenCV + Qt display pipeline** | Fast path for the MVP |
| Version control | **Git** | Source/history management |
| Testing | **pytest** | Unit and integration tests |
| Environment | **Python virtual environment** | Dependency isolation |
| Configuration | **TOML / JSON / Python configuration layer** | Runtime settings |

This stack is deliberately conservative.

---

# 3. Language — Python

## Choice

**Python 3.x**

## Why

Python is the best fit for the first version because:

- OpenCV has mature Python support.
- NumPy makes image-array operations straightforward.
- Computer-vision libraries have strong Python ecosystems.
- Development is fast.
- Experiments can be created quickly.
- The project can remain understandable for a student developer.

## Role

Python owns the application-level pipeline:

```text
Camera
 ↓
Vision
 ↓
State
 ↓
Effects
 ↓
UI
```

## Important Boundary

Python should not automatically be replaced just because performance becomes important.

We should first identify the actual bottleneck.

Only performance-critical sections should eventually move toward lower-level/GPU implementations.

---

# 4. OpenCV

## Choice

**OpenCV**

## Primary responsibilities

- Camera capture
- Frame handling
- Image processing
- Color conversion
- Resizing
- Cropping
- Blurring
- Thresholding
- Edge detection
- Geometric transformations
- Perspective transforms
- Drawing/debug overlays
- Basic tracking utilities where appropriate

OpenCV is effectively the project's **core image-processing toolkit**.

## Why

It is mature, widely used, well documented, and directly maps to the operations required by the prototype.

---

# 5. NumPy

## Choice

**NumPy**

## Role

Images represented through OpenCV are fundamentally numerical arrays.

NumPy provides:

- Array operations
- Matrix calculations
- Coordinate manipulation
- Mask operations
- Efficient numerical processing
- Custom mathematical transformations

Conceptually:

```text
Camera Frame
    ↓
OpenCV
    ↓
NumPy Array
    ↓
Mathematical Processing
    ↓
OpenCV
```

NumPy should be treated as foundational infrastructure rather than an optional add-on.

---

# 6. Detection and Tracking

The project should **not lock itself to one vision model too early**.

The detector/tracker should sit behind a project-defined interface.

```text
Vision Pipeline
      ↓
Detector Interface
      ↓
┌───────────────┐
│ Implementation│
├───────────────┤
│ MediaPipe     │
│ OpenCV        │
│ Custom Model  │
│ Other Model   │
└───────────────┘
```

This allows the underlying technology to change without redesigning the rest of the application.

---

# 7. MediaPipe

## Recommended role

**Optional MVP/early-stage vision dependency**

MediaPipe is useful when the project needs structured perception capabilities such as:

- Face landmarks
- Hand landmarks
- Pose landmarks
- Other supported vision tasks

## Why

It can provide useful higher-level information without requiring us to train our own models.

## Important limitation

MediaPipe should not become a dependency for everything.

If a simple OpenCV technique solves the problem, use the simpler technique.

---

# 8. Machine-Learning Models

Custom or external ML models are considered **optional advanced infrastructure**.

Possible future uses:

- Object detection
- Segmentation
- Pose estimation
- Depth estimation
- Specialized object recognition

The architecture should allow these to be introduced later.

The MVP does **not** require model training.

---

# 9. UI Framework

## Recommended choice

**PySide6**

The initial proof-of-concept can use an OpenCV window, but a proper desktop interface should eventually use PySide6.

## Why PySide6

It provides:

- Native desktop UI capabilities
- Layout systems
- Buttons and controls
- Panels
- Sliders
- Menus
- Settings screens
- Custom widgets
- Good Python integration

This makes it suitable for turning the technical prototype into a polished desktop application.

---

# 10. Rendering Strategy

Rendering should evolve in stages.

## Stage 1 — Simple Rendering

Use OpenCV for:

- Frame display
- Debug overlays
- Basic compositing
- 2D transformations

This keeps the initial system simple.

## Stage 2 — Qt Integration

Use PySide6 for the application shell while the vision pipeline continues to produce processed frames.

```text
Vision Pipeline
      ↓
Processed Frame
      ↓
Qt Display
```

## Stage 3 — GPU Rendering

Only introduce a GPU rendering layer when experiments actually require it.

Potential technologies:

- OpenGL
- Qt OpenGL integration
- Shader-based processing
- GPU compute frameworks where justified

GPU rendering is **not required for the MVP**.

---

# 11. GPU / Acceleration Strategy

The project should follow this progression:

```text
CPU Prototype
     ↓
Measure Performance
     ↓
Identify Bottleneck
     ↓
Optimize Algorithm
     ↓
Use Efficient Data Flow
     ↓
GPU Acceleration if Needed
```

Do not start by rewriting the project around CUDA or GPU shaders.

## Potential future acceleration

Depending on the actual bottleneck:

- OpenCV GPU functionality
- CUDA
- OpenGL shaders
- GPU-accelerated model inference
- Other specialized acceleration APIs

The exact technology should be chosen based on the experiment and hardware.

---

# 12. Configuration

Runtime configuration should remain simple.

Possible configuration categories:

```text
Camera
├── Device
├── Resolution
└── FPS preference

Vision
├── Detector
├── Tracking
└── Detection interval

Effects
├── Active experiment
└── Parameters

Debug
├── Overlay
├── FPS
└── Performance metrics
```

## Recommended approach

Use a small configuration layer backed by TOML or JSON where persistence is useful.

Avoid introducing a database for basic application settings.

---

# 13. Testing

## Framework

**pytest**

## What should be tested

Computer vision does not mean everything has to be tested with live camera input.

Test deterministic logic such as:

- Coordinate conversion
- Geometry calculations
- Bounding-box operations
- Perspective calculations
- Motion calculations
- State transitions
- Effect parameter logic
- Configuration handling

## Vision integration tests

Use recorded/static frames where practical rather than depending on a physical webcam.

```text
Test Image
   ↓
Vision Component
   ↓
Expected Result
```

This makes tests repeatable.

---

# 14. Development Environment

## Recommended

- VS Code
- Python virtual environment
- Git
- GitHub or another Git remote
- `.gitignore`
- Project-level dependency file

The environment should be reproducible from a fresh checkout.

---

# 15. Dependency Management

The project should explicitly track dependencies.

Possible approach:

```text
requirements.txt
```

for a straightforward MVP.

As the project becomes larger, a more structured Python packaging setup can be introduced.

## Principle

Do not install libraries globally just to make the project work.

Use an isolated project environment.

---

# 16. Project Structure

The technology stack should support a structure approximately like:

```text
vision-lab/
│
├── app/
│   ├── camera/
│   ├── vision/
│   ├── tracking/
│   ├── geometry/
│   ├── effects/
│   ├── rendering/
│   ├── ui/
│   └── core/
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

The exact directory structure can evolve with the architecture document.

---

# 17. Architecture-to-Technology Mapping

```text
┌─────────────────────────────────────────┐
│               PySide6 UI                │
└────────────────────┬────────────────────┘
                     ↓
┌─────────────────────────────────────────┐
│            Application Core             │
└────────────────────┬────────────────────┘
                     ↓
┌─────────────────────────────────────────┐
│          Vision Pipeline (Python)       │
├─────────────────────────────────────────┤
│ OpenCV │ NumPy │ Detection │ Tracking   │
└────────────────────┬────────────────────┘
                     ↓
┌─────────────────────────────────────────┐
│             Effect Engine               │
│       OpenCV / NumPy / future GPU       │
└────────────────────┬────────────────────┘
                     ↓
┌─────────────────────────────────────────┐
│              Rendering                  │
└─────────────────────────────────────────┘
```

---

# 18. MVP Technology Decisions

The initial implementation should use:

### Required

- Python 3.x
- OpenCV
- NumPy
- Git
- Virtual environment
- pytest

### Add when needed

- PySide6 for the proper desktop UI
- MediaPipe for landmark-based experiments
- Additional ML models for advanced detection
- GPU APIs for demonstrated performance requirements

This keeps the first milestone lightweight.

---

# 19. Technologies We Are Deliberately Avoiding Initially

## Backend Frameworks

No FastAPI/Django/Flask is required.

The project is local-first and does not need a web backend for the core experience.

## Database

No SQLite/database is required for the MVP.

## Cloud APIs

No cloud AI or vision API should be required for the core pipeline.

## JavaScript Frontend

No React/Next.js/etc. is required for the desktop prototype.

## Mobile Framework

No Android/iOS framework is part of the initial implementation.

## Containerization

Docker is unnecessary for the first local prototype.

---

# 20. When to Introduce More Technology

A new technology should enter the project only when a concrete problem justifies it.

Examples:

| Problem | Possible addition |
|---|---|
| Need better landmarks | MediaPipe / specialized model |
| Need object detection | Dedicated detector |
| Need segmentation | Segmentation model |
| CPU processing is too slow | GPU acceleration |
| UI becoming complex | PySide6 architecture |
| Advanced 2D rendering | OpenGL/shaders |
| 3D visual experiments | OpenGL / dedicated 3D framework |
| Packaging for users | Python application packager |

The project should evolve **from measured needs**, not from technology hype.

---

# 21. Recommended Technology Progression

```text
Python
  ↓
OpenCV
  ↓
NumPy
  ↓
Basic Detection / Tracking
  ↓
Custom Effect Engine
  ↓
PySide6 UI
  ↓
MediaPipe / Advanced Vision
  ↓
Performance Profiling
  ↓
GPU / Shader Experiments
```

This is the preferred development path.

---

# 22. Final Stack Decision

### Default Stack

**Python + OpenCV + NumPy + pytest + Git**

with **PySide6** introduced for the proper desktop UI.

### Optional Vision

**MediaPipe or task-specific models**, selected according to the experiment.

### Optional Advanced Rendering

**OpenGL/shaders/GPU acceleration**, introduced only when the visual experiments or performance requirements justify them.

The guiding rule is:

> **Start with the smallest stack that can prove the computer-vision idea, then add technology only when the project has a real reason to need it.**
