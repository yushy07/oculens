"""
Unit tests for Camera and Frame Manager.
"""

import numpy as np

from app.camera.camera_manager import CameraFrame, CameraManager
from app.camera.frame_manager import FrameManager


def test_frame_manager_freshness_and_scaling():
    manager = FrameManager(process_width=320, process_height=240)
    assert manager.get_latest_frame() is None

    frame1 = CameraFrame(
        image=np.zeros((480, 640, 3), dtype=np.uint8),
        timestamp=1.0,
        frame_id=1,
        width=640,
        height=480,
    )
    manager.update_frame(frame1)
    assert manager.get_latest_frame() == frame1

    # Verify scaling
    resized, sx, sy = manager.get_processed_view()
    assert resized.shape == (240, 320, 3)
    assert sx == 2.0
    assert sy == 2.0

    # Overwrite with newer frame (stale frame dropped)
    frame2 = CameraFrame(
        image=np.ones((480, 640, 3), dtype=np.uint8),
        timestamp=2.0,
        frame_id=2,
        width=640,
        height=480,
    )
    manager.update_frame(frame2)
    assert manager.get_latest_frame() == frame2

    manager.clear()
    assert manager.get_latest_frame() is None


def test_camera_manager_error_handling():
    # Test probing non-existent camera index
    invalid_cam = CameraManager(device_index=999)
    success = invalid_cam.start()
    assert success is False
    assert invalid_cam.is_running is False
    assert invalid_cam.last_error is not None
    invalid_cam.stop()
