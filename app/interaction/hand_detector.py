"""
Hand Detection and Landmark Estimation implementations for Oculens.
Uses OpenCV DNN with official MediaPipe ONNX models for real-time local inference.
"""

from __future__ import annotations

import logging
import math
import threading
from concurrent.futures import Future, ThreadPoolExecutor
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2 as cv
import numpy as np

from app.interaction.landmarks import (
    HandLandmarks,
    HandObservation,
    Landmark,
)

logger = logging.getLogger(__name__)


class BaseHandDetector(ABC):
    """Abstract interface for hand detectors."""

    @abstractmethod
    def detect(self, frame: np.ndarray, timestamp: float = 0.0) -> List[HandObservation]:
        """
        Detect hands in a camera frame.

        Args:
            frame: Input BGR image array.
            timestamp: Frame capture timestamp in seconds.

        Returns:
            List of detected HandObservation objects (0, 1, or 2 hands).
        """
        pass


class NullHandDetector(BaseHandDetector):
    """Zero-overhead default detector returning no hands."""

    def detect(self, frame: np.ndarray, timestamp: float = 0.0) -> List[HandObservation]:
        return []


class AsyncHandDetector(BaseHandDetector):
    """Non-blocking latest-frame wrapper around an expensive hand detector."""

    def __init__(self, detector: BaseHandDetector, max_inference_fps: float = 30.0) -> None:
        self.detector = detector
        self.min_submit_interval = 1.0 / max(1.0, max_inference_fps)
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="oculens-hand")
        self._future: Optional[Future[List[HandObservation]]] = None
        self._cached: List[HandObservation] = []
        self._last_submit_timestamp = -1.0
        self._lock = threading.Lock()

    def detect(self, frame: np.ndarray, timestamp: float = 0.0) -> List[HandObservation]:
        with self._lock:
            if self._future is not None and self._future.done():
                try:
                    self._cached = self._future.result()
                except Exception as exc:
                    logger.warning(f"Asynchronous hand detection failed: {exc}")
                    self._cached = []
                self._future = None

            can_submit = (
                self._future is None
                and frame is not None
                and frame.size > 0
                and (
                    self._last_submit_timestamp < 0.0
                    or timestamp - self._last_submit_timestamp >= self.min_submit_interval
                )
            )
            if can_submit:
                self._last_submit_timestamp = timestamp
                self._future = self._executor.submit(self.detector.detect, frame.copy(), timestamp)

            return list(self._cached)

    def reset(self) -> None:
        with self._lock:
            self._cached = []
            self._last_submit_timestamp = -1.0
            if self._future is not None and self._future.done():
                self._future = None
            if self._future is None and hasattr(self.detector, "reset"):
                self.detector.reset()


