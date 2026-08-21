# Oculens — Complete Project Walkthrough

> **Local-First Real-Time Computer Vision Desktop Application & Visual Laboratory**
> Python 3.14 · OpenCV 4.8+ · MediaPipe ONNX · PySide6 (Qt6) · 100% Offline

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Repository Structure](#2-repository-structure)
3. [Technology Stack & Dependencies](#3-technology-stack--dependencies)
4. [Application Entry Point](#4-application-entry-point)
5. [Core Architecture Layer](#5-core-architecture-layer)
6. [Camera Subsystem](#6-camera-subsystem)
7. [Vision Subsystem](#7-vision-subsystem)
8. [Interaction Subsystem (Phases 1–8)](#8-interaction-subsystem-phases-18)
9. [Spatial World Subsystem (Phase 10)](#9-spatial-world-subsystem-phase-10)
10. [Effect Engine & Visual Experiments](#10-effect-engine--visual-experiments)
11. [Rendering & Compositing](#11-rendering--compositing)
12. [Desktop UI Layer](#12-desktop-ui-layer)
13. [End-to-End Pipeline Walkthrough](#13-end-to-end-pipeline-walkthrough)
14. [Data Flow & Signal Diagram](#14-data-flow--signal-diagram)
15. [Phase-by-Phase Feature Map](#15-phase-by-phase-feature-map)
16. [Test Suite & Verification](#16-test-suite--verification)
17. [How to Run](#17-how-to-run)
18. [Codebase Statistics](#18-codebase-statistics)

---

## 1. Project Overview

Oculens is a **fully local, privacy-first, real-time computer vision desktop laboratory**. It captures live video from a webcam and runs a deterministic, multi-stage vision pipeline at **60 Hz** that:

- **Detects and tracks** a primary face target using OpenCV YuNet / Haar Cascade.
- **Detects hands** via MediaPipe ONNX models (palm detection + 21-landmark pose estimation).
- **Recognizes gestures** (pinch, open, two-hand) with hysteresis and debouncing.
- **Constructs virtual geometry** — a 4-corner `VirtualQuad` anchored to fingertips.
- **Manages portal lifecycle** — smooth fade-in/out, grace periods, spatial velocity.
- **Drives 20 real-time visual experiments** — from basic filters to multi-portal spatial labs.
- **Renders** debug overlays, hand skeletons, HUD cards, and spatial controls onto the frame.
- **Presents** everything in a refined dark-themed PySide6 desktop interface with live telemetry.

### Design Principles

| Principle | Implementation |
|---|---|
| **Local-first** | Zero network calls, no cloud, no telemetry upload — all ONNX models run on-device |
| **Real-time** | 16 ms frame budget (60 FPS target), per-stage timing instrumentation |
| **Safety** | Every effect wrapped in try/except; hand detector gracefully falls back to `NullHandDetector` |
| **Deterministic** | Fixed pipeline stage ordering, reproducible with synthetic `CameraFrame` inputs |
| **Extensible** | `BaseEffect` abstract class + `EffectEngine` registry pattern for adding new experiments |

---

## 2. Repository Structure

```text
oculens/
├── main.py                          # Application entry point (80 lines)
├── requirements.txt                 # Python dependencies
├── README.md                        # Project documentation
│
├── config/                          # Runtime configuration
│   └── default_config.json          # Serialized AppConfig
│
├── assets/
│   └── models/                      # ONNX inference models
│       ├── face_detection_yunet.onnx    # YuNet face detector (227 KB)
│       ├── palm_detection.onnx          # MediaPipe palm detection (3.7 MB)
│       └── handpose_estimation.onnx     # MediaPipe 21-landmark hand pose (3.9 MB)
│
├── context/                         # Design specifications (Phases 0–10)
│   ├── OVERVIEW(10).md
│   ├── ARCHITECTURE.md
│   ├── CORE_FEATURES.md
│   ├── EFFECT_ENGINE.md
│   ├── MVP.md
│   ├── PERFORMANCE.md
│   ├── TECH_STACK.md
│   ├── UI_UX.md
│   ├── VISION.md
│   └── phase0.md ... phase10.md
│
├── app/                             # Application source (69 files, 15,769 lines)
│   ├── camera/                      #   Capture subsystem (214 lines)
│   ├── core/                        #   Pipeline, config, state, controller (940 lines)
│   ├── vision/                      #   Face detection, tracking, motion (768 lines)
│   ├── interaction/                 #   Hand vision, gestures, geometry, portals, menus, spatial controls (5,771 lines)
│   ├── effects/                     #   Effect engine and 20 visual experiments (3,185 lines)
│   ├── spatial/                     #   Phase 10 spatial world, objects, persistence (1,978 lines)
│   ├── rendering/                   #   Compositor and renderer (893 lines)
│   └── ui/                          #   PySide6 desktop interface (1,644 lines)
│
└── tests/                           # Automated test suite (24 files, 4,655 lines, 180 tests)
    ├── test_camera.py
    ├── test_effects.py
    ├── test_geometry.py
    ├── ... (20 more test files)
    └── test_virtual_geometry_phase3.py
```

---

## 3. Technology Stack & Dependencies

[`requirements.txt`](file:///c:/Users/ayush/Desktop/oculens/requirements.txt):

| Dependency | Version | Purpose |
|---|---|---|
| `opencv-python` | ≥ 4.8.0 | Camera capture, face detection (YuNet/Haar), DNN inference, image processing |
| `numpy` | ≥ 1.24.0 | Array operations, mathematical transforms, coordinate geometry |
| `PySide6` | ≥ 6.5.0 | Qt6 desktop UI framework — windows, widgets, timers, QImage |
| `pytest` | ≥ 7.4.0 | Automated testing framework |

### ML Models (Bundled ONNX)

| Model | File | Size | Purpose |
|---|---|---|---|
| YuNet Face Detection | [`face_detection_yunet.onnx`](file:///c:/Users/ayush/Desktop/oculens/assets/models/face_detection_yunet.onnx) | 227 KB | High-speed single-face detection |
| MediaPipe Palm Detection | [`palm_detection.onnx`](file:///c:/Users/ayush/Desktop/oculens/assets/models/palm_detection.onnx) | 3.7 MB | Stage 1: Locate palms in frame |
| MediaPipe Hand Pose | [`handpose_estimation.onnx`](file:///c:/Users/ayush/Desktop/oculens/assets/models/handpose_estimation.onnx) | 3.9 MB | Stage 2: Extract 21 3D landmarks per hand |

---

## 4. Application Entry Point

[`main.py`](file:///c:/Users/ayush/Desktop/oculens/main.py) (80 lines)

```mermaid
flowchart LR
    A["parse_args()"] --> B["setup_logging()"]
    B --> C["QApplication()"]
    C --> D["ApplicationController(config_path)"]
    D --> E["MainWindow(controller)"]
    E --> F["window.show()"]
    F --> G["window.start_pipeline()"]
    G --> H["app.exec()"]
```

**CLI Arguments:**
- `--config <path>` — Path to JSON configuration file (default: `config/default_config.json`)
- `--debug` — Enable technical debug HUD overlay on startup
- `--verbose` / `-v` — Enable verbose debug logging to console

---

## 5. Core Architecture Layer

### 5.1 Configuration System

[`app/core/config.py`](file:///c:/Users/ayush/Desktop/oculens/app/core/config.py) (99 lines)

Hierarchical dataclass configuration with JSON serialization:

| Config Dataclass | Key Fields | Purpose |
|---|---|---|
| `CameraConfig` | `device_index`, `width`, `height`, `target_fps` | Camera hardware settings |
| `VisionConfig` | `detector_type`, `detection_interval`, `min_confidence`, `smoothing_factor`, `process_width/height` | Vision processing parameters |
| `EffectConfig` | `active_effect`, `parameters` (nested dict) | Active experiment and per-effect parameter overrides |
| `DebugConfig` | `enabled`, `show_fps`, `show_bounds`, `show_center`, `show_motion`, `show_timings`, `show_geometry` | Debug overlay toggles |
| `InteractionConfig` | `enabled`, `max_hands` | Hand interaction system toggle |
| **`AppConfig`** | All of the above | Root configuration container |

`AppConfig` supports `save(filepath)` and `load(filepath)` for JSON persistence between sessions.

---

### 5.2 Runtime State

[`app/core/state.py`](file:///c:/Users/ayush/Desktop/oculens/app/core/state.py) (118 lines)

**Enums:**
- `CameraStatus` — `DISCONNECTED` | `CONNECTING` | `LIVE` | `PAUSED` | `ERROR`
- `TrackingState` — `NO_TARGET` | `DETECTED` | `TRACKING` | `UNCERTAIN` | `LOST`
- `VisionStatus` — `IDLE` | `LIVE` | `PROCESSING` | `TARGET_NOT_FOUND` | `TRACKING_UNCERTAIN` | `CAMERA_ERROR`
- `MotionState` — `STATIONARY` | `MOVING` | `FAST_MOVEMENT`

**`StageTimings` dataclass** — Per-frame timing breakdown:
- `capture_ms`, `detection_ms`, `tracking_ms`, `geometry_ms`
- `hand_detection_ms`, `gesture_ms`, `portal_geometry_ms`
- `interaction_ms`, `spatial_update_ms`
- `effect_ms`, `composite_ms`, `render_ms`
- `total_frame_ms`

**`RuntimeState` dataclass** — Complete application runtime snapshot:
- Camera, vision, tracking, and motion states
- FPS measurement, frame counter, error message
- Interaction state, portal state, interaction context (Phase 9)
- Interaction intensity, motion intensity, pinch amount (Phase 9)
- Particle count, trail length (Phase 9)
- Spatial world reference, object count, active object ID, session owner/operation (Phase 10)

---

### 5.3 Application Controller

[`app/core/application.py`](file:///c:/Users/ayush/Desktop/oculens/app/core/application.py) (222 lines)

`ApplicationController` is the **central mediator** between the UI layer and the `VisionPipeline`:

| Method | Purpose |
|---|---|
| `start()` / `stop()` / `shutdown()` | Camera lifecycle and config persistence |
| `step()` → `np.ndarray` | Execute one pipeline frame |
| `get_available_effects()` | List all 20 registered effect names |
| `set_active_effect(name)` | Switch active experiment (alias + case-insensitive) |
| `get_active_effect_parameters()` | Get `List[EffectParameter]` for active effect |
| `set_effect_parameter(name, value)` | Modify a parameter and persist to config |
| `reset_active_effect()` | Reset parameters to defaults |
| `set_debug_enabled(bool)` | Toggle debug HUD |
| `configure_camera(device, w, h, fps)` | Hot-swap camera device/resolution |
| `add_spatial_portal(effect_name)` | Create a new `SpatialPortal` with smart effect detection |
| `add_spatial_control(name, label, min, max, default, ...)` | Create a new `SpatialControl` slider with flexible kwargs |
| `delete_selected_spatial_object()` | Remove the active spatial object |
| `reset_spatial_world()` / `load_spatial_preset(name)` | Manage spatial world state |
| `save_spatial_layout(path)` / `load_spatial_layout(path)` | Persist/restore spatial layouts to JSON |

---

### 5.4 Vision Pipeline Coordinator

[`app/core/pipeline.py`](file:///c:/Users/ayush/Desktop/oculens/app/core/pipeline.py) (502 lines)

`VisionPipeline` is the **heart of the system** — it orchestrates the entire real-time frame lifecycle:

**Owned Components:**
- `CameraManager` — Hardware video capture
- `FrameManager` — Frame freshness and resolution scaling
- `FaceDetector` — OpenCV YuNet / Haar face detection
- `TargetTracker` — EMA-smoothed temporal tracking state machine
- `MotionAnalyzer` — Velocity and motion state classification
- `MediaPipeHandDetector` (or `NullHandDetector` fallback) — 21-landmark hand detection
- `GestureRecognizer` — Pinch/open gesture state machine
- `GeometrySolver` — Virtual quad construction from fingertips
- `PortalLifecycleManager` — Portal fade/grace/velocity dynamics
- `InteractionManager` — Owns `VirtualMenu`, `SpatialPanel`, `TwoHandSpatialController`
- `InteractionIntensityCalculator` — EMA-smoothed interaction/motion intensity
- `SpatialWorld` — Phase 10 multi-object spatial laboratory
- `EffectEngine` — 20 registered visual experiments
- `Renderer` — Debug overlays, HUD, skeletons, spatial objects

**`step(custom_frame=None) → np.ndarray`** executes 6 sequential stages (see [Section 13](#13-end-to-end-pipeline-walkthrough)).

---

## 6. Camera Subsystem

### 6.1 Camera Manager

[`app/camera/camera_manager.py`](file:///c:/Users/ayush/Desktop/oculens/app/camera/camera_manager.py) (157 lines)

| Class | Purpose |
|---|---|
| `CameraFrame` | Dataclass holding `image` (np.ndarray), `timestamp`, `frame_id`, `width`, `height` |
| `CameraManager` | Manages physical OpenCV `VideoCapture` — device probing, initialization, frame reading, release |

**Key Behaviors:**
- `discover_cameras(max_probe=4)` — Probes device indices 0–3, returns list of available indices
- Uses `CAP_DSHOW` backend on Windows for fast startup, falls back to `CAP_ANY`
- `start()` — Opens device, sets resolution/FPS, reads test frame, returns success/failure
- `read_frame()` → `CameraFrame` — Reads newest frame with `time.perf_counter()` timestamp
- `stop()` — Safe release with exception handling in `finally` block

### 6.2 Frame Manager

[`app/camera/frame_manager.py`](file:///c:/Users/ayush/Desktop/oculens/app/camera/frame_manager.py) (56 lines)

- Stores only the **freshest frame** (discards backlog)
- `get_processed_view()` → `(resized_image, scale_x, scale_y)` for downscaled vision processing
- Returns scale factors for coordinate mapping back to capture resolution

---

## 7. Vision Subsystem

### 7.1 Face Detector

[`app/vision/detector.py`](file:///c:/Users/ayush/Desktop/oculens/app/vision/detector.py) (287 lines)

| Class | Description |
|---|---|
| `DetectionResult` | Dataclass: `target_type`, `bounds`, `center`, `confidence`, `rotation_deg` |
| `BaseDetector` (ABC) | Abstract `detect(frame, tracked_bounds)` → `Optional[DetectionResult]` |
| `FaceDetector` | Two-backend face detector with single-target temporal association |

**FaceDetector Architecture:**
1. **Primary backend:** OpenCV `FaceDetectorYN` (YuNet ONNX model) — sub-5ms inference
2. **Fallback backend:** OpenCV `CascadeClassifier` (Haar cascade) — used if YuNet fails to load
3. **Optimized downscaling:** Input is resized to max `320px` dimension before inference
4. **Single-target temporal association:** When `tracked_bounds` is provided, the closest detection (by IoU) to the previous target is preferred, preventing identity jumps in multi-face scenes

### 7.2 Target Tracker

[`app/vision/tracker.py`](file:///c:/Users/ayush/Desktop/oculens/app/vision/tracker.py) (176 lines)

**`TargetTracker`** — Temporal tracking state machine:

```mermaid
stateDiagram-v2
    [*] --> NO_TARGET
    NO_TARGET --> DETECTED : Detection received
    DETECTED --> TRACKING : Sustained detection
    TRACKING --> UNCERTAIN : Detection gap < timeout
    UNCERTAIN --> TRACKING : Detection reacquired
    UNCERTAIN --> LOST : Timeout exceeded
    LOST --> DETECTED : New detection
    TRACKING --> LOST : Timeout exceeded
```

**Key Features:**
- **Decoupled center + size EMA smoothing** — Separate `smoothing_factor` applied to center (cx, cy) and size (w, h) independently, preventing jitter without lag
- **Velocity computation** — Pixel/sec velocity from smoothed center deltas
- **Reacquisition timeout** — Configurable `reacquire_timeout_sec` (default 1.5s) before declaring target LOST
- Outputs `TargetState` with pixel bounds, normalized bounds, center, confidence, velocity, speed, direction

### 7.3 Motion Analyzer

[`app/vision/motion.py`](file:///c:/Users/ayush/Desktop/oculens/app/vision/motion.py) (114 lines)

Classifies motion based on target velocity into:
- `STATIONARY` — Below movement threshold
- `MOVING` — Normal movement speed
- `FAST_MOVEMENT` — Above fast threshold

### 7.4 Geometry Utilities

[`app/vision/geometry.py`](file:///c:/Users/ayush/Desktop/oculens/app/vision/geometry.py) (149 lines)

Mathematical primitives: distance, midpoint, angle, IoU overlap, bounding box operations.

### 7.5 Scene State

[`app/vision/scene.py`](file:///c:/Users/ayush/Desktop/oculens/app/vision/scene.py) (42 lines)

| Dataclass | Fields |
|---|---|
| `TargetState` | `id`, `target_type`, `bounds`, `normalized_bounds`, `center`, `normalized_center`, `size`, `confidence`, `tracking_state`, `velocity`, `speed`, `direction_deg`, `rotation_deg`, `time_since_detection` |
| `SceneState` | `frame_id`, `timestamp`, `target`, `motion_state`, `vision_status`, `frame_dimensions` |

---

## 8. Interaction Subsystem (Phases 1–8)

This is the largest subsystem (5,771 lines across 14 files) implementing **hand vision, gesture recognition, virtual geometry, portal lifecycle, virtual menu, spatial parameter controls, and two-hand manipulation**.

### 8.1 Hand Landmark Data Model

[`app/interaction/landmarks.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/landmarks.py) (177 lines)

| Class | Purpose |
|---|---|
| `Landmark` | Normalized 2D/3D point: `x`, `y`, `z`, `visibility`. Methods: `is_valid`, `as_tuple()`, `to_pixel_coords(w, h)` |
| `HandLandmarks` | Collection of 21 `Landmark` points with semantic accessors: `wrist`, `thumb_tip`, `index_tip`, `middle_tip`, `ring_tip`, `pinky_tip` |
| `HandState` | Enum: `UNKNOWN`, `OPEN`, `FIST`, `PINCH`, `POINT` |
| `HandObservation` | Complete hand observation: `hand_id`, `handedness` (LEFT/RIGHT), `landmarks`, `hand_state`, `confidence`, `timestamp`, index/thumb tip accessors |

### 8.2 Hand Detector (Phase 1)

[`app/interaction/hand_detector.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/hand_detector.py) (247 lines)

| Class | Description |
|---|---|
| `BaseHandDetector` (ABC) | Abstract `detect(frame, timestamp)` → `List[HandObservation]` |
| `NullHandDetector` | Zero-overhead fallback returning empty list |
| `MediaPipeHandDetector` | Two-stage ONNX detector with temporal smoothing |

**MediaPipeHandDetector Pipeline:**
1. **Palm Detection** — Runs `palm_detection.onnx` on processing-resolution frame (~10ms). Outputs palm bounding boxes + handedness.
2. **Hand Pose Estimation** — Crops each detected palm region, runs `handpose_estimation.onnx` to extract 21 normalized 3D landmarks with confidence.
3. **Temporal Smoothing** — EMA smoothing (`alpha=0.65`) on landmark positions to reduce jitter.
4. **ID Continuity** — Maintains stable `hand_id` across frames using spatial proximity matching.
5. Supports up to `max_hands=2` simultaneous hands.

### 8.3 Gesture Recognizer (Phase 2)

[`app/interaction/gestures.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/gestures.py) (251 lines)

**`GestureRecognizer`** — Temporal gesture recognition engine:

| Feature | Implementation |
|---|---|
| **Scale normalization** | Pinch distance divided by hand scale (wrist-to-middle-finger-MCP distance) — works at any camera distance |
| **Dual-threshold hysteresis** | `pinch_enter_threshold=0.38`, `pinch_release_threshold=0.55` — prevents flickering at boundary |
| **Debounce confirmation** | Requires `debounce_frames=2` consecutive frames before state transition |
| **Cooldown gating** | `cooldown_sec=0.3` lockout after gesture transitions |
| **Continuous pinch amount** | `pinch_amount` (0.0 = fully open, 1.0 = firmly pinched) — used for analog effect modulation |
| **Events** | `PINCH_STARTED`, `PINCH_RELEASED`, `GESTURE_ENTERED`, `GESTURE_EXITED` |

**Output:** `GestureData` dataclass with `active_gesture`, `confidence`, `active_hand_id`, `pinch_distance`, `normalized_pinch_distance`, `pinch_amount`, `events`, `timestamp`.

**Gesture States:** `NONE` → `OPEN` → `PINCHED` → `OPEN` (with debounce and cooldown)

### 8.4 Interaction Geometry & Virtual Quad (Phase 3)

[`app/interaction/interaction_geometry.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/interaction_geometry.py) (370 lines)

**Core Data Structures:**

| Dataclass | Description |
|---|---|
| `VirtualQuad` | 4-corner quadrilateral in normalized [0,1] coordinates: `p0` (TL), `p1` (TR), `p2` (BR), `p3` (BL). Methods: `as_array()`, `as_pixel_coords(w, h)` |
| `InteractionGeometry` | Complete geometry: `center`, `width`, `height`, `rotation_deg`, `scale`, `quad`, `valid`, `left_tip`, `right_tip`, `timestamp` |

**`GeometrySolver`** — Constructs the `VirtualQuad` from two-hand index fingertips:

1. **Hand pairing** — Identifies left/right hand by `handedness` field, falling back to X-position sorting
2. **Midpoint and distance** — Computes center and inter-hand distance
3. **Orientation angle** — `atan2` from left to right fingertip
4. **Aspect ratio preservation** — Fixed 5:3 aspect ratio with distance-proportional scaling
5. **Corner generation** — Creates rotated rectangle corners from center, dimensions, angle
6. **Velocity-adaptive smoothing** — Lower smoothing when hands move fast (less lag), higher when stationary (less jitter)
7. **Bounding constraints** — Clamps quad to [0,1] viewport

### 8.5 Portal Lifecycle (Phase 4)

[`app/interaction/portal_state.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/portal_state.py) (217 lines)

**`PortalLifecycleManager`** manages activation/deactivation transitions:

| Parameter | Default | Purpose |
|---|---|---|
| `fade_in_duration` | 0.2s | Smooth opacity ramp from 0→1 when hands form valid geometry |
| `fade_out_duration` | 0.35s | Smooth opacity ramp from 1→0 when hands are lost |
| `grace_period_sec` | 0.4s | Time to keep portal alive after temporary hand loss (prevents popping) |

**Computed Properties:** `velocity` (dx/dy per second), `speed` (magnitude), `angular_velocity` (degrees/sec).

**Output:** `PortalState` dataclass with `center`, `width`, `height`, `scale`, `rotation_deg`, `quad`, `velocity`, `speed`, `angular_velocity`, `active`, `opacity`, `stability`, `timestamp`.

### 8.6 Virtual Menu (Phase 6)

[`app/interaction/virtual_menu.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/virtual_menu.py) (369 lines)

**In-camera floating effect selection menu:**

| Feature | Implementation |
|---|---|
| **Hit testing** | Index fingertip pointer tested against menu item bounding boxes |
| **Dwell highlight** | Items glow progressively during hover with configurable dwell time |
| **Selection animation** | Flash confirmation when pinch-selecting an item |
| **Menu lifecycle** | States: `CLOSED` → `OPENING` → `OPEN` → `CLOSING` |
| **Effect switching** | Selected menu item triggers `EffectEngine.set_active_effect()` |

**Output:** `VirtualMenuData` with `menu_items`, `is_visible`, `pointer_position`, `hovered_item_id`, `selected_item_id`.

### 8.7 Spatial Parameter Controls (Phase 7)

[`app/interaction/spatial_controls.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/spatial_controls.py) (491 lines)

**In-camera interactive parameter sliders:**

| Class | Purpose |
|---|---|
| `SpatialSlider` | Single floating slider with label, track, thumb, value display, hit testing |
| `SpatialPanel` | Container managing multiple sliders, hover detection, grab/drag/release lifecycle |
| `ParameterMapper` | Maps normalized slider position [0,1] to parameter value with clamping and quantization |

**Interaction Flow:**
1. Pointer enters slider hit zone → `HOVER` state, highlight effect
2. Pinch gesture → `GRABBING` state, records grab offset
3. Horizontal drag → `DRAGGING` state, slider thumb follows pointer with relative offset
4. Release pinch → `NORMAL` state, final parameter value committed to EffectEngine
5. Hand loss during drag → Freeze at last value, safe release

### 8.8 Two-Hand Spatial Controller (Phase 8)

[`app/interaction/two_hand_spatial.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/two_hand_spatial.py) (578 lines)

**`TwoHandSpatialController`** — Derives portal translation, scale, and rotation from two-hand geometry:

| Feature | Implementation |
|---|---|
| **Hand pairing** | Left/right identification by handedness, with crossing stability |
| **Temporal stabilization** | `TWO_HAND_CANDIDATE` → `TWO_HAND_READY` after stabilization period |
| **Baseline capture** | Records initial hand midpoint, distance, angle at transform start |
| **Relative transforms** | Delta translation = midpoint - baseline; scale = distance/baseline distance; rotation = angle - baseline angle |
| **Angle unwrapping** | Prevents ±180° jumps in rotation computation |
| **Viewport clamping** | Soft-clamps portal center to [0.05, 0.95] range |
| **Scale bounds** | Clamps scale to [0.3, 3.0] range |
| **Hand loss freezing** | On single hand loss, freezes transform at last valid state |
| **Reacquisition** | Requires fresh baseline capture when both hands return |

**Output:** `TwoHandState` dataclass with `status`, `left_hand`, `right_hand`, `midpoint`, `distance`, `angle_deg`, `both_visible`, `midpoint_velocity`, `transform`, `timestamp`.

### 8.9 Interaction Manager (Phase 6 + 7 + 8)

[`app/interaction/interaction_manager.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/interaction_manager.py) (435 lines)

**Central arbitration hub** coordinating ownership between competing interaction systems:

**Ownership Hierarchy:**
```
NONE → MENU → PARAMETER → PORTAL (priority order, higher takes precedence)
```

| Owner | Condition | Actions |
|---|---|---|
| `MENU` | Hand near menu zone + gesture | Virtual menu hover, selection, effect switch |
| `PARAMETER` | Pointer over spatial slider + pinch | Slider grab, drag, value update |
| `PORTAL` | Two hands detected, no menu/parameter | Portal geometry, two-hand transform |
| `NONE` | No hands detected | Idle state |

**Owned Components:**
- `VirtualMenu` — Effect selection menu
- `SpatialPanel` — Parameter sliders
- `TwoHandSpatialController` — Two-hand manipulation

### 8.10 Interaction Intensity Calculator (Phase 9)

[`app/interaction/intensity.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/intensity.py) (140 lines)

**EMA-smoothed intensity metrics** for driving spatial effects:

| Metric | Derivation |
|---|---|
| `motion_intensity` | Normalized from portal/hand speed. 0.0 = stationary, 1.0 = fast. EMA smoothed. |
| `interaction_intensity` | Composite of gesture state, pinch amount, and confidence. 0.0 = no interaction, 1.0 = fully engaged. |

These intensities modulate Phase 9 spatial effects (particle emission rate, field amplitude, warp strength, etc.).

### 8.11 Interaction State

[`app/interaction/interaction_state.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/interaction_state.py) (182 lines)

Comprehensive composite state container aggregating all interaction subsystem outputs:

| Dataclass | Key Fields |
|---|---|
| `InteractionState` | `hand_count`, `hand_observations`, `gesture_state`, `geometry`, `menu_state`, `pointer_position`, `hovered_item`, `selected_item`, `menu_data`, `owner`, `spatial_controls`, `active_parameter_id`, `parameter_state`, `two_hand_state` |
| `InteractionContext` | Phase 9 unified context: `hand_count`, `left_hand`, `right_hand`, `gesture_state`, `two_hand_state`, `portal`, `interaction_owner`, `interaction_intensity`, `motion_intensity`, `pinch_amount`, `pointer_position`, `state`, `geometry` |

---

## 9. Spatial World Subsystem (Phase 10)

The Spatial World is a **multi-object co-existence container** enabling simultaneous portals, sliders, and field emitters.

### 9.1 Spatial Transform

[`app/spatial/transform.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/transform.py) (148 lines)

`SpatialTransform` — Normalized 2D spatial transform:
- `position: (x, y)` — Center position in [0, 1]
- `size: (w, h)` — Normalized width/height
- `rotation_deg: float` — Rotation angle in degrees
- `scale: float` — Scale multiplier
- `get_corners()` → 4 rotated corner points
- `get_bounds()` → Axis-aligned bounding box

### 9.2 Spatial Object

[`app/spatial/object.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/object.py) (218 lines)

| Field | Type | Description |
|---|---|---|
| `id` | `str` | Unique identifier |
| `object_type` | `SpatialObjectType` | `PORTAL`, `CONTROL`, `FIELD`, `PARTICLE_EMITTER`, `OVERLAY` |
| `transform` | `SpatialTransform` | Position, size, rotation, scale |
| `layer` | `SpatialLayer` | `BACKGROUND(0)`, `WORLD(10)`, `INTERACTION(20)`, `OVERLAY(30)`, `DEBUG(40)` |
| `z_index` | `int` | Sorting priority within layer |
| `capabilities` | `InteractionCapabilities` | What interactions this object supports |
| `visible`, `enabled`, `selected`, `hovered`, `grabbed`, `active` | `bool` | State flags |
| `opacity` | `float` | Visual opacity 0.0–1.0 |

### 9.3 Spatial Portal

[`app/spatial/portal.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/portal.py) (218 lines)

Extends `SpatialObject` with:
- `effect_name` — Which visual effect renders inside this portal
- `to_portal_state(timestamp)` → Converts to `PortalState` for the effect engine
- `from_portal_state(portal_state)` — Sync from external portal dynamics

### 9.4 Spatial Control

[`app/spatial/control.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/control.py) (205 lines)

Extends `SpatialObject` with:
- `parameter_name`, `target_effect`, `label`
- `min_value`, `max_value`, `current_value`
- `set_value_from_normalized(normalized)` — Maps [0,1] to [min, max]
- `get_normalized_value()` — Maps current value to [0,1]

### 9.5 Interaction Capabilities

[`app/spatial/capabilities.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/capabilities.py) (117 lines)

Per-object capability flags: `can_hover`, `can_grab`, `can_translate`, `can_rotate`, `can_scale`, `can_pinch`, `can_resize`.

Factory methods: `for_portal()`, `for_control()`, `none()`.

### 9.6 Hit Testing

[`app/spatial/hit_testing.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/hit_testing.py) (126 lines)

- `point_in_rect(point, x1, y1, x2, y2)` — Axis-aligned rect test
- `point_in_rotated_rect(point, center, size, rotation_deg)` — Rotation-aware rect test
- `point_in_polygon(point, polygon_points)` — General polygon (ray casting)
- `point_in_quad(point, quad)` — VirtualQuad hit test
- `hit_test_spatial_object(point, obj, tolerance)` — Object-level hit test with margin tolerance

### 9.7 Spatial Events

[`app/spatial/events.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/events.py) (118 lines)

Event types: `HOVER_ENTER`, `HOVER_EXIT`, `GRAB_START`, `GRAB_END`, `DRAG`, `TRANSLATE`, `SCALE`, `ROTATE`, `SELECT`, `DESELECT`, `VALUE_CHANGED`, `OBJECT_ADDED`, `OBJECT_REMOVED`, `WORLD_RESET`.

`SpatialEventQueue` — Thread-safe bounded event queue with `push()`, `pop()`, `drain()`.

### 9.8 Persistence

[`app/spatial/persistence.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/persistence.py) (259 lines)

- `save_layout_to_file(objects, filepath)` → JSON serialization of all spatial objects
- `load_layout_from_file(filepath)` → Deserializes objects from JSON
- `get_available_presets()` → `["DEFAULT", "PORTAL LAB", "DUAL PORTAL", "EFFECT LAB"]`
- `get_preset_layout(name)` → Returns pre-built object lists for lab presets

### 9.9 Spatial World

[`app/spatial/world.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/world.py) (466 lines)

**`SpatialWorld`** — The master container:

| Feature | Implementation |
|---|---|
| **Object registry** | Dict of `SpatialObject` by ID, max 10 objects, max 4 portals |
| **Z-order sorting** | `get_sorted_objects()` — Sorted by `(layer, z_index)` ascending |
| **Hit testing** | `hit_test(point)` — Tests all visible objects in reverse z-order (top-first), returns highest hit |
| **Interaction sessions** | `InteractionSession` — Tracks active grab/drag operations with owner, timing, geometry |
| **Object management** | `add_object()`, `remove_object()`, `set_active_object()` |
| **Event dispatch** | `SpatialEventQueue` emits events for all state changes |
| **Preset layouts** | `load_preset(name)` loads `DEFAULT`, `PORTAL LAB`, `DUAL PORTAL`, or `EFFECT LAB` |
| **Parameter updates** | `last_parameter_updates` dict for propagating slider changes to `EffectEngine` |

---

## 10. Effect Engine & Visual Experiments

### 10.1 Effect Architecture

[`app/effects/base.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/base.py) (94 lines)

| Class | Description |
|---|---|
| `EffectParameter` | Descriptor: `name`, `label`, `param_type` (float/int/bool/enum), `default`, `min_val`, `max_val`, `options`, `current_value` |
| `EffectContext` | Input to every effect: `frame`, `scene_state`, `target`, `parameters`, `timestamp`, `interaction_state`, `portal_state`, `interaction` (context), `motion_intensity`, `interaction_intensity`, `quality_level`, `spatial_world` |
| `FrameResult` | Output: `image` (np.ndarray) + `metadata` dict |
| `BaseEffect` (ABC) | Abstract contract: `name`, `description`, `get_parameters()`, `process(context)`, `reset()` |

### 10.2 Effect Engine

[`app/effects/engine.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/engine.py) (206 lines)

**`EffectEngine`** manages all 20 experiments:

- **Registration** — `register_effect(effect)` stores effect + initializes default parameters
- **Parameter store** — `Dict[effect_name, Dict[param_name, value]]` — persisted separately from effect instances
- **Active switching** — `set_active_effect(name)` with alias resolution (`"Signature"` → `"Signature Effect"`) and case-insensitive fallback
- **Safe execution** — `process()` wraps `effect.process(context)` in try/except, returning original frame on error
- **Quality levels** — `LOW`, `MEDIUM`, `HIGH` presets affecting particle counts, blur radii, etc.

### 10.3 All 20 Visual Experiments

#### Category A: Full-Frame Effects

| # | Effect | File | Lines | Parameters | Description |
|---|---|---|---|---|---|
| 1 | **Original** | [`original.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/original.py) | 23 | — | Passthrough, unmodified camera feed |
| 2 | **Grayscale** | [`grayscale.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/grayscale.py) | 77 | `intensity` (0–1), `tint` (Neutral/Cold Cyan/Warm Sepia/Matrix Green) | Luminance conversion with color tinting |
| 3 | **Edge** | [`edges.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/edges.py) | 90 | `threshold1`, `threshold2`, `edge_color` (5 options), `overlay_on_original` | Canny edge detection with neon-colored overlays |
| 4 | **Color Map** | [`color_map.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/color_map.py) | 70 | `color_map` (Inferno/Jet/Plasma/Viridis/Ocean/Rainbow/Turbo), `intensity` | OpenCV color map transformations |
| 5 | **Region Effect** | [`region_effect.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/region_effect.py) | 149 | `mode` (Pixelate/Invert/Edge/Color Pop/Thermal), `mask_shape` (Rectangle/Ellipse), `border_highlight` | Target-following region processing |
| 6 | **Signature Effect** | [`signature_effect.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/signature_effect.py) | 240 | `glow_intensity`, `contrast`, `scan_line_density`, `target_overlay_style` | Cybernetic aesthetic with neon glow, scanlines, crosshair overlays |

#### Category B: Hand Portal Effects (Phases 4 & 5)

| # | Effect | File | Lines | Description |
|---|---|---|---|---|
| 7 | **Hand Portal** | [`hand_portal.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/hand_portal.py) | 270 | Base portal renderer — perspective/affine warp + mask + composite |
| 8 | **Original Portal** | [`portal_effects.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/portal_effects.py) | (shared) | Live video through hand-anchored quad |
| 9 | **Grayscale Portal** | same | — | Grayscale effect bounded inside portal |
| 10 | **Color Map Portal** | same | — | Color map rendered inside portal aperture |
| 11 | **Edge Portal** | same | — | Edge detection with glow borders inside portal |
| 12 | **Signature Portal** | same | — | Multi-layer cybernetic field inside portal |

**Portal rendering pipeline** (`PortalAdapterEffect`):
1. Extract portal quad corner coordinates
2. Compute perspective transform (or affine if degenerate)
3. Warp full-frame effect output into quad shape
4. Create polygon mask for the quad
5. Composite warped effect onto original frame using mask + opacity

#### Category C: Spatial Field Effects (Phase 9)

| # | Effect | File | Lines | Description |
|---|---|---|---|---|
| 13 | **Portal Field** | [`experimental_effects.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/experimental_effects.py) | (shared) | Portal + oscillating spatial energy field responding to rotation/scale/pinch |
| 14 | **Particle Portal** | same | — | Real-time particle physics field from portal borders |
| 15 | **Motion Portal** | same | — | Temporal motion echoes with decaying trail history |
| 16 | **Gesture Field** | same | — | Reactive field centered on pointer, modulated by pinch amount |
| 17 | **Spatial Warp** | same | — | Motion-driven perspective warp distortion inside portal |
| 18 | **Vision Field** | same | — | Unified multi-system environment combining all dynamics |

**Supporting modules:**
- [`spatial_field.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/spatial_field.py) (126 lines) — Oscillating energy field generation
- [`spatial_particles.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/spatial_particles.py) (259 lines) — Particle pool, emission modes (BORDER, SURFACE, BURST), lifetime, velocity, gravity
- [`spatial_warp.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/spatial_warp.py) (116 lines) — Perspective distortion driven by portal velocity
- [`motion_trail.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/motion_trail.py) (113 lines) — Frame history ring buffer with alpha decay

#### Category D: Spatial Interaction Lab (Phase 10)

| # | Effect | File | Lines | Description |
|---|---|---|---|---|
| 19 | **Dual Portal** | [`experimental_effects.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/experimental_effects.py) | (shared) | Two concurrent spatial portals with independent transforms/effects |
| 20 | **Spatial Lab** | same | — | Full spatial lab: multi-portal + particle emitters + spatial fields |

---

## 11. Rendering & Compositing

### 11.1 Compositor

[`app/rendering/compositor.py`](file:///c:/Users/ayush/Desktop/oculens/app/rendering/compositor.py) (52 lines)

`Compositor.composite_region(base, region, bounds, alpha)` — Alpha-blends a region onto a base frame with edge clamping for out-of-bounds regions.

### 11.2 Renderer

[`app/rendering/renderer.py`](file:///c:/Users/ayush/Desktop/oculens/app/rendering/renderer.py) (839 lines)

**The largest single file in the project.** Draws all visual overlays when debug mode is enabled:

| Overlay | Description |
|---|---|
| **Target bounding box** | Color-coded rectangle (green=tracking, yellow=uncertain, red=lost) |
| **Target crosshair** | Center marker with direction indicator |
| **Motion vector** | Velocity arrow showing target movement direction |
| **Hand skeleton** | 21-landmark skeleton with palm mesh and connection lines |
| **Fingertip markers** | Highlighted index and thumb tips for gesture indication |
| **Portal quad outline** | Animated dashed outline of the virtual quad boundary |
| **Virtual menu** | Floating effect selection cards with hover/selection states |
| **Spatial sliders** | In-camera parameter slider tracks with thumb positions |
| **Two-hand debug** | Midpoint, distance line, angle arc, status indicators |
| **Spatial objects** | Portal bounds, control sliders, field indicators for Phase 10 objects |
| **HUD cards** | Frosted-glass info cards showing: effect name, FPS, latency, gesture state, portal metrics |
| **Stage timing bars** | Per-stage latency breakdown visualization |
| **Status indicators** | Camera status pill, gesture state pill, interaction owner pill |

**`to_qimage(frame)` → `QImage`** — Converts BGR numpy array to Qt-displayable `QImage` with `Format_RGB888`.

---

## 12. Desktop UI Layer

### 12.1 Main Window

[`app/ui/main_window.py`](file:///c:/Users/ayush/Desktop/oculens/app/ui/main_window.py) (592 lines)

**3-Zone Layout:**

```text
┌────────────────────────────────────────────────────────────────────────┐
│  HEADER BAR: App title, active effect pill, gesture state, status, FPS │
├──────────────────────────────────────┬─────────────────────────────────┤
│                                      │  RIGHT PANEL                   │
│                                      │  ┌───────────────────────────┐ │
│                                      │  │  STATUS PANEL             │ │
│                                      │  │  (Vision Telemetry)       │ │
│      CAMERA CANVAS                   │  └───────────────────────────┘ │
│      (Aspect-ratio preserving)       │  ┌───────────────────────────┐ │
│                                      │  │  DEBUG PANEL              │ │
│                                      │  │  (Performance Profiler)   │ │
│                                      │  └───────────────────────────┘ │
├──────────────────────────────────────┴─────────────────────────────────┤
│  CONTROLS PANEL                                                        │
│  Experiment buttons, Lab Objects toolbar, Parameter sliders             │
└────────────────────────────────────────────────────────────────────────┘
```

**Dark Theme:** Custom `DARK_STYLESHEET` with `#0c0e12` background, `#00d2ff` accent (cyan), glassmorphic cards, hover transitions.

**Keyboard Shortcuts:**

| Key | Action |
|---|---|
| `Space` | Start / Pause camera feed |
| `D` | Toggle debug HUD overlay |
| `R` | Reset active experiment parameters |
| `S` | Open settings dialog |
| `1`–`6` | Switch full-frame experiments |
| `7`–`0`, `P` | Switch portal experiments |
| `?` / `F1` | Show shortcut help |

**Timer Loop:** `QTimer` at 16ms (60 Hz) calls `_on_frame_tick()` which:
1. Calls `controller.step()` to run one pipeline frame
2. Converts result to `QImage` via `Renderer.to_qimage()`
3. Updates `CameraCanvas` with the new frame
4. Syncs telemetry to `StatusPanel`, `DebugPanel`, header bar
5. Syncs parameter slider values from `EffectEngine` to `ControlsPanel`

### 12.2 Camera Canvas

[`app/ui/preview.py`](file:///c:/Users/ayush/Desktop/oculens/app/ui/preview.py) (89 lines)

**`CameraCanvas(QWidget)`** — Aspect-ratio-preserving video display:
- Black letterbox/pillarbox background
- `update_frame(QImage)` — Stores and repaints
- `show_placeholder(text)` — Shows waiting message
- `show_error(message)` — Shows error state in red

### 12.3 Controls Panel

[`app/ui/controls.py`](file:///c:/Users/ayush/Desktop/oculens/app/ui/controls.py) (357 lines)

**`ControlsPanel(QWidget)`** — Experiment selection and parameter control:

**Experiment buttons** organized by category:
- **Full Frame:** Original, Grayscale, Edge, Color Map, Region Effect, Signature Effect
- **Hand Portal:** Hand Portal, Original Portal, Grayscale Portal, Color Map Portal, Edge Portal, Signature Portal
- **Spatial Field:** Portal Field, Particle Portal, Motion Portal, Gesture Field, Spatial Warp, Vision Field
- **Spatial Lab:** Dual Portal, Spatial Lab

**Lab Objects toolbar:**
- `[+ Portal]` — Adds a new `SpatialPortal` via controller
- `[+ Slider]` — Adds a new `SpatialControl` via controller
- `[Delete Selected]` — Removes the active spatial object
- Preset dropdown: `DEFAULT`, `PORTAL LAB`, `DUAL PORTAL`, `EFFECT LAB`
- `[Reset]` — Resets spatial world

**Dynamic parameter sliders:**
- `update_parameters(List[EffectParameter])` — Creates/destroys slider widgets to match active effect
- Supports `float` (QSlider), `int` (QSlider), `bool` (QCheckBox), `enum` (QComboBox) parameter types
- `sync_values(params)` — Updates slider positions from external state without triggering feedback loops

### 12.4 Status Panel

[`app/ui/status_panel.py`](file:///c:/Users/ayush/Desktop/oculens/app/ui/status_panel.py) (344 lines)

**Vision Telemetry Display:**

| Field | Display |
|---|---|
| Target | `Detected` / `Not Found` |
| Tracking | `Stable` / `Searching` / `Uncertain` / `Lost` |
| Confidence | `0%` – `100%` with color coding |
| Hands | Count and handedness (`Left`, `Right`) |
| Gesture | `None` / `Open` / `Pinched` with pinch % |
| Menu | `Closed` / `Open` / `Selecting: [item]` |
| Portal | `Active`/`Inactive`, opacity %, dimensions, velocity |
| Spatial Lab | Object count, active object name, session info |

### 12.5 Debug Panel

[`app/ui/debug_panel.py`](file:///c:/Users/ayush/Desktop/oculens/app/ui/debug_panel.py) (130 lines)

**Performance Profiler:**
- FPS display with color coding (green ≥55, yellow ≥30, red <30)
- Frame time in milliseconds
- Per-stage latency breakdown (capture, detection, tracking, hand, gesture, effect, render)
- `[Toggle Debug HUD]` button emitting `debug_toggled` signal

### 12.6 Settings Dialog

[`app/ui/settings_dialog.py`](file:///c:/Users/ayush/Desktop/oculens/app/ui/settings_dialog.py) (135 lines)

**Camera Configuration Modal:**
- Camera device index selection (0–3)
- Resolution presets: 640×480, 1280×720, 1920×1080
- Target FPS: 30, 60 (default), 120
- Apply/Cancel with hot-swap camera reconfiguration

---

## 13. End-to-End Pipeline Walkthrough

Every call to `VisionPipeline.step()` executes these stages sequentially:

```mermaid
flowchart TD
    subgraph "Stage 1: Capture"
        A1["CameraManager.read_frame()"] --> A2["FrameManager.update_frame()"]
        A2 --> A3["FPS calculation (sliding window)"]
    end

    subgraph "Stage 2: Vision"
        B1["FaceDetector.detect(frame)"] --> B2["TargetTracker.update(detection)"]
        B2 --> B3["TargetState with smoothed bounds, velocity"]
    end

    subgraph "Stage 3: Interaction"
        C1["MediaPipeHandDetector.detect(frame)"] --> C2["GestureRecognizer.update(hands)"]
        C2 --> C3["InteractionManager.update(hands, gestures)"]
        C3 --> C31["VirtualMenu — Effect selection"]
        C3 --> C32["SpatialPanel — Parameter drag"]
        C3 --> C33["TwoHandSpatialController — Transform"]
        C33 --> C4["GeometrySolver.solve(hands, two_hand_transform)"]
        C4 --> C5["PortalLifecycleManager.update(geometry)"]
        C5 --> C6["InteractionIntensityCalculator.update()"]
        C6 --> C7["Build InteractionState + InteractionContext"]
    end

    subgraph "Stage 4: Spatial World"
        D1["Build SpatialContext"] --> D2["SpatialWorld.update(context)"]
        D2 --> D3["Hit test, session management, parameter propagation"]
        D3 --> D4["Sync parameter updates to EffectEngine"]
    end

    subgraph "Stage 5: Effect"
        E1["EffectEngine.process(frame, scene, target, ...)"] --> E2["Active effect transforms frame"]
        E2 --> E3["FrameResult with image + metadata"]
    end

    subgraph "Stage 6: Render"
        F1["Renderer.render(frame, scene, debug_config, ...)"] --> F2["Debug overlays, HUD, skeletons"]
        F2 --> F3["Final rendered np.ndarray"]
    end

    A3 --> B1
    B3 --> C1
    C7 --> D1
    D4 --> E1
    E3 --> F1
```

**Timing Budget (16ms target):**

| Stage | Typical Latency |
|---|---|
| Capture | ~1 ms |
| Face Detection | ~3–5 ms (every Nth frame) |
| Tracking + Motion | ~0.5 ms |
| Hand Detection | ~5–8 ms |
| Gesture Recognition | ~0.3 ms |
| Geometry + Portal | ~0.5 ms |
| Interaction Manager | ~0.3 ms |
| Spatial World | ~0.2 ms |
| Effect Processing | ~3–8 ms (varies by effect complexity) |
| Rendering + HUD | ~1–3 ms |
| **Total** | **~12–16 ms** |

---

## 14. Data Flow & Signal Diagram

### UI ↔ Controller ↔ Pipeline

```mermaid
sequenceDiagram
    participant UI as MainWindow
    participant Ctrl as ApplicationController
    participant Pipe as VisionPipeline
    participant EE as EffectEngine
    participant SW as SpatialWorld

    loop Every 16ms (QTimer)
        UI->>Ctrl: step()
        Ctrl->>Pipe: step()
        Pipe->>Pipe: Capture → Vision → Interaction → Spatial → Effect → Render
        Pipe-->>Ctrl: rendered np.ndarray
        Ctrl-->>UI: rendered np.ndarray
        UI->>UI: Convert to QImage, update CameraCanvas
        UI->>UI: Sync StatusPanel, DebugPanel, ControlsPanel
    end

    UI->>Ctrl: set_active_effect("Signature")
    Ctrl->>EE: set_active_effect("Signature Effect")

    UI->>Ctrl: set_effect_parameter("glow_intensity", 0.8)
    Ctrl->>EE: set_parameter("Signature Effect", "glow_intensity", 0.8)

    UI->>Ctrl: add_spatial_portal()
    Ctrl->>SW: add_object(SpatialPortal)

    UI->>Ctrl: add_spatial_control(name="glow_intensity", ...)
    Ctrl->>SW: add_object(SpatialControl)
```

### Parameter Synchronization (No Feedback Loops)

```mermaid
flowchart LR
    subgraph "Sources"
        A["In-Camera Spatial Slider drag"]
        B["Desktop UI QSlider change"]
        C["SpatialWorld Control update"]
    end

    subgraph "Central Store"
        D["EffectEngine._parameter_store"]
    end

    subgraph "Consumers"
        E["Active Effect.process()"]
        F["ControlsPanel.sync_values()"]
        G["SpatialPanel slider positions"]
    end

    A -->|"InteractionManager.last_parameter_updates"| D
    B -->|"ApplicationController.set_effect_parameter()"| D
    C -->|"SpatialWorld.last_parameter_updates"| D
    D --> E
    D -->|"blockSignals=True"| F
    D --> G
```

---

## 15. Phase-by-Phase Feature Map

| Phase | Name | Specification | Key Implementation Files | Tests |
|---|---|---|---|---|
| **0** | Foundation | [`phase0.md`](file:///c:/Users/ayush/Desktop/oculens/context/phase0.md) | [`pipeline.py`](file:///c:/Users/ayush/Desktop/oculens/app/core/pipeline.py), [`config.py`](file:///c:/Users/ayush/Desktop/oculens/app/core/config.py), [`state.py`](file:///c:/Users/ayush/Desktop/oculens/app/core/state.py), [`camera_manager.py`](file:///c:/Users/ayush/Desktop/oculens/app/camera/camera_manager.py), [`detector.py`](file:///c:/Users/ayush/Desktop/oculens/app/vision/detector.py), [`tracker.py`](file:///c:/Users/ayush/Desktop/oculens/app/vision/tracker.py), [`main_window.py`](file:///c:/Users/ayush/Desktop/oculens/app/ui/main_window.py) | [`test_camera.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_camera.py), [`test_state.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_state.py), [`test_motion.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_motion.py), [`test_rendering.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_rendering.py), [`test_effects.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_effects.py), [`test_pipeline_integration.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_pipeline_integration.py) |
| **1** | Hand Vision | [`phase1.md`](file:///c:/Users/ayush/Desktop/oculens/context/phase1.md) | [`hand_detector.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/hand_detector.py), [`landmarks.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/landmarks.py) | [`test_hand_detector.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_hand_detector.py), [`test_landmarks.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_landmarks.py), [`test_hand_state.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_hand_state.py) |
| **2** | Gestures | [`phase2.md`](file:///c:/Users/ayush/Desktop/oculens/context/phase2.md) | [`gestures.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/gestures.py), [`interaction_state.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/interaction_state.py) | [`test_gestures.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_gestures.py), [`test_gestures_phase2.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_gestures_phase2.py), [`test_interaction_state.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_interaction_state.py) |
| **3** | Virtual Geometry | [`phase3.md`](file:///c:/Users/ayush/Desktop/oculens/context/phase3.md) | [`interaction_geometry.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/interaction_geometry.py), [`geometry.py`](file:///c:/Users/ayush/Desktop/oculens/app/vision/geometry.py) | [`test_geometry.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_geometry.py), [`test_interaction_geometry.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_interaction_geometry.py), [`test_virtual_geometry_phase3.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_virtual_geometry_phase3.py) |
| **4** | Hand Portal | [`phase4.md`](file:///c:/Users/ayush/Desktop/oculens/context/phase4.md) | [`portal_state.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/portal_state.py), [`hand_portal.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/hand_portal.py) | [`test_hand_portal_phase4.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_hand_portal_phase4.py) |
| **5** | Portal Effects | [`phase5.md`](file:///c:/Users/ayush/Desktop/oculens/context/phase5.md) | [`portal_effects.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/portal_effects.py), [`engine.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/engine.py) | [`test_portal_effect_engine_phase5.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_portal_effect_engine_phase5.py) |
| **6** | Gesture UI | [`phase6.md`](file:///c:/Users/ayush/Desktop/oculens/context/phase6.md) | [`virtual_menu.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/virtual_menu.py), [`interaction_manager.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/interaction_manager.py) | [`test_gesture_selection_phase6.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_gesture_selection_phase6.py) |
| **7** | Spatial Parameters | [`phase7.md`](file:///c:/Users/ayush/Desktop/oculens/context/phase7.md) | [`spatial_controls.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/spatial_controls.py), [`parameter_mapper.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/parameter_mapper.py) | [`test_spatial_interaction_phase7.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_spatial_interaction_phase7.py) |
| **8** | Two-Hand Control | [`phase8.md`](file:///c:/Users/ayush/Desktop/oculens/context/phase8.md) | [`two_hand_spatial.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/two_hand_spatial.py) | [`test_two_hand_spatial_phase8.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_two_hand_spatial_phase8.py) |
| **9** | Spatial Effects | [`phase9.md`](file:///c:/Users/ayush/Desktop/oculens/context/phase9.md) | [`experimental_effects.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/experimental_effects.py), [`spatial_field.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/spatial_field.py), [`spatial_particles.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/spatial_particles.py), [`spatial_warp.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/spatial_warp.py), [`motion_trail.py`](file:///c:/Users/ayush/Desktop/oculens/app/effects/motion_trail.py), [`intensity.py`](file:///c:/Users/ayush/Desktop/oculens/app/interaction/intensity.py) | [`test_spatial_effects_phase9.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_spatial_effects_phase9.py) |
| **10** | Spatial Lab | [`phase10.md`](file:///c:/Users/ayush/Desktop/oculens/context/phase10.md) | [`world.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/world.py), [`object.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/object.py), [`portal.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/portal.py), [`control.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/control.py), [`transform.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/transform.py), [`hit_testing.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/hit_testing.py), [`events.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/events.py), [`persistence.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/persistence.py), [`capabilities.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/capabilities.py), [`context.py`](file:///c:/Users/ayush/Desktop/oculens/app/spatial/context.py) | [`test_spatial_world_phase10.py`](file:///c:/Users/ayush/Desktop/oculens/tests/test_spatial_world_phase10.py) |

---

## 16. Test Suite & Verification

### 180 Automated Tests across 24 Test Files

```text
tests/test_camera.py                       2 tests     53 lines
tests/test_effects.py                      7 tests    135 lines
tests/test_geometry.py                     5 tests     93 lines
tests/test_gesture_selection_phase6.py    19 tests    466 lines
tests/test_gestures.py                     1 test      46 lines
tests/test_gestures_phase2.py              7 tests    202 lines
tests/test_hand_detector.py                5 tests     50 lines
tests/test_hand_portal_phase4.py           6 tests    241 lines
tests/test_hand_state.py                   3 tests     78 lines
tests/test_interaction_geometry.py         4 tests     83 lines
tests/test_interaction_state.py            4 tests     59 lines
tests/test_landmarks.py                    5 tests     77 lines
tests/test_motion.py                       4 tests     81 lines
tests/test_pipeline_integration.py         3 tests     83 lines
tests/test_portal_effect_engine_phase5.py 13 tests    319 lines
tests/test_rendering.py                    3 tests     82 lines
tests/test_spatial_effects_phase9.py      16 tests    421 lines
tests/test_spatial_interaction_phase7.py  17 tests    572 lines
tests/test_spatial_world_phase10.py       19 tests    480 lines
tests/test_state.py                        1 test      50 lines
tests/test_two_hand_spatial_phase8.py     20 tests    562 lines
tests/test_ui.py                           7 tests    236 lines
tests/test_virtual_geometry_phase3.py      9 tests    183 lines
─────────────────────────────────────────────────────────────
TOTAL                                    180 tests  4,655 lines
```

### What the Tests Cover

| Test Category | Key Validations |
|---|---|
| **Camera** | `CameraFrame` construction, `FrameManager` freshness and scaling |
| **Vision** | Detection result structure, tracker state machine lifecycle, motion classification |
| **Landmarks** | Semantic accessors, coordinate conversion, validity checks |
| **Gestures** | Scale normalization, hysteresis transitions, debounce, cooldown, continuous pinch amount |
| **Geometry** | Midpoint/distance calculations, quad construction, aspect ratio, smoothing, hand pairing |
| **Portal** | Fade-in/out dynamics, grace period, velocity calculation, opacity transitions |
| **Menu (Phase 6)** | Hit testing, dwell highlight, selection lifecycle, ownership arbitration |
| **Spatial Controls (Phase 7)** | Parameter mapping, bounds/midpoint, int quantization, smoothing, grab/drag/release, ownership exclusion |
| **Two-Hand (Phase 8)** | Midpoint, distance, angle, unwrapping, pairing, stabilization, translation/scale/rotation mapping, clamping, hand loss freezing, reacquisition |
| **Spatial Effects (Phase 9)** | Speed normalization, intensity calculation, parameter binding, particle pool, emission modes, trail decay, energy field, warp bounds, all 6 effect rendering, missing hand fallback, quality levels |
| **Spatial World (Phase 10)** | Object creation, transform, bounds, hit testing, capabilities, sessions, ownership, priority, z-order, context, events, portal-as-object, control mapping, grab/release, multi-selection, multi-portal, reset, layout save/load |
| **Effects** | All 20 effects execute without crash, produce correct output dimensions, parameter updates work |
| **Rendering** | Compositor blending, debug HUD rendering, QImage conversion |
| **Pipeline Integration** | 10-frame synthetic pipeline execution, effect switching under load, interaction-enabled pipeline |
| **UI** | ApplicationController lifecycle, ControlsPanel widget management, StatusPanel display, DebugPanel metrics, CameraCanvas states, SettingsDialog, MainWindow full workflow |

### Running Tests

```bash
cd c:\Users\ayush\Desktop\oculens
pytest                # Run all 180 tests
pytest -v             # Verbose output with individual test names
pytest tests/test_ui.py  # Run specific test file
```

---

## 17. How to Run

### Prerequisites

```bash
pip install -r requirements.txt
```

### Launch the Application

```bash
python main.py                          # Standard launch
python main.py --debug                  # Launch with debug HUD enabled
python main.py --verbose                # Launch with verbose console logging
python main.py --config path/to/config.json  # Use custom config
```

### Run the Test Suite

```bash
pytest                                  # 180 tests, ~8 seconds
```

---

## 18. Codebase Statistics

| Metric | Value |
|---|---|
| **Application source files** | 69 Python files |
| **Application source lines** | 15,769 lines |
| **Test files** | 24 Python files |
| **Test lines** | 4,655 lines |
| **Total Python lines** | 20,424+ lines |
| **Total automated tests** | 180 tests |
| **Test pass rate** | 100% (180/180) |
| **Test execution time** | ~8.5 seconds |
| **Visual experiments** | 20 registered effects |
| **ONNX ML models** | 3 (YuNet face, Palm detection, Hand pose) |
| **Design specification files** | 13 (OVERVIEW + ARCHITECTURE + CORE_FEATURES + ... + phase0–phase10) |
| **Development phases** | 11 phases (0–10) |

### Lines of Code by Subsystem

| Subsystem | Directory | Lines | % |
|---|---|---|---|
| Interaction (Phases 1–8) | `app/interaction/` | 5,771 | 36.6% |
| Effects (20 experiments) | `app/effects/` | 3,185 | 20.2% |
| Spatial World (Phase 10) | `app/spatial/` | 1,978 | 12.5% |
| Desktop UI | `app/ui/` | 1,644 | 10.4% |
| Core Pipeline & Config | `app/core/` | 940 | 6.0% |
| Rendering | `app/rendering/` | 893 | 5.7% |
| Vision | `app/vision/` | 768 | 4.9% |
| Camera | `app/camera/` | 214 | 1.4% |
| Package inits | Various `__init__.py` | 376 | 2.4% |
| **Total** | | **15,769** | **100%** |
