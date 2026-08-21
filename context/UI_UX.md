# Custom Computer Vision Prototype — UI/UX

## 1. UX Vision

The application should feel like a **desktop visual laboratory for real-time computer vision**.

The interface should make three things immediately clear:

1. **What the camera sees**
2. **What the vision system understands**
3. **What the current experiment is doing with that information**

The UI should support experimentation without becoming visually distracting.

This is a technical creative tool, not a social camera application.

---

# 2. Experience Goals

## Primary Goals

### G1 — Live First

The camera output should be the dominant element of the interface.

### G2 — Understandable

Users should be able to tell:

- What is detected
- What is being tracked
- Which experiment is active
- Whether the system is working correctly

### G3 — Interactive

Changing an experiment or parameter should produce an immediate visual response.

### G4 — Technical Without Being Cluttered

Debug information should be available without permanently covering the visual output.

### G5 — Experiment-Friendly

The user should be able to quickly switch between experiments and compare results.

### G6 — Stable

The UI should not freeze while computer-vision processing is running.

---

# 3. Information Hierarchy

The UI should prioritize information in this order:

```text
1. LIVE VISUAL OUTPUT
        ↓
2. ACTIVE EXPERIMENT
        ↓
3. EXPERIMENT CONTROLS
        ↓
4. VISION STATUS
        ↓
5. PERFORMANCE / DEBUG
        ↓
6. APPLICATION SETTINGS
```

The camera view should always receive the most visual space.

---

# 4. Main Workspace

The primary application screen should use a three-zone structure:

```text
┌──────────────────────────────────────────────────────────────┐
│  VISION LAB                              ● LIVE   60 FPS      │
├──────────────────────────────────────┬───────────────────────┤
│                                      │                       │
│                                      │   VISION STATUS       │
│                                      │                       │
│             LIVE VIEW                │   Target      ●       │
│                                      │   Tracking    ●       │
│                                      │   Confidence  94%     │
│                                      │                       │
│                                      │   GEOMETRY            │
│                                      │   Position            │
│                                      │   Scale               │
│                                      │   Rotation            │
│                                      │                       │
│                                      │   PERFORMANCE         │
│                                      │   FPS                 │
│                                      │   Frame time          │
│                                      │                       │
├──────────────────────────────────────┴───────────────────────┤
│  EXPERIMENTS   Original   Edge   Warp   Motion   Experimental │
└──────────────────────────────────────────────────────────────┘
```

This is a conceptual layout, not a final pixel-perfect design.

---

# 5. Application Shell

The application shell should contain:

### Top Bar

- Application name
- Current experiment
- Camera status
- FPS
- Settings access

Example:

```text
VISION LAB                     Motion Warp        ● Camera   60 FPS
```

### Main Content

Large live visual canvas.

### Secondary Panel

Vision information and experiment-specific controls.

### Bottom Area

Experiment selection and quick controls.

---

# 6. Live Camera Canvas

The camera canvas is the most important UI element.

## Requirements

- Large
- High visual priority
- Stable aspect ratio
- Minimal unnecessary chrome
- Smooth updates
- Optional overlays

## Overlay Modes

### Clean Mode

Only processed visual output.

```text
┌──────────────────────────────┐
│                              │
│        LIVE OUTPUT           │
│                              │
└──────────────────────────────┘
```

### Debug Mode

Visual CV information is shown.

```text
┌──────────────────────────────┐
│ FPS 59                       │
│                              │
│       ┌─────────────┐        │
│       │   TARGET    │        │
│       │      •      │        │
│       └─────────────┘        │
│             → motion         │
└──────────────────────────────┘
```

Debug overlays should be toggleable.

---

# 7. Vision Status Panel

The status panel answers:

> **Is the computer vision system working?**

Example:

```text
VISION

Target
● Detected

Tracking
● Stable

Confidence
94%

Position
x: 0.52
y: 0.43

Motion
→ Moving

Rotation
+7°
```

