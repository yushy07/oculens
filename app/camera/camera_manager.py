"""
Camera Manager for Oculens.
Handles device probing, initialization, frame capture, resolution configuration,
and safe resource release.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import List, Optional, Tuple

import cv2
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class CameraFrame:
    image: np.ndarray
    timestamp: float = 0.0
    frame_id: int = 0
    width: int = 640
    height: int = 480

    def __post_init__(self) -> None:
        if self.image is not None and hasattr(self.image, "shape") and len(self.image.shape) >= 2:
            self.height, self.width = self.image.shape[:2]


class CameraManager:
    """Manages physical video capture devices using OpenCV."""

    def __init__(self, device_index: int = 0, width: int = 1280, height: int = 720, target_fps: int = 60) -> None:
        self.device_index = device_index
        self.requested_width = width
        self.requested_height = height
        self.target_fps = target_fps

        self._cap: Optional[cv2.VideoCapture] = None
        self._frame_counter: int = 0
        self._is_running: bool = False
        self._last_error: Optional[str] = None

    @staticmethod
    def discover_cameras(max_probe: int = 4) -> List[int]:
        """Probes video device indices to discover connected cameras."""
        available_devices: List[int] = []
        for idx in range(max_probe):
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW if hasattr(cv2, "CAP_DSHOW") else cv2.CAP_ANY)
            if cap.isOpened():
                ret, _ = cap.read()
                if ret:
                    available_devices.append(idx)
                cap.release()
        return available_devices

    def start(self) -> bool:
        """Opens and initializes the selected camera device."""
        self.stop()
        self._last_error = None
        try:
            # Use CAP_DSHOW on Windows for fast startup if available
            backend = cv2.CAP_DSHOW if hasattr(cv2, "CAP_DSHOW") else cv2.CAP_ANY
            self._cap = cv2.VideoCapture(self.device_index, backend)

            if not self._cap.isOpened():
                # Fallback to default backend
                self._cap = cv2.VideoCapture(self.device_index)

            if not self._cap.isOpened():
                self._last_error = f"Cannot open camera device {self.device_index}"
                logger.error(self._last_error)
                self._cap = None
                self._is_running = False
                return False

            # Configure resolution and FPS
            # MJPG is commonly required for 720p/60 capture on Windows webcams;
            # unsupported properties are safely ignored by OpenCV backends.
            if hasattr(cv2, "VideoWriter_fourcc"):
                self._cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.requested_width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.requested_height)
            self._cap.set(cv2.CAP_PROP_FPS, self.target_fps)
            # This camera's automatic low-light exposure drops capture to
            # 15 FPS even while reporting 60. A 1/30-ish exposure restores
            # the device's measured 30 FPS ceiling on DirectShow.
            if backend == cv2.CAP_DSHOW and self.target_fps >= 30 and hasattr(cv2, "CAP_PROP_EXPOSURE"):
                self._cap.set(cv2.CAP_PROP_EXPOSURE, -5)

            # Test frame read
            ret, frame = self._cap.read()
            if not ret or frame is None:
                self._last_error = f"Camera device {self.device_index} opened but failed to read initial frame."
                logger.error(self._last_error)
                self.stop()
                return False

            self._is_running = True
            self._frame_counter = 0
            logger.info(f"Camera {self.device_index} started. Actual size: {frame.shape[1]}x{frame.shape[0]}")
            return True
        except Exception as e:
            self._last_error = f"Exception opening camera {self.device_index}: {e}"
            logger.exception(self._last_error)
            self.stop()
            return False

    def read_frame(self) -> Optional[CameraFrame]:
        """Reads the newest frame from the camera."""
        if not self._is_running or self._cap is None or not self._cap.isOpened():
            return None

        try:
            ret, image = self._cap.read()
            if not ret or image is None:
                self._last_error = "Failed to capture frame from active camera."
                logger.warning(self._last_error)
                return None

            now = time.perf_counter()
            self._frame_counter += 1
            h, w = image.shape[:2]

            return CameraFrame(
                image=image,
                timestamp=now,
                frame_id=self._frame_counter,
                width=w,
                height=h,
            )
        except Exception as e:
            self._last_error = f"Error reading frame: {e}"
            logger.exception(self._last_error)
            return None

    def stop(self) -> None:
        """Safely stops and releases the camera device."""
        self._is_running = False
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception as e:
                logger.warning(f"Error releasing camera: {e}")
            finally:
                self._cap = None

    @property
    def is_running(self) -> bool:
        return self._is_running and self._cap is not None and self._cap.isOpened()

    @property
    def last_error(self) -> Optional[str]:
        return self._last_error

    def get_actual_resolution(self) -> Tuple[int, int]:
        """Returns (width, height) of current camera capture."""
        if self._cap is not None and self._cap.isOpened():
            w = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            return (w, h)
        return (0, 0)
