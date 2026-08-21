<div align="center">

# 👁️✨ Oculens
### Real-Time Computer Vision Desktop Laboratory & Spatial Interaction System

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%20%7C%203.14-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.8%2B-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![PySide6](https://img.shields.io/badge/PySide6-Qt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)](https://www.qt.io/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-ONNX-00C4B4?style=for-the-badge&logo=google&logoColor=white)](https://developers.google.com/mediapipe)
[![Tests](https://img.shields.io/badge/Tests-180%20Passed-brightgreen?style=for-the-badge&logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![License](https://img.shields.io/badge/License-Apache%202.0-F25022?style=for-the-badge)](LICENSE)

<br />

**See • Understand • Transform • Respond**

*A 100% offline, local-first spatial computing workbench powered by neural landmark tracking, homography perspective warping, and real-time visual synthesis.*

<br />

<img src="assets/images/hero_preview.jpg" alt="Oculens Vision Lab Preview" width="100%" style="border-radius: 12px; box-shadow: 0 8px 32px rgba(0,0,0,0.4);" />

<br />

[Features](#-key-features) • [Architecture](#-architecture--pipeline) • [Tech Stack](#-technology-stack) • [Effect Catalog](#-20-effect-visual-catalog) • [Getting Started](#-getting-started) • [Shortcuts](#-controls--keyboard-shortcuts) • [Testing](#-testing--verification)

</div>

---

## 🌟 Overview

**Oculens** is a high-performance computer vision desktop application and visual computing laboratory. Rather than applying generic screen-space shader filters, Oculens uses **real-time computer-vision scene understanding** to synthesize dynamic perspective portals, track fine-grained hand kinematics, compute multi-hand geometric transformations, and project holographic in-camera user interfaces.

Operating strictly offline with zero external cloud dependencies, Oculens delivers sub-16ms latency pipelines designed for creators, computer-vision researchers, and interactive visual artists.

<div align="center">
  <img src="assets/images/spatial_portal_demo.jpg" alt="Oculens Spatial Portal Interaction" width="92%" style="border-radius: 10px; margin: 16px 0;" />
</div>

---

## 🚀 Key Features

### 🖐️ 21-Landmark Dual-Hand Spatial Tracking
* **Neural Kinematics**: High-speed ONNX-accelerated palm detection and 21-point 3D landmark regression running locally at 60+ FPS.
* **Temporal Stabilization**: Exponential moving average (EMA) smoothing and velocity tracking eliminate camera jitter while maintaining razor-sharp tactile response.
* **Continuous Gesture Engine**: Multi-stage hysteresis-gated pinch recognition (`RELEASED` ➔ `POSSIBLE` ➔ `PINCHING`) prevents accidental activations.
* **Dual-Hand Synthesis**: Dynamic left/right hand pairing, hand-crossing resolution, and geometric center-point calculation.

### 🪟 Virtual Quads & Homography Spatial Portals
* **Perspective Homography**: Mathematical 4-point perspective warp projection (`cv2.getPerspectiveTransform` + `cv2.warpPerspective`) mapping custom visual dimensions inside hand-formed portals.
* **Multi-Portal Coexistence**: Spawn, drag, scale, rotate, and freeze multiple concurrent spatial portals within a 3D-layered world canvas.
* **Physical Velocity & Deceleration**: Portals carry momentum, inertial gliding, edge damping, and smooth fade transitions when tracking is interrupted.

### 🎮 In-Camera Holographic UI
* **Radial Wheel HUD**: Floating circular menu attached dynamically to hand anchors for hands-free, in-air effect switching via dwell and pinch gestures.
* **Spatial Holographic Sliders**: Floating in-camera parameter controls that can be pinched and dragged in mid-air with instantaneous bi-directional desktop UI synchronization.
* **Mutual Exclusion & Ownership**: Strict interaction arbitration ensures hands never trigger conflicting actions simultaneously.

### ⚡ Vision-Driven Effects & Particle Dynamics
* **Recycled Particle Pool Engine**: Zero-garbage-collection particle systems supporting directional emission, vortex orbits, life decay, and speed-coupled turbulence.
* **Motion-Coupled Energy Fields**: Optical flow vectors, radial ripple displacements, velocity trails, and chromatic distortion.
* **Adaptive Quality Scaling**: Real-time performance monitors dynamically scale particle density and grid resolutions to guarantee rock-solid frame rates.

---

## 🏛️ Architecture & Pipeline

Oculens is built with a strictly decoupled, multi-stage pipeline architecture separating capture, perception, spatial simulation, effect synthesis, and hardware-accelerated rendering.

### End-to-End Pipeline Data Flow

```mermaid
flowchart TD
    subgraph Capture ["1. Hardware Capture Layer"]
        CAM[Camera Hardware / Virtual Stream] -->|Thread-Safe Buffer| CM[CameraManager]
        CM -->|CameraFrame| FM[FrameManager]
    end

    subgraph Perception ["2. Neural Perception & Tracking Layer"]
        FM --> FD[YuNet Face Detector]
        FM --> HD[MediaPipe 21-Landmark Hand Detector]
        FD --> TT[TargetTracker - EMA & Kalman]
        HD --> GR[GestureRecognizer - Hysteresis Pinch]
        FM --> MA[MotionAnalyzer - Optical Velocity]
    end

    subgraph Spatial ["3. Spatial Math & Interaction Lab"]
        HD & GR --> GS[GeometrySolver - VirtualQuads]
        GS --> TH[TwoHandSpatialController - Translation / Scale / Rotation]
        TH --> SW[SpatialWorld - Multi-Object Scene Canvas]
        SW --> VM[VirtualMenuController - Radial HUD]
        SW --> SP[SpatialPanelController - In-Air Sliders]
    end

    subgraph Synthesis ["4. Visual Synthesis & Effect Engine"]
        FM & SW & MA --> EE[EffectEngine - 20 Experiments]
        EE --> FX_STD[Full-Frame Effects]
        EE --> FX_PRT[Homography Portal Effects]
        EE --> FX_EXP[Particle & Energy Fields]
        EE --> FX_LAB[Spatial Sandbox Portals]
    end

    subgraph Rendering ["5. Compositing & Desktop UI Layer"]
        FX_STD & FX_PRT & FX_EXP & FX_LAB --> RD[Renderer - Multi-Layer Compositor]
        RD --> HUD[Technical Debug HUD & Telemetry Overlay]
        HUD --> APP[PySide6 Desktop Application]
    end
```

### Subsystem Responsibilities

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                             DESKTOP UI LAYER                                │
│       MainWindow  •  CameraCanvas  •  ControlsPanel  •  StatusPanel  • HUD  │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ Signals & Parameter Slots
┌──────────────────────────────────────▼──────────────────────────────────────┐
│                            APPLICATION CONTROLLER                           │
│       Lifecycle Management  •  JSON Configuration  •  Bi-Directional Bridge │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ Drives (60 Hz Step Loop)
┌──────────────────────────────────────▼──────────────────────────────────────┐
│                               VISION PIPELINE                               │
│                                                                             │
│   1. Video Ingestion   ──▶ CameraManager (Threaded Non-Blocking Buffer)     │
│   2. Face Tracking     ──▶ FaceDetectorYN (Lightweight YuNet ONNX)          │
│   3. Hand Pose 3D      ──▶ MediaPipeHandDetector (21 Landmarks ONNX)        │
│   4. Motion & Vectors  ──▶ MotionAnalyzer (Velocity & Motion Intensity)     │
│   5. Spatial Geometry  ──▶ GeometrySolver (VirtualQuad Anchor Solvers)      │
│   6. Dual-Hand Sync    ──▶ TwoHandSpatialController (Scale, Rot, Pinch)     │
│   7. Spatial Lab World ──▶ SpatialWorld (Multi-Object Persistence & Hit)   │
│   8. Holographic HUD   ──▶ VirtualMenu & SpatialControls Controllers        │
│   9. Visual Synthesis  ──▶ EffectEngine (20 Registered Effect Plugins)      │
│  10. Layer Compositing ──▶ Renderer (Alpha Blending, Mesh Grid & Telemetry) │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Technology Stack

| Layer | Technology | Version | Purpose |
|---|---|---|---|
| **Core Runtime** | **Python** | `3.11+ / 3.14` | High-level orchestration, state management, and math |
| **Computer Vision** | **OpenCV** (`opencv-python`) | `4.8+` | Image processing, video capture, homography transforms, color grading |
| **Neural Inference** | **OpenCV DNN / ONNX** | `4.8+` | Real-time execution of YuNet face & MediaPipe handpose models |
| **Numerical Math** | **NumPy** | `1.24+` | Tensor arithmetic, geometry coordinates, matrix transforms, particle arrays |
| **Desktop GUI** | **PySide6 (Qt6)** | `6.5+` | Multi-panel desktop UI, hardware-rendered canvas, status telemetry |
| **Test Framework** | **pytest** | `7.4+` | Deterministic algorithmic, mathematical, integration & UI test suite |

### Key Architectural Patterns
* **Local-First & Zero Telemetry**: 100% self-contained inference without cloud roundtrips or privacy compromises.
* **Component-Based Effect Engine**: Strict `BaseEffect` and `EffectContext` contracts enabling hot-swappable visual experiments.
* **Double-Buffered State Isolation**: Decoupled `RuntimeState` preventing UI thread stalls during intensive computer vision steps.
* **Object-Pooled Particle Arrays**: Pre-allocated memory blocks eliminating Python runtime garbage collection pauses.

---

## 🎨 20-Effect Visual Catalog

Oculens features 20 distinct real-time visual experiments grouped across 4 core modalities:

| Modality | Effect Name | Description | Key Parameters |
|---|---|---|---|
| **Full-Frame Classic** | `Original` | Unaltered camera baseline for system latency benchmarking | — |
| | `Grayscale` | Monochromatic luminance conversion with adjustable blend factor | Intensity Blend |
| | `Edge` | Canny edge extraction with cybernetic neon luminance mode | Low/High Threshold, Neon Glow |
| | `Color Map` | 7 algorithmic pseudocolor gradients (*Inferno, Viridis, Ocean, Jet...*) | Colormap Index, Blend Factor |
| | `Region Effect` | Selective target-bounded pixelation, inversion, or color isolation | Mode, Pixel Size, Highlight |
| | `Signature Effect` | Dynamic perspective grid with motion-reactive glowing edge trails | Grid Density, Glow, Trails |
| | `Hand Portal` | Single-hand geometric perspective window with edge beveling | Portal Scale, Opacity |
| **Portal Effects** | `Original Portal` | Clean pass-through viewing window inside active video stream | Border Width, Alpha Opacity |
| | `Grayscale Portal` | Localized black-and-white visual portal window | Contrast, Invert Mode |
| | `Color Map Portal` | Localized thermal and false-color spatial portal window | Colormap Selector, Alpha Blend |
| | `Edge Portal` | Localized cybernetic wireframe matrix portal | Edge Threshold, Edge Glow |
| | `Signature Portal` | Holographic warped perspective grid operating inside fingertip quad | Grid Scale, Glow, Warp Factor |
| **Experimental Spatial** | `Portal Field` | Multi-portal energy grid with ambient spatial field distortions | Field Intensity, Influence Radius |
| | `Particle Portal` | Kinetic particles emitting from hand anchors and orbiting portals | Particle Count, Speed, Life |
| | `Motion Portal` | Velocity-stretched portal trailing behind dynamic hand gestures | Trail Length, Decay Rate |
| | `Gesture Field` | Ripple distortion waves propagating on fingertip pinch events | Ripple Frequency, Amplitude |
| | `Spatial Warp` | Radial displacement and perspective lens distortion inside quads | Distortion Px, Wave Phase |
| | `Vision Field` | Optical flow energy field dynamically coupling face & hand targets | Vector Density, Field Glow |
| **Spatial Lab** | `Dual Portal` | Twin linked spatial portals streaming warped feeds between hands | Link Distance, Portal Blend |
| | `Spatial Lab` | Full multi-object sandbox with menus, sliders, portals & quads | Sandbox Mode, Z-Order Mode |

---

## 📦 Getting Started

### Prerequisites
* **Python 3.11** or higher (fully verified on Python 3.14)
* A standard USB webcam or integrated camera

### 1. Installation

```bash
# 1. Clone repository
git clone https://github.com/yushy07/oculens.git
cd oculens

# 2. Install dependencies
pip install -r requirements.txt
```

### 2. Launching Oculens

```bash
# Launch standard application
python main.py

# Launch with Technical Debug HUD overlay enabled
python main.py --debug

# Launch with custom configuration file
python main.py --config config/default_config.json

# Launch with verbose logging
python main.py -v
```

---

## ⌨️ Controls & Keyboard Shortcuts

| Shortcut | Description |
|---|---|
| <kbd>Space</kbd> | Toggle Camera Stream Start / Stop |
| <kbd>D</kbd> | Toggle Technical Debug Overlay HUD |
| <kbd>R</kbd> | Reset Active Effect Parameters to Default |
| <kbd>1</kbd> | Switch to **Original** |
| <kbd>2</kbd> | Switch to **Grayscale** |
| <kbd>3</kbd> | Switch to **Edge Detection** |
| <kbd>4</kbd> | Switch to **Color Map** |
| <kbd>5</kbd> | Switch to **Region Effect** |
| <kbd>6</kbd> | Switch to **Signature Effect** |
| <kbd>7</kbd> | Switch to **Hand Portal** |
| <kbd>8</kbd> | Switch to **Particle Portal** |
| <kbd>9</kbd> | Switch to **Spatial Warp** |
| <kbd>0</kbd> | Switch to **Spatial Lab** |

---

## 📁 Repository Structure

```text
oculens/
├── app/
│   ├── camera/              # Video capture hardware management & frame ring buffers
│   ├── core/                # ApplicationController, AppConfig & VisionPipeline
│   ├── effects/             # 20 visual effects, particle pools & spatial warp engine
│   ├── interaction/         # 21 landmarks, gestures, quads, sliders & radial wheel
│   │   └── models/          # MediaPipe palm & handpose pre/post-processors
│   ├── rendering/           # Layer compositor, HUD overlays & QImage conversion
│   ├── spatial/             # SpatialWorld, SpatialPortal, hit testing & persistence
│   ├── ui/                  # PySide6 desktop interface, preview canvas & panels
│   └── vision/              # Face detector (YuNet), Kalman tracker & motion analyzer
├── assets/
│   ├── images/              # Designer screenshots & documentation illustrations
│   └── models/              # Neural weights (face_detection, palm_det, handpose)
├── config/
│   └── default_config.json  # Serialized application presets & parameters
├── tests/                   # 180 automated unit, integration & UI test suites
├── main.py                  # CLI and desktop entry point
├── pyproject.toml           # Packaging metadata & pytest configuration
├── requirements.txt         # Production dependency list
├── LICENSE                  # Apache 2.0 License
└── README.md                # Project documentation
```

---

## 🧪 Testing & Verification

Oculens includes a complete automated test suite verifying mathematical solvers, temporal smoothing, homography mappings, state machines, gesture transitions, effect engines, and offscreen UI controllers.

```bash
# Run the entire test suite (180 tests)
pytest

# Run tests with verbose breakdown
pytest -v

# Run targeted subsystem test suites
pytest tests/test_spatial_world_phase10.py
pytest tests/test_two_hand_spatial_phase8.py
pytest tests/test_gestures_phase2.py
pytest tests/test_portal_effect_engine_phase5.py
```

---

## 📄 License

This project is licensed under the **Apache License 2.0**. See the [LICENSE](LICENSE) file for complete details.

```
Copyright 2026 Ayush Kant

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0
```

---

<div align="center">
  <sub>Engineered with precision by <b>Ayush Kant</b> • 2026</sub>
</div>
