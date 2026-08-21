"""
Unit tests for Tracking State Machine and reacquisition logic.
"""

from app.core.state import TrackingState
from app.vision.detector import DetectionResult
from app.vision.tracker import TargetTracker


def test_tracking_state_machine_lifecycle():
    tracker = TargetTracker(smoothing_factor=0.7, reacquire_timeout_sec=1.0)
    assert tracker.current_state == TrackingState.NO_TARGET

    # 1. Initial detection hit
    det1 = DetectionResult(target_type="face", bounds=(100, 100, 50, 50), center=(125, 125), confidence=0.85)
    t1 = tracker.update(det1, timestamp=1.0, frame_w=640, frame_h=480)
    assert t1 is not None
    assert tracker.current_state == TrackingState.DETECTED
    assert t1.tracking_state == TrackingState.DETECTED

    # 2. Subsequent detection: moves to TRACKING
    det2 = DetectionResult(target_type="face", bounds=(105, 105, 50, 50), center=(130, 130), confidence=0.88)
    t2 = tracker.update(det2, timestamp=1.1, frame_w=640, frame_h=480)
    assert t2 is not None
    assert tracker.current_state == TrackingState.TRACKING
    assert t2.tracking_state == TrackingState.TRACKING

    # 3. Detection miss: enters UNCERTAIN
    t3 = tracker.update(None, timestamp=1.2, frame_w=640, frame_h=480)
    assert t3 is not None
    assert tracker.current_state == TrackingState.UNCERTAIN
    assert t3.tracking_state == TrackingState.UNCERTAIN

    # 4. Reacquired before timeout (t=1.4 < 1.0 + 1.0)
    det4 = DetectionResult(target_type="face", bounds=(110, 110, 50, 50), center=(135, 135), confidence=0.9)
    t4 = tracker.update(det4, timestamp=1.4, frame_w=640, frame_h=480)
    assert t4 is not None
    assert tracker.current_state == TrackingState.TRACKING

    # 5. Detection miss again and timeout elapsed (> 1.0s)
    tracker.update(None, timestamp=1.5, frame_w=640, frame_h=480)  # UNCERTAIN
    t_lost = tracker.update(None, timestamp=2.6, frame_w=640, frame_h=480)  # > 1.0s elapsed
    assert t_lost is None
    assert tracker.current_state == TrackingState.LOST

    # 6. Fresh detection reacquisition from LOST
    det_fresh = DetectionResult(target_type="face", bounds=(200, 200, 60, 60), center=(230, 230), confidence=0.92)
    t_reacquired = tracker.update(det_fresh, timestamp=3.0, frame_w=640, frame_h=480)
    assert t_reacquired is not None
    assert tracker.current_state == TrackingState.DETECTED
