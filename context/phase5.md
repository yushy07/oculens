# `PHASE_5_PORTAL_EFFECT_ENGINE.md`

```md
# Oculens — Phase 5: Portal + Effect Engine

## Status

Planned

## Phase Objective

Connect the new hand-controlled Portal system to the existing Oculens Effect Engine.

This is the phase where the interaction pipeline becomes:

HAND
 ↓
HAND VISION
 ↓
GESTURE / INTERACTION STATE
 ↓
PORTAL GEOMETRY
 ↓
EFFECT ENGINE
 ↓
PERSPECTIVE TRANSFORMATION
 ↓
COMPOSITING
 ↓
RENDERING

The key principle is:

> The portal controls WHERE the effect exists, while the Effect Engine controls WHAT happens inside it.

---

# 1. Core Experience

The user sees the live camera normally.

Using both hands, they create and manipulate a virtual portal.

The selected effect is rendered only inside that portal.

Conceptually:

```text
             🖐️                         🖐️
              ●─────────────────────────●
              │                         │
              │       EFFECT AREA       │
              │                         │
              │                         │
              └─────────────────────────┘
```

The user can:

- move the portal
- resize the portal
- rotate the portal
- change the effect
- adjust effect parameters
- release the portal
- recreate it

without directly interacting with conventional UI controls for the visual transformation itself.

---

# 2. Scope

Phase 5 implements:

- Portal → Effect Engine integration
- effect selection for portal content
- portal-local effect processing
- perspective-aware effect rendering
- effect parameter handling
- portal-specific effect context
- five portal experiments
- Original Portal
- Grayscale Portal
- Color Map Portal
- Edge Portal
- Signature Portal
- effect switching
- effect reset
- portal/effect compositing
- performance measurement
- error handling
- automated tests
- manual verification

Phase 5 does NOT implement:

- pinch-controlled effect menus
- gesture-controlled UI
- multiple portals
- hand-controlled parameter sliders
- complex gesture vocabulary
- advanced spatial UI
- portal-to-portal interactions

Those belong to later phases.

---

# 3. Architectural Principle

Do not rewrite the existing Effect Engine.

Do not put portal-specific logic inside the existing effects.

Instead introduce a clean integration boundary.

```text
                    ┌──────────────────┐
                    │  Hand Interaction │
                    └────────┬─────────┘
                             ↓
                    ┌──────────────────┐
                    │ Portal Geometry  │
                    └────────┬─────────┘
                             ↓
                    ┌──────────────────┐
                    │ Portal Processor │
                    └────────┬─────────┘
                             ↓
                    ┌──────────────────┐
                    │  Effect Engine   │
                    └────────┬─────────┘
                             ↓
                    ┌──────────────────┐
                    │ Portal Composite │
                    └──────────────────┘
```

The existing effects remain reusable.

---

# 4. Data Flow

The complete Phase 5 frame flow is:

```text
Camera Frame
     ↓
Hand Detection
     ↓
Hand States
     ↓
Interaction Geometry
     ↓
Portal State
     ↓
Extract Source Region
     ↓
Build Portal Effect Context
     ↓
Effect Engine
     ↓
Effect Processing
     ↓
Perspective Mapping
     ↓
Portal Compositing
     ↓
Portal Border / Glow
     ↓
Optional Debug Overlay
     ↓
Final Camera Frame
```

---

# 5. Portal Effect Context

The Effect Engine currently receives an `EffectContext`.

Phase 5 should extend the context cleanly rather than creating a completely separate effect architecture.

Conceptually:

```python
@dataclass
class PortalEffectContext:
    source_frame: np.ndarray
    source_region: np.ndarray
    portal_geometry: InteractionGeometry
    portal_state: PortalState
    scene_state: SceneState
    interaction_state: InteractionState
    parameters: dict
    timing: dict
```

The exact implementation should follow the existing Oculens `EffectContext` architecture.

Do not duplicate `SceneState`, `TargetState`, or geometry representations.

---

# 6. Portal Effect Boundary

The Effect Engine should not need to know how the user's hands created the portal.

It only receives the standardized portal context.

Therefore:

```text
HAND DETAILS
      ↓
Interaction subsystem
      ↓
Portal geometry
      ↓
Effect Engine
```

The Effect Engine should not directly access:

- MediaPipe/OpenCV hand detector
- raw hand landmarks
- gesture detection internals

---

# 7. Portal Source Region

The portal uses the live camera frame as its source.

Conceptually:

```text
FULL CAMERA FRAME

