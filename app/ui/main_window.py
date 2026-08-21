"""
Main Application Window for Oculens.
Desktop Visual Laboratory shell implementing the 3-zone layout with refined dark laboratory theme,
live canvas, vision telemetry, experiment controls, debug monitoring, and shortcut guidance.
"""

from __future__ import annotations

import logging
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from app.core.application import ApplicationController
from app.core.state import CameraStatus
from app.interaction.interaction_state import GestureState, InteractionOwner, ParameterInteractionState
from app.interaction.virtual_menu import MenuState
from app.rendering.renderer import Renderer
from app.ui.controls import ControlsPanel
from app.ui.debug_panel import DebugPanel
from app.ui.preview import CameraCanvas
from app.ui.settings_dialog import SettingsDialog
from app.ui.status_panel import StatusPanel


logger = logging.getLogger(__name__)

DARK_STYLESHEET = """
QMainWindow {
    background-color: #0c0e12;
}
QWidget {
    background-color: #0c0e12;
    color: #c9d4df;
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
}
QGroupBox {
    background-color: #12151c;
    border: 1px solid #1e2430;
    border-radius: 6px;
    margin-top: 14px;
    font-weight: 700;
    font-size: 11px;
    color: #00d2ff;
    letter-spacing: 0.5px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 4px;
}
QPushButton {
    background-color: #161b24;
    border: 1px solid #232b38;
    border-radius: 4px;
    padding: 6px 12px;
    color: #c4d1dc;
    font-size: 11px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #1f2735;
    border-color: #00d2ff;
    color: #ffffff;
}
QPushButton:pressed {
    background-color: #0f131a;
}
QPushButton#primaryBtn {
    background-color: #0077a3;
    border: 1px solid #00d2ff;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#primaryBtn:hover {
    background-color: #0096cc;
}
QPushButton#expBtn {
    background-color: #141820;
    border: 1px solid #202734;
    padding: 8px 14px;
    font-size: 11px;
}
QPushButton#expBtn:checked {
    background-color: #00364d;
    border: 1px solid #00d2ff;
    color: #00d2ff;
    font-weight: 700;
}
QPushButton#debugToggleBtn:checked {
    background-color: #003d2b;
    border: 1px solid #00e676;
    color: #00e676;
}
QSlider::groove:horizontal {
    height: 4px;
    background: #1c222c;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #00d2ff;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #e2e8f0;
    border: 1px solid #00d2ff;
    width: 12px;
    margin-top: -4px;
    margin-bottom: -4px;
    border-radius: 6px;
}
QSlider::handle:horizontal:hover {
    background: #00d2ff;
}
QComboBox {
    background-color: #141820;
    border: 1px solid #232b38;
    border-radius: 4px;
    padding: 4px 8px;
    color: #d1d9e0;
    font-size: 11px;
}
QComboBox:hover {
    border-color: #00d2ff;
}
QComboBox QAbstractItemView {
    background-color: #141820;
    border: 1px solid #232b38;
    selection-background-color: #00364d;
    selection-color: #00d2ff;
}
QCheckBox {
    color: #d1d9e0;
    font-size: 11px;
}
QCheckBox::indicator {
    width: 14px;
    height: 14px;
    border: 1px solid #232b38;
    border-radius: 3px;
    background-color: #141820;
}
QCheckBox::indicator:checked {
    background-color: #00d2ff;
    border-color: #00d2ff;
}
"""