class MediaPipeHandDetector(BaseHandDetector):
    """
    Two-stage hand detector using OpenCV DNN:
    1. Palm Detection ONNX (runs on processing resolution for ~10ms latency).
    2. Hand Pose Estimation ONNX (extracts 21 3D landmarks, handedness, and confidence).
    Includes temporal smoothing and ID continuity for up to 2 hands.
    """

    def __init__(
        self,
        palm_model_path: str = "assets/models/palm_detection.onnx",
        handpose_model_path: str = "assets/models/handpose_estimation.onnx",
        score_threshold: float = 0.6,
        nms_threshold: float = 0.3,
        conf_threshold: float = 0.6,
        max_hands: int = 2,
        smoothing_alpha: float = 0.65,
    ) -> None:
        self.score_threshold = score_threshold
        self.nms_threshold = nms_threshold
        self.conf_threshold = conf_threshold
        self.max_hands = max_hands
        self.smoothing_alpha = smoothing_alpha

        self.palm_model_path = Path(palm_model_path)
        self.handpose_model_path = Path(handpose_model_path)

        self._palm_det = None
        self._hand_pose = None
        self._initialized = False

        # Temporal tracking history: hand_id -> smoothed landmarks list
        self._tracked_landmarks: Dict[int, List[Tuple[float, float, Optional[float]]]] = {}
        self._hand_ids_by_side: Dict[str, int] = {}
        self._next_id = 0

        self._initialize_models()

    def _initialize_models(self) -> None:
        """Loads ONNX models via OpenCV Zoo helper wrappers if files exist."""
        if not self.palm_model_path.exists() or not self.handpose_model_path.exists():
            logger.warning(
                f"Hand models not found at '{self.palm_model_path}' or '{self.handpose_model_path}'. "
                "Hand detection will fallback to empty observations."
            )
            return

        try:
            from app.interaction.models.mp_palmdet import MPPalmDet
            from app.interaction.models.mp_handpose import MPHandPose

            self._palm_det = MPPalmDet(
                modelPath=str(self.palm_model_path),
                nmsThreshold=self.nms_threshold,
                scoreThreshold=self.score_threshold,
            )
            self._hand_pose = MPHandPose(
                modelPath=str(self.handpose_model_path),
                confThreshold=self.conf_threshold,
            )
            self._initialized = True
            logger.info("MediaPipeHandDetector initialized successfully with OpenCV DNN.")
        except Exception as e:
            logger.error(f"Failed to load MediaPipe hand models: {e}")
            self._initialized = False

    def reset(self) -> None:
        """Resets temporal smoothing and ID continuity state."""
        self._tracked_landmarks.clear()
        self._hand_ids_by_side.clear()

    def detect(self, frame: np.ndarray, timestamp: float = 0.0) -> List[HandObservation]:
        """
        Executes palm detection and landmark estimation on the input image.
        Returns up to max_hands HandObservation instances with normalized coordinates.
        """
        if not self._initialized or self._palm_det is None or self._hand_pose is None:
            return []

        if frame is None or frame.size == 0:
            return []

        orig_h, orig_w = frame.shape[:2]

        try:
            # Run both palm and landmark inference on a compact image. The
            # returned coordinates are normalized, so accuracy is retained
            # without repeatedly processing the full 720p camera frame.
            max_dim = 512
            scale_factor = 1.0
            if max(orig_w, orig_h) > max_dim:
                scale_factor = max_dim / float(max(orig_w, orig_h))
                proc_w = int(orig_w * scale_factor)
                proc_h = int(orig_h * scale_factor)
                proc_frame = cv.resize(frame, (proc_w, proc_h), interpolation=cv.INTER_AREA)
            else:
                proc_frame = frame
                scale_factor = 1.0

            # 2. Palm Detection inference
            palms = self._palm_det.infer(proc_frame)
            if palms is None or len(palms) == 0:
                self.reset()
                return []

            # Sort palms by score descending and take up to max_hands
            palms = sorted(palms, key=lambda p: p[-1], reverse=True)[: self.max_hands]

            observations: List[HandObservation] = []

            proc_h, proc_w = proc_frame.shape[:2]
            for palm_data in palms:
                # 3. Hand Pose Landmark estimation on the same compact frame.
                pose_res = self._hand_pose.infer(proc_frame, palm_data)
                if pose_res is None:
                    continue

                # Parse pose_res:
                # [0:4] bbox, [4:67] 21 landmarks (x,y,z), [67:130] world, [130] handedness, [131] conf
                screen_landmarks_raw = pose_res[4:67].reshape(-1, 3)
                handedness_val = float(pose_res[130])
                confidence_val = float(pose_res[131])

                # Handedness: 0 = Left, 1 = Right
                handedness = "Right" if handedness_val > 0.5 else "Left"

                # Assign stable ID based on handedness
                if handedness not in self._hand_ids_by_side:
                    self._hand_ids_by_side[handedness] = self._next_id
                    self._next_id += 1
                hand_id = self._hand_ids_by_side[handedness]

                # 4. Normalize landmarks to [0.0, 1.0] and apply temporal smoothing
                raw_pts = []
                for pt in screen_landmarks_raw:
                    norm_x = np.clip(float(pt[0]) / proc_w, 0.0, 1.0)
                    norm_y = np.clip(float(pt[1]) / proc_h, 0.0, 1.0)
                    norm_z = float(pt[2]) / proc_w  # Relative depth normalized
                    raw_pts.append((norm_x, norm_y, norm_z))

                # Smooth landmarks
                if hand_id in self._tracked_landmarks:
                    prev_pts = self._tracked_landmarks[hand_id]
                    smoothed_pts = []
                    for i in range(len(raw_pts)):
                        rx, ry, rz = raw_pts[i]
                        px, py, pz = prev_pts[i]

                        # Velocity-adaptive alpha: faster hand movement uses higher alpha
                        dist = math.hypot(rx - px, ry - py)
                        adaptive_alpha = np.clip(self.smoothing_alpha + dist * 2.0, self.smoothing_alpha, 0.95)

                        sx = px + adaptive_alpha * (rx - px)
                        sy = py + adaptive_alpha * (ry - py)
                        sz = pz + adaptive_alpha * (rz - pz) if pz is not None and rz is not None else None
                        smoothed_pts.append((sx, sy, sz))
                    self._tracked_landmarks[hand_id] = smoothed_pts
                else:
                    smoothed_pts = raw_pts
                    self._tracked_landmarks[hand_id] = smoothed_pts

                # Build Landmark objects
                landmark_objs = [
                    Landmark(x=float(p[0]), y=float(p[1]), z=float(p[2]) if p[2] is not None else None, visibility=1.0)
                    for p in smoothed_pts
                ]
                hand_landmarks = HandLandmarks(points=landmark_objs)

                # Normalized bounding box
                bounds = hand_landmarks.bounds()

                obs = HandObservation(
                    id=hand_id,
                    handedness=handedness,
                    confidence=confidence_val,
                    landmarks=hand_landmarks,
                    bounds=bounds,
                    timestamp=timestamp,
                )
                observations.append(obs)

            # Cleanup tracked hands that were not seen
            seen_ids = {obs.id for obs in observations}
            for hid in list(self._tracked_landmarks.keys()):
                if hid not in seen_ids:
                    del self._tracked_landmarks[hid]

            return observations

        except Exception as e:
            logger.error(f"Error during hand detection step: {e}")
            return []
