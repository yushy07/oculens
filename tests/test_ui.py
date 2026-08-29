"""
Unit tests for PySide6 UI components, panels, dialogs, and ApplicationController.
Runs in headless offscreen Qt environment.
"""

import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"

import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage

from app.core.application import ApplicationController
from app.core.state import RuntimeState, TrackingState, MotionState, StageTimings
from app.effects.base import EffectParameter
from app.ui.main_window import MainWindow
from app.ui.controls import ControlsPanel
from app.ui.status_panel import StatusPanel
from app.ui.debug_panel import DebugPanel
from app.ui.preview import CameraCanvas
from app.ui.settings_dialog import SettingsDialog
from app.vision.scene import TargetState


@pytest.fixture(scope="session")
def qapp():
    """Provides a shared QApplication instance for headless Qt tests."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_application_controller(qapp, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ctrl = ApplicationController()
    assert ctrl.runtime_state is not None
    assert len(ctrl.get_available_effects()) >= 12
    # Startup restores the effect persisted in the loaded configuration.
    assert ctrl.active_effect_name == ctrl.config.effects.active_effect

    # Effect switching
    assert ctrl.set_active_effect("Signature") is True
    assert ctrl.active_effect_name == "Signature Effect"
    assert ctrl.set_active_effect("Unknown") is False

    # Parameter access & modification
    params = ctrl.get_active_effect_parameters()
    assert len(params) > 0
    ctrl.set_effect_parameter(params[0].name, 0.9)
    ctrl.reset_active_effect()

    # Debug toggle
    ctrl.set_debug_enabled(True)
    assert ctrl.is_debug_enabled is True
    ctrl.set_debug_enabled(False)
    assert ctrl.is_debug_enabled is False

    # Spatial World Management (starts with 1 default portal)
    init_count = len(ctrl.spatial_world.objects)
    assert init_count == 1

    p_id = ctrl.add_spatial_portal("Signature Portal")
    assert p_id is not None
    assert len(ctrl.spatial_world.objects) == init_count + 1

    c_id = ctrl.add_spatial_control(name="glow_intensity", label="Glow", min_val=0.0, max_val=2.0, default_val=0.5)
    assert c_id is not None
    assert len(ctrl.spatial_world.objects) == init_count + 2

    # Select & Delete
    ctrl.spatial_world.set_active_object(p_id)
    del_id = ctrl.delete_selected_spatial_object()
    assert del_id == p_id
    assert len(ctrl.spatial_world.objects) == init_count + 1

    # Presets & Reset
    ctrl.load_spatial_preset("DUAL PORTAL")
    assert len(ctrl.spatial_world.objects) == 2
    ctrl.reset_spatial_world()
    assert len(ctrl.spatial_world.objects) == 0

    ctrl.shutdown()


def test_controls_panel(qapp):
    panel = ControlsPanel()
    experiments = [
        "Original", "Grayscale", "Signature", "Original Portal", "Signature Portal",
        "Portal Field", "Particle Portal", "Dual Portal", "Spatial Lab"
    ]
    panel.set_experiments(experiments, "Original")

    # Verify buttons created in distinct categories
    assert len(panel._buttons) == len(experiments)
    assert panel._active_effect == "Original"

    # Test dynamic parameters
    mock_params = [
        EffectParameter(name="intensity", label="Intensity", param_type="float", default=0.5, min_val=0.0, max_val=1.0),
        EffectParameter(name="count", label="Count", param_type="int", default=10, min_val=0, max_val=50),
        EffectParameter(name="active", label="Active", param_type="bool", default=True),
        EffectParameter(name="color", label="Color", param_type="enum", default="Cyan", options=["Cyan", "Green", "Red"]),
    ]

    panel.update_parameters(mock_params)
    assert len(panel._param_widgets) == 4

    # Test sync values without exception
    mock_params[0].current_value = 0.8
    mock_params[1].current_value = 25
    mock_params[2].current_value = False
    mock_params[3].current_value = "Green"
    panel.sync_values(mock_params)

    # Empty parameters
    panel.update_parameters([])
    assert len(panel._param_widgets) == 0


def test_status_panel(qapp):
    panel = StatusPanel()
    state = RuntimeState()
    target = TargetState(
        id=1,
        target_type="face",
        bounds=(100, 100, 150, 150),
        normalized_bounds=(0.2, 0.2, 0.2, 0.2),
        center=(175, 175),
        normalized_center=(0.3, 0.3),
        size=(150, 150),
        confidence=0.92,
        tracking_state=TrackingState.TRACKING,
        velocity=(20.0, 10.0),
        speed=22.3,
        direction_deg=26.5,
    )
    state.target_detected = True
    state.tracking_state = TrackingState.TRACKING
    state.motion_state = MotionState.MOVING

    panel.update_status(state, target)
    assert "Detected" in panel.val_target.text()
    assert "Stable" in panel.val_track.text()
    assert "92%" in panel.val_conf.text()


def test_debug_panel(qapp):
    panel = DebugPanel()
    state = RuntimeState()
    state.measured_fps = 58.4
    state.timings = StageTimings(
        total_frame_ms=17.1,
        capture_ms=1.5,
        detection_ms=3.2,
        tracking_ms=0.8,
        effect_ms=6.4,
        render_ms=2.1,
    )

    panel.update_metrics(state)
    assert "58.4 FPS" in panel.val_fps.text()
    assert "17.1 ms" in panel.val_ft.text()

    # Test debug HUD button toggle
    toggled = []
    panel.debug_toggled.connect(lambda val: toggled.append(val))
    panel.toggle_debug_btn.setChecked(True)
    assert toggled == [True]


def test_preview_canvas(qapp):
    canvas = CameraCanvas()
    assert canvas._image is None

    # Test placeholder and error states
    canvas.show_placeholder("Waiting for stream...")
    assert canvas._status_text == "Waiting for stream..."

    canvas.show_error("Camera Device Disconnected")
    assert canvas._is_error is True

    # Test frame update with real QImage
    img = QImage(640, 480, QImage.Format.Format_RGB888)
    img.fill(0)
    canvas.update_frame(img)
    assert canvas._image is not None
    assert canvas._is_error is False


def test_settings_dialog(qapp):
    dlg = SettingsDialog(
        current_device=0,
        current_width=1280,
        current_height=720,
        current_fps=60,
    )
    dev_id, w, h, fps = dlg.get_settings()
    assert dev_id == 0
    assert w == 1280
    assert h == 720
    assert fps == 60


def test_main_window_full_workflow(qapp, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ctrl = ApplicationController()
    win = MainWindow(controller=ctrl)
    win.show()

    # Step through camera frame tick
    win._on_frame_tick()

    # Switch effects
    effects = ctrl.get_available_effects()
    for eff in effects[:4]:
        win._on_experiment_switched(eff)
        assert ctrl.active_effect_name == eff

    # Toolbar signals
    win._on_add_portal()
    win._on_add_control()
    win._on_preset_selected("PORTAL LAB")
    win._on_reset_lab()

    # Toggle debug
    win._toggle_debug_shortcut()
    assert ctrl.is_debug_enabled is True
    win._toggle_debug_shortcut()
    assert ctrl.is_debug_enabled is False

    # Close window cleanly
    win.close()