The panel should avoid exposing technical information unless it helps the user understand the current experiment.

---

# 8. Status Indicators

Use clear visual states.

### Active

```text
● LIVE
```

### Processing

```text
● PROCESSING
```

### No Target

```text
○ TARGET NOT FOUND
```

### Warning

```text
△ TRACKING UNCERTAIN
```

### Error

```text
× CAMERA ERROR
```

Color should not be the only way status is communicated. Use icons/text as well.

---

# 9. Experiment Selector

The experiment selector should make experimentation fast.

Possible layout:

```text
EXPERIMENTS

[ Original ]
[ Edge ]
[ Region Color ]
[ Perspective Warp ]
[ Motion Trail ]
[ Motion Warp ]
[ Experimental ]
```

Each experiment can optionally display:

- Name
- Short description
- Required vision capabilities
- Active/inactive state

The selector should not require navigating through multiple pages for basic experiments.

---

# 10. Experiment Control Panel

When an experiment has parameters, the panel should update dynamically.

Example:

```text
MOTION WARP

Strength
───────●──────  0.65

Falloff
────●────────  0.40

Direction
[ Follow Motion ]

[ Reset Parameters ]
```

Controls should use appropriate widgets:

- Sliders for continuous values
- Toggles for on/off
- Dropdowns for modes
- Buttons for actions
- Numeric fields when exact values matter

---

# 11. Debug Panel

Debugging information should be available but optional.

Possible categories:

### Vision

```text
Detector      Active
Tracker       Active
Confidence    0.94
Targets       1
```

### Geometry

```text
Center        (642, 381)
Size          220 × 280
Rotation      7°
```

### Performance

```text
FPS            59.7
Frame          16.7 ms
Detection       3.1 ms
Tracking        1.2 ms
Effect          4.8 ms
Rendering       2.0 ms
```

The debug panel can eventually become collapsible.

---

# 12. Performance Indicator

Real-time performance should be visible without dominating the interface.

Minimal display:

```text
● LIVE   60 FPS
```

Expanded display:

```text
PERFORMANCE

FPS            59.7
Frame Time     16.7 ms
Vision          4.3 ms
Effect          4.8 ms
Render          2.0 ms
```

A performance warning should appear if the system consistently falls below the target performance threshold.

---

# 13. Camera Controls

Camera controls should be simple.

Possible settings:

```text
CAMERA

Device
[ Integrated Camera ▼ ]

Resolution
[ 1280 × 720 ▼ ]

Processing Resolution
[ 960 × 540 ▼ ]

[ Start Camera ]
[ Stop Camera ]
```

Advanced settings should be hidden until needed.

---

# 14. Settings

Settings should be separated from the main experiment workspace.

Possible sections:

```text
SETTINGS

Camera
Vision
Rendering
Performance
Debug
Application
```

The settings screen should not expose implementation-specific details unless they are useful to the user.

---

# 15. Visual Design Language

The application should have a **technical, modern, experimental** visual identity.

### Desired characteristics

- Clean
- Dark-focused
- High contrast
- Minimal
- Precise
- Slightly futuristic
- Tool-like rather than entertainment-oriented

The UI should feel closer to a creative developer tool than a generic webcam application.

---

# 16. Color System

A dark interface is recommended because the camera canvas and visual experiments should remain the visual focus.

Suggested semantic roles:

```text
Background       → Very dark neutral
Surface          → Slightly lighter neutral
Primary text     → High-contrast light
Secondary text   → Muted neutral
Active state     → Accent
Success          → Positive status
Warning          → Warning status
Error            → Error status
```

The exact palette should be established during the visual design phase rather than hardcoded in this document.

---

# 17. Typography

Typography should prioritize readability.

### Recommended hierarchy

```text
Application Title
      ↓
Section Heading
      ↓
Control Label
      ↓
Status / Value
      ↓
Secondary Metadata
```

