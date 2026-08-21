"""
Integration tests for the complete VisionPipeline using deterministic synthetic frames.
"""

import cv2
import numpy as np

from app.camera.camera_manager import CameraFrame
from app.core.config import AppConfig
from app.core.pipeline import VisionPipeline


def generate_synthetic_frame(frame_id: int, cx: int, cy: int) -> CameraFrame:
    """Generates a synthetic 640x480 test frame with an oval/face-like shape."""
    img = np.full((480, 640, 3), 30, dtype=np.uint8)
    # Draw high-contrast facial oval and eyes
    cv2.ellipse(img, (cx, cy), (50, 70), 0, 0, 360, (200, 180, 160), -1)
    cv2.circle(img, (cx - 20, cy - 15), 8, (40, 40, 40), -1)
    cv2.circle(img, (cx + 20, cy - 15), 8, (40, 40, 40), -1)
    cv2.ellipse(img, (cx, cy + 25), (20, 8), 0, 0, 180, (40, 40, 40), 2)

    return CameraFrame(
        image=img,
        timestamp=float(frame_id) * 0.033,  # 30 fps
        frame_id=frame_id,
        width=640,
        height=480,
    )


def test_pipeline_synthetic_execution():
    config = AppConfig()
    config.debug.enabled = True
    pipeline = VisionPipeline(config=config)

    # Step through 10 frames with target moving rightwards
    for i in range(1, 11):
        cx = 200 + i * 10
        cy = 240
        frame = generate_synthetic_frame(i, cx, cy)

        rendered = pipeline.step(custom_frame=frame)

        assert rendered is not None
        assert rendered.shape == (480, 640, 3)
        assert pipeline.stage_timings.total_frame_ms >= 0.0

    # Verify state tracking telemetry
    assert pipeline.runtime_state.frame_count == 10
    assert pipeline.stage_timings.capture_ms >= 0.0
    assert pipeline.stage_timings.effect_ms >= 0.0
    assert pipeline.stage_timings.render_ms >= 0.0


def test_pipeline_effect_switching_under_load():
    pipeline = VisionPipeline()
    effects = pipeline.effect_engine.get_available_effects()

    for i, eff_name in enumerate(effects, start=1):
        pipeline.effect_engine.set_active_effect(eff_name)
        frame = generate_synthetic_frame(i, 300, 240)
        rendered = pipeline.step(custom_frame=frame)
        assert rendered is not None
        assert rendered.shape == (480, 640, 3)
        assert pipeline.runtime_state.active_experiment == eff_name


def test_pipeline_with_interaction_enabled():
    config = AppConfig()
    config.interaction.enabled = True
    config.debug.enabled = True
    pipeline = VisionPipeline(config=config)

    for i in range(1, 6):
        frame = generate_synthetic_frame(i, 300, 240)
        rendered = pipeline.step(custom_frame=frame)
        assert rendered is not None
        assert rendered.shape == (480, 640, 3)
        assert pipeline.stage_timings.hand_detection_ms >= 0.0
        assert pipeline.stage_timings.gesture_ms >= 0.0
        assert pipeline.runtime_state.interaction_state is not None

