"""
Target Detector module for Oculens.
Defines abstract BaseDetector and high-performance FaceDetector using OpenCV.
Optimized for low-latency inference (~4-5ms) with single-target temporal association.
"""

from __future__ import annotations

import abc
import logging
import math
import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

import cv2
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class DetectionResult:
    """Normalized output from a target detector."""
    target_type: str
    bounds: Tuple[int, int, int, int]  # (x, y, w, h) in original frame pixels
    center: Tuple[int, int]            # (cx, cy) in original frame pixels
    confidence: float                  # 0.0 to 1.0
    rotation_deg: float = 0.0
    face_landmarks: Tuple[Tuple[float, float], ...] = ()


class BaseDetector(abc.ABC):
    """Abstract interface for all target detectors in Oculens."""

    @abc.abstractmethod
    def detect(
        self,
        frame: np.ndarray,
        tracked_bounds: Optional[Tuple[int, int, int, int]] = None,
    ) -> Optional[DetectionResult]:
        """
        Runs detection on an image frame with optional temporal association.
        Returns DetectionResult if target is found, otherwise None.
        """
        pass


class AsyncDetector(BaseDetector):
    """Non-blocking latest-result wrapper for CPU-heavy vision detectors."""

    def __init__(self, detector: BaseDetector, max_inference_fps: float = 12.0) -> None:
        self.detector = detector
        self.min_submit_interval = 1.0 / max(1.0, max_inference_fps)
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="oculens-face")
        self._future: Optional[Future[Optional[DetectionResult]]] = None
        self._cached: Optional[DetectionResult] = None
        self._last_submit_time = -1.0
        self._lock = threading.Lock()

    def detect(
        self,
        frame: np.ndarray,
        tracked_bounds: Optional[Tuple[int, int, int, int]] = None,
    ) -> Optional[DetectionResult]:
        now = time.perf_counter()
        with self._lock:
            if self._future is not None and self._future.done():
                try:
                    self._cached = self._future.result()
                except Exception as exc:
                    logger.warning(f"Asynchronous face detection failed: {exc}")
                    self._cached = None
                self._future = None

            if (
                self._future is None
                and (self._last_submit_time < 0.0 or now - self._last_submit_time >= self.min_submit_interval)
            ):
                self._last_submit_time = now
                self._future = self._executor.submit(
                    self.detector.detect,
                    frame.copy(),
                    tracked_bounds,
                )
            return self._cached

    def reset(self) -> None:
        with self._lock:
            self._cached = None
            self._last_submit_time = -1.0