┌──────────────────────────────────────┐
│                                      │
│         ┌───────────────┐            │
│         │ SOURCE REGION │            │
│         └───────────────┘            │
│                                      │
└──────────────────────────────────────┘
```

The source region must be:

- safely extracted
- clamped to frame boundaries
- appropriately sized
- independent from the final portal dimensions

---

# 8. Portal Processing Pipeline

Use:

```text
Camera Frame
     ↓
Source Region Extraction
     ↓
Effect Processing
     ↓
Processed Region
     ↓
Perspective Transform
     ↓
Virtual Portal Quad
     ↓
Alpha Composite
```

The effect should be applied before the final portal perspective mapping where appropriate.

This keeps the effect independent from the portal's final orientation.

---

# 9. Effect Selection

Phase 5 provides five portal effects.

## 1. Original Portal

```text
Portal
 ↓
Original camera region
```

The portal simply displays the selected source region.

This is the baseline.

---

## 2. Grayscale Portal

```text
Portal
 ↓
Grayscale Effect
 ↓
Perspective
 ↓
Composite
```

Only the portal content becomes grayscale.

The rest of the camera remains unchanged.

---

## 3. Color Map Portal

```text
Portal
 ↓
Color Map Effect
 ↓
Perspective
 ↓
Composite
```

The selected OpenCV colormap is applied only to the portal.

Existing Color Map parameters should remain reusable.

---

## 4. Edge Portal

```text
Portal
 ↓
Edge Effect
 ↓
Perspective
 ↓
Composite
```

The portal becomes an edge visualization.

Existing Edge parameters should remain reusable.

---

## 5. Signature Portal

This is the key Phase 5 experiment.

```text
Hands
 ↓
Portal
 ↓
Signature Effect
```

The existing Signature Effect becomes the visual transformation inside the hand-controlled portal.

Conceptually:

```text
             🖐️                 🖐️
              ●─────────────────●
              │                 │
              │   SIGNATURE     │
              │     EFFECT      │
              │                 │
              └─────────────────┘
```

---

# 10. Reusing Existing Effects

Do not create:

```text
PortalGrayscaleEffect
PortalColorMapEffect
PortalEdgeEffect
```

if the existing effects can already process an image region.

Prefer:

```text
Existing Effect
       ↓
Portal Source Region
       ↓
Perspective Mapping
       ↓
Portal Composite
```

This prevents duplicate effect implementations.

---

# 11. Effect Engine Integration

The existing:

```text
EffectEngine
```

should remain the central effect registry.

Conceptually:

```python
effect_engine.get_effect("original")
effect_engine.get_effect("grayscale")
effect_engine.get_effect("color_map")
effect_engine.get_effect("edge")
effect_engine.get_effect("signature")
```

The portal system should request an effect rather than directly constructing one.

---

# 12. Portal Experiment Registry

Add portal experiments separately from the existing full-frame experiments.

For example:

```text
PORTAL EXPERIMENTS

Original Portal
Grayscale Portal
Color Map Portal
Edge Portal
Signature Portal
```

This distinction matters.

Existing experiments:

```text
Full Frame → Effect
```

Portal experiments:

```text
Portal Region → Effect → Portal
```

Do not accidentally replace the original six MVP experiments.

---

# 13. Original Portal

The Original Portal is the baseline validation experiment.

Expected behavior:

```text
Camera
 ├── normal outside portal
 │
 └── transformed source region inside portal
```

The portal should visibly demonstrate:

- geometry
- movement
- scale
- rotation
- perspective mapping

without introducing additional image processing.

---

# 14. Grayscale Portal

Reuse:

```text
GrayscaleEffect
```

Apply it only to the portal source region.

Parameters such as:

```text
intensity
tint
```

should continue to work if already supported by the effect.

The effect must not modify pixels outside the portal.

---

# 15. Color Map Portal

Reuse:

```text
ColorMapEffect
```

The portal should support the existing colormap choices.

Example:

```text
Inferno
Viridis
Ocean
Jet
Bone
Plasma
Magma
```

The rest of the camera remains untouched.

---

# 16. Edge Portal

Reuse:

```text
EdgeEffect
```

Existing controls such as:

```text
threshold1
threshold2
overlay
color
background dimming
```

should remain compatible where supported.

The output is perspective-mapped into the portal.

---

# 17. Signature Portal

The Signature Portal should reuse:

```text
SignatureEffect
```

rather than creating another independent signature implementation.

Its inputs remain vision-driven.

The effect may use:

```text
target position
target geometry
motion
velocity
confidence
```

where those values are meaningful.

However, portal geometry becomes the primary visual boundary.

---

# 18. Signature Portal Concept

The final experience should be:

```text
HAND
 ↓
