"""
Performance & Debug Panel for Oculens.
Exposes measured real-time FPS, total frame time, per-stage breakdown, and debug overlay toggles.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.core.state import RuntimeState


class DebugPanel(QWidget):
    """Performance metrics and debug overlay configuration panel."""

    debug_toggled = Signal(bool)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        group = QGroupBox("PERFORMANCE PROFILER")
        group.setObjectName("debugGroup")
        group_layout = QGridLayout(group)
        group_layout.setContentsMargins(12, 12, 12, 12)
        group_layout.setVerticalSpacing(5)
        group_layout.setHorizontalSpacing(10)

        # Row 0: FPS
        lbl_fps = QLabel("Framerate")
        lbl_fps.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_fps = QLabel("0.0 FPS")
        self.val_fps.setStyleSheet("color: #00d2ff; font-weight: bold; font-family: 'Consolas', monospace; font-size: 12px;")
        group_layout.addWidget(lbl_fps, 0, 0)
        group_layout.addWidget(self.val_fps, 0, 1)

        # Row 1: Total Frame Time
        lbl_ft = QLabel("Total Latency")
        lbl_ft.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_ft = QLabel("0.0 ms")
        self.val_ft.setStyleSheet("color: #e1e7ec; font-family: 'Consolas', monospace; font-size: 11px;")
        group_layout.addWidget(lbl_ft, 1, 0)
        group_layout.addWidget(self.val_ft, 1, 1)

        # Row 2: Capture Timing
        lbl_cap = QLabel("  ├ Capture")
        lbl_cap.setStyleSheet("color: #617080; font-size: 10px;")
        self.val_cap = QLabel("0.0 ms")
        self.val_cap.setStyleSheet("color: #8fa0b2; font-family: 'Consolas', monospace; font-size: 10px;")
        group_layout.addWidget(lbl_cap, 2, 0)
        group_layout.addWidget(self.val_cap, 2, 1)

        # Row 3: Detection Timing
        lbl_det = QLabel("  ├ Detect/Track")
        lbl_det.setStyleSheet("color: #617080; font-size: 10px;")
        self.val_det = QLabel("0.0 ms")
        self.val_det.setStyleSheet("color: #8fa0b2; font-family: 'Consolas', monospace; font-size: 10px;")
        group_layout.addWidget(lbl_det, 3, 0)
        group_layout.addWidget(self.val_det, 3, 1)

        # Row 4: Effect Timing
        lbl_eff = QLabel("  ├ Effect")
        lbl_eff.setStyleSheet("color: #617080; font-size: 10px;")
        self.val_eff = QLabel("0.0 ms")
        self.val_eff.setStyleSheet("color: #8fa0b2; font-family: 'Consolas', monospace; font-size: 10px;")
        group_layout.addWidget(lbl_eff, 4, 0)
        group_layout.addWidget(self.val_eff, 4, 1)

        # Row 5: Render Timing
        lbl_rnd = QLabel("  └ Render")
        lbl_rnd.setStyleSheet("color: #617080; font-size: 10px;")
        self.val_rnd = QLabel("0.0 ms")
        self.val_rnd.setStyleSheet("color: #8fa0b2; font-family: 'Consolas', monospace; font-size: 10px;")
        group_layout.addWidget(lbl_rnd, 5, 0)
        group_layout.addWidget(self.val_rnd, 5, 1)

        # Debug Overlay Toggle Button
        self.toggle_debug_btn = QPushButton("Toggle Debug HUD [D]")
        self.toggle_debug_btn.setCheckable(True)
        self.toggle_debug_btn.setObjectName("debugToggleBtn")
        self.toggle_debug_btn.toggled.connect(self._on_debug_toggled)
        group_layout.addWidget(self.toggle_debug_btn, 6, 0, 1, 2)

        layout.addWidget(group)

    def _on_debug_toggled(self, checked: bool) -> None:
        self.toggle_debug_btn.setText("HUD: Active [D]" if checked else "Toggle Debug HUD [D]")
        self.debug_toggled.emit(checked)

    def set_debug_state(self, enabled: bool) -> None:
        self.toggle_debug_btn.blockSignals(True)
        self.toggle_debug_btn.setChecked(enabled)
        self.toggle_debug_btn.setText("HUD: Active [D]" if enabled else "Toggle Debug HUD [D]")
        self.toggle_debug_btn.blockSignals(False)

    def update_metrics(self, runtime_state: RuntimeState) -> None:
        """Updates UI labels with current FPS and stage timings."""
        self.val_fps.setText(f"{runtime_state.measured_fps:.1f} FPS")

        # Color-code FPS based on 60 Hz budget
        if runtime_state.measured_fps >= 50.0:
            self.val_fps.setStyleSheet("color: #00e676; font-weight: bold; font-family: 'Consolas', monospace; font-size: 12px;")
        elif runtime_state.measured_fps >= 28.0:
            self.val_fps.setStyleSheet("color: #00d2ff; font-weight: bold; font-family: 'Consolas', monospace; font-size: 12px;")
        else:
            self.val_fps.setStyleSheet("color: #ff9100; font-weight: bold; font-family: 'Consolas', monospace; font-size: 12px;")

        t = runtime_state.timings
        self.val_ft.setText(f"{t.total_frame_ms:.1f} ms")
        self.val_cap.setText(f"{t.capture_ms:.1f} ms")
        self.val_det.setText(f"{(t.detection_ms + t.tracking_ms):.1f} ms")
        self.val_eff.setText(f"{t.effect_ms:.1f} ms")
        self.val_rnd.setText(f"{t.render_ms:.1f} ms")
