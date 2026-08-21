# Custom Computer Vision Prototype — Performance

## 1. Performance Goal

The application is a **real-time computer-vision system**, so performance is part of the product experience.

The primary objective is not to maximize a benchmark number.

The objective is:

> **Keep the camera response smooth, responsive, and visually stable while doing meaningful computer-vision processing.**

The system should prioritize:

1. Low latency
2. Stable frame delivery
3. Reliable tracking
4. Consistent visual output
5. Efficient resource usage

---

# 2. Performance Model

Every frame passes through several stages:

```text
Camera
  ↓
Capture
  ↓
Preprocessing
  ↓
Detection
  ↓
Tracking
  ↓
Geometry / Motion
  ↓
Effect Processing
  ↓
Compositing
  ↓
Rendering
  ↓
Display
```

The total frame time is approximately:

```text
T_total =
T_capture
+ T_preprocess
+ T_detection
+ T_tracking
+ T_geometry
+ T_effect
+ T_composite
+ T_render
```

The slowest stages determine the practical performance of the application.

---

# 3. Performance Targets

The initial targets should be realistic for a student-built local prototype.

## MVP

| Metric | Target |
|---|---:|
| Preview FPS | ~30 FPS minimum |
| Preferred FPS | 45–60 FPS |
| Interactive latency | As low as practical |
| Frame drops | Minimal |
| Tracking | Visually stable |
| Camera feed | No persistent backlog |

The exact target depends on the computer, camera, detection method, and experiment.

A stable 30 FPS experience is preferable to an unstable 60 FPS pipeline.

---

# 4. Latency vs FPS

FPS and latency are related but not identical.

For example:

```text
60 FPS
≈ 16.7 ms/frame
```

```text
30 FPS
≈ 33.3 ms/frame
```

But a system can still feel delayed if frames are waiting in a queue.

Therefore:

> **Fresh frames are more important than processing every old frame.**

The architecture should prefer dropping stale work rather than building an increasingly delayed queue.

---

# 5. Frame Queue Strategy

Avoid:

```text
Camera
 ↓
Frame Queue
 ↓
Frame 1
Frame 2
Frame 3
Frame 4
Frame 5
 ↓
Processor
```

if the processor is slower than the camera.

Prefer:

```text
Camera
 ↓
Latest Frame
 ↓
Processor
 ↓
Latest Result
```

The goal is to process the newest useful frame.

This is especially important for interactive computer vision.

---

# 6. Resolution Strategy

Higher resolution increases processing cost.

A useful approach is to separate:

### Capture Resolution

Resolution provided by the camera.

### Processing Resolution

Resolution used for computer vision.

### Display Resolution

Resolution used by the UI.

For example:

```text
Camera
1280 × 720
     ↓
Processing
960 × 540
     ↓
Effect
960 × 540
     ↓
Display
1280 × 720
```

The processing resolution can be reduced when necessary without reducing the final UI size.

---

# 7. Detection Frequency

Detection does not necessarily need to run every frame.

Example:

```text
Frame 1 → Detect
Frame 2 → Track
Frame 3 → Track
Frame 4 → Track
Frame 5 → Detect
```

This can significantly reduce computational cost.

The detection interval should depend on:

- Target movement
- Detector speed
- Tracking reliability
- Desired responsiveness

---

# 8. Adaptive Detection

A future optimization can make detection frequency dynamic.

```text
Stable Target
     ↓
Less Frequent Detection

Fast / Uncertain Movement
     ↓
More Frequent Detection
```

Example concept:

```text
High confidence + low movement
→ reduce detection frequency

Low confidence + high movement
→ increase detection frequency
```

This should be introduced only after basic profiling.

---

# 9. Tracking Performance

Tracking should normally be cheaper than full detection.

The pipeline can therefore use:

```text
Detection
   ↓
Tracking
   ↓
Tracking
   ↓
Tracking
   ↓
Detection
```

The tracker should also provide confidence/state information so the system knows when a fresh detection is required.

---

# 10. Region-Based Processing

Whenever possible, expensive effects should operate only on the relevant region.

Instead of:

```text
Full Frame
 ↓
Expensive Effect
 ↓
Output
```

prefer:

```text
Full Frame
 ↓
Target Region
 ↓
Expensive Effect
 ↓
Composite
 ↓
Output
```

This can significantly reduce processing cost.

---

# 11. Avoid Unnecessary Frame Copies

Image-processing pipelines can become slow if the same frame is copied repeatedly.

Prefer:

```text
Capture
 ↓
Process
 ↓
Composite
 ↓
Render
```

rather than creating unnecessary intermediate full-frame images.

However, memory safety and API requirements should take priority over premature optimization.

---

# 12. NumPy Efficiency

NumPy operations should generally be preferred over slow Python-level pixel loops.

Avoid conceptually:

```text
for every pixel:
    calculate something
```

when a vectorized array operation can perform the same work.

The exact optimization should be measured rather than assumed.

---

# 13. Effect Performance

Every effect should have a performance cost.

Conceptually:

```text
Effect
├── Processing time
├── Memory use
└── Required vision capabilities
```