PORTAL POSITION
 ↓
PORTAL SIZE
 ↓
PORTAL ROTATION
 ↓
SIGNATURE EFFECT
 ↓
VISUAL TRANSFORMATION
```

Therefore two independent information streams meet:

```text
VISION
  │
  ├── target / motion information
  │
  ↓
Signature Effect

HAND INTERACTION
  │
  ├── portal geometry
  │
  ↓
Portal Processor
```

Together:

```text
Vision
  +
Hand Interaction
  ↓
Signature Portal
```

---

# 19. Perspective Transformation

The processed effect region must be mapped into the virtual quad.

Conceptually:

```text
Processed Rectangle

┌──────────────┐
│              │
│    EFFECT    │
│              │
└──────────────┘

       ↓

Virtual Quad

       P0────────P1
       │          │
       │  EFFECT  │
       │          │
       P3────────P2
```

Use the existing Oculens geometry utilities.

Do not create another perspective transformation implementation.

---

# 20. Portal Mask

The portal must have a proper mask.

At minimum:

```text
Quad Mask
```

The mask determines which pixels are allowed to enter the final camera frame.

This prevents the transformed source from leaking outside the portal.

---

# 21. Feathering

Use the existing compositor's feathering capabilities where appropriate.

The portal boundary should not produce:

```text
hard rectangular edges
```

unless intentionally selected.

Prefer:

```text
processed portal
      ↓
soft alpha edge
      ↓
camera
```

The feather amount must remain bounded.

---

# 22. Portal Border

The border is rendered after the portal content.

Rendering order:

```text
Camera
 ↓
Portal Content
 ↓
Portal Feather
 ↓
Portal Border
 ↓
Portal Glow
 ↓
Debug
```

The border must follow:

- position
- size
- rotation
- perspective

of the portal.

---

# 23. Portal Glow

The existing portal glow should remain lightweight.

It can be generated from:

```text
portal mask
      ↓
blur
      ↓
alpha reduction
      ↓
composite
```

Do not add a GPU dependency.

---

# 24. Effect Switching

The user must be able to switch between:

```text
Original Portal
Grayscale Portal
Color Map Portal
Edge Portal
Signature Portal
```

without restarting the camera.

Switching should be immediate.

The portal itself should remain in its current location.

---

# 25. Effect State

When switching effects:

```text
Portal Geometry
      │
      ├── remains unchanged
      │
      ↓
New Effect
```

Do not reset the portal position unless explicitly requested.

---

# 26. Effect Reset

Reset should reset the active effect's parameters/state.

It should NOT:

- disable hand tracking
- destroy portal geometry
- restart the camera
- reset application state

Expected:

```text
Reset Effect
     ↓
Effect Defaults
     ↓
Portal Continues
```

---

# 27. Portal Parameter Controls

Initially, effect parameters can continue to use the existing Oculens UI.

For example:

```text
SIGNATURE PORTAL

Motion Sensitivity   ─────●──
Geometry Scale       ───●────
Grid Density         ─────●──
Glow Intensity       ──────●─
Trail Persistence    ───●────
```

The portal itself does not need a new parameter-control system yet.

---

# 28. No Gesture-Based Effect Selection Yet

Do NOT implement:

```text
Pinch → change effect
Swipe → change effect
Hand gesture → open menu
```

in Phase 5.

The purpose of Phase 5 is to establish:

```text
HAND
 ↓
PORTAL
 ↓
EFFECT
```

Gesture-controlled UI belongs to a later interaction phase.

---

# 29. Portal State During Effect Switching

If the effect changes while the portal is active:

```text
Portal remains active
       ↓
Effect changes
       ↓
Next frame uses new effect
```

Do not create unnecessary fade-outs between basic experiments.

The visual response should feel immediate.

---

# 30. Error Handling

If an effect fails:

```text
Effect Error
     ↓
Log error
     ↓
Fallback to Original Portal
```

The portal itself should remain operational.

Do not crash the entire application.

---

# 31. Missing Hands During Effects

If hands disappear:

```text
Portal Active
     ↓
Hands Lost
     ↓
Portal Grace Period
     ↓
Portal Fade
```

The effect should stop receiving new portal geometry once the portal becomes invalid.

Do not continue indefinitely using stale geometry.

---

# 32. Performance Architecture

The portal should process only the necessary region wherever practical.

Prefer:

```text
Full Camera Frame
       ↓
