"""
Renderer module for Oculens.
Draws debug overlays, HUD instrumentation, hand skeletons, interaction geometry,
portal telemetry, and formats image buffers for Qt display.
"""

from __future__ import annotations

from typing import Any, Optional, Tuple

import cv2
import numpy as np
from PySide6.QtGui import QImage

from app.core.config import DebugConfig
from app.core.state import StageTimings, TrackingState
from app.interaction.interaction_geometry import InteractionGeometry
from app.interaction.interaction_state import GestureState, InteractionOwner, InteractionState
from app.interaction.portal_state import PortalState
from app.interaction.spatial_controls import SpatialControlData
from app.interaction.virtual_menu import MenuState, VirtualMenuData
from app.vision.scene import SceneState



class Renderer:
    """Renders final presentation frame with optional technical debug overlays."""

    HAND_CONNECTIONS = [
        # Palm
        (0, 1), (1, 2), (2, 5), (5, 9), (9, 13), (13, 17), (17, 0),
        # Thumb
        (2, 3), (3, 4),
        # Index
        (5, 6), (6, 7), (7, 8),
        # Middle
        (9, 10), (10, 11), (11, 12),
        # Ring
        (13, 14), (14, 15), (15, 16),
        # Pinky
        (17, 18), (18, 19), (19, 20),
    ]

    def __init__(self) -> None:
        pass

    def render(
        self,
        frame: np.ndarray,
        scene_state: SceneState,
        debug_config: DebugConfig,
        timings: Optional[StageTimings] = None,
        interaction_state: Optional[InteractionState] = None,
        portal_state: Optional[PortalState] = None,
        interaction_context: Optional[Any] = None,
        measured_fps: float = 0.0,
        spatial_world: Optional[Any] = None,
        showcase_effect_name: Optional[str] = None,
        showcase_message: Optional[str] = None,
    ) -> np.ndarray:
        """
        Draws in-camera virtual menu, spatial world objects, and optional debug overlays.
        Returns final BGR numpy array ready for presentation.
        """
        out = frame.copy()
        fh, fw = out.shape[:2]

        # Draw spatial world objects (controls, multiple portals, etc.)
        if spatial_world is not None:
            self._draw_spatial_world_objects(out, spatial_world, interaction_state.pointer_position if interaction_state else None, fw, fh)

        # Always draw spatial parameter controls if active (both clean & debug modes)
        if interaction_state is not None and interaction_state.spatial_controls is not None and interaction_state.spatial_controls.active:
            self._draw_spatial_controls(out, interaction_state.spatial_controls, interaction_state.pointer_position, fw, fh)

        # Always draw virtual menu if active (part of interactive experience in both clean & debug modes)
        if interaction_state is not None and interaction_state.menu_data is not None and interaction_state.menu_data.opacity > 0.01:
            self._draw_virtual_menu(out, interaction_state.menu_data, interaction_state.pointer_position, fw, fh)

        if debug_config.enabled and scene_state.target is not None and scene_state.target.face_mesh_points:
            self._draw_face_mesh(out, scene_state.target, portal_state, fw, fh)

        if showcase_effect_name is not None:
            self._draw_showcase_overlay(out, showcase_effect_name, showcase_message, fw, fh)

        if not debug_config.enabled:
            return out


        target = scene_state.target


        # 1. Draw target geometry & motion overlay if target exists
        if target is not None and debug_config.show_bounds:
            x, y, w, h = target.bounds
            cx, cy = target.center

            # Color code based on tracking state
            if target.tracking_state == TrackingState.TRACKING:
                color = (0, 255, 120)  # Bright Green
            elif target.tracking_state == TrackingState.UNCERTAIN:
                color = (0, 220, 255)  # Bright Yellow/Amber
            elif target.tracking_state == TrackingState.DETECTED:
                color = (255, 200, 0)  # Cyan
            else:
                color = (100, 100, 255)  # Soft Red

            # Draw bounding box
            cv2.rectangle(out, (x, y), (x + w, y + h), color, 2)

            # Draw center crosshair
            if debug_config.show_center:
                arm = 8
                cv2.line(out, (cx - arm, cy), (cx + arm, cy), (0, 255, 255), 1)
                cv2.line(out, (cx, cy - arm), (cx, cy + arm), (0, 255, 255), 1)

            # Draw motion vector arrow
            if debug_config.show_motion and target.speed > 10.0:
                vx, vy = target.velocity
                scale = 0.15
                end_x = int(cx + vx * scale)
                end_y = int(cy + vy * scale)
                cv2.arrowedLine(out, (cx, cy), (end_x, end_y), (0, 255, 255), 2, tipLength=0.3)

            # Target status badge
            badge_text = f"{target.target_type.upper()} | Conf: {int(target.confidence * 100)}% | {int(target.speed)} px/s"
            (tw, th), _ = cv2.getTextSize(badge_text, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
            badge_y = max(th + 6, y - 6)
            cv2.rectangle(out, (x, badge_y - th - 4), (x + tw + 8, badge_y + 4), (20, 22, 26), -1)
            cv2.rectangle(out, (x, badge_y - th - 4), (x + tw + 8, badge_y + 4), color, 1)
            cv2.putText(out, badge_text, (x + 4, badge_y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (240, 240, 240), 1, cv2.LINE_AA)

        # 2. Draw Hand Vision & Gesture debug overlay
        if interaction_state is not None and interaction_state.hands:
            self._draw_hand_debug(out, interaction_state, fw, fh, interaction_context=interaction_context)

        # 3. Draw Phase 3 Interaction Geometry debug overlay
        if interaction_state is not None and interaction_state.geometry is not None and interaction_state.geometry.valid:
            self._draw_geometry_debug(out, interaction_state.geometry, fw, fh)

        # 4. Draw Phase 4 Portal debug overlay (if active)
        if portal_state is not None and portal_state.active and portal_state.geometry is not None:
            self._draw_portal_debug(out, portal_state, fw, fh)


        # 5. Draw HUD timings block in top-left
        if debug_config.show_timings and timings is not None:
            hud_lines = [
                f"FPS: {measured_fps:.1f}",
                f"Frame Time: {timings.total_frame_ms:.1f} ms",
                f" - Capture:   {timings.capture_ms:.1f} ms",
                f" - Detection: {timings.detection_ms:.1f} ms",
                f" - Tracking:  {timings.tracking_ms:.1f} ms",
            ]
            if timings.hand_detection_ms > 0.0:
                hud_lines.append(f" - Hand Det:  {timings.hand_detection_ms:.1f} ms")
            if timings.gesture_ms > 0.0:
                hud_lines.append(f" - Gesture:   {timings.gesture_ms:.1f} ms")
            if timings.portal_geometry_ms > 0.0:
                hud_lines.append(f" - Geom/Port: {timings.portal_geometry_ms:.1f} ms")
            if timings.interaction_ms > 0.0:
                hud_lines.append(f" - Intensity: {timings.interaction_ms:.1f} ms")
            hud_lines.extend([
                f" - Effect:    {timings.effect_ms:.1f} ms",
                f" - Render:    {timings.render_ms:.1f} ms",
            ])

            start_y = 24
            line_height = 18
            block_h = len(hud_lines) * line_height + 12
            cv2.rectangle(out, (10, 10), (195, 10 + block_h), (18, 20, 24), -1)
            cv2.rectangle(out, (10, 10), (195, 10 + block_h), (0, 210, 255), 1)

            for i, line in enumerate(hud_lines):
                c = (0, 230, 255) if i == 0 else (220, 225, 230)
                cv2.putText(
                    out,
                    line,
                    (18, start_y + i * line_height),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.4,
                    c,
                    1,
                    cv2.LINE_AA,
                )

        return out

    def _draw_face_mesh(
        self,
        out: np.ndarray,
        target: Any,
        portal_state: Optional[PortalState],
        fw: int,
        fh: int,
    ) -> None:
        """Render a restrained polygon surface over the tracked face."""
        points = np.asarray(target.face_mesh_points, dtype=np.int32)
        polygons = target.face_mesh_polygons
        if len(points) < 15 or not polygons:
            return

        mesh_layer = out.copy()
        for index, polygon in enumerate(polygons):
            triangle = points[list(polygon)]
            fill_value = 205 if index % 2 == 0 else 145
            cv2.fillConvexPoly(mesh_layer, triangle, (fill_value, fill_value, fill_value), cv2.LINE_AA)
            cv2.polylines(mesh_layer, [triangle], True, (245, 245, 245), 1, cv2.LINE_AA)

        # Limit the overlay to the inferred face silhouette, and to the hand
        # portal as well when one is active.
        alpha_mask = np.zeros((fh, fw), dtype=np.float32)
        cv2.fillConvexPoly(alpha_mask, points[:10], 0.26)
        if portal_state is not None and portal_state.active and portal_state.geometry is not None:
            portal_mask = np.zeros((fh, fw), dtype=np.float32)
            portal_points = portal_state.geometry.quad.as_pixel_coords(fw, fh).astype(np.int32)
            cv2.fillConvexPoly(portal_mask, portal_points, 1.0)
            alpha_mask *= portal_mask

        if target.tracking_state == TrackingState.UNCERTAIN:
            alpha_mask *= 0.55
        alpha = alpha_mask[:, :, None]
        blended = out.astype(np.float32) * (1.0 - alpha) + mesh_layer.astype(np.float32) * alpha
        out[:] = np.clip(blended, 0, 255).astype(np.uint8)

    def _draw_showcase_overlay(
        self,
        out: np.ndarray,
        effect_name: str,
        message: Optional[str],
        fw: int,
        fh: int,
    ) -> None:
        """Draw the minimal filter label and gesture guidance into the camera feed."""
        display_name = effect_name.removeprefix("Portal ").upper()
        font = cv2.FONT_HERSHEY_SIMPLEX
        cv2.putText(out, display_name, (24, fh - 28), font, 0.62, (245, 245, 245), 1, cv2.LINE_AA)
        hint = "PINCH LEFT  PREVIOUS     PINCH RIGHT  NEXT"
        (hint_w, _), _ = cv2.getTextSize(hint, font, 0.38, 1)
        cv2.putText(out, hint, (max(24, fw - hint_w - 24), fh - 28), font, 0.38, (190, 190, 190), 1, cv2.LINE_AA)

        if message:
            label = message.upper()
            (text_w, text_h), _ = cv2.getTextSize(label, font, 0.78, 2)
            x = max(12, (fw - text_w) // 2)
            y = max(text_h + 16, int(fh * 0.13))
            overlay = out.copy()
            cv2.rectangle(overlay, (x - 16, y - text_h - 12), (x + text_w + 16, y + 12), (12, 12, 12), -1)
            cv2.addWeighted(overlay, 0.72, out, 0.28, 0, out)
            cv2.putText(out, label, (x, y), font, 0.78, (250, 250, 250), 2, cv2.LINE_AA)

    def _draw_hand_debug(
        self,
        out: np.ndarray,
        interaction_state: InteractionState,
        fw: int,
        fh: int,
        interaction_context: Optional[Any] = None,
    ) -> None:
        """Draws skeletal hand connections, landmark points, and gesture telemetry HUD."""
        for hand in interaction_state.hands:
            pts = hand.landmarks.points
            if not pts:
                continue

            # Convert normalized points to pixel coordinates
            pixel_pts = [p.to_pixel_coords(fw, fh) for p in pts]

            # 1. Draw skeletal bones
            bone_color = (255, 180, 0) if hand.handedness == "Left" else (0, 200, 255)  # Cyan / Amber
            for start_idx, end_idx in self.HAND_CONNECTIONS:
                if start_idx < len(pixel_pts) and end_idx < len(pixel_pts):
                    p1 = pixel_pts[start_idx]
                    p2 = pixel_pts[end_idx]
                    cv2.line(out, p1, p2, bone_color, 2, cv2.LINE_AA)

            # 2. Draw landmark joints
            for i, (px, py) in enumerate(pixel_pts):
                if i in (4, 8):  # Thumb tip, Index tip
                    cv2.circle(out, (px, py), 5, (0, 255, 255), -1, cv2.LINE_AA)
                    cv2.circle(out, (px, py), 6, (0, 0, 0), 1, cv2.LINE_AA)
                elif i == 0:  # Wrist
                    cv2.circle(out, (px, py), 5, (0, 100, 255), -1, cv2.LINE_AA)
                else:
                    cv2.circle(out, (px, py), 3, (0, 255, 120), -1, cv2.LINE_AA)

            # 3. Draw palm center
            if len(pts) >= 18:
                palm_cx = int(round(sum(pts[i].x for i in [0, 5, 9, 13, 17]) / 5.0 * fw))
                palm_cy = int(round(sum(pts[i].y for i in [0, 5, 9, 13, 17]) / 5.0 * fh))
                cv2.circle(out, (palm_cx, palm_cy), 4, (255, 0, 255), -1, cv2.LINE_AA)

            # 4. Draw pinch connection line if active
            if len(pixel_pts) > 8:
                thumb_px = pixel_pts[4]
                index_px = pixel_pts[8]
                is_pinched = interaction_state.gesture in (GestureState.PINCHED, GestureState.PINCH_CANDIDATE)
                pinch_color = (0, 255, 255) if is_pinched else (120, 120, 140)
                pinch_thick = 2 if is_pinched else 1
                cv2.line(out, thumb_px, index_px, pinch_color, pinch_thick, cv2.LINE_AA)
                if is_pinched:
                    mid_px = ((thumb_px[0] + index_px[0]) // 2, (thumb_px[1] + index_px[1]) // 2)
                    cv2.circle(out, mid_px, 6, (0, 0, 255), -1, cv2.LINE_AA)
                    cv2.circle(out, mid_px, 8, (0, 255, 255), 1, cv2.LINE_AA)

            # 5. Hand bounding box & badge
            if hand.bounds is not None:
                bx, by, bw, bh = hand.bounds
                px_x = int(round(bx * fw))
                px_y = int(round(by * fh))
                px_w = int(round(bw * fw))
                px_h = int(round(bh * fh))

                cv2.rectangle(out, (px_x, px_y), (px_x + px_w, px_y + px_h), bone_color, 1)
                side_label = f"{(hand.handedness or 'HAND').upper()} {int(hand.confidence * 100)}%"
                cv2.putText(
                    out,
                    side_label,
                    (px_x + 4, max(16, px_y - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.4,
                    bone_color,
                    1,
                    cv2.LINE_AA,
                )

        # 6. Gesture & Spatial Interaction HUD card (top-right)
        g_data = interaction_state.gesture_data
        gesture_name = interaction_state.gesture.value.upper()
        hud_right = [
            f"HANDS: {len(interaction_state.hands)}",
            f"GESTURE: {gesture_name}",
        ]
        if interaction_context is not None:
            hud_right.append(f"INTENSITY:  {interaction_context.interaction_intensity:.2f}")
            hud_right.append(f"MOTION INT: {interaction_context.motion_intensity:.2f}")
            if interaction_context.portal is not None and getattr(interaction_context.portal, "active", False):
                hud_right.append(f"PORTAL SPD: {interaction_context.portal.speed * fw:.0f} px/s")

        if interaction_state.two_hand_state is not None:
            t2 = interaction_state.two_hand_state
            hud_right.append(f"2-HAND: {t2.status.value.upper()}")
            if t2.both_visible:
                hud_right.append(f"DISTANCE: {t2.distance:.2f}")
                hud_right.append(f"ANGLE: {t2.angle_deg:+.1f}°")
                if t2.transform is not None and t2.transform.is_active:
                    hud_right.append(f"DX/DY: ({t2.transform.translation[0]:+.2f}, {t2.transform.translation[1]:+.2f})")
                    hud_right.append(f"SCALE: {t2.transform.scale:.2f}x")
                    hud_right.append(f"ROT: {t2.transform.rotation_deg:+.1f}°")

        if interaction_state.owner != InteractionOwner.NONE:
            hud_right.append(f"OWNER: {interaction_state.owner.value.upper()}")
        if interaction_state.active_parameter_id:
            hud_right.append(f"PARAM: {interaction_state.active_parameter_id}")
            if interaction_state.active_parameter_value is not None:
                hud_right.append(f"VALUE: {interaction_state.active_parameter_value:.2f}")
            if interaction_state.parameter_state is not None:
                hud_right.append(f"P-STATE: {interaction_state.parameter_state.value.upper()}")
        if interaction_state.menu_state != MenuState.HIDDEN:
            hud_right.append(f"MENU: {interaction_state.menu_state.value.upper()}")
        if interaction_state.hovered_item:
            hud_right.append(f"HOVER: {interaction_state.hovered_item.upper()}")
        if interaction_state.selected_item:
            hud_right.append(f"SELECTED: {interaction_state.selected_item.upper()}")
        if interaction_state.pointer_position:
            px, py = interaction_state.pointer_position
            hud_right.append(f"POINTER: ({px:.2f}, {py:.2f})")
        if g_data and g_data.normalized_pinch_distance is not None:
            hud_right.append(f"PINCH DIST: {g_data.normalized_pinch_distance:.2f}")
            hud_right.append(f"PINCH AMT:  {int(g_data.pinch_amount * 100)}%")

        # Phase 10 Spatial World Telemetry
        if interaction_context is not None and getattr(interaction_context, "spatial_world", None) is not None:
            sw = interaction_context.spatial_world
            hud_right.append(f"WORLD OBJS: {len(sw.objects)}")
            if sw.active_object_id:
                hud_right.append(f"ACTIVE OBJ: {sw.active_object_id}")
            if sw.current_session and sw.current_session.is_active:
                hud_right.append(f"S-OWNER: {sw.current_session.owner_id}")
                hud_right.append(f"S-OP: {sw.current_session.operation.value.upper()}")

        start_x = fw - 205
        start_y = 24
        line_height = 17
        block_h = len(hud_right) * line_height + 12
        cv2.rectangle(out, (start_x - 8, 10), (fw - 10, 10 + block_h), (18, 20, 24), -1)
        cv2.rectangle(out, (start_x - 8, 10), (fw - 10, 10 + block_h), (0, 255, 120), 1)

        for i, line in enumerate(hud_right):
            c = (0, 255, 120) if i == 1 else (220, 225, 230)
            if "OWNER: PARAMETER" in line or "S-OWNER:" in line:
                c = (0, 255, 140)
            elif "INTENSITY:" in line or "MOTION INT:" in line:
                c = (0, 255, 220)
            elif "PARAM:" in line or "VALUE:" in line or "WORLD OBJS:" in line:
                c = (0, 240, 255)
            elif "HOVER:" in line or "ACTIVE OBJ:" in line:
                c = (0, 220, 255)
            elif "SELECTED:" in line:
                c = (0, 255, 120)
            cv2.putText(
                out,
                line,
                (start_x, start_y + i * line_height),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.38,
                c,
                1,
                cv2.LINE_AA,
            )


    def _draw_spatial_controls(
        self,
        out: np.ndarray,
        spatial: SpatialControlData,
        pointer_pos: Optional[Tuple[float, float]],
        fw: int,
        fh: int,
    ) -> None:
        """Draws the in-camera floating Spatial Parameter Controls panel."""
        if spatial.opacity <= 0.01 or not spatial.sliders:
            return

        px = int(round(spatial.position[0] * fw))
        py = int(round(spatial.position[1] * fh))
        pw = int(round(spatial.size[0] * fw))
        ph = int(round(spatial.size[1] * fh))

        # Clamp boundaries inside image
        x1 = max(0, min(fw - 1, px))
        y1 = max(0, min(fh - 1, py))
        x2 = max(0, min(fw, px + pw))
        y2 = max(0, min(fh, py + ph))

        if x2 <= x1 or y2 <= y1:
            return

        # 1. Frosted translucent backdrop
        sub = out[y1:y2, x1:x2]
        backdrop = np.full_like(sub, (16, 20, 26))
        alpha = float(min(1.0, max(0.0, 0.88 * spatial.opacity)))
        cv2.addWeighted(backdrop, alpha, sub, 1.0 - alpha, 0, sub)

        # 2. Main card border (cyan or bright green if grabbing)
        is_any_grabbing = (spatial.grabbed_param_name is not None)
        border_color = (0, 255, 140) if is_any_grabbing else (0, 210, 255)
        cv2.rectangle(out, (x1, y1), (x2, y2), border_color, 1, cv2.LINE_AA)

        # 3. Header title banner
        header_h = max(22, int(round(0.038 * fh)))
        hdr_y2 = min(y2, y1 + header_h)
        cv2.rectangle(out, (x1, y1), (x2, hdr_y2), (24, 30, 40), -1)
        cv2.line(out, (x1, hdr_y2), (x2, hdr_y2), border_color, 1)

        # Header Title & Active Effect Badge
        title_text = "PARAMETERS"
        cv2.putText(
            out,
            title_text,
            (x1 + 10, y1 + int(header_h * 0.68)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.40,
            (0, 220, 255),
            1,
            cv2.LINE_AA,
        )

        badge_text = spatial.effect_name.upper()
        (bw, bh), _ = cv2.getTextSize(badge_text, cv2.FONT_HERSHEY_SIMPLEX, 0.32, 1)
        cv2.putText(
            out,
            badge_text,
            (x2 - bw - 8, y1 + int(header_h * 0.68)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.32,
            (0, 255, 140) if is_any_grabbing else (180, 190, 205),
            1,
            cv2.LINE_AA,
        )

        # 4. Render Sliders
        for slider in spatial.sliders:
            # Slider row bounds
            sx = int(round(slider.bounds[0] * fw))
            sy = int(round(slider.bounds[1] * fh))
            sw = int(round(slider.bounds[2] * fw))
            sh = int(round(slider.bounds[3] * fh))
            sx2 = min(fw, sx + sw)
            sy2 = min(fh, sy + sh)

            # Row background highlight if hovered/grabbed
            if slider.grabbed:
                cv2.rectangle(out, (sx, sy), (sx2, sy2), (20, 45, 30), -1)
                cv2.rectangle(out, (sx, sy), (sx2, sy2), (0, 255, 140), 1, cv2.LINE_AA)
            elif slider.hovered:
                cv2.rectangle(out, (sx, sy), (sx2, sy2), (36, 42, 54), -1)
                cv2.rectangle(out, (sx, sy), (sx2, sy2), (0, 200, 240), 1, cv2.LINE_AA)

            # Parameter Label
            lbl_color = (0, 255, 140) if slider.grabbed else ((0, 230, 255) if slider.hovered else (210, 220, 230))
            cv2.putText(
                out,
                slider.label,
                (sx + 6, sy + int(sh * 0.36)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.36,
                lbl_color,
                1,
                cv2.LINE_AA,
            )

            # Value string (formatted nicely)
            if slider.param_type == "int":
                val_str = f"{int(slider.current_value)}"
            else:
                val_str = f"{slider.current_value:.2f}"

            (vw, vh), _ = cv2.getTextSize(val_str, cv2.FONT_HERSHEY_SIMPLEX, 0.36, 1)
            cv2.putText(
                out,
                val_str,
                (sx2 - vw - 6, sy + int(sh * 0.36)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.36,
                (0, 255, 140) if slider.grabbed else (0, 220, 255),
                1,
                cv2.LINE_AA,
            )

            # Track groove
            tx = int(round(slider.track_bounds[0] * fw))
            ty = int(round(slider.track_bounds[1] * fh))
            tw = int(round(slider.track_bounds[2] * fw))
            th = max(3, int(round(slider.track_bounds[3] * fh)))

            # Track background
            cv2.rectangle(out, (tx, ty), (tx + tw, ty + th), (30, 36, 46), -1)

            # Sub-page progress
            prog_w = int(round(slider.handle_position_norm * tw))
            fill_color = (0, 255, 140) if slider.grabbed else (0, 210, 255)
            if prog_w > 0:
                cv2.rectangle(out, (tx, ty), (tx + prog_w, ty + th), fill_color, -1)

            # Handle circle
            hcx = tx + prog_w
            hcy = ty + th // 2

            if slider.grabbed:
                # Glowing grabbed handle
                cv2.circle(out, (hcx, hcy), 8, (0, 255, 140), -1, cv2.LINE_AA)
                cv2.circle(out, (hcx, hcy), 11, (0, 255, 140), 1, cv2.LINE_AA)
                cv2.circle(out, (hcx, hcy), 3, (255, 255, 255), -1, cv2.LINE_AA)
            elif slider.hovered:
                # Glowing hover handle
                cv2.circle(out, (hcx, hcy), 7, (0, 230, 255), -1, cv2.LINE_AA)
                cv2.circle(out, (hcx, hcy), 9, (255, 255, 255), 1, cv2.LINE_AA)
                cv2.circle(out, (hcx, hcy), 2, (10, 20, 30), -1, cv2.LINE_AA)
            else:
                # Normal handle
                cv2.circle(out, (hcx, hcy), 5, (220, 230, 240), -1, cv2.LINE_AA)
                cv2.circle(out, (hcx, hcy), 5, (0, 210, 255), 1, cv2.LINE_AA)

        # 5. Pointer marker on index fingertip
        if pointer_pos is not None and (spatial.hovered_param_name is not None or spatial.grabbed_param_name is not None):
            px_ptr = int(round(pointer_pos[0] * fw))
            py_ptr = int(round(pointer_pos[1] * fh))
            ptr_color = (0, 255, 140) if spatial.grabbed_param_name else (0, 230, 255)
            cv2.circle(out, (px_ptr, py_ptr), 6, ptr_color, 2, cv2.LINE_AA)
            cv2.circle(out, (px_ptr, py_ptr), 2, (255, 255, 255), -1, cv2.LINE_AA)

    def _draw_virtual_menu(
        self,
        out: np.ndarray,
        menu: VirtualMenuData,
        pointer_pos: Optional[Tuple[float, float]],
        fw: int,
        fh: int,
    ) -> None:
        """Draws the in-camera floating Virtual Effect Selector menu."""
        if menu.opacity <= 0.01:
            return

        mx = int(round(menu.position[0] * fw))
        my = int(round(menu.position[1] * fh))
        mw = int(round(menu.size[0] * fw))
        mh = int(round(menu.size[1] * fh))

        # Clamp boundaries inside image
        x1 = max(0, min(fw - 1, mx))
        y1 = max(0, min(fh - 1, my))
        x2 = max(0, min(fw, mx + mw))
        y2 = max(0, min(fh, my + mh))

        if x2 <= x1 or y2 <= y1:
            return

        # 1. Frosted translucent backdrop
        sub = out[y1:y2, x1:x2]
        backdrop = np.full_like(sub, (16, 20, 26))
        alpha = float(min(1.0, max(0.0, 0.88 * menu.opacity)))
        cv2.addWeighted(backdrop, alpha, sub, 1.0 - alpha, 0, sub)

        # 2. Main card border
        border_color = (0, 210, 255) if menu.state != MenuState.SELECTING else (0, 230, 120)
        cv2.rectangle(out, (x1, y1), (x2, y2), border_color, 1, cv2.LINE_AA)

        # 3. Header title banner
        header_h = max(24, int(round(0.040 * fh)))
        hdr_y2 = min(y2, y1 + header_h)
        cv2.rectangle(out, (x1, y1), (x2, hdr_y2), (24, 30, 40), -1)
        cv2.line(out, (x1, hdr_y2), (x2, hdr_y2), border_color, 1)

        # Header Title
        title_text = "EFFECT SELECTOR"
        cv2.putText(
            out,
            title_text,
            (x1 + 10, y1 + int(header_h * 0.68)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            (0, 220, 255),
            1,
            cv2.LINE_AA,
        )

        # State badge
        badge_text = menu.state.value.upper()
        badge_color = (0, 255, 120) if menu.state == MenuState.OPEN else (200, 200, 200)
        (bw, bh), _ = cv2.getTextSize(badge_text, cv2.FONT_HERSHEY_SIMPLEX, 0.32, 1)
        cv2.putText(
            out,
            badge_text,
            (x2 - bw - 8, y1 + int(header_h * 0.68)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.32,
            badge_color,
            1,
            cv2.LINE_AA,
        )

        # 4. Render Menu Items
        for item in menu.items:
            ix = int(round(item.bounds[0] * fw))
            iy = int(round(item.bounds[1] * fh))
            iw = int(round(item.bounds[2] * fw))
            ih = int(round(item.bounds[3] * fh))

            ix2 = min(fw, ix + iw)
            iy2 = min(fh, iy + ih)

            is_selected = (item.id == menu.selected_item_id)
            is_hovered = item.hovered and not is_selected

            if is_selected:
                # Bright selection confirmation state
                cv2.rectangle(out, (ix, iy), (ix2, iy2), (20, 90, 45), -1)
                cv2.rectangle(out, (ix, iy), (ix2, iy2), (0, 240, 120), 2, cv2.LINE_AA)
                label_str = f"[OK] {item.label.upper()}"
                cv2.putText(
                    out,
                    label_str,
                    (ix + 12, iy + int(ih * 0.68)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.42,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )
            elif is_hovered:
                # Hover highlight state
                cv2.rectangle(out, (ix, iy), (ix2, iy2), (60, 45, 15), -1)
                cv2.rectangle(out, (ix, iy), (ix2, iy2), (0, 230, 255), 2, cv2.LINE_AA)
                label_str = f"> {item.label}"
                cv2.putText(
                    out,
                    label_str,
                    (ix + 12, iy + int(ih * 0.68)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.42,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )
            else:
                # Normal state
                cv2.rectangle(out, (ix, iy), (ix2, iy2), (26, 30, 38), -1)
                cv2.rectangle(out, (ix, iy), (ix2, iy2), (40, 46, 56), 1, cv2.LINE_AA)
                cv2.putText(
                    out,
                    f"  {item.label}",
                    (ix + 8, iy + int(ih * 0.68)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.40,
                    (195, 205, 215),
                    1,
                    cv2.LINE_AA,
                )

        # 5. Pointer marker on index fingertip
        if pointer_pos is not None and menu.state in (MenuState.OPENING, MenuState.OPEN, MenuState.SELECTING):
            px_ptr = int(round(pointer_pos[0] * fw))
            py_ptr = int(round(pointer_pos[1] * fh))
            ptr_color = (0, 255, 120) if menu.hovered_item_id else (0, 220, 255)
            cv2.circle(out, (px_ptr, py_ptr), 6, ptr_color, 2, cv2.LINE_AA)
            cv2.circle(out, (px_ptr, py_ptr), 2, (255, 255, 255), -1, cv2.LINE_AA)


    def _draw_geometry_debug(
        self,
        out: np.ndarray,
        geom: InteractionGeometry,
        fw: int,
        fh: int,
    ) -> None:
        """Draws Phase 3 index anchors, connecting axis, center crosshair, and quad vertices."""
        # 1. Draw connecting anchor line if anchors exist
        if geom.left_anchor and geom.right_anchor:
            lx, ly = int(round(geom.left_anchor[0] * fw)), int(round(geom.left_anchor[1] * fh))
            rx, ry = int(round(geom.right_anchor[0] * fw)), int(round(geom.right_anchor[1] * fh))
            cv2.line(out, (lx, ly), (rx, ry), (0, 230, 255), 1, cv2.LINE_AA)
            cv2.circle(out, (lx, ly), 7, (255, 100, 0), 2, cv2.LINE_AA)
            cv2.putText(out, "L", (lx - 4, ly - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 180, 0), 1, cv2.LINE_AA)
            cv2.circle(out, (rx, ry), 7, (0, 150, 255), 2, cv2.LINE_AA)
            cv2.putText(out, "R", (rx - 4, ry - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 200, 255), 1, cv2.LINE_AA)

        # 2. Draw center crosshair
        cx, cy = int(round(geom.center[0] * fw)), int(round(geom.center[1] * fh))
        cv2.drawMarker(out, (cx, cy), (0, 255, 255), cv2.MARKER_CROSS, 16, 2)
        cv2.putText(out, "M", (cx + 6, cy + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 255), 1, cv2.LINE_AA)

        # 3. Draw quad rectangle outline & labeled vertices
        quad_pts = geom.quad.as_pixel_coords(fw, fh)
        cv2.polylines(out, [quad_pts], isClosed=True, color=(0, 255, 255), thickness=1, lineType=cv2.LINE_AA)

        corner_labels = ["P0 (TL)", "P1 (TR)", "P2 (BR)", "P3 (BL)"]
        for i, (px, py) in enumerate(quad_pts):
            cv2.circle(out, (px, py), 4, (0, 255, 255), -1, cv2.LINE_AA)
            cv2.putText(
                out,
                corner_labels[i],
                (px + 6, py - 6),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.35,
                (0, 255, 255),
                1,
                cv2.LINE_AA,
            )

        # 4. Interaction Geometry Telemetry Card (Bottom-Right)
        geom_lines = [
            "INTERACTION GEOMETRY",
            f"Center:   {geom.center[0]:.2f}, {geom.center[1]:.2f}",
            f"Size:     {geom.width:.2f} x {geom.height:.2f}",
            f"Rotation: {geom.rotation_deg:.1f}°",
            f"Scale:    {geom.scale:.2f}",
            f"Stab:     {int(geom.stability * 100)}%",
        ]

        start_x = fw - 210
        start_y = fh - 130
        line_height = 17
        block_h = len(geom_lines) * line_height + 10

        cv2.rectangle(out, (start_x - 8, start_y - 12), (fw - 10, start_y + block_h - 12), (18, 20, 24), -1)
        cv2.rectangle(out, (start_x - 8, start_y - 12), (fw - 10, start_y + block_h - 12), (0, 210, 255), 1)

        for i, line in enumerate(geom_lines):
            c = (0, 210, 255) if i == 0 else (220, 225, 230)
            cv2.putText(
                out,
                line,
                (start_x, start_y + i * line_height),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.38,
                c,
                1,
                cv2.LINE_AA,
            )

    def _draw_portal_debug(
        self,
        out: np.ndarray,
        portal: PortalState,
        fw: int,
        fh: int,
    ) -> None:
        """Draws Phase 4 Portal technical state telemetry."""
        if portal.geometry is None:
            return

        cx, cy = int(round(portal.geometry.center[0] * fw)), int(round(portal.geometry.center[1] * fh))
        portal_badge = f"PORTAL: ACTIVE | Opacity: {int(portal.opacity * 100)}%"
        (tw, th), _ = cv2.getTextSize(portal_badge, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)

        cv2.rectangle(out, (cx - tw // 2 - 6, cy - 24), (cx + tw // 2 + 6, cy - 6), (18, 20, 24), -1)
        cv2.rectangle(out, (cx - tw // 2 - 6, cy - 24), (cx + tw // 2 + 6, cy - 6), (0, 255, 180), 1)
        cv2.putText(
            out,
            portal_badge,
            (cx - tw // 2, cy - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.42,
            (0, 255, 180),
            1,
            cv2.LINE_AA,
        )

    def _draw_spatial_world_objects(
        self,
        out: np.ndarray,
        spatial_world: Any,
        pointer_pos: Optional[Tuple[float, float]],
        fw: int,
        fh: int,
    ) -> None:
        """Renders objects managed by the SpatialWorld container (controls, multi-portals)."""
        if spatial_world is None:
            return

        sorted_objects = spatial_world.get_sorted_objects()
        portals = [o for o in sorted_objects if getattr(o, "object_type", "") == "PORTAL"]

        for obj in sorted_objects:
            if not getattr(obj, "visible", True) or getattr(obj, "opacity", 1.0) <= 0.01:
                continue

            obj_type = getattr(obj, "object_type", "")

            # 1. Multi-portal indicators and selection highlights
            if obj_type == "PORTAL" and len(portals) > 1:
                corners = obj.get_corners() if hasattr(obj, "get_corners") else []
                if len(corners) == 4:
                    pts = np.array([[int(round(c[0] * fw)), int(round(c[1] * fh))] for c in corners], dtype=np.int32)
                    is_selected = getattr(obj, "selected", False)
                    is_hovered = getattr(obj, "hovered", False)

                    border_color = (0, 255, 120) if is_selected else ((0, 220, 255) if is_hovered else (80, 100, 120))
                    thickness = 2 if (is_selected or is_hovered) else 1
                    cv2.polylines(out, [pts], isClosed=True, color=border_color, thickness=thickness, lineType=cv2.LINE_AA)

                    # Label badge
                    top_pt = pts[0]
                    lbl = f"[{'ACTIVE' if is_selected else 'PORTAL'}] {obj.name}"
                    (tw, th), _ = cv2.getTextSize(lbl, cv2.FONT_HERSHEY_SIMPLEX, 0.35, 1)
                    bx1 = max(0, top_pt[0])
                    by1 = max(th + 4, top_pt[1] - 4)
                    cv2.rectangle(out, (bx1, by1 - th - 4), (bx1 + tw + 6, by1 + 2), (18, 20, 24), -1)
                    cv2.rectangle(out, (bx1, by1 - th - 4), (bx1 + tw + 6, by1 + 2), border_color, 1)
                    cv2.putText(out, lbl, (bx1 + 3, by1 - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.35, border_color, 1, cv2.LINE_AA)

            # 2. In-camera Spatial Control sliders
            elif obj_type == "CONTROL":
                from app.spatial.control import SpatialControl
                if isinstance(obj, SpatialControl):
                    cx, cy = obj.position
                    w, h = obj.transform.width, obj.transform.height
                    x1 = int(round((cx - w * 0.5) * fw))
                    y1 = int(round((cy - h * 0.5) * fh))
                    x2 = int(round((cx + w * 0.5) * fw))
                    y2 = int(round((cy + h * 0.5) * fh))

                    if x2 > x1 and y2 > y1:
                        # Background card
                        sub = out[max(0, y1):min(fh, y2), max(0, x1):min(fw, x2)]
                        if sub.size > 0:
                            backdrop = np.full_like(sub, (20, 24, 32))
                            cv2.addWeighted(backdrop, 0.85, sub, 0.15, 0, sub)

                        is_grab = getattr(obj, "grabbed", False)
                        is_hov = getattr(obj, "hovered", False)
                        card_color = (0, 255, 140) if is_grab else ((0, 210, 255) if is_hov else (100, 120, 140))
                        cv2.rectangle(out, (x1, y1), (x2, y2), card_color, 1, cv2.LINE_AA)

                        # Label and value
                        lbl_text = f"{obj.label}: {obj.current_value:.2f}" if obj.param_type != "int" else f"{obj.label}: {int(obj.current_value)}"
                        cv2.putText(out, lbl_text, (x1 + 6, y1 + int((y2 - y1) * 0.42)), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (230, 240, 250), 1, cv2.LINE_AA)

                        # Track & Handle
                        tx1 = x1 + 6
                        tx2 = x2 - 6
                        ty = y1 + int((y2 - y1) * 0.72)
                        th_h = max(2, int(round(0.006 * fh)))
                        cv2.rectangle(out, (tx1, ty), (tx2, ty + th_h), (35, 42, 54), -1)

                        prog_x = tx1 + int(round(obj.normalized_progress * (tx2 - tx1)))
                        if prog_x > tx1:
                            cv2.rectangle(out, (tx1, ty), (prog_x, ty + th_h), card_color, -1)

                        # Handle
                        hc_r = 5 if not is_grab else 7
                        cv2.circle(out, (prog_x, ty + th_h // 2), hc_r, (255, 255, 255) if is_grab else card_color, -1, cv2.LINE_AA)


    @staticmethod
    def to_qimage(frame: np.ndarray) -> QImage:
        """Converts an OpenCV BGR numpy array to a PySide6 QImage efficiently."""
        if frame is None or frame.size == 0:
            return QImage()

        h, w, ch = frame.shape
        bytes_per_line = ch * w

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        qimg = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        return qimg.copy()
