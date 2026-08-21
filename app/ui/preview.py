"""
Camera Preview Canvas for Oculens.
High-performance PySide6 widget rendering live video frames with aspect ratio preservation
and minimalist clean background presentation.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPaintEvent
from PySide6.QtWidgets import QWidget


class CameraCanvas(QWidget):
    """Live visual canvas maintaining aspect ratio with minimalist styling."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setMinimumSize(480, 270)

        self._image: Optional[QImage] = None
        self._status_text: str = "Initializing camera feed..."
        self._is_error: bool = False

    def update_frame(self, image: Optional[QImage]) -> None:
        """Receives new rendered frame from the pipeline and triggers paint update."""
        self._image = image
        self._is_error = False
        self.update()

    def show_error(self, message: str) -> None:
        """Displays error state message on the canvas."""
        self._image = None
        self._status_text = message
        self._is_error = True
        self.update()

    def show_placeholder(self, text: str) -> None:
        """Displays informative placeholder on canvas."""
        self._image = None
        self._status_text = text
        self._is_error = False
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        widget_w = self.width()
        widget_h = self.height()

        # Fill minimalist dark background
        bg_color = QColor(14, 16, 20)
        painter.fillRect(self.rect(), bg_color)

        if self._image is not None and not self._image.isNull():
            img_w = self._image.width()
            img_h = self._image.height()

            # Calculate centered aspect ratio bounds
            scale = min(widget_w / float(img_w), widget_h / float(img_h))
            target_w = img_w * scale
            target_h = img_h * scale
            target_x = (widget_w - target_w) / 2.0
            target_y = (widget_h - target_h) / 2.0

            target_rect = QRectF(target_x, target_y, target_w, target_h)
            source_rect = QRectF(0, 0, img_w, img_h)

            painter.drawImage(target_rect, self._image, source_rect)

        else:
            # Draw clean placeholder / error message
            if self._is_error:
                painter.setPen(QColor(240, 80, 80))
            else:
                painter.setPen(QColor(130, 145, 160))

            font = QFont("Segoe UI", 11)
            font.setBold(self._is_error)
            painter.setFont(font)

            rect_adjusted = self.rect().adjusted(20, 20, -20, -20)
            painter.drawText(rect_adjusted, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self._status_text)