Small Source Region
       ↓
Effect
       ↓
Perspective Transform
       ↓
Composite
```

over:

```text
Full Camera Frame
       ↓
Full-frame expensive Effect
       ↓
Crop Portal
```

especially for computationally expensive effects.

---

# 33. Performance Metrics

Add portal-specific measurements where useful:

```text
Portal Geometry
Portal Extraction
Portal Effect
Portal Transform
Portal Composite
```

Keep the existing global metrics:

```text
FPS
Total Frame Time
```

The performance system should remain centralized.

---

# 34. Memory

Temporal effects such as Signature may use history.

Keep buffers bounded.

Do not allow:

```text
unlimited portal history
```

Use the existing Oculens memory/performance strategy.

---

# 35. Rendering Architecture

The final rendering sequence should be:

```text
                  CAMERA FRAME
                       │
          ┌────────────┴────────────┐
          │                         │
          │                  HAND / VISION
          │                         │
          │                         ↓
          │                 PORTAL GEOMETRY
          │                         │
          │                         ↓
          │                  SOURCE REGION
          │                         │
          │                         ↓
          │                    EFFECT ENGINE
          │                         │
          │                         ↓
          │               PROCESSED PORTAL
          │                         │
          │                         ↓
          │                PERSPECTIVE WARP
          │                         │
          └─────────────────────────┤
                                    ↓
                              COMPOSITOR
                                    ↓
                              PORTAL BORDER
                                    ↓
                               PORTAL GLOW
                                    ↓
                              DEBUG OVERLAY
                                    ↓
                              FINAL FRAME
```

---

# 36. UI Integration

Add a dedicated portal experiment group.

For example:

```text
EXPERIMENTS

FULL FRAME
[ Original ]
[ Grayscale ]
[ Edge ]
[ Color Map ]
[ Region ]
[ Signature ]

HAND PORTAL
[ Original Portal ]
[ Grayscale Portal ]
[ Color Map Portal ]
[ Edge Portal ]
[ Signature Portal ]
```

The exact UI layout should follow the existing Oculens UI/UX architecture.

Do not redesign the entire application.

---

# 37. Portal Status

The UI should expose portal state.

Example:

```text
INTERACTION

Hands        2 / 2
Portal       ACTIVE
Geometry     STABLE
Effect       SIGNATURE PORTAL
```

When unavailable:

```text
Hands        1 / 2
Portal       WAITING
```

This information should be presented cleanly.

---

# 38. Debug Mode

Debug mode should expose:

```text
PORTAL STATUS
ACTIVE / INACTIVE

CENTER
0.51, 0.47

SIZE
0.42 × 0.25

ROTATION
13.2°

EFFECT
SIGNATURE PORTAL

PORTAL EFFECT
8.3 ms

TRANSFORM
1.4 ms

COMPOSITE
0.7 ms
```

Also show:

- portal quad
- source region
- hand anchors
- portal center
- effect boundary

---

# 39. Clean Mode

Clean mode should contain only:

```text
Live Camera
+
Portal
+
Portal Effect
```

No technical overlays.

The goal is to make the experiment feel like a finished visual interaction rather than a development tool.

---

# 40. Testing

## Effect Integration

Verify every portal effect can process a valid source region.

---

## Original Portal

Verify:

- source region appears correctly
- perspective mapping works
- portal remains inside valid boundaries

---

## Grayscale Portal

Verify:

- only portal content becomes grayscale
- outside camera remains unchanged

---

## Color Map Portal

Verify:

- selected colormap is applied
- blend works
- outside region remains unchanged

---

## Edge Portal

Verify:

- edges are generated
- parameters are respected
- output maps correctly into quad

---

## Signature Portal

Verify:

- effect initializes
- geometry is consumed
- motion data is consumed where available
- visual output follows portal geometry
- temporal state resets correctly

---

## Effect Switching

Verify:

```text
Original
 ↓
Grayscale
 ↓
Color Map
 ↓
Edge
 ↓
Signature
```

can occur while the portal remains active.

---

## Portal Persistence

Verify effect switching does not change:

```text
center
size
rotation
```

of the portal.

---

## Hand Loss

Verify:

```text
Hands Lost
 ↓
Portal Grace Period
 ↓
