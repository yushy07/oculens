"""
Settings Dialog for Oculens.
Allows configuration of camera device, resolution, and target FPS.
"""

from __future__ import annotations

from typing import Optional, Tuple

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.camera.camera_manager import CameraManager


class SettingsDialog(QDialog):
    """Modal dialog for camera and hardware configuration."""

    def __init__(
        self,
        current_device: int = 0,
        current_width: int = 1280,
        current_height: int = 720,
        current_fps: int = 60,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Camera & Hardware Settings — Oculens")
        self.setFixedSize(380, 240)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)

        self._selected_device = current_device
        self._selected_width = current_width
        self._selected_height = current_height
        self._selected_fps = current_fps

        self._init_ui(current_device, current_width, current_height, current_fps)

    def _init_ui(self, current_device: int, current_w: int, current_h: int, current_fps: int) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(14)

        title = QLabel("Hardware Configuration")
        title.setStyleSheet("font-size: 14px; font-weight: bold; color: #00d2ff;")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(10)

        # Camera device combo
        self.device_combo = QComboBox()
        available_devices = CameraManager.discover_cameras(max_probe=4)
        if not available_devices:
            available_devices = [0]

        for dev_id in available_devices:
            self.device_combo.addItem(f"Camera Device {dev_id}", dev_id)

        idx = self.device_combo.findData(current_device)
        if idx >= 0:
            self.device_combo.setCurrentIndex(idx)
        form.addRow("Video Device:", self.device_combo)

        # Resolution combo
        self.res_combo = QComboBox()
        resolutions = [
            ("1280 × 720 (HD - 16:9)", 1280, 720),
            ("1920 × 1080 (FHD - 16:9)", 1920, 1080),
            ("960 × 540 (qHD - 16:9)", 960, 540),
            ("640 × 480 (VGA - 4:3)", 640, 480),
        ]
        for label, w, h in resolutions:
            self.res_combo.addItem(label, (w, h))

        current_res_match = False
        for i in range(self.res_combo.count()):
            rw, rh = self.res_combo.itemData(i)
            if rw == current_w and rh == current_h:
                self.res_combo.setCurrentIndex(i)
                current_res_match = True
                break
        if not current_res_match:
            self.res_combo.insertItem(0, f"{current_w} × {current_h} (Custom)", (current_w, current_h))
            self.res_combo.setCurrentIndex(0)
        form.addRow("Capture Resolution:", self.res_combo)

        # FPS combo
        self.fps_combo = QComboBox()
        for fps in [60, 30, 24]:
            self.fps_combo.addItem(f"{fps} FPS", fps)
        fps_idx = self.fps_combo.findData(current_fps)
        if fps_idx >= 0:
            self.fps_combo.setCurrentIndex(fps_idx)
        form.addRow("Target FPS:", self.fps_combo)

        layout.addLayout(form)
        layout.addStretch()

        # Action buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        apply_btn = QPushButton("Apply Settings")
        apply_btn.setObjectName("primaryBtn")
        apply_btn.clicked.connect(self._on_apply)
        btn_layout.addWidget(apply_btn)

        layout.addLayout(btn_layout)

    def _on_apply(self) -> None:
        self._selected_device = int(self.device_combo.currentData())
        w, h = self.res_combo.currentData()
        self._selected_width = int(w)
        self._selected_height = int(h)
        self._selected_fps = int(self.fps_combo.currentData())
        self.accept()

    def get_settings(self) -> Tuple[int, int, int, int]:
        """Returns (device_index, width, height, fps)."""
        return (self._selected_device, self._selected_width, self._selected_height, self._selected_fps)