Simple effects:

```text
Grayscale
Edge detection
Color mapping
```

should remain inexpensive.

More expensive experiments:

```text
Segmentation
Optical flow
Depth
Complex particles
GPU shaders
```

should be treated as advanced workloads.

---

# 14. Performance Budget

A frame budget can be used as a mental model.

For approximately 60 FPS:

```text
Total frame budget
≈ 16.7 ms
```

For approximately 30 FPS:

```text
Total frame budget
≈ 33.3 ms
```

Example 60 FPS budget:

```text
Capture       1.0 ms
Vision        5.0 ms
Effect        5.0 ms
Rendering     3.0 ms
Other         2.7 ms
--------------------
Total        16.7 ms
```

These numbers are examples, not fixed requirements.

Actual timings should come from profiling.

---

# 15. Performance Instrumentation

The application should measure the major pipeline stages.

Example:

```text
PERFORMANCE

FPS             58.7
Frame Time      17.0 ms

Capture          0.8 ms
Detection        3.4 ms
Tracking         1.0 ms
Geometry         0.2 ms
Effect           5.1 ms
Composite        1.8 ms
Render           2.7 ms
```

This makes optimization evidence-based.

---

# 16. Performance Overlay

A compact overlay should be available in developer mode.

```text
● 59 FPS
Frame 16.9 ms
Vision 4.5 ms
Effect 5.0 ms
Render 2.4 ms
```

It should be hidden in clean/presentation mode.

---

# 17. CPU Usage

CPU usage should be monitored when investigating performance problems.

Potential causes of high CPU usage:

- Detection every frame
- High processing resolution
- Expensive image operations
- Excessive frame copies
- Python-level loops
- Multiple simultaneous effects

Optimization order should generally be:

```text
Measure
 ↓
Find bottleneck
 ↓
Reduce unnecessary work
 ↓
Optimize algorithm
 ↓
Reduce processing resolution if acceptable
 ↓
Use acceleration if justified
```

---

# 18. GPU Strategy

GPU acceleration is a later optimization.

Possible workloads:

- Neural-network inference
- Large image operations
- Particle systems
- Shader effects
- Advanced rendering

The project should not assume that GPU acceleration automatically improves every workload.

GPU transfers themselves have a cost.

---

# 19. GPU Decision Rule

Only introduce GPU processing when:

```text
CPU version
    ↓
Profiling
    ↓
Confirmed bottleneck
    ↓
GPU provides meaningful benefit
```

Possible future technologies:

- CUDA
- OpenGL
- GPU shaders
- Framework-specific acceleration

The exact choice should depend on the workload.

---

# 20. Concurrency

The MVP should preferably remain simple.

Initial model:

```text
Capture
 ↓
Vision
 ↓
Effect
 ↓
Render
```

If performance later requires concurrency:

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

The application should avoid creating many threads without a measurable reason.

---

# 21. UI Performance

The UI must not block the vision pipeline.

Avoid performing heavy work directly inside UI event handlers.

Bad:

```text
Button Click
 ↓
Run Heavy Detection
 ↓
UI freezes
```

Better:

```text
Button Click
 ↓
Update Configuration
 ↓
Pipeline Uses New Configuration
```

The user should always be able to interact with the application.

---

# 22. Rendering Performance

Rendering should:

- Avoid unnecessary resizing
- Avoid repeated conversions
- Reuse display resources where practical
- Keep debug overlays lightweight
- Render only the required information

Debug mode should not significantly reduce FPS.

---

# 23. Memory Management

Real-time video can consume substantial memory.

Avoid unlimited storage of:

- Full-resolution frames
- Previous frames
- Tracking history
- Intermediate images

Temporal effects should use bounded buffers.

Example:

```text
Frame History
[ t-4 ]
[ t-3 ]
[ t-2 ]
[ t-1 ]
[ t   ]
```

not an unlimited history.

---

# 24. Temporal Effect Optimization

Temporal effects should store only the information they need.

For example, an effect may require:

```text
Previous frame
```

rather than:

```text
Previous 500 frames
```

If longer histories are required, memory usage should be explicitly considered.

---

# 25. Adaptive Quality

Advanced experiments may support quality levels.

```text
QUALITY

Low
Medium
High
```

The system can potentially reduce:

- Processing resolution
- Detection frequency
- Effect complexity
- Particle count
- Temporal history

when performance drops.

This should be introduced only where it produces a clear UX benefit.

---

# 26. Performance Degradation Strategy

When the system becomes overloaded:

```text
Performance drops
      ↓
Reduce unnecessary processing
      ↓
Reduce detection frequency
      ↓
Reduce processing resolution
      ↓
Reduce effect quality
      ↓
Maintain responsive preview
```

The goal is graceful degradation rather than freezing.

---

# 27. Stale Data Handling

Vision data can become stale if processing falls behind.

Each scene state should conceptually have timing information.

```text
Scene State
├── Timestamp
├── Frame ID
└── Age
```

If data is too old:

```text
Old Scene State
      ↓
Reduce confidence
      ↓
Re-detect / reset
```

