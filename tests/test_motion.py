"""
Unit tests for Motion Analysis module.
"""

import pytest

from app.core.state import MotionState, TrackingState
from app.vision.motion import MotionAnalyzer
from app.vision.scene import TargetState


def create_mock_target(cx: int, cy: int) -> TargetState:
    return TargetState(
        id=1,
        target_type="face",
        bounds=(cx - 50, cy - 50, 100, 100),
        normalized_bounds=(0.4, 0.4, 0.2, 0.2),
        center=(cx, cy),
        normalized_center=(0.5, 0.5),
        size=(100, 100),
        confidence=0.9,
        tracking_state=TrackingState.TRACKING,
    )


def test_motion_initialization_and_stationary():
    analyzer = MotionAnalyzer(stationary_threshold_px_s=20.0, fast_movement_threshold_px_s=200.0, velocity_smoothing=1.0)

    t1 = create_mock_target(200, 200)
    state1 = analyzer.analyze(t1, current_timestamp=1.0)
    assert state1 == MotionState.STATIONARY
    assert t1.speed == 0.0

    # Stationary delta (small jitter)
    t2 = create_mock_target(201, 200)
    state2 = analyzer.analyze(t2, current_timestamp=1.1)  # 1px in 0.1s = 10 px/s
    assert state2 == MotionState.STATIONARY
    assert pytest.approx(t2.speed, 0.1) == 10.0


def test_motion_moving_and_direction():
    analyzer = MotionAnalyzer(stationary_threshold_px_s=20.0, fast_movement_threshold_px_s=200.0, velocity_smoothing=1.0)

    # First frame at t=1.0, (100, 100)
    t1 = create_mock_target(100, 100)
    analyzer.analyze(t1, 1.0)

    # Move right: (100 -> 110) in 0.1s => 100 px/s, dx=10, dy=0 => angle 0 deg
    t2 = create_mock_target(110, 100)
    state2 = analyzer.analyze(t2, 1.1)
    assert state2 == MotionState.MOVING
    assert pytest.approx(t2.speed, 0.1) == 100.0
    assert pytest.approx(t2.direction_deg, 0.1) == 0.0

    # Move down: (110, 100 -> 110, 110) in 0.1s => 100 px/s, dx=0, dy=10 => angle 90 deg
    t3 = create_mock_target(110, 110)
    state3 = analyzer.analyze(t3, 1.2)
    assert state3 == MotionState.MOVING
    assert pytest.approx(t3.speed, 0.1) == 100.0
    assert pytest.approx(t3.direction_deg, 0.1) == 90.0


def test_motion_fast_movement():
    analyzer = MotionAnalyzer(stationary_threshold_px_s=20.0, fast_movement_threshold_px_s=200.0, velocity_smoothing=1.0)

    t1 = create_mock_target(100, 100)
    analyzer.analyze(t1, 1.0)

    # Fast jump: dx=30 in 0.1s = 300 px/s
    t2 = create_mock_target(130, 100)
    state2 = analyzer.analyze(t2, 1.1)
    assert state2 == MotionState.FAST_MOVEMENT
    assert pytest.approx(t2.speed, 0.1) == 300.0


def test_heading_arrows():
    assert MotionAnalyzer.get_heading_arrow(0.0, 5.0) == "•"
    assert MotionAnalyzer.get_heading_arrow(0.0, 50.0) == "→"
    assert MotionAnalyzer.get_heading_arrow(90.0, 50.0) == "↓"
    assert MotionAnalyzer.get_heading_arrow(180.0, 50.0) == "←"
    assert MotionAnalyzer.get_heading_arrow(270.0, 50.0) == "↑"