Portal Fade
```

works correctly.

---

## Boundary Tests

Test:

- portal near left edge
- portal near right edge
- portal near top
- portal near bottom
- very small portal
- very large portal
- rotated portal
- rapidly moving portal

No crashes or invalid array operations should occur.

---

# 41. Automated Test Targets

Add tests for:

```text
test_portal_effect_context
test_original_portal
test_grayscale_portal
test_colormap_portal
test_edge_portal
test_signature_portal
test_portal_effect_switching
test_portal_geometry_persistence
test_portal_mask
test_portal_compositing
test_portal_boundary_safety
test_portal_hand_loss
```

Existing Oculens tests must continue passing.

---

# 42. Manual Verification

Launch:

```bash
python main.py
```

Enable Hand Portal.

---

## Test 1 — Original Portal

Create the portal.

Expected:

```text
portal appears
camera region appears inside it
```

---

## Test 2 — Move

Move both hands.

Expected:

```text
portal follows hands
```

---

## Test 3 — Resize

Move hands apart.

Expected:

```text
portal grows
```

Move them together.

Expected:

```text
portal shrinks
```

---

## Test 4 — Rotate

Move one hand relative to the other.

Expected:

```text
portal rotates smoothly
```

---

## Test 5 — Grayscale

Switch to Grayscale Portal.

Expected:

```text
ONLY PORTAL = GRAYSCALE
OUTSIDE = NORMAL CAMERA
```

---

## Test 6 — Color Map

Switch colormaps.

Expected:

```text
ONLY PORTAL = SELECTED COLOR MAP
```

---

## Test 7 — Edge

Switch to Edge Portal.

Expected:

```text
ONLY PORTAL = EDGE VISUALIZATION
```

---

## Test 8 — Signature

Switch to Signature Portal.

Expected:

```text
HANDS
 ↓
PORTAL
 ↓
SIGNATURE EFFECT
```

The Signature transformation should move with the portal.

---

## Test 9 — Effect Switching

Switch effects while moving the portal.

Expected:

```text
portal remains stable
effect changes immediately
```

---

## Test 10 — Hand Loss

Remove one hand.

Expected:

```text
portal does not instantly disappear
portal enters graceful fade
```

---

## Test 11 — Reacquisition

Return both hands.

Expected:

```text
portal reappears
current effect remains selected
```

---

# 43. Performance Acceptance

The Phase 5 system should maintain real-time interaction.

Target:

```text
≥ 30 FPS
```

Preferred:

```text
45–60 FPS
```

The portal should remain responsive during:

- movement
- resizing
- rotation
- effect switching

Signature Portal may be more expensive than Original Portal, but it must remain usable.

---

# 44. Definition of Done

Phase 5 is complete when:

- [ ] Portal system connects cleanly to Effect Engine.
- [ ] Existing Effect Engine architecture remains intact.
- [ ] Original Portal works.
- [ ] Grayscale Portal works.
- [ ] Color Map Portal works.
- [ ] Edge Portal works.
- [ ] Signature Portal works.
- [ ] Effects are applied only inside the portal.
- [ ] Perspective mapping works.
- [ ] Portal geometry controls the output region.
- [ ] Portal movement works.
- [ ] Portal resizing works.
- [ ] Portal rotation works.
- [ ] Effect switching works without restarting the camera.
- [ ] Effect reset does not destroy portal state.
- [ ] Portal hand-loss behavior works.
- [ ] Portal border and glow remain correctly aligned.
- [ ] Clean mode works.
- [ ] Debug mode works.
- [ ] Portal-specific timing can be measured.
- [ ] Performance remains real-time.
- [ ] Automated tests pass.
- [ ] Existing Oculens MVP effects continue working.
- [ ] Existing face detection/tracking continues working.
- [ ] No duplicated effect implementations are introduced.

---

# 45. Exit Condition

At the end of Phase 5, Oculens has its first complete interaction-to-effect pipeline:

```text
             HANDS
               ↓
        HAND LANDMARKS
               ↓
        TWO-HAND GEOMETRY
               ↓
             PORTAL
               ↓
        ┌──────┴──────┐
        ↓             ↓
     EFFECT       PERSPECTIVE
        ↓             ↓
        └──────┬──────┘
               ↓
          COMPOSITING
               ↓
          FINAL FRAME
```

The user can physically create and manipulate a portal and change what happens inside it.

The most important final experience is:

```text
🖐️                 🖐️
 ●─────────────────●
 │                 │
 │    SIGNATURE    │
 │     EFFECT      │
 │                 │
 └─────────────────┘
```

The portal is controlled by the user's hands.

The visual transformation is controlled by Oculens's Effect Engine.

