"""
Unit and integration tests for BaseHandDetector, NullHandDetector, and MediaPipeHandDetector.
"""

from __future__ import annotations

import numpy as np

from app.interaction.hand_detector import (
    BaseHandDetector,
    MediaPipeHandDetector,
    NullHandDetector,
)


def test_null_hand_detector() -> None:
    detector = NullHandDetector()
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    res = detector.detect(frame, timestamp=1.0)
    assert isinstance(res, list)
    assert len(res) == 0


def test_mediapipe_hand_detector_init() -> None:
    detector = MediaPipeHandDetector()
    assert detector.max_hands == 2
    assert detector.score_threshold == 0.6
    assert detector.conf_threshold == 0.6


def test_mediapipe_hand_detector_empty_frame() -> None:
    detector = MediaPipeHandDetector()
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    res = detector.detect(frame, timestamp=2.0)
    assert isinstance(res, list)
    assert len(res) == 0


def test_mediapipe_hand_detector_none_frame() -> None:
    detector = MediaPipeHandDetector()
    res = detector.detect(None, timestamp=2.0)
    assert res == []


def test_mediapipe_hand_detector_reset() -> None:
    detector = MediaPipeHandDetector()
    detector.reset()
    assert len(detector._tracked_landmarks) == 0
    assert len(detector._hand_ids_by_side) == 0
