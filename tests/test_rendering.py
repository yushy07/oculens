"""
Unit tests for Compositor and Renderer modules.
"""

import numpy as np
from PySide6.QtGui import QImage

from app.core.config import DebugConfig
from app.core.state import MotionState, StageTimings, TrackingState, VisionStatus
from app.rendering.compositor import Compositor
from app.rendering.renderer import Renderer
from app.vision.scene import SceneState, TargetState


def test_compositor_region():
    base = np.zeros((200, 200, 3), dtype=np.uint8)
    reg = np.full((50, 50, 3), 255, dtype=np.uint8)

    # Composite in middle
    out = Compositor.composite_region(base, reg, (50, 50, 50, 50), alpha=1.0)
    assert np.all(out[50:100, 50:100] == 255)
    assert np.all(out[0:50, 0:50] == 0)

    # Alpha blend 50%
    out_blend = Compositor.composite_region(base, reg, (50, 50, 50, 50), alpha=0.5)
    assert np.all(np.abs(out_blend[50:100, 50:100].astype(int) - 127) <= 2)

    # Edge clamping composite (partially outside)
    out_edge = Compositor.composite_region(base, reg, (180, 180, 50, 50), alpha=1.0)
    assert out_edge.shape == (200, 200, 3)


def test_renderer_debug_and_clean():
    renderer = Renderer()
    frame = np.full((480, 640, 3), 80, dtype=np.uint8)

    target = TargetState(
        id=1,
        target_type="face",
        bounds=(100, 100, 120, 120),
        normalized_bounds=(100/640, 100/480, 120/640, 120/480),
        center=(160, 160),
        normalized_center=(160/640, 160/480),
        size=(120, 120),
        confidence=0.9,
        tracking_state=TrackingState.TRACKING,
        velocity=(100.0, 50.0),
        speed=111.8,
        direction_deg=26.5,
    )

    scene = SceneState(
        frame_id=1,
        timestamp=1.0,
        target=target,
        motion_state=MotionState.MOVING,
        vision_status=VisionStatus.LIVE,
        frame_dimensions=(640, 480),
    )

    debug_cfg = DebugConfig(enabled=False)
    clean_rendered = renderer.render(frame, scene, debug_cfg)
    assert np.array_equal(clean_rendered, frame)

    debug_cfg.enabled = True
    debug_rendered = renderer.render(
        frame,
        scene,
        debug_cfg,
        timings=StageTimings(total_frame_ms=16.6, capture_ms=1.0),
        measured_fps=60.0,
    )
    assert not np.array_equal(debug_rendered, frame)  # HUD was drawn
    assert debug_rendered.shape == (480, 640, 3)


def test_renderer_to_qimage():
    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    qimg = Renderer.to_qimage(frame)
    assert isinstance(qimg, QImage)
    assert qimg.width() == 200
    assert qimg.height() == 100