This prevents old tracking information from controlling new frames indefinitely.

---

# 28. Camera and Processing Synchronization

The camera, vision system, and renderer do not need to operate at identical rates.

For example:

```text
Camera       → 60 FPS
Detection    → 15 FPS
Tracking     → 60 FPS
Effects      → 60 FPS
UI metrics   → 5–10 FPS
```

This can be more efficient than forcing every component to run at the same frequency.

---

# 29. Performance Testing

Performance should be tested using repeatable scenarios.

### Scenario A — Idle

No target movement.

### Scenario B — Normal Movement

Typical interaction.

### Scenario C — Fast Movement

Rapid target movement.

### Scenario D — Complex Effect

Use an expensive visual experiment.

### Scenario E — Multiple Targets

When supported.

### Scenario F — Long Session

Run continuously to detect:

- Memory growth
- FPS degradation
- Resource leaks
- Accumulating frame queues

---

# 30. Performance Acceptance Criteria

A feature should be considered performance-ready when:

- It maintains an acceptable interactive frame rate.
- It does not create persistent frame backlog.
- Memory usage remains stable.
- The UI remains responsive.
- Tracking remains visually stable.
- Performance degradation is predictable.
- Expensive processing is measurable.

The exact FPS threshold may vary by experiment.

---

# 31. Profiling Workflow

The standard optimization workflow should be:

```text
1. Observe a performance problem
        ↓
2. Measure the pipeline
        ↓
3. Identify the bottleneck
        ↓
4. Form a hypothesis
        ↓
5. Change one thing
        ↓
6. Measure again
        ↓
7. Keep or revert
```

Do not optimize based purely on intuition.

---

# 32. Common Performance Problems

## Problem: Low FPS

Possible causes:

- Too much processing per frame
- High resolution
- Slow detector
- Expensive effect
- Excessive copies

## Problem: High Latency

Possible causes:

- Frame queue backlog
- Slow asynchronous pipeline
- Processing stale frames

## Problem: Jitter

Possible causes:

- Unstable detection
- No smoothing
- Inconsistent frame timing

## Problem: Memory Growth

Possible causes:

- Unbounded frame history
- Cached images
- Resource leaks
- Persistent debug data

## Problem: UI Freezing

Possible causes:

- Heavy processing on UI thread
- Synchronous model inference
- Expensive image conversion in UI code

---

# 33. Optimization Priorities

Optimization should generally follow this order:

```text
1. Correctness
      ↓
2. Measure
      ↓
3. Remove unnecessary work
      ↓
4. Improve algorithms
      ↓
5. Optimize memory/data flow
      ↓
6. Reduce processing resolution if acceptable
      ↓
7. Parallelize where justified
      ↓
8. GPU acceleration
```

Do not start at step 8.

---

# 34. MVP Performance Architecture

The MVP should use:

```text
Camera
  ↓
Latest Frame
  ↓
Detection
  ↓
Tracking
  ↓
Basic Effect
  ↓
Render
  ↓
Display
```

with:

- A bounded/no-stale frame strategy
- Basic FPS measurement
- Basic timing instrumentation
- Reasonable processing resolution
- No unnecessary multithreading

---

# 35. Advanced Performance Architecture

Later:

```text
                 ┌───────────────┐
                 │    Camera     │
                 └───────┬───────┘
                         ↓
                  Latest Frame
                         ↓
                 ┌───────────────┐
                 │ Vision Worker │
                 └───────┬───────┘
                         ↓
                    Scene State
                         ↓
                 ┌───────────────┐
                 │ Effect Worker │
                 └───────┬───────┘
                         ↓
                 ┌───────────────┐
                 │    Renderer   │
                 └───────┬───────┘
                         ↓
                         UI
```

This should only be introduced if profiling demonstrates that the sequential pipeline is insufficient.

---

# 36. Performance and Architecture Relationship

Performance should not be treated as a separate optimization layer added at the end.

The architecture should make it possible to measure:

```text
Camera
 ↓ timing
Vision
 ↓ timing
Effect
 ↓ timing
Renderer
 ↓ timing
Display
```

This allows each component to be improved independently.

---

# 37. Performance Principles

### 1. Freshness Over Backlog

Prefer current frames over stale frames.

### 2. Measure Before Optimizing

Use real timings.

### 3. Region Over Full Frame

Process smaller areas when possible.

### 4. Detection Does Not Need Every Frame

Use tracking between detections where reliable.

### 5. Stable 30 FPS Beats Unstable 60 FPS

Consistency matters.

### 6. Keep the UI Responsive

Never allow vision processing to freeze interaction.

### 7. Avoid Premature GPU Work

Use GPU acceleration when there is a demonstrated need.

### 8. Bound Memory

Never allow frame history or temporary data to grow indefinitely.

### 9. Optimize the Actual Bottleneck

Do not spend time optimizing a stage that contributes only a tiny portion of total frame time.

---

# 38. Final Performance Principle

> **The fastest computer-vision system is not the one that does the most work; it is the one that does exactly the necessary work, at the right frequency, while keeping the visual response fresh and stable.**