class MainWindow(QMainWindow):
    """Main desktop application window for Oculens."""

    def __init__(self, controller: ApplicationController) -> None:
        super().__init__()
        self.controller = controller

        self.setWindowTitle("Oculens — Real-Time Computer Vision Laboratory")
        self.resize(1280, 840)
        self.setMinimumSize(960, 600)
        self.setStyleSheet(DARK_STYLESHEET)

        self._last_active_experiment: str = self.controller.active_effect_name

        self._init_ui()
        self._init_shortcuts()

        # Frame pump timer running at ~60 Hz (16 ms)
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_frame_tick)


    def _init_ui(self) -> None:
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(14, 10, 14, 12)
        main_layout.setSpacing(10)

        # 1. TOP BAR
        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        top_bar.setSpacing(12)

        title_container = QHBoxLayout()
        title_container.setSpacing(6)
        app_title = QLabel("OCULENS")
        app_title.setStyleSheet("font-size: 16px; font-weight: 800; color: #00d2ff; letter-spacing: 2px;")
        sub_title = QLabel("• VISUAL LABORATORY")
        sub_title.setStyleSheet("font-size: 10px; color: #627282; font-weight: 600; letter-spacing: 1px; margin-top: 2px;")
        title_container.addWidget(app_title)
        title_container.addWidget(sub_title)
        top_bar.addLayout(title_container)

        top_bar.addSpacing(16)

        # Active experiment badge in top bar
        self.active_badge = QLabel(f"Active: {self.controller.active_effect_name}")
        self.active_badge.setStyleSheet(
            "background-color: #141b24; border: 1px solid #202b3a; border-radius: 4px; "
            "padding: 3px 8px; font-size: 11px; font-weight: 600; color: #00d2ff;"
        )
        top_bar.addWidget(self.active_badge)

        top_bar.addStretch()

        # Hand Interaction availability indicator pill (Phase 6)
        self.hand_status_pill = QLabel("○ NO HAND")
        self.hand_status_pill.setStyleSheet(
            "background-color: #1a1e26; border: 1px solid #323b49; border-radius: 4px; "
            "padding: 3px 8px; font-size: 10px; font-weight: bold; color: #768696;"
        )
        top_bar.addWidget(self.hand_status_pill)

        # Camera live indicator pill
        self.status_pill = QLabel("● LIVE")
        self.status_pill.setStyleSheet(
            "background-color: #16241a; border: 1px solid #00e676; border-radius: 4px; "
            "padding: 3px 8px; font-size: 10px; font-weight: bold; color: #00e676;"
        )
        top_bar.addWidget(self.status_pill)

        # Top bar FPS counter
        self.top_fps_label = QLabel("0.0 FPS")
        self.top_fps_label.setStyleSheet("color: #00d2ff; font-family: 'Consolas', monospace; font-weight: bold; font-size: 11px;")
        top_bar.addWidget(self.top_fps_label)


        # Camera toggle button
        self.cam_toggle_btn = QPushButton("Stop Feed [Space]")
        self.cam_toggle_btn.clicked.connect(self._on_toggle_camera)
        top_bar.addWidget(self.cam_toggle_btn)

        # Settings button
        self.settings_btn = QPushButton("⚙ Settings [S]")
        self.settings_btn.clicked.connect(self._on_open_settings)
        top_bar.addWidget(self.settings_btn)

        # Help button
        self.help_btn = QPushButton("? Shortcuts")
        self.help_btn.clicked.connect(self._show_shortcuts_dialog)
        top_bar.addWidget(self.help_btn)

        main_layout.addLayout(top_bar)

        # 2. MAIN 3-ZONE MIDDLE SECTION
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("QSplitter::handle { background-color: #141820; width: 4px; }")

        # Left: Dominant Camera Canvas
        self.canvas = CameraCanvas(splitter)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        splitter.addWidget(self.canvas)

        # Right: Vision Status & Debug Sidebar
        sidebar = QWidget(splitter)
        sidebar.setFixedWidth(280)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(8, 0, 0, 0)
        sidebar_layout.setSpacing(10)

        self.status_panel = StatusPanel(sidebar)
        sidebar_layout.addWidget(self.status_panel)

        self.debug_panel = DebugPanel(sidebar)
        self.debug_panel.debug_toggled.connect(self._on_debug_toggled)
        self.debug_panel.set_debug_state(self.controller.is_debug_enabled)
        sidebar_layout.addWidget(self.debug_panel)

        sidebar_layout.addStretch()
        splitter.addWidget(sidebar)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 1)

        main_layout.addWidget(splitter, stretch=1)

        # 3. BOTTOM EXPERIMENT CONTROLS
        self.controls_panel = ControlsPanel(self)
        self.controls_panel.set_experiments(
            self.controller.get_available_effects(),
            self.controller.active_effect_name,
        )
        self.controls_panel.update_parameters(self.controller.get_active_effect_parameters())
        self.controls_panel.experiment_changed.connect(self._on_experiment_switched)
        self.controls_panel.parameter_changed.connect(self._on_parameter_changed)
        self.controls_panel.reset_clicked.connect(self._on_reset_clicked)

        # Phase 10 Spatial Lab Object Toolbar signals
        self.controls_panel.add_portal_clicked.connect(self._on_add_portal)
        self.controls_panel.add_control_clicked.connect(self._on_add_control)
        self.controls_panel.delete_selected_clicked.connect(self._on_delete_selected)
        self.controls_panel.reset_lab_clicked.connect(self._on_reset_lab)
        self.controls_panel.preset_selected.connect(self._on_preset_selected)

        main_layout.addWidget(self.controls_panel)


    def _init_shortcuts(self) -> None:
        """Configures keyboard shortcuts for fast laboratory interaction."""
        # D: Toggle debug overlay
        self.shortcut_debug = QShortcut(QKeySequence(Qt.Key.Key_D), self)
        self.shortcut_debug.activated.connect(self._toggle_debug_shortcut)

        # Space: Start / Stop camera
        self.shortcut_space = QShortcut(QKeySequence(Qt.Key.Key_Space), self)
        self.shortcut_space.activated.connect(self._on_toggle_camera)

        # R: Reset experiment
        self.shortcut_reset = QShortcut(QKeySequence(Qt.Key.Key_R), self)
        self.shortcut_reset.activated.connect(self._on_reset_clicked)

        # S: Open settings
        self.shortcut_settings = QShortcut(QKeySequence(Qt.Key.Key_S), self)
        self.shortcut_settings.activated.connect(self._on_open_settings)

        # ? / F1: Show shortcuts guide
        self.shortcut_help1 = QShortcut(QKeySequence(Qt.Key.Key_Question), self)
        self.shortcut_help1.activated.connect(self._show_shortcuts_dialog)
        self.shortcut_help2 = QShortcut(QKeySequence(Qt.Key.Key_F1), self)
        self.shortcut_help2.activated.connect(self._show_shortcuts_dialog)

        # Quick experiment switching shortcuts
        effects = self.controller.get_available_effects()
        for idx, effect_name in enumerate(effects):
            if idx < 9:
                sc_key = str(idx + 1)
            elif idx == 9:
                sc_key = "0"
            elif idx == 10:
                sc_key = "P"
            else:
                continue

            sc = QShortcut(QKeySequence(sc_key), self)
            sc.activated.connect(lambda n=effect_name: self._on_experiment_switched(n))

    def start_pipeline(self) -> None:
        """Starts the vision pipeline and starts the frame timer."""
        success = self.controller.start()
        self._update_camera_ui_state(success)
        self._timer.start()

    def _update_camera_ui_state(self, is_running: bool) -> None:
        if is_running:
            self.status_pill.setText("● LIVE")
            self.status_pill.setStyleSheet(
                "background-color: #16241a; border: 1px solid #00e676; border-radius: 4px; "
                "padding: 3px 8px; font-size: 10px; font-weight: bold; color: #00e676;"
            )
            self.cam_toggle_btn.setText("Stop Feed [Space]")
        else:
            state = self.controller.runtime_state
            if state.camera_status == CameraStatus.ERROR:
                self.status_pill.setText("× CAMERA ERROR")
                self.status_pill.setStyleSheet(
                    "background-color: #2b1717; border: 1px solid #ff3d71; border-radius: 4px; "
                    "padding: 3px 8px; font-size: 10px; font-weight: bold; color: #ff3d71;"
                )
                err_msg = state.error_message or "Camera device could not be opened."
                self.canvas.show_error(f"Camera Device Unavailable\n\n{err_msg}\n\nPress [Settings] to select another device or retry.")
            else:
                self.status_pill.setText("○ PAUSED")
                self.status_pill.setStyleSheet(
                    "background-color: #20242c; border: 1px solid #5a6878; border-radius: 4px; "
                    "padding: 3px 8px; font-size: 10px; font-weight: bold; color: #8c9ba8;"
                )
                self.canvas.show_placeholder("Optical Feed Paused\n\nPress [Space] or [Start Feed] to resume live camera pipeline.")
            self.cam_toggle_btn.setText("Start Feed [Space]")

    def _on_frame_tick(self) -> None:
        """Tick event executing one step of the pipeline and updating display."""
        frame_bgr = self.controller.step()
        state = self.controller.runtime_state

        if frame_bgr is not None:
            qimg = Renderer.to_qimage(frame_bgr)
            self.canvas.update_frame(qimg)
        else:
            if state.camera_status == CameraStatus.ERROR:
                self._update_camera_ui_state(False)

        # Update HUD and telemetry panels
        self.top_fps_label.setText(f"{state.measured_fps:.1f} FPS")
        self.status_panel.update_status(state, self.controller.pipeline.last_target)
        self.debug_panel.update_metrics(state)

        # Update Hand Interaction Status Pill in top bar
        inter_state = state.interaction_state
        if inter_state is not None and inter_state.hands:
            if inter_state.owner == InteractionOwner.PARAMETER and inter_state.active_parameter_id:
                val_txt = f"{inter_state.active_parameter_value:.2f}" if inter_state.active_parameter_value is not None else ""
                self.hand_status_pill.setText(f"🖐 GRAB: {inter_state.active_parameter_id.upper()} ({val_txt})")
                self.hand_status_pill.setStyleSheet(
                    "background-color: #123322; border: 1px solid #00ff8c; border-radius: 4px; "
                    "padding: 3px 8px; font-size: 10px; font-weight: bold; color: #00ff8c;"
                )
            elif inter_state.menu_state != MenuState.HIDDEN:
                self.hand_status_pill.setText(f"● MENU {inter_state.menu_state.value.upper()}")
                self.hand_status_pill.setStyleSheet(
                    "background-color: #12283a; border: 1px solid #00d2ff; border-radius: 4px; "
                    "padding: 3px 8px; font-size: 10px; font-weight: bold; color: #00d2ff;"
                )
            elif inter_state.active_parameter_id and inter_state.parameter_state == ParameterInteractionState.HOVER:
                self.hand_status_pill.setText(f"● HOVER: {inter_state.active_parameter_id.upper()}")
                self.hand_status_pill.setStyleSheet(
                    "background-color: #1a2c3a; border: 1px solid #00d2ff; border-radius: 4px; "
                    "padding: 3px 8px; font-size: 10px; font-weight: bold; color: #00d2ff;"
                )
            elif inter_state.gesture == GestureState.PINCHED:
                self.hand_status_pill.setText("🤏 PINCHED")
                self.hand_status_pill.setStyleSheet(
                    "background-color: #2e2612; border: 1px solid #ffd600; border-radius: 4px; "
                    "padding: 3px 8px; font-size: 10px; font-weight: bold; color: #ffd600;"
                )
            else:
                self.hand_status_pill.setText("● HAND READY")
                self.hand_status_pill.setStyleSheet(
                    "background-color: #14281c; border: 1px solid #00e676; border-radius: 4px; "
                    "padding: 3px 8px; font-size: 10px; font-weight: bold; color: #00e676;"
                )
        else:
            self.hand_status_pill.setText("○ NO HAND")
            self.hand_status_pill.setStyleSheet(
                "background-color: #1a1e26; border: 1px solid #323b49; border-radius: 4px; "
                "padding: 3px 8px; font-size: 10px; font-weight: bold; color: #768696;"
            )

        # Synchronize desktop controls if active effect changed via gesture
        if state.active_experiment != self._last_active_experiment:
            self._last_active_experiment = state.active_experiment
            self.active_badge.setText(f"Active: {state.active_experiment}")
            self.controls_panel.set_experiments(
                self.controller.get_available_effects(),
                state.active_experiment,
            )
            self.controls_panel.update_parameters(self.controller.get_active_effect_parameters())
        else:
            # Synchronize parameter values in real time if changed via spatial interaction
            if inter_state is not None and inter_state.owner == InteractionOwner.PARAMETER:
                self.controls_panel.sync_values(self.controller.get_active_effect_parameters())


    def _on_toggle_camera(self) -> None:
        if self.controller.pipeline.camera_manager.is_running:
            self.controller.stop()
            self._update_camera_ui_state(False)
        else:
            success = self.controller.start()
            self._update_camera_ui_state(success)

    def _on_experiment_switched(self, name: str) -> None:
        self.controller.set_active_effect(name)
        self.active_badge.setText(f"Active: {name}")
        self.controls_panel.set_experiments(
            self.controller.get_available_effects(),
            name,
        )
        self.controls_panel.update_parameters(self.controller.get_active_effect_parameters())

    def _on_parameter_changed(self, param_name: str, value: object) -> None:
        self.controller.set_effect_parameter(param_name, value)

    def _on_reset_clicked(self) -> None:
        self.controller.reset_active_effect()
        self.controls_panel.update_parameters(self.controller.get_active_effect_parameters())

    def _on_add_portal(self) -> None:
        self.controller.add_spatial_portal()

    def _on_add_control(self) -> None:
        # Adds an interactive spatial slider mapped to the active effect parameter
        params = self.controller.get_active_effect_parameters()
        if params:
            first_p = params[0]
            self.controller.add_spatial_control(
                name=first_p.name,
                label=first_p.label,
                min_val=first_p.min_val or 0.0,
                max_val=first_p.max_val or 2.0,
                default_val=first_p.default if isinstance(first_p.default, (int, float)) else 1.0,
            )
        else:
            self.controller.add_spatial_control(
                name="intensity",
                label="Intensity",
                min_val=0.0,
                max_val=2.0,
                default_val=1.0,
            )

    def _on_delete_selected(self) -> None:
        self.controller.delete_selected_spatial_object()

    def _on_reset_lab(self) -> None:
        self.controller.reset_spatial_world()

    def _on_preset_selected(self, preset_name: str) -> None:
        self.controller.load_spatial_preset(preset_name)


    def _on_debug_toggled(self, enabled: bool) -> None:
        self.controller.set_debug_enabled(enabled)

    def _toggle_debug_shortcut(self) -> None:
        new_state = not self.controller.is_debug_enabled
        self.controller.set_debug_enabled(new_state)
        self.debug_panel.set_debug_state(new_state)

    def _on_open_settings(self) -> None:
        cam_cfg = self.controller.config.camera
        dlg = SettingsDialog(
            current_device=cam_cfg.device_index,
            current_width=cam_cfg.width,
            current_height=cam_cfg.height,
            current_fps=cam_cfg.target_fps,
            parent=self,
        )
        if dlg.exec():
            dev_id, w, h, fps = dlg.get_settings()
            success = self.controller.configure_camera(dev_id, w, h, fps)
            self._update_camera_ui_state(success)

    def _show_shortcuts_dialog(self) -> None:
        """Displays shortcut guidance modal."""
        dlg = QDialog(self)
        dlg.setWindowTitle("Laboratory Keyboard Shortcuts")
        dlg.setFixedSize(360, 300)

        layout = QVBoxLayout(dlg)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)

        title = QLabel("Keyboard Navigation")
        title.setStyleSheet("font-size: 14px; font-weight: bold; color: #00d2ff;")
        layout.addWidget(title)

        grid = QGridLayout()
        grid.setVerticalSpacing(8)
        grid.setHorizontalSpacing(12)

        shortcuts = [
            ("Space", "Start / Pause live camera feed"),
            ("D", "Toggle technical debug HUD overlay"),
            ("R", "Reset active experiment parameters"),
            ("S", "Open camera & hardware settings"),
            ("1 – 6", "Full-Frame experiments (Original to Signature)"),
            ("7 – 0 / P", "Hand-Portal experiments (Original to Signature Portal)"),
            ("? / F1", "Open this shortcut reference guide"),
        ]

        for row, (key, desc) in enumerate(shortcuts):
            key_lbl = QLabel(key)
            key_lbl.setStyleSheet(
                "background-color: #1c232e; border: 1px solid #2d3848; border-radius: 3px; "
                "padding: 2px 6px; font-family: 'Consolas', monospace; font-size: 11px; font-weight: bold; color: #00d2ff;"
            )
            key_lbl.setFixedWidth(70)
            desc_lbl = QLabel(desc)
            desc_lbl.setStyleSheet("color: #d1d9e0; font-size: 11px;")
            grid.addWidget(key_lbl, row, 0)
            grid.addWidget(desc_lbl, row, 1)

        layout.addLayout(grid)
        layout.addStretch()

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dlg.accept)
        layout.addWidget(close_btn)

        dlg.exec()

    def closeEvent(self, event) -> None:
        self._timer.stop()
        self.controller.shutdown()
        event.accept()