Use a small number of font sizes and weights.

Avoid decorative typography.

Numerical values such as FPS, confidence, coordinates, and processing time should use a visually clear style suitable for technical information.

---

# 18. Component System

The UI should eventually establish reusable components.

Examples:

```text
VisionStatusCard
ExperimentCard
ParameterSlider
StatusIndicator
PerformancePanel
DebugOverlay
CameraSelector
SectionHeader
MetricRow
Toggle
ActionButton
```

The purpose is consistency, not building a massive design system.

---

# 19. Interaction Model

The basic interaction should be:

```text
Launch
 ↓
Camera starts
 ↓
Choose experiment
 ↓
Observe result
 ↓
Adjust parameters
 ↓
Move in front of camera
 ↓
System responds
```

Interactions should have immediate feedback.

For example:

```text
Slider movement
      ↓
Parameter update
      ↓
Next processed frame
      ↓
Visual result changes
```

---

# 20. Keyboard Shortcuts

Keyboard shortcuts can make experimentation faster.

Potential shortcuts:

```text
Space       Start / Stop
1–9         Select experiment
D           Toggle debug
F           Toggle performance
R           Reset experiment
Esc         Close active panel
```

Exact shortcuts can be finalized during implementation.

---

# 21. Resize Behavior

The application should support window resizing.

Priority:

1. Preserve camera aspect ratio.
2. Keep live output large.
3. Prevent controls from becoming unusably small.
4. Collapse secondary information when space becomes limited.

Conceptually:

```text
Large Window
┌─────────────────────────────────────────┐
│             Large Live View             │
│                         │ Status Panel  │
└─────────────────────────────────────────┘
```

Smaller Window:

```text
┌────────────────────────────┐
│       Live View            │
├────────────────────────────┤
│ Experiment Controls        │
├────────────────────────────┤
│ Status / Debug             │
└────────────────────────────┘
```

---

# 22. Application States

The UI should explicitly support major states.

## 22.1 Startup

```text
VISION LAB

Initializing camera...
```

## 22.2 Ready

```text
Camera Ready
Choose an experiment
```

## 22.3 Running

```text
● LIVE
Target detected
```

## 22.4 No Target

```text
Camera active
No target detected
```

The application should still show the live feed.

## 22.5 Tracking Uncertain

```text
△ Tracking uncertain
Searching...
```

## 22.6 Camera Error

```text
× Camera unavailable

Check camera permissions or device selection.

[ Retry ]
[ Camera Settings ]
```

---

# 23. Onboarding

The application should require minimal onboarding.

First launch can show a short sequence:

```text
VISION LAB
Explore real-time computer vision.

1. Start your camera
2. Choose an experiment
3. Move in front of the camera
4. Watch the system respond

[ Start ]
```

Do not introduce a long tutorial.

The best onboarding is seeing the system work quickly.

---

# 24. Experiment Discovery

Experiments should be grouped by complexity.

```text
BASIC

Original
Grayscale
Edges
Color Map

GEOMETRY

Region Warp
Perspective
Rotation

MOTION

Motion Trail
Motion Warp
Direction Effects

ADVANCED

Landmarks
Segmentation
Optical Flow

EXPERIMENTAL

Particles
Distortion
Unknown
```

This makes the growing project easier to navigate.

---

# 25. Advanced Future UI

As the computer-vision capabilities expand, the UI can expose deeper information.

Potential future screens:

### Vision Inspector

```text
FRAME
Resolution
Timestamp
Color Space

TARGETS
Target 01
Target 02

LANDMARKS
33 points

MOTION
Vector field
```

### Experiment Builder

A future tool could allow:

```text
Vision Input
      ↓
Parameter Mapping
      ↓
Visual Effect
```

For example:

```text
Motion Speed
     ↓
Effect Strength
```

This is a long-term experiment, not an MVP requirement.

