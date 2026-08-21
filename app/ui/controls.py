"""
Controls Panel for Oculens.
Renders experiment selection buttons and dynamically generates interactive parameter controls.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Tuple

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.effects.base import EffectParameter


class ControlsPanel(QWidget):
    """Dynamic controls panel for experiment switching and parameter manipulation."""

    experiment_changed = Signal(str)
    parameter_changed = Signal(str, object)
    reset_clicked = Signal()

    # Phase 10 Spatial Lab signals
    add_portal_clicked = Signal()
    add_control_clicked = Signal()
    delete_selected_clicked = Signal()
    reset_lab_clicked = Signal()
    preset_selected = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._buttons: Dict[str, QPushButton] = {}
        self._active_effect: str = "Original"
        self._param_widgets: Dict[str, Tuple[str, QWidget, Optional[QLabel], Optional[Tuple[float, float]]]] = {}
        self._init_ui()

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 8, 12, 12)
        main_layout.setSpacing(8)

        # Header with title and reset button
        header_layout = QHBoxLayout()
        exp_title = QLabel("EXPERIMENTS")
        exp_title.setStyleSheet("font-weight: bold; font-size: 11px; color: #00d2ff; letter-spacing: 1px;")
        header_layout.addWidget(exp_title)

        header_layout.addStretch()

        self.reset_btn = QPushButton("Reset Parameters")
        self.reset_btn.setObjectName("resetBtn")
        self.reset_btn.clicked.connect(self.reset_clicked.emit)
        header_layout.addWidget(self.reset_btn)

        main_layout.addLayout(header_layout)

        # Experiment selector categories container
        self.exp_container = QWidget()
        self.exp_container_layout = QVBoxLayout(self.exp_container)
        self.exp_container_layout.setContentsMargins(0, 0, 0, 0)
        self.exp_container_layout.setSpacing(5)

        # Full-frame row
        self.row_ff = QHBoxLayout()
        self.row_ff.setSpacing(6)
        lbl_ff = QLabel("FULL FRAME:")
        lbl_ff.setStyleSheet("color: #7b8a99; font-size: 10px; font-weight: 700; min-width: 80px;")
        self.row_ff.addWidget(lbl_ff)
        self.exp_container_layout.addLayout(self.row_ff)

        # Portal row
        self.row_portal = QHBoxLayout()
        self.row_portal.setSpacing(6)
        lbl_portal = QLabel("HAND PORTAL:")
        lbl_portal.setStyleSheet("color: #00d2ff; font-size: 10px; font-weight: 700; min-width: 80px;")
        self.row_portal.addWidget(lbl_portal)
        self.exp_container_layout.addLayout(self.row_portal)

        # Spatial / Experimental row (Phase 9)
        self.row_exp = QHBoxLayout()
        self.row_exp.setSpacing(6)
        lbl_exp = QLabel("SPATIAL FIELD:")
        lbl_exp.setStyleSheet("color: #00ffaa; font-size: 10px; font-weight: 700; min-width: 80px;")
        self.row_exp.addWidget(lbl_exp)
        self.exp_container_layout.addLayout(self.row_exp)

        # Spatial Lab row (Phase 10)
        self.row_lab = QHBoxLayout()
        self.row_lab.setSpacing(6)
        lbl_lab = QLabel("SPATIAL LAB:")
        lbl_lab.setStyleSheet("color: #ffd600; font-size: 10px; font-weight: 700; min-width: 80px;")
        self.row_lab.addWidget(lbl_lab)
        self.exp_container_layout.addLayout(self.row_lab)

        self.btn_group = QButtonGroup(self)
        self.btn_group.setExclusive(True)
        main_layout.addWidget(self.exp_container)

        # Spatial Lab Object Controls Bar
        self.lab_bar = QHBoxLayout()
        self.lab_bar.setSpacing(8)

        lbl_tools = QLabel("LAB OBJECTS:")
        lbl_tools.setStyleSheet("color: #a0aec0; font-size: 10px; font-weight: 700; min-width: 80px;")
        self.lab_bar.addWidget(lbl_tools)

        self.add_portal_btn = QPushButton("+ Portal")
        self.add_portal_btn.setStyleSheet("padding: 4px 8px; font-size: 10px;")
        self.add_portal_btn.clicked.connect(self.add_portal_clicked.emit)
        self.lab_bar.addWidget(self.add_portal_btn)

        self.add_control_btn = QPushButton("+ Slider")
        self.add_control_btn.setStyleSheet("padding: 4px 8px; font-size: 10px;")
        self.add_control_btn.clicked.connect(self.add_control_clicked.emit)
        self.lab_bar.addWidget(self.add_control_btn)

        self.del_obj_btn = QPushButton("Delete Selected")
        self.del_obj_btn.setStyleSheet("padding: 4px 8px; font-size: 10px; color: #ff6b81;")
        self.del_obj_btn.clicked.connect(self.delete_selected_clicked.emit)
        self.lab_bar.addWidget(self.del_obj_btn)

        self.lab_bar.addSpacing(12)

        lbl_preset = QLabel("Preset:")
        lbl_preset.setStyleSheet("color: #7b8a99; font-size: 10px;")
        self.lab_bar.addWidget(lbl_preset)

        self.preset_combo = QComboBox()
        self.preset_combo.addItems(["DEFAULT", "PORTAL LAB", "DUAL PORTAL", "EFFECT LAB"])
        self.preset_combo.setStyleSheet("font-size: 10px; padding: 2px 6px;")
        self.preset_combo.currentTextChanged.connect(self.preset_selected.emit)
        self.lab_bar.addWidget(self.preset_combo)

        self.reset_lab_btn = QPushButton("Reset Lab")
        self.reset_lab_btn.setStyleSheet("padding: 4px 8px; font-size: 10px;")
        self.reset_lab_btn.clicked.connect(self.reset_lab_clicked.emit)
        self.lab_bar.addWidget(self.reset_lab_btn)

        self.lab_bar.addStretch()
        main_layout.addLayout(self.lab_bar)

        # Separator line
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #242930;")
        main_layout.addWidget(sep)

        # Dynamic parameter controls container
        self.params_container = QWidget()
        self.params_layout = QGridLayout(self.params_container)
        self.params_layout.setContentsMargins(0, 4, 0, 4)
        self.params_layout.setSpacing(8)
        main_layout.addWidget(self.params_container)

    def set_experiments(self, experiment_names: List[str], active_name: str) -> None:
        """Sets the experiment buttons list categorized by Full Frame, Hand Portal, Spatial Field, and Spatial Lab."""
        self._active_effect = active_name

        # Clear existing buttons
        for btn in self._buttons.values():
            self.btn_group.removeButton(btn)
            btn.setParent(None)
            btn.deleteLater()
        self._buttons.clear()

        phase9_experiments = {
            "Portal Field",
            "Particle Portal",
            "Motion Portal",
            "Gesture Field",
            "Spatial Warp",
            "Vision Field",
        }

        phase10_experiments = {
            "Dual Portal",
            "Spatial Lab",
        }

        for name in experiment_names:
            btn = QPushButton(name)
            btn.setCheckable(True)
            btn.setObjectName("expBtn")
            if name == active_name:
                btn.setChecked(True)

            btn.clicked.connect(lambda checked, n=name: self._on_experiment_clicked(n))
            self.btn_group.addButton(btn)

            if name in phase10_experiments:
                self.row_lab.addWidget(btn)
            elif name in phase9_experiments:
                self.row_exp.addWidget(btn)
            elif "Portal" in name:
                self.row_portal.addWidget(btn)
            else:
                self.row_ff.addWidget(btn)

            self._buttons[name] = btn

        self.row_ff.addStretch()
        self.row_portal.addStretch()
        self.row_exp.addStretch()
        self.row_lab.addStretch()


    def _on_experiment_clicked(self, name: str) -> None:
        self._active_effect = name
        self.experiment_changed.emit(name)

        self._param_widgets: Dict[str, Tuple[str, QWidget, Optional[QLabel], Optional[Tuple[float, float]]]] = {}

    def update_parameters(self, parameters: List[EffectParameter]) -> None:
        """Dynamically populates sliders/combos/checkboxes for active effect parameters."""
        # Clear existing parameter widgets
        while self.params_layout.count() > 0:
            item = self.params_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._param_widgets.clear()

        if not parameters:
            no_param_label = QLabel("No adjustable parameters for this experiment.")
            no_param_label.setStyleSheet("color: #707e8d; font-size: 11px; font-style: italic;")
            self.params_layout.addWidget(no_param_label, 0, 0, 1, 3)
            return

        for row, param in enumerate(parameters):
            label = QLabel(param.label)
            label.setStyleSheet("color: #c4d1dc; font-size: 11px; font-weight: 500;")
            self.params_layout.addWidget(label, row, 0)

            if param.param_type == "float":
                min_v = param.min_val if param.min_val is not None else 0.0
                max_v = param.max_val if param.max_val is not None else 1.0
                curr_v = float(param.current_value if param.current_value is not None else param.default)

                val_label = QLabel(f"{curr_v:.2f}")
                val_label.setStyleSheet("color: #00d2ff; font-size: 11px; font-family: monospace;")
                val_label.setFixedWidth(40)

                slider = QSlider(Qt.Orientation.Horizontal)
                slider.setRange(0, 100)
                pos = int(np_interp(curr_v, min_v, max_v, 0, 100))
                slider.setValue(pos)

                def make_float_handler(p_name: str, p_min: float, p_max: float, v_lbl: QLabel) -> Callable[[int], None]:
                    return lambda val: self._on_float_slider(p_name, val, p_min, p_max, v_lbl)

                slider.valueChanged.connect(make_float_handler(param.name, min_v, max_v, val_label))
                self.params_layout.addWidget(slider, row, 1)
                self.params_layout.addWidget(val_label, row, 2)
                self._param_widgets[param.name] = ("float", slider, val_label, (min_v, max_v))

            elif param.param_type == "int":
                min_v = int(param.min_val if param.min_val is not None else 0)
                max_v = int(param.max_val if param.max_val is not None else 100)
                curr_v = int(param.current_value if param.current_value is not None else param.default)

                val_label = QLabel(str(curr_v))
                val_label.setStyleSheet("color: #00d2ff; font-size: 11px; font-family: monospace;")
                val_label.setFixedWidth(40)

                slider = QSlider(Qt.Orientation.Horizontal)
                slider.setRange(min_v, max_v)
                slider.setValue(curr_v)

                def make_int_handler(p_name: str, v_lbl: QLabel) -> Callable[[int], None]:
                    return lambda val: self._on_int_slider(p_name, val, v_lbl)

                slider.valueChanged.connect(make_int_handler(param.name, val_label))
                self.params_layout.addWidget(slider, row, 1)
                self.params_layout.addWidget(val_label, row, 2)
                self._param_widgets[param.name] = ("int", slider, val_label, (min_v, max_v))

            elif param.param_type == "bool":
                chk = QCheckBox()
                chk.setChecked(bool(param.current_value if param.current_value is not None else param.default))
                chk.toggled.connect(lambda checked, n=param.name: self.parameter_changed.emit(n, checked))
                self.params_layout.addWidget(chk, row, 1, 1, 2)
                self._param_widgets[param.name] = ("bool", chk, None, None)

            elif param.param_type == "enum" and param.options:
                combo = QComboBox()
                combo.addItems(param.options)
                curr_idx = param.options.index(param.current_value) if param.current_value in param.options else 0
                combo.setCurrentIndex(curr_idx)
                combo.currentTextChanged.connect(lambda text, n=param.name: self.parameter_changed.emit(n, text))
                self.params_layout.addWidget(combo, row, 1, 1, 2)
                self._param_widgets[param.name] = ("enum", combo, None, None)

    def sync_values(self, parameters: List[EffectParameter]) -> None:
        """Synchronizes widget values with external parameter states without rebuilding UI or triggering signals."""
        for param in parameters:
            if param.name not in self._param_widgets:
                continue
            p_type, widget, val_label, bounds = self._param_widgets[param.name]
            curr_val = param.current_value if param.current_value is not None else param.default

            if p_type == "float" and isinstance(widget, QSlider) and bounds is not None:
                min_v, max_v = bounds
                pos = int(np_interp(float(curr_val), min_v, max_v, 0, 100))
                widget.blockSignals(True)
                widget.setValue(pos)
                widget.blockSignals(False)
                if val_label is not None:
                    val_label.setText(f"{float(curr_val):.2f}")

            elif p_type == "int" and isinstance(widget, QSlider):
                widget.blockSignals(True)
                widget.setValue(int(curr_val))
                widget.blockSignals(False)
                if val_label is not None:
                    val_label.setText(str(int(curr_val)))

            elif p_type == "bool" and isinstance(widget, QCheckBox):
                widget.blockSignals(True)
                widget.setChecked(bool(curr_val))
                widget.blockSignals(False)

            elif p_type == "enum" and isinstance(widget, QComboBox) and param.options:
                if curr_val in param.options:
                    idx = param.options.index(curr_val)
                    widget.blockSignals(True)
                    widget.setCurrentIndex(idx)
                    widget.blockSignals(False)

    def _on_float_slider(self, param_name: str, slider_val: int, min_val: float, max_val: float, val_label: QLabel) -> None:
        real_val = min_val + (slider_val / 100.0) * (max_val - min_val)
        val_label.setText(f"{real_val:.2f}")
        self.parameter_changed.emit(param_name, real_val)

    def _on_int_slider(self, param_name: str, slider_val: int, val_label: QLabel) -> None:
        val_label.setText(str(slider_val))
        self.parameter_changed.emit(param_name, slider_val)


def np_interp(val: float, in_min: float, in_max: float, out_min: float, out_max: float) -> float:
    if in_max == in_min:
        return out_min
    norm = (val - in_min) / (in_max - in_min)
    return out_min + norm * (out_max - out_min)