class FaceDetector(BaseDetector):
    """
    High-performance single-face detector using OpenCV YuNet (FaceDetectorYN)
    with CascadeClassifier fallback. Employs optimized downscaled inference
    and temporal association for single-target stability.
    """

    def __init__(
        self,
        process_max_dim: int = 320,
        score_threshold: float = 0.5,
        model_path: Optional[str | Path] = None,
    ) -> None:
        self.process_max_dim = process_max_dim
        self.score_threshold = score_threshold

        self._yunet = None
        self._cascade = None
        self._last_input_size: Optional[Tuple[int, int]] = None

        # 1. Initialize modern FaceDetectorYN (YuNet)
        default_model_path = Path("assets/models/face_detection_yunet.onnx")
        chosen_path = Path(model_path) if model_path else default_model_path

        if hasattr(cv2, "FaceDetectorYN_create") and chosen_path.exists():
            try:
                self._yunet = cv2.FaceDetectorYN_create(
                    model=str(chosen_path),
                    config="",
                    input_size=(320, 320),
                    score_threshold=self.score_threshold,
                    nms_threshold=0.3,
                    top_k=1000,
                )
                logger.info(f"Initialized OpenCV FaceDetectorYN using {chosen_path}")
            except Exception as e:
                logger.warning(f"Could not initialize FaceDetectorYN: {e}")
                self._yunet = None

        # 2. Fallback to CascadeClassifier if available
        if self._yunet is None and hasattr(cv2, "CascadeClassifier") and hasattr(cv2, "data") and hasattr(cv2.data, "haarcascades"):
            cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            try:
                cascade = cv2.CascadeClassifier(cascade_path)
                if not cascade.empty():
                    self._cascade = cascade
                    logger.info("Initialized OpenCV Haar Cascade Classifier")
            except Exception as e:
                logger.warning(f"Could not initialize CascadeClassifier: {e}")
                self._cascade = None

    def detect(
        self,
        frame: np.ndarray,
        tracked_bounds: Optional[Tuple[int, int, int, int]] = None,
    ) -> Optional[DetectionResult]:
        if frame is None or frame.size == 0:
            return None

        fh, fw = frame.shape[:2]

        # Calculate optimal downscaled resolution (e.g. 320x180 for 16:9, 320x240 for 4:3)
        scale = min(1.0, float(self.process_max_dim) / max(fw, fh))
        det_w = max(32, int(round(fw * scale)))
        det_h = max(32, int(round(fh * scale)))

        # A. Execute with FaceDetectorYN (YuNet)
        if self._yunet is not None:
            try:
                # Resize for ultra-fast ~4ms inference
                if scale < 0.99:
                    det_frame = cv2.resize(frame, (det_w, det_h), interpolation=cv2.INTER_LINEAR)
                else:
                    det_frame = frame

                if self._last_input_size != (det_w, det_h):
                    self._yunet.setInputSize((det_w, det_h))
                    self._last_input_size = (det_w, det_h)

                retval, faces = self._yunet.detect(det_frame)
                if retval > 0 and faces is not None and len(faces) > 0:
                    best_face = self._select_candidate_face(faces, tracked_bounds, fw, fh, det_w, det_h)
                    if best_face is not None:
                        sx, sy, sw, sh = best_face[:4]
                        score = float(best_face[-1])

                        # Scale coordinates back to full frame
                        orig_x = int(round(sx * (fw / float(det_w))))
                        orig_y = int(round(sy * (fh / float(det_h))))
                        orig_w = int(round(sw * (fw / float(det_w))))
                        orig_h = int(round(sh * (fh / float(det_h))))

                        orig_cx = int(orig_x + orig_w / 2.0)
                        orig_cy = int(orig_y + orig_h / 2.0)

                        scale_to_original_x = fw / float(det_w)
                        scale_to_original_y = fh / float(det_h)
                        landmark_values = best_face[4:14]
                        face_landmarks = tuple(
                            (
                                float(landmark_values[index] * scale_to_original_x),
                                float(landmark_values[index + 1] * scale_to_original_y),
                            )
                            for index in range(0, min(10, len(landmark_values)), 2)
                        )
                        rotation_deg = 0.0
                        if len(face_landmarks) >= 2:
                            eye_a, eye_b = face_landmarks[0], face_landmarks[1]
                            left_eye, right_eye = sorted((eye_a, eye_b), key=lambda point: point[0])
                            rotation_deg = math.degrees(
                                math.atan2(right_eye[1] - left_eye[1], right_eye[0] - left_eye[0])
                            )

                        return DetectionResult(
                            target_type="face",
                            bounds=(orig_x, orig_y, orig_w, orig_h),
                            center=(orig_cx, orig_cy),
                            confidence=float(np.clip(score, 0.3, 0.99)),
                            rotation_deg=rotation_deg,
                            face_landmarks=face_landmarks,
                        )
            except Exception as e:
                logger.debug(f"YuNet detection exception: {e}")

        # B. Fallback to CascadeClassifier
        if self._cascade is not None:
            try:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame
                if scale < 0.99:
                    small_gray = cv2.resize(gray, (det_w, det_h), interpolation=cv2.INTER_LINEAR)
                else:
                    small_gray = gray

                faces, reject_levels, level_weights = self._cascade.detectMultiScale3(
                    small_gray,
                    scaleFactor=1.15,
                    minNeighbors=5,
                    minSize=(max(16, int(30 * scale)), max(16, int(30 * scale))),
                    outputRejectLevels=True,
                )
                if len(faces) > 0:
                    # Select best candidate
                    best_idx = 0
                    if tracked_bounds is not None:
                        # Find closest to tracked face
                        tx, ty, tw, th = tracked_bounds
                        tcx = (tx + tw / 2.0) * scale
                        tcy = (ty + th / 2.0) * scale
                        best_dist = float("inf")
                        for i, (x, y, w, h) in enumerate(faces):
                            fcx = x + w / 2.0
                            fcy = y + h / 2.0
                            d = math.hypot(fcx - tcx, fcy - tcy)
                            if d < best_dist:
                                best_dist = d
                                best_idx = i
                    else:
                        best_area = 0
                        for i, (x, y, w, h) in enumerate(faces):
                            area = w * h
                            if area > best_area:
                                best_area = area
                                best_idx = i

                    x, y, w, h = faces[best_idx]
                    orig_x = int(round(x * (fw / float(det_w))))
                    orig_y = int(round(y * (fh / float(det_h))))
                    orig_w = int(round(w * (fw / float(det_w))))
                    orig_h = int(round(h * (fh / float(det_h))))

                    raw_w = level_weights[best_idx][0] if len(level_weights) > best_idx else 3.0
                    confidence = float(np.clip(raw_w / 8.0, 0.35, 0.99))

                    return DetectionResult(
                        target_type="face",
                        bounds=(orig_x, orig_y, orig_w, orig_h),
                        center=(int(orig_x + orig_w / 2.0), int(orig_y + orig_h / 2.0)),
                        confidence=confidence,
                        rotation_deg=0.0,
                    )
            except Exception as e:
                logger.debug(f"Cascade detection exception: {e}")

        return None

    def _select_candidate_face(
        self,
        faces: np.ndarray,
        tracked_bounds: Optional[Tuple[int, int, int, int]],
        fw: int,
        fh: int,
        det_w: int,
        det_h: int,
    ) -> Optional[np.ndarray]:
        """
        Single-target temporal association: selects the candidate face that best matches
        the currently tracked face using IoU and centroid distance, or selects the primary face.
        """
        if len(faces) == 1:
            return faces[0]

        scale_x = float(det_w) / fw
        scale_y = float(det_h) / fh
        diag = math.hypot(det_w, det_h)

        if tracked_bounds is not None:
            # Match against tracked bounds
            tx, ty, tw, th = tracked_bounds
            dtx = tx * scale_x
            dty = ty * scale_y
            dtw = tw * scale_x
            dth = th * scale_y
            dtcx = dtx + dtw / 2.0
            dtcy = dty + dth / 2.0

            best_score = -1.0
            best_idx = 0

            for i in range(len(faces)):
                fx, fy, fw_box, fh_box = faces[i][:4]
                fcx = fx + fw_box / 2.0
                fcy = fy + fh_box / 2.0

                # Compute IoU
                ix1 = max(dtx, fx)
                iy1 = max(dty, fy)
                ix2 = min(dtx + dtw, fx + fw_box)
                iy2 = min(dty + dth, fy + fh_box)
                iw = max(0.0, ix2 - ix1)
                ih = max(0.0, iy2 - iy1)
                intersection = iw * ih
                union = (dtw * dth) + (fw_box * fh_box) - intersection
                iou = intersection / max(1.0, union)

                # Centroid distance score
                dist = math.hypot(fcx - dtcx, fcy - dtcy)
                proximity = max(0.0, 1.0 - (dist / max(1.0, diag * 0.5)))

                # Weighted association score
                assoc_score = 0.6 * iou + 0.4 * proximity
                if assoc_score > best_score:
                    best_score = assoc_score
                    best_idx = i

            return faces[best_idx]

        else:
            # No prior track: choose largest bounding box area
            best_area = 0.0
            best_idx = 0
            for i in range(len(faces)):
                w = faces[i][2]
                h = faces[i][3]
                area = w * h
                if area > best_area:
                    best_area = area
                    best_idx = i
            return faces[best_idx]