---

# 26. Accessibility

The UI should remain usable despite being a visual application.

Requirements:

- Text labels for important controls
- Keyboard-accessible controls
- Sufficient text contrast
- Status conveyed through text/icon as well as color
- Reasonable control sizes
- Clear focus states
- Avoid relying solely on animation
- Avoid rapidly flashing UI elements

The live visual output itself may be dynamic, but the interface surrounding it should remain predictable.

---

# 27. Error UX Principles

Errors should explain:

1. What happened
2. Whether the application can continue
3. What the user can do

Bad:

```text
Error: -107374...
```

Better:

```text
Camera unavailable

The selected camera could not be opened.

[ Retry ]
[ Choose Another Camera ]
```

Technical details can be available through the debug panel.

---

# 28. Debug vs Presentation Mode

The application should eventually support two visual modes.

## Clean Mode

Designed for observing the experiment.

```text
┌──────────────────────────────┐
│                              │
│        VISUAL OUTPUT         │
│                              │
└──────────────────────────────┘
```

## Developer Mode

Designed for understanding the system.

```text
┌──────────────────────────────┐
│ FPS 59.8                     │
│                              │
│   ┌──────────────┐           │
│   │ TARGET       │ → 0.42    │
│   └──────────────┘           │
│                              │
│ Detection   3.2ms            │
│ Tracking    1.1ms            │
│ Effect      4.7ms            │
└──────────────────────────────┘
```

This separation is important because debugging information can otherwise overwhelm the visual experiment.

---

# 29. UX Performance Principles

The UI should never become the reason the computer-vision pipeline feels slow.

### Principles

- Do not block the UI thread with expensive processing.
- Prefer displaying the newest available result.
- Avoid unnecessary frame copies.
- Keep UI updates lightweight.
- Update metrics at a sensible frequency.
- Separate heavy vision processing from UI interaction when necessary.

---

# 30. MVP UI

The first usable interface only needs:

```text
┌─────────────────────────────────────────────┐
│ VISION LAB                         60 FPS   │
├─────────────────────────────────────────────┤
│                                             │
│                                             │
│               LIVE CAMERA                   │
│                                             │
│                                             │
├─────────────────────────────────────────────┤
│ Experiment: [ Original ▼ ]                  │
│                                             │
│ [ Debug ] [ Reset ] [ Settings ]            │
└─────────────────────────────────────────────┘
```

The first goal is to get the computer-vision loop working.

A sophisticated UI should come after the underlying system proves itself.

---

# 31. Future UI Evolution

The interface should evolve in stages:

```text
MVP
 │
 ├── Live View
 ├── Experiment Selector
 └── Basic Controls
      │
      ▼
Phase 2
 │
 ├── Vision Status
 ├── Debug Overlay
 └── Performance Metrics
      │
      ▼
Phase 3
 │
 ├── Proper Desktop Shell
 ├── Settings
 └── Reusable Components
      │
      ▼
Phase 4
 │
 ├── Experiment Library
 ├── Vision Inspector
 └── Advanced Controls
      │
      ▼
Phase 5
 │
 └── Experimental Visual Tooling
```

---

# 32. UI/UX Principles

### 1. The Visual Experiment Is the Hero

The interface exists to support the visual system.

### 2. Don't Hide Important State

The user should know whether detection and tracking are working.

### 3. Debug Information Is Optional

Keep the clean experience uncluttered.

### 4. Immediate Feedback

Controls should visibly affect the next available result.

### 5. Progressive Complexity

Basic users should see a simple interface. Advanced information should be available when needed.

### 6. Consistency

Repeated controls and states should behave the same way throughout the application.

### 7. Performance Is Part of UX

A beautiful interface that makes the vision pipeline lag is a bad interface.

---

# 33. Final UX Principle

> **The UI should make the computer-vision system feel understandable, controllable, and alive—without becoming more important than the experiment itself.**
