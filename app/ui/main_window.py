"""Camera-first desktop shell for the Oculens gesture showcase."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.core.application import ApplicationController
from app.core.state import CameraStatus
from app.rendering.renderer import Renderer
from app.ui.preview import CameraCanvas
from app.ui.settings_dialog import SettingsDialog


SHOWCASE_STYLESHEET = """
QMainWindow, QWidget { background: #090909; color: #f1f1f1; font-family: Arial, sans-serif; }
QWidget#topBar { background: #0d0d0d; border-bottom: 1px solid #242424; }
QLabel#brand { color: #ffffff; font-size: 14px; font-weight: 800; letter-spacing: 3px; }
QLabel#filterName { color: #d8d8d8; font-size: 11px; font-weight: 600; }
QLabel#status { color: #a8a8a8; font-size: 10px; }
QPushButton {
    background: #151515; border: 1px solid #303030; border-radius: 5px;
    color: #dddddd; padding: 6px 11px; font-size: 10px;
}
QPushButton:hover { background: #222222; border-color: #666666; color: #ffffff; }
QPushButton:pressed { background: #080808; }
"""


class MainWindow(QMainWindow):
    """Minimal live-camera experience controlled primarily with hand gestures."""

    def __init__(self, controller: ApplicationController) -> None:
        super().__init__()
        self.controller = controller
        self.setWindowTitle("Oculens")
        self.resize(1280, 760)
        self.setMinimumSize(800, 520)
        self.setStyleSheet(SHOWCASE_STYLESHEET)

        self._init_ui()
        self._init_shortcuts()

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_frame_tick)

    @staticmethod
    def _display_effect_name(name: str) -> str:
        return name.removeprefix("Portal ")

    def _init_ui(self) -> None:
        root = QWidget(self)
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        top_bar = QWidget(root)
        top_bar.setObjectName("topBar")
        top_bar.setFixedHeight(52)
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(18, 0, 14, 0)
        top_layout.setSpacing(10)

        brand = QLabel("OCULENS", top_bar)
        brand.setObjectName("brand")
        top_layout.addWidget(brand)

        self.active_badge = QLabel(self._display_effect_name(self.controller.active_effect_name).upper(), top_bar)
        self.active_badge.setObjectName("filterName")
        top_layout.addSpacing(12)
        top_layout.addWidget(self.active_badge)
        top_layout.addStretch()

        self.hand_status_pill = QLabel("SHOW BOTH HANDS", top_bar)
        self.hand_status_pill.setObjectName("status")
        top_layout.addWidget(self.hand_status_pill)

        self.top_fps_label = QLabel("0 FPS", top_bar)
        self.top_fps_label.setObjectName("status")
        top_layout.addWidget(self.top_fps_label)

        self.cam_toggle_btn = QPushButton("Pause", top_bar)
        self.cam_toggle_btn.clicked.connect(self._on_toggle_camera)
        top_layout.addWidget(self.cam_toggle_btn)

        settings_btn = QPushButton("Settings", top_bar)
        settings_btn.clicked.connect(self._on_open_settings)
        top_layout.addWidget(settings_btn)

        exit_btn = QPushButton("Exit", top_bar)
        exit_btn.clicked.connect(self.close)
        top_layout.addWidget(exit_btn)

        self.canvas = CameraCanvas(root)
        layout.addWidget(top_bar)
        layout.addWidget(self.canvas, stretch=1)

    def _init_shortcuts(self) -> None:
        bindings = [
            (Qt.Key.Key_Space, self._on_toggle_camera),
            (Qt.Key.Key_D, self._toggle_debug_shortcut),
            (Qt.Key.Key_S, self._on_open_settings),
            (Qt.Key.Key_R, self._on_reset_clicked),
            (Qt.Key.Key_F1, self._show_shortcuts_dialog),
            (Qt.Key.Key_Escape, self.close),
        ]
        self._shortcuts = []
        for key, callback in bindings:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.activated.connect(callback)
            self._shortcuts.append(shortcut)

    def start_pipeline(self) -> None:
        success = self.controller.start()
        self._update_camera_ui_state(success)
        self._timer.start()

    def _update_camera_ui_state(self, is_running: bool) -> None:
        if is_running:
            self.cam_toggle_btn.setText("Pause")
            return

        self.cam_toggle_btn.setText("Start")
        state = self.controller.runtime_state
        if state.camera_status == CameraStatus.ERROR:
            message = state.error_message or "Camera device could not be opened."
            self.canvas.show_error(f"Camera unavailable\n\n{message}\n\nOpen Settings to choose another camera.")
        else:
            self.canvas.show_placeholder("Camera paused\n\nPress Space to resume")

    def _on_frame_tick(self) -> None:
        frame_bgr = self.controller.step()
        state = self.controller.runtime_state

        if frame_bgr is not None:
            self.canvas.update_frame(Renderer.to_qimage(frame_bgr))
        elif state.camera_status == CameraStatus.ERROR:
            self._update_camera_ui_state(False)

        self.top_fps_label.setText(f"{state.measured_fps:.0f} FPS")
        self.active_badge.setText(self._display_effect_name(state.active_experiment).upper())

        interaction = state.interaction_state
        hand_count = len(interaction.hands) if interaction is not None else 0
        if hand_count >= 2:
            self.hand_status_pill.setText("READY  •  LEFT ‹  › RIGHT")
        elif hand_count == 1:
            self.hand_status_pill.setText("SHOW SECOND HAND")
        else:
            self.hand_status_pill.setText("SHOW BOTH HANDS")

    def _on_toggle_camera(self) -> None:
        if self.controller.pipeline.camera_manager.is_running:
            self.controller.stop()
            self._update_camera_ui_state(False)
        else:
            self._update_camera_ui_state(self.controller.start())

    def _on_open_settings(self) -> None:
        camera = self.controller.config.camera
        dialog = SettingsDialog(
            current_device=camera.device_index,
            current_width=camera.width,
            current_height=camera.height,
            current_fps=camera.target_fps,
            parent=self,
        )
        if dialog.exec():
            device, width, height, fps = dialog.get_settings()
            self._update_camera_ui_state(self.controller.configure_camera(device, width, height, fps))

    def _toggle_debug_shortcut(self) -> None:
        self.controller.set_debug_enabled(not self.controller.is_debug_enabled)

    def _on_reset_clicked(self) -> None:
        self.controller.reset_active_effect()

    def _show_shortcuts_dialog(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Oculens controls")
        dialog.setFixedSize(390, 245)
        layout = QVBoxLayout(dialog)
        grid = QGridLayout()
        controls = [
            ("Left-hand pinch", "Previous filter"),
            ("Right-hand pinch", "Next filter"),
            ("Space", "Pause or resume camera"),
            ("D", "Technical debug overlay"),
            ("S", "Camera settings"),
            ("Esc", "Exit"),
        ]
        for row, (control, action) in enumerate(controls):
            grid.addWidget(QLabel(control), row, 0)
            grid.addWidget(QLabel(action), row, 1)
        layout.addLayout(grid)
        close_button = QPushButton("Close")
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button)
        dialog.exec()

    # Compatibility hooks retained for existing integrations; they are no
    # longer visible in the camera-first interface.
    def _on_experiment_switched(self, name: str) -> None:
        if self.controller.set_active_effect(name):
            self.controller.pipeline.filter_carousel.set_current(name)

    def _on_add_portal(self) -> None:
        self.controller.add_spatial_portal()

    def _on_add_control(self) -> None:
        self.controller.add_spatial_control(name="intensity", label="Intensity")

    def _on_delete_selected(self) -> None:
        self.controller.delete_selected_spatial_object()

    def _on_reset_lab(self) -> None:
        self.controller.reset_spatial_world()

    def _on_preset_selected(self, preset_name: str) -> None:
        self.controller.load_spatial_preset(preset_name)

    def closeEvent(self, event) -> None:
        self._timer.stop()
        self.controller.shutdown()
        event.accept()
