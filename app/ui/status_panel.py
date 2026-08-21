"""
Vision Status Panel for Oculens.
Displays real-time target detection, tracking state, confidence, position, motion dynamics,
hand interaction, virtual geometry, and portal telemetry.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import (
    QGridLayout,
    QGroupBox,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.core.state import MotionState, RuntimeState, TrackingState
from app.interaction.virtual_menu import MenuState
from app.vision.motion import MotionAnalyzer
from app.vision.scene import TargetState



class StatusPanel(QWidget):
    """Vision status summary panel with telemetry metrics."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # 1. Vision Telemetry Group
        group = QGroupBox("VISION TELEMETRY")
        group.setObjectName("statusGroup")
        group_layout = QGridLayout(group)
        group_layout.setContentsMargins(12, 12, 12, 12)
        group_layout.setVerticalSpacing(7)
        group_layout.setHorizontalSpacing(10)

        # Row 0: Target Detection
        lbl_target = QLabel("Target")
        lbl_target.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_target = QLabel("○ Not Found")
        self.val_target.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
        group_layout.addWidget(lbl_target, 0, 0)
        group_layout.addWidget(self.val_target, 0, 1)

        # Row 1: Tracking State
        lbl_track = QLabel("Tracking")
        lbl_track.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_track = QLabel("○ Idle")
        self.val_track.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
        group_layout.addWidget(lbl_track, 1, 0)
        group_layout.addWidget(self.val_track, 1, 1)

        # Row 2: Confidence
        lbl_conf = QLabel("Confidence")
        lbl_conf.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_conf = QLabel("-")
        self.val_conf.setStyleSheet("color: #d8e2ec; font-family: 'Consolas', monospace; font-size: 11px;")
        group_layout.addWidget(lbl_conf, 2, 0)
        group_layout.addWidget(self.val_conf, 2, 1)

        # Row 3: Position (Normalized)
        lbl_pos = QLabel("Position (x, y)")
        lbl_pos.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_pos = QLabel("-")
        self.val_pos.setStyleSheet("color: #d8e2ec; font-family: 'Consolas', monospace; font-size: 11px;")
        group_layout.addWidget(lbl_pos, 3, 0)
        group_layout.addWidget(self.val_pos, 3, 1)

        # Row 4: Size (Pixels)
        lbl_size = QLabel("Bounds (w × h)")
        lbl_size.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_size = QLabel("-")
        self.val_size.setStyleSheet("color: #d8e2ec; font-family: 'Consolas', monospace; font-size: 11px;")
        group_layout.addWidget(lbl_size, 4, 0)
        group_layout.addWidget(self.val_size, 4, 1)

        # Row 5: Motion State & Vector
        lbl_motion = QLabel("Motion")
        lbl_motion.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_motion = QLabel("• Stationary")
        self.val_motion.setStyleSheet("color: #617080; font-size: 11px;")
        group_layout.addWidget(lbl_motion, 5, 0)
        group_layout.addWidget(self.val_motion, 5, 1)

        layout.addWidget(group)

        # 2. Hand & Gesture Telemetry Group
        self.group_interaction = QGroupBox("HAND & GESTURE")
        self.group_interaction.setObjectName("interactionGroup")
        inter_layout = QGridLayout(self.group_interaction)
        inter_layout.setContentsMargins(12, 12, 12, 12)
        inter_layout.setVerticalSpacing(7)
        inter_layout.setHorizontalSpacing(10)

        # Row 0: Hands detected
        lbl_hands = QLabel("Hands")
        lbl_hands.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_hands = QLabel("0 Detected")
        self.val_hands.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
        inter_layout.addWidget(lbl_hands, 0, 0)
        inter_layout.addWidget(self.val_hands, 0, 1)

        # Row 1: Active Gesture
        lbl_gest = QLabel("Gesture")
        lbl_gest.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_gest = QLabel("None")
        self.val_gest.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
        inter_layout.addWidget(lbl_gest, 1, 0)
        inter_layout.addWidget(self.val_gest, 1, 1)

        # Row 2: Pinch Metrics
        lbl_pinch = QLabel("Pinch Metric")
        lbl_pinch.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_pinch = QLabel("-")
        self.val_pinch.setStyleSheet("color: #d8e2ec; font-family: 'Consolas', monospace; font-size: 11px;")
        inter_layout.addWidget(lbl_pinch, 2, 0)
        inter_layout.addWidget(self.val_pinch, 2, 1)

        # Row 3: Menu State (Phase 6)
        lbl_menu = QLabel("Virtual Menu")
        lbl_menu.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_menu = QLabel("○ Hidden")
        self.val_menu.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
        inter_layout.addWidget(lbl_menu, 3, 0)
        inter_layout.addWidget(self.val_menu, 3, 1)

        layout.addWidget(self.group_interaction)


        # 3. Geometry & Portal Telemetry Group (Phases 3 & 4)
        self.group_portal = QGroupBox("VIRTUAL PORTAL")
        self.group_portal.setObjectName("portalGroup")
        portal_layout = QGridLayout(self.group_portal)
        portal_layout.setContentsMargins(12, 12, 12, 12)
        portal_layout.setVerticalSpacing(7)
        portal_layout.setHorizontalSpacing(10)

        # Row 0: Geometry Validity
        lbl_geom = QLabel("Geometry")
        lbl_geom.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_geom = QLabel("○ Inactive")
        self.val_geom.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
        portal_layout.addWidget(lbl_geom, 0, 0)
        portal_layout.addWidget(self.val_geom, 0, 1)

        # Row 1: Portal Quad Size
        lbl_qsize = QLabel("Quad Size")
        lbl_qsize.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_qsize = QLabel("-")
        self.val_qsize.setStyleSheet("color: #d8e2ec; font-family: 'Consolas', monospace; font-size: 11px;")
        portal_layout.addWidget(lbl_qsize, 1, 0)
        portal_layout.addWidget(self.val_qsize, 1, 1)

        # Row 2: Rotation & Stability
        lbl_rot = QLabel("Orientation")
        lbl_rot.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_rot = QLabel("-")
        self.val_rot.setStyleSheet("color: #d8e2ec; font-family: 'Consolas', monospace; font-size: 11px;")
        portal_layout.addWidget(lbl_rot, 2, 0)
        portal_layout.addWidget(self.val_rot, 2, 1)

        layout.addWidget(self.group_portal)

        # 4. Spatial Interaction Lab Group (Phase 10)
        self.group_spatial = QGroupBox("SPATIAL LAB WORLD")
        self.group_spatial.setObjectName("spatialGroup")
        spatial_layout = QGridLayout(self.group_spatial)
        spatial_layout.setContentsMargins(12, 12, 12, 12)
        spatial_layout.setVerticalSpacing(7)
        spatial_layout.setHorizontalSpacing(10)

        # Row 0: World Objects
        lbl_sobjs = QLabel("Objects")
        lbl_sobjs.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_sobjs = QLabel("0 Objects")
        self.val_sobjs.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
        spatial_layout.addWidget(lbl_sobjs, 0, 0)
        spatial_layout.addWidget(self.val_sobjs, 0, 1)

        # Row 1: Active Target & Session
        lbl_sact = QLabel("Active Target")
        lbl_sact.setStyleSheet("color: #7b8a99; font-size: 11px;")
        self.val_sact = QLabel("-")
        self.val_sact.setStyleSheet("color: #d8e2ec; font-family: 'Consolas', monospace; font-size: 11px;")
        spatial_layout.addWidget(lbl_sact, 1, 0)
        spatial_layout.addWidget(self.val_sact, 1, 1)

        layout.addWidget(self.group_spatial)

    def update_status(self, runtime_state: RuntimeState, target: Optional[TargetState]) -> None:
        """Updates vision panel labels with fresh runtime measurements."""
        # Target state
        if runtime_state.target_detected and target is not None:
            self.val_target.setText("● Detected")
            self.val_target.setStyleSheet("color: #00e676; font-weight: 600; font-size: 11px;")
        else:
            self.val_target.setText("○ Not Detected")
            self.val_target.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")

        # Tracking state
        track_state = runtime_state.tracking_state
        if track_state == TrackingState.TRACKING:
            self.val_track.setText("● Stable Tracking")
            self.val_track.setStyleSheet("color: #00e676; font-weight: 600; font-size: 11px;")
        elif track_state == TrackingState.UNCERTAIN:
            self.val_track.setText("△ Uncertain")
            self.val_track.setStyleSheet("color: #ffd600; font-weight: 600; font-size: 11px;")
        elif track_state == TrackingState.DETECTED:
            self.val_track.setText("● Detected")
            self.val_track.setStyleSheet("color: #00d2ff; font-weight: 600; font-size: 11px;")
        else:
            self.val_track.setText("○ No Target")
            self.val_track.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")

        # Confidence & Coordinates
        if target is not None:
            self.val_conf.setText(f"{int(target.confidence * 100)}%")
            nx, ny = target.normalized_center
            self.val_pos.setText(f"x:{nx:.2f}, y:{ny:.2f}")
            w, h = target.size
            self.val_size.setText(f"{w} × {h} px")

            # Motion & Heading Vector
            spd = int(target.speed)
            arrow = MotionAnalyzer.get_heading_arrow(target.direction_deg, target.speed)
            if runtime_state.motion_state == MotionState.FAST_MOVEMENT:
                self.val_motion.setText(f"{arrow} Fast ({spd} px/s)")
                self.val_motion.setStyleSheet("color: #ff3d71; font-weight: 600; font-size: 11px;")
            elif runtime_state.motion_state == MotionState.MOVING:
                self.val_motion.setText(f"{arrow} Moving ({spd} px/s)")
                self.val_motion.setStyleSheet("color: #00d2ff; font-size: 11px;")
            else:
                self.val_motion.setText(f"• Stationary ({spd} px/s)")
                self.val_motion.setStyleSheet("color: #8c9ba8; font-size: 11px;")
        else:
            self.val_conf.setText("-")
            self.val_pos.setText("-")
            self.val_size.setText("-")
            self.val_motion.setText("• Stationary")
            self.val_motion.setStyleSheet("color: #617080; font-size: 11px;")

        # Interaction & Gesture status
        inter_state = runtime_state.interaction_state
        if inter_state is not None and inter_state.hands:
            num_hands = len(inter_state.hands)
            sides = ", ".join(h.handedness or "Hand" for h in inter_state.hands)
            self.val_hands.setText(f"● {num_hands} ({sides})")
            self.val_hands.setStyleSheet("color: #00e676; font-weight: 600; font-size: 11px;")

            gest_str = inter_state.gesture.value
            if gest_str in ("Pinched", "Pinch Candidate"):
                self.val_gest.setText(f"🤏 {gest_str}")
                self.val_gest.setStyleSheet("color: #ffd600; font-weight: 600; font-size: 11px;")
            elif gest_str == "Open Hand":
                self.val_gest.setText(f"🖐 {gest_str}")
                self.val_gest.setStyleSheet("color: #00e676; font-weight: 600; font-size: 11px;")
            elif gest_str == "Released":
                self.val_gest.setText(f"↺ {gest_str}")
                self.val_gest.setStyleSheet("color: #00d2ff; font-weight: 600; font-size: 11px;")
            else:
                self.val_gest.setText(gest_str)
                self.val_gest.setStyleSheet("color: #d8e2ec; font-size: 11px;")

            if inter_state.gesture_data and inter_state.gesture_data.normalized_pinch_distance is not None:
                p_dist = inter_state.gesture_data.normalized_pinch_distance
                p_amt = int(inter_state.gesture_data.pinch_amount * 100)
                self.val_pinch.setText(f"d:{p_dist:.2f} ({p_amt}%)")
            else:
                self.val_pinch.setText("-")

            # Virtual Menu status
            if inter_state.menu_state != MenuState.HIDDEN:
                if inter_state.selected_item:
                    self.val_menu.setText(f"● Selected ({inter_state.selected_item})")
                    self.val_menu.setStyleSheet("color: #00e676; font-weight: 600; font-size: 11px;")
                elif inter_state.hovered_item:
                    self.val_menu.setText(f"● Hover ({inter_state.hovered_item})")
                    self.val_menu.setStyleSheet("color: #00d2ff; font-weight: 600; font-size: 11px;")
                else:
                    self.val_menu.setText(f"● {inter_state.menu_state.value}")
                    self.val_menu.setStyleSheet("color: #00d2ff; font-weight: 600; font-size: 11px;")
            else:
                self.val_menu.setText("○ Hidden")
                self.val_menu.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
        else:
            self.val_hands.setText("○ 0 Detected")
            self.val_hands.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
            self.val_gest.setText("None")
            self.val_gest.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
            self.val_pinch.setText("-")
            self.val_menu.setText("○ Hidden")
            self.val_menu.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")


        # Portal & Geometry status (Phases 3 & 4)
        port_state = runtime_state.portal_state
        if port_state is not None and port_state.active and port_state.geometry is not None:
            geom = port_state.geometry
            op_pct = int(port_state.opacity * 100)
            self.val_geom.setText(f"● Active ({op_pct}%)")
            self.val_geom.setStyleSheet("color: #00e676; font-weight: 600; font-size: 11px;")

            self.val_qsize.setText(f"{geom.width:.2f} × {geom.height:.2f} (s:{geom.scale:.2f})")
            self.val_rot.setText(f"{geom.rotation_deg:.1f}° (Stab:{int(geom.stability * 100)}%)")
        elif inter_state is not None and inter_state.geometry is not None and inter_state.geometry.valid:
            geom = inter_state.geometry
            self.val_geom.setText("● Tracking Geometry")
            self.val_geom.setStyleSheet("color: #00d2ff; font-weight: 600; font-size: 11px;")
            self.val_qsize.setText(f"{geom.width:.2f} × {geom.height:.2f}")
            self.val_rot.setText(f"{geom.rotation_deg:.1f}°")
        else:
            self.val_geom.setText("○ Inactive")
            self.val_geom.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
            self.val_qsize.setText("-")
            self.val_rot.setText("-")

        # Phase 10 Spatial World Telemetry
        num_objs = runtime_state.spatial_object_count
        if num_objs > 0:
            act_id = runtime_state.active_spatial_object_id or "None"
            self.val_sobjs.setText(f"● {num_objs} Objects")
            self.val_sobjs.setStyleSheet("color: #00e676; font-weight: 600; font-size: 11px;")

            if runtime_state.spatial_owner_id:
                op_str = runtime_state.spatial_operation or "ACTIVE"
                self.val_sact.setText(f"{runtime_state.spatial_owner_id} ({op_str})")
            else:
                self.val_sact.setText(f"{act_id}")
        else:
            self.val_sobjs.setText("○ 0 Objects")
            self.val_sobjs.setStyleSheet("color: #617080; font-weight: 600; font-size: 11px;")
            self.val_sact.setText("-")

