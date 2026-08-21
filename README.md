# Oculens 👁️✨

<div align="center">

[![Python 3.11+](https://img.shields.io/badge/python-3.11%20%7C%203.14-blue.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.8%2B-5C3EE8.svg?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![PySide6](https://img.shields.io/badge/PySide6-Qt6-41CD52.svg?style=for-the-badge&logo=qt&logoColor=white)](https://www.qt.io/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-ONNX-00C4B4.svg?style=for-the-badge&logo=google&logoColor=white)](https://developers.google.com/mediapipe)
[![Tests](https://img.shields.io/badge/tests-180%20passed-brightgreen.svg?style=for-the-badge&logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![License](https://img.shields.io/badge/License-Apache%202.0-orange.svg?style=for-the-badge)](LICENSE)

<br />

**Local-First Real-Time Computer Vision Desktop Application & Visual Laboratory**

*See → Understand → Transform → Respond*

[Key Features](#-key-features) • [Architecture](#-architecture--pipeline) • [Effect Catalog](#-20-effect-visual-catalog) • [Getting Started](#-getting-started) • [Shortcuts](#-controls--keyboard-shortcuts) • [Tests](#-testing--verification)

</div>

---

## 🌟 Overview

**Oculens** is a high-performance, local-first computer-vision desktop laboratory and spatial interaction environment. It transforms a standard webcam feed into an intelligent, interactive reality engine by estimating 21-landmark hand poses, tracking movement dynamics, synthesizing virtual spatial portals, and rendering hardware-accelerated visual transformations in real time.

Built 100% offline with zero cloud dependencies, Oculens bridges raw computer vision algorithms with an intuitive PySide6 desktop laboratory.

```
                    ┌────────────────────────────┐
                    │    Live Video Hardware     │
                    └─────────────┬──────────────┘
                                  ▼
                    ┌────────────────────────────┐
                    │ Face & 21-Landmark Vision  │
                    └─────────────┬──────────────┘
                                  ▼
                    ┌────────────────────────────┐
                    │ Temporal Tracking & Motion │
                    └─────────────┬──────────────┘
                                  ▼
                    ┌────────────────────────────┐
                    │  Virtual Quads & Portals   │
                    └─────────────┬──────────────┘
                                  ▼
                    ┌────────────────────────────┐
                    │ In-Camera Gesture Controls │
                    └─────────────┬──────────────┘
                                  ▼
                    ┌────────────────────────────┐
                    │ 20-Effect Synthesis Engine │
                    └─────────────┬──────────────┘
                                  ▼
                    ┌────────────────────────────┐
                    │ Multi-Layer Spatial Canvas │
                    └────────────────────────────┘
```

---

## 🚀 Key Features

### 🖐️ Dual-Hand Spatial Tracking (Phases 1–3, 8)
- **21-Landmark 3D Pose Estimation**: Fast ONNX palm detector and handpose estimator with landmark smoothing.
- **Dynamic Pinch & Gesture Engine**: Multi-stage hysteresis-gated pinch detection (`RELEASED`, `POSSIBLE`, `PINCHING`).
- **Virtual Geometry Solver**: Converts fingertip anchors into smooth `VirtualQuad` coordinate systems with angle unwrapping and perspective matrices.
- **Two-Hand Transformations**: Real-time translation, pinch-to-scale ($[0.3\times, 3.5\times]$), and rotation with hand-crossing stabilization.

### 🪟 Hand-Driven Spatial Portals (Phases 4–5, 10)
- **Dynamic Perspective Warping**: Homography mapping that renders custom visual realities directly inside fingertip-bounded quads.
- **Multi-Portal Coexistence**: Spawn, drag, resize, rotate, and freeze multiple concurrent spatial portals in a persistent 3D-layered world.
- **Velocity Physics & Lifecycle**: Inertial motion, smooth entrance ramp-ups, and natural decay when hands exit the camera frame.

### 🎮 In-Camera Gesture Interface (Phases 6–7)
- **Radial Wheel Menu**: Floating circular menu attached to hand anchors for hands-free effect switching with dwell/pinch selection.
- **Spatial Sliders**: In-camera holographic sliders that allow physical pinching and dragging to adjust live parameters with bi-directional UI synchronization.

### ⚡ Vision-Driven Effects & Particle Dynamics (Phase 9)
- **Particle System**: Recycled object-pool particle engine with emitter modes, life decay, and speed-driven turbulence.
- **Motion-Reactive Energy Fields**: Radial distortion ripples, speed trails, and velocity-coupled luminescence.
- **Adaptive Performance Quality**: Dynamically scales particle density and sampling resolutions to maintain 60 FPS.

---

## 🎨 20-Effect Visual Catalog

Oculens includes 20 specialized visual experiments across 4 distinct categories:

| Category | Effect Name | Description | Key Parameters |
|---|---|---|---|
| **Full-Frame Classic** | `Original` | Unmodified camera baseline for performance benchmarking | — |
| | `Grayscale` | Monochromatic luminance with blend factor | Intensity |
| | `Edge` | Canny edge detector with neon overlay mode | Low/High Thresholds, Neon Mode |
| | `Color Map` | Pseudocolor gradients (Inferno, Viridis, Ocean, Jet, etc.) | Colormap Index, Blend |
| | `Region Effect` | Target-selective pixelation, inversion, or color pop | Effect Mode, Pixel Size |
| | `Signature Effect` | Dynamic perspective grid with motion edge glow | Grid Density, Glow, Trails |
| | `Hand Portal` | Single-hand perspective portal with edge bevel | Portal Scale, Opacity |
| **Portal Effects** | `Original Portal` | Clean pass-through portal window inside video feed | Border Width, Opacity |
| | `Grayscale Portal` | Localized black-and-white portal window | Contrast, Invert |
| | `Color Map Portal` | Localized thermal / false-color portal window | Colormap, Blend |
| | `Edge Portal` | Localized cybernetic wireframe portal window | Edge Threshold, Glow |
| | `Signature Portal` | Holographic grid with motion trails inside portal | Grid Density, Glow, Speed Warp |
| **Experimental Spatial** | `Portal Field` | Multi-portal energy grid with ambient spatial field | Field Intensity, Radius |
| | `Particle Portal` | Kinetic particles orbiting and emitting from portal corners | Particle Count, Speed, Life |
| | `Motion Portal` | Velocity-stretched portal trailing behind hand gestures | Trail Length, Decay Rate |
| | `Gesture Field` | Ripple distortion waves propagating on pinch events | Ripple Frequency, Amplitude |
| | `Spatial Warp` | Radial displacement and perspective lens distortion | Distortion Px, Wave Phase |
| | `Vision Field` | Optical flow energy field coupling face and hand targets | Vector Density, Glow |
| **Spatial Lab** | `Dual Portal` | Twin linked spatial portals with cross-portal streaming | Link Distance, Portal Blend |
| | `Spatial Lab` | Full multi-object sandbox with menus, sliders, & quads | Sandbox Mode, Z-Order Mode |

---

## 🏛️ Architecture & Pipeline

Oculens follows a strict decoupled, pipeline-driven architecture:

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│                             DESKTOP UI LAYER                                │
│        MainWindow • CameraCanvas • ControlsPanel • StatusPanel • DebugHUD   │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ Signals / Slots
┌──────────────────────────────────────▼──────────────────────────────────────┐
│                            APPLICATION CONTROLLER                           │
│        Lifecycle Management • Config Storage • Dynamic Parameter Bridge     │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ Orchestrates
┌──────────────────────────────────────▼──────────────────────────────────────┐
│                               VISION PIPELINE                               │
│                                                                             │
│   1. Capture Stage     ──▶ CameraManager (60 FPS Non-Blocking Buffer)       │
│   2. Face Vision       ──▶ FaceDetectorYN (YuNet ONNX Face Tracker)         │
│   3. Hand Vision       ──▶ MediaPipeHandDetector (21-Landmark ONNX)         │
│   4. Gesture & Motion  ──▶ GestureRecognizer + MotionAnalyzer               │
│   5. Spatial Geometry  ──▶ GeometrySolver + TwoHandSpatialController        │
│   6. Spatial World     ──▶ SpatialWorld (Multi-Object & Portal Session)     │
│   7. In-Camera UI      ──▶ VirtualMenuController + SpatialPanelController  │
│   8. Effect Synthesis  ──▶ EffectEngine (20 Registered Experiments)         │
│   9. Compositing       ──▶ Renderer (Layer Compositor & Debug HUD Overlay)  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Technology Stack

- **Language**: Python 3.11+ / Python 3.14
- **Computer Vision**: OpenCV (`opencv-python >= 4.8.0`)
- **Numerical Computing**: NumPy (`numpy >= 1.24.0`)
- **Desktop GUI**: PySide6 / Qt6 (`PySide6 >= 6.5.0`)
- **Testing**: pytest (`pytest >= 7.4.0`)

---

## 📦 Getting Started

### Prerequisites
- Python 3.11 or higher
- A standard USB or integrated webcam

### 1. Installation

```bash
# Clone the repository
git clone https://github.com/ayushkant/oculens.git
cd oculens

# Install dependencies
pip install -r requirements.txt
```

### 2. Launching Oculens

```bash
# Run the desktop application
python main.py

# Launch with Debug HUD overlay active
python main.py --debug

# Launch with custom configuration
python main.py --config config/default_config.json

# Verbose logging
python main.py -v
```

---

## ⌨️ Controls & Keyboard Shortcuts

| Key | Action |
|---|---|
| <kbd>Space</kbd> | Toggle Camera Play / Pause |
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
│   ├── camera/              # Video capture, device discovery & frame buffers
│   ├── core/                # ApplicationController, AppConfig & VisionPipeline
│   ├── effects/             # 20 visual effects, particle pool & spatial warp
│   ├── interaction/         # 21 landmarks, gestures, quads, sliders & wheel menu
│   │   └── models/          # MediaPipe palm & handpose pre/post-processors
│   ├── rendering/           # Layer compositor, HUD overlays & QImage conversion
│   ├── spatial/             # SpatialWorld, SpatialPortal, hit testing & persistence
│   ├── ui/                  # PySide6 desktop interface, preview canvas & panels
│   └── vision/              # Face detector (YuNet), Kalman tracker & motion analyzer
├── assets/
│   └── models/              # ONNX neural network weights (face, palm, handpose)
├── config/
│   └── default_config.json  # Serialized application defaults
├── context/                 # System documentation & phase blueprints
├── tests/                   # 180 comprehensive unit, integration & UI tests
├── main.py                  # CLI and desktop entry point
├── pyproject.toml           # Python packaging configuration
├── requirements.txt         # Pinned runtime dependencies
├── LICENSE                  # Apache 2.0 License
└── README.md                # Project documentation
```

---

## 🧪 Testing & Verification

Oculens includes a complete automated test suite covering algorithms, geometry math, state machines, gesture transitions, effect engines, and offscreen UI controllers.

```bash
# Run the complete test suite (180 tests)
pytest

# Run tests with verbose output
pytest -v

# Run a specific subsystem test
pytest tests/test_spatial_world_phase10.py
pytest tests/test_two_hand_spatial_phase8.py
pytest tests/test_gestures_phase2.py
```

---

## 📄 License

This project is licensed under the **Apache License 2.0**. See the [LICENSE](LICENSE) file for details.

```
Copyright 2026 Ayush Kant

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0
```

---

<div align="center">
  <b>Oculens</b> — Crafted with passion by <b>Ayush Kant</b> (2026)
</div>
