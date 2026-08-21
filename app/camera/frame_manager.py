"""
Frame Manager for Oculens.
Responsible for holding the freshest frame, managing processing-resolution scaling,
and preventing stale frame backlog.
"""

from __future__ import annotations

from typing import Optional, Tuple

import cv2
import numpy as np

from app.camera.camera_manager import CameraFrame


class FrameManager:
    """Manages frame freshness and resolution scaling between capture and vision processing."""

    def __init__(self, process_width: Optional[int] = None, process_height: Optional[int] = None) -> None:
        self.process_width = process_width
        self.process_height = process_height
        self._latest_frame: Optional[CameraFrame] = None

    def update_frame(self, frame: CameraFrame) -> None:
        """Stores the freshest frame, discarding any older backlog."""
        self._latest_frame = frame

    def get_latest_frame(self) -> Optional[CameraFrame]:
        """Returns the newest available camera frame."""
        return self._latest_frame

    def get_processed_view(self, frame: Optional[CameraFrame] = None) -> Tuple[np.ndarray, float, float]:
        """
        Returns (resized_image, scale_x, scale_y) for vision processing.
        scale_x and scale_y are factors to convert from processed coordinates back to capture coordinates.
        """
        target_frame = frame if frame is not None else self._latest_frame
        if target_frame is None:
            raise ValueError("No frame available to process.")

        img = target_frame.image
        orig_h, orig_w = img.shape[:2]

        if self.process_width and self.process_height and (orig_w != self.process_width or orig_h != self.process_height):
            resized = cv2.resize(img, (self.process_width, self.process_height), interpolation=cv2.INTER_LINEAR)
            scale_x = orig_w / float(self.process_width)
            scale_y = orig_h / float(self.process_height)
            return resized, scale_x, scale_y

        return img, 1.0, 1.0

    def clear(self) -> None:
        """Clears stored frame reference."""
        self._latest_frame = None
