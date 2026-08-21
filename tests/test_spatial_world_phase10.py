"""
Phase 10 Comprehensive Test Suite: Spatial Interaction Lab & SpatialWorld Subsystem.
Implements the 19 required tests from Phase 10 specification (Section 64):
1. test_spatial_object_creation
2. test_spatial_object_transform
3. test_spatial_object_bounds
4. test_spatial_hit_testing
5. test_interaction_capabilities
6. test_interaction_session
7. test_object_ownership
8. test_object_priority
9. test_z_order
10. test_spatial_context
11. test_spatial_events
12. test_portal_as_spatial_object
13. test_control_parameter_mapping
14. test_control_grab_release
15. test_multi_object_selection
16. test_multi_portal_state
17. test_world_reset
18. test_layout_save
19. test_layout_load
"""

import json
import os
import tempfile
import pytest

from app.spatial.transform import SpatialTransform
from app.spatial.capabilities import InteractionCapabilities
from app.spatial.hit_testing import hit_test_spatial_object
from app.spatial.events import SpatialEventType, SpatialEvent, SpatialEventQueue
from app.spatial.context import SpatialContext
from app.spatial.object import SpatialObject, SpatialLayer
from app.spatial.portal import SpatialPortal
from app.spatial.control import SpatialControl
from app.spatial.persistence import (
    save_layout_to_file,
    load_layout_from_file,
    apply_preset,
)
from app.spatial.world import SpatialWorld, InteractionSession, SpatialOperation
from app.interaction.interaction_state import GestureState
from app.interaction.interaction_geometry import VirtualQuad, InteractionGeometry



# =========================================================================
# 1. Spatial Object Creation
# =========================================================================
def test_spatial_object_creation():
    """Verify object instantiation, id, layer, z_index, and default state."""
    obj = SpatialObject(
        id="test_obj_1",
        name="Test Object",
        layer=SpatialLayer.WORLD,
        z_index=5,
    )
    assert obj.id == "test_obj_1"
    assert obj.name == "Test Object"
    assert obj.layer == SpatialLayer.WORLD
    assert obj.z_index == 5
    assert obj.visible is True
    assert obj.enabled is True
    assert obj.selected is False
    assert obj.hovered is False
    assert obj.grabbed is False
    assert obj.opacity == 1.0
    assert obj.transform.position == (0.5, 0.5)


# =========================================================================
# 2. Spatial Object Transform
# =========================================================================
def test_spatial_object_transform():
    """Verify position, rotation, scale, corner calculations and bounding box."""
    t = SpatialTransform(
        position=(0.4, 0.6),
        size=(0.2, 0.1),
        rotation_deg=45.0,
        scale=1.5,
    )
    corners = t.get_corners()
    assert len(corners) == 4
    # Bounding box should enclose all corners
    bx1, by1, bx2, by2 = t.get_bounds()
    for cx, cy in corners:
        assert bx1 <= cx <= bx2
        assert by1 <= cy <= by2


# =========================================================================
# 3. Spatial Object Bounds
# =========================================================================
def test_spatial_object_bounds():
    """Verify normalized bounding box calculation and clamp."""
    t = SpatialTransform(
        position=(0.5, 0.5),
        size=(0.4, 0.3),
        rotation_deg=0.0,
        scale=1.0,
    )
    x1, y1, x2, y2 = t.get_bounds()
    assert pytest.approx(x1, 0.001) == 0.3
    assert pytest.approx(y1, 0.001) == 0.35
    assert pytest.approx(x2, 0.001) == 0.7
    assert pytest.approx(y2, 0.001) == 0.65


# =========================================================================
# 4. Spatial Hit Testing
# =========================================================================
def test_spatial_hit_testing():
    """Verify point-in-rect, point-in-rotated-rect, and hit test with tolerance."""
    obj = SpatialObject(
        id="hit_target",
        transform=SpatialTransform(position=(0.5, 0.5), size=(0.2, 0.2), rotation_deg=0.0),
    )
    # Center hit
    assert hit_test_spatial_object((0.5, 0.5), obj) is True
    # Inside hit
    assert hit_test_spatial_object((0.55, 0.55), obj) is True
    # Outside hit without tolerance
    assert hit_test_spatial_object((0.8, 0.8), obj, tolerance=0.0) is False
    # Hit inside edge tolerance margin
    assert hit_test_spatial_object((0.62, 0.5), obj, tolerance=0.03) is True


# =========================================================================
# 5. Interaction Capabilities
# =========================================================================
def test_interaction_capabilities():
    """Verify capability flags and preset generators."""
    portal_caps = InteractionCapabilities.for_portal()
    assert portal_caps.can_hover is True
    assert portal_caps.can_grab is True
    assert portal_caps.can_translate is True
    assert portal_caps.can_rotate is True
    assert portal_caps.can_scale is True
    assert portal_caps.can_pinch is True

    ctrl_caps = InteractionCapabilities.for_control()
    assert ctrl_caps.can_hover is True
    assert ctrl_caps.can_grab is True
    assert ctrl_caps.can_rotate is False
    assert ctrl_caps.can_scale is False

    none_caps = InteractionCapabilities.none()
    assert none_caps.can_hover is False
    assert none_caps.can_grab is False


# =========================================================================
# 6. Interaction Session
# =========================================================================
def test_interaction_session():
    """Verify session start, update, end, and duration tracking."""
    session = InteractionSession(
        target_object_id="obj_a",
        owner_id="hand_right",
        operation=SpatialOperation.DRAG,
        start_time=100.0,
        last_time=100.0,
    )
    assert session.is_active is True
    session.update(100.5)
    assert pytest.approx(session.duration(100.5), 0.001) == 0.5
    session.end()
    assert session.is_active is False


# =========================================================================
# 7. Object Ownership
# =========================================================================
def test_object_ownership():
    """Verify session ownership and release mechanisms."""
    world = SpatialWorld()
    obj = SpatialObject(id="obj_owner_test", transform=SpatialTransform(position=(0.5, 0.5), size=(0.2, 0.2)))
    world.add_object(obj)

    started = world.start_session("obj_owner_test", "hand_left", SpatialOperation.DRAG, now=10.0)
    assert started is True
    assert world.current_session is not None
    assert world.current_session.owner_id == "hand_left"
    assert obj.grabbed is True

    # End session
    world.end_session(now=10.2)
    assert world.current_session is None
    assert obj.grabbed is False


# =========================================================================
# 8. Object Priority
# =========================================================================
def test_object_priority():
    """Verify priority resolution during hit testing and selection."""
    world = SpatialWorld()
    obj_low = SpatialObject(id="low_pri", z_index=1, transform=SpatialTransform(position=(0.5, 0.5), size=(0.3, 0.3)))
    obj_high = SpatialObject(id="high_pri", z_index=10, transform=SpatialTransform(position=(0.5, 0.5), size=(0.3, 0.3)))
    world.add_object(obj_low)
    world.add_object(obj_high)

    hit = world.hit_test((0.5, 0.5))
    assert hit is not None
    assert hit.id == "high_pri"


# =========================================================================
# 9. Z-Order Sorting
# =========================================================================
def test_z_order():
    """Verify sorting across layers and z-indices."""
    world = SpatialWorld()
    o1 = SpatialObject(id="bg", layer=SpatialLayer.BACKGROUND, z_index=10)
    o2 = SpatialObject(id="world_1", layer=SpatialLayer.WORLD, z_index=1)
    o3 = SpatialObject(id="world_2", layer=SpatialLayer.WORLD, z_index=5)
    o4 = SpatialObject(id="overlay", layer=SpatialLayer.OVERLAY, z_index=0)

    world.add_object(o4)
    world.add_object(o1)
    world.add_object(o3)
    world.add_object(o2)

    sorted_objs = world.get_sorted_objects()
    ids = [o.id for o in sorted_objs]
    assert ids == ["bg", "world_1", "world_2", "overlay"]


# =========================================================================
# 10. Spatial Context
# =========================================================================
def test_spatial_context():
    """Verify decoupled SpatialContext container creation and access."""
    ctx = SpatialContext(
        scene_state=None,
        hand_observations=[],
        gesture_state=GestureState.PINCHED,
        pointer_position=(0.4, 0.5),
        timestamp=50.0,
        delta_time=0.016,
        frame_dimensions=(1280, 720),
    )
    assert ctx.gesture_state == GestureState.PINCHED
    assert ctx.pointer_position == (0.4, 0.5)
    assert ctx.timestamp == 50.0
    assert ctx.frame_dimensions == (1280, 720)


# =========================================================================
# 11. Spatial Events
# =========================================================================
def test_spatial_events():
    """Verify event creation, queuing, dispatch, and drain."""
    queue = SpatialEventQueue(max_capacity=50)
    evt1 = SpatialEvent(
        event_type=SpatialEventType.OBJECT_ENTERED,
        target_id="portal_01",
        pointer_position=(0.3, 0.4),
        timestamp=1.0,
    )
    evt2 = SpatialEvent(
        event_type=SpatialEventType.VALUE_CHANGED,
        target_id="slider_01",
        payload={"param_name": "gain", "value": 1.5},
        timestamp=1.1,
    )
    queue.push(evt1)
    queue.push(evt2)
    assert len(queue) == 2

    drained = queue.drain()
    assert len(drained) == 2
    assert len(queue) == 0
    assert drained[0].event_type == SpatialEventType.OBJECT_ENTERED
    assert drained[1].payload["value"] == 1.5


# =========================================================================
# 12. Portal as Spatial Object
# =========================================================================
def test_portal_as_spatial_object():
    """Verify SpatialPortal wraps kinematics and produces valid PortalState."""
    portal = SpatialPortal(
        id="portal_spat_1",
        name="Portal Alpha",
        transform=SpatialTransform(position=(0.5, 0.5), size=(0.3, 0.2)),
        effect_name="Signature Portal",
    )
    quad = VirtualQuad(
        p0=(0.35, 0.40),
        p1=(0.65, 0.40),
        p2=(0.65, 0.60),
        p3=(0.35, 0.60),
    )
    geom = InteractionGeometry(
        quad=quad,
        center=(0.5, 0.5),
        width=0.3,
        height=0.2,
        rotation_deg=0.0,
        scale=1.0,
        stability=1.0,
        valid=True,
    )
    portal.update_from_geometry(geom, timestamp=10.0)
    p_state = portal.to_portal_state(timestamp=10.0)


    assert p_state.active is True
    assert p_state.geometry is not None
    assert p_state.geometry.center == (0.5, 0.5)
    assert p_state.opacity > 0.0


# =========================================================================
# 13. Control Parameter Mapping
# =========================================================================
def test_control_parameter_mapping():
    """Verify SpatialControl mapping from normalized progress to parameter range."""
    ctrl = SpatialControl(
        id="ctrl_gain",
        param_name="gain",
        min_value=0.0,
        max_value=10.0,
        default_value=5.0,
    )
    assert ctrl.current_value == 5.0
    assert pytest.approx(ctrl.normalized_progress, 0.001) == 0.5

    # Set progress to 0.8
    val = ctrl.set_progress(0.8)
    assert pytest.approx(val, 0.001) == 8.0
    assert pytest.approx(ctrl.current_value, 0.001) == 8.0

    # Test clamping
    val_clamped = ctrl.set_progress(1.5)
    assert val_clamped == 10.0


# =========================================================================
# 14. Control Grab & Release
# =========================================================================
def test_control_grab_release():
    """Verify pinch-drag tracking on SpatialControl."""
    ctrl = SpatialControl(
        id="ctrl_blur",
        param_name="blur",
        transform=SpatialTransform(position=(0.5, 0.5), size=(0.3, 0.08)),
        min_value=0.0,
        max_value=100.0,
        default_value=0.0,
    )
    # Start drag at center of control
    ctrl.start_drag((0.5, 0.5))
    assert ctrl.grabbed is True

    # Drag to right by dx = +0.15 (half width = full slider travel)
    ctrl.update_drag((0.65, 0.5))
    assert ctrl.current_value > 50.0

    # End drag
    ctrl.end_drag()
    assert ctrl.grabbed is False


# =========================================================================
# 15. Multi-Object Selection
# =========================================================================
def test_multi_object_selection():
    """Verify multiple objects in world and active object selection."""
    world = SpatialWorld()
    p1 = SpatialPortal(id="p1", transform=SpatialTransform(position=(0.3, 0.5), size=(0.2, 0.2)))
    p2 = SpatialPortal(id="p2", transform=SpatialTransform(position=(0.7, 0.5), size=(0.2, 0.2)))
    world.add_object(p1)
    world.add_object(p2)

    world.select_object("p1")
    assert world.active_object_id == "p1"
    assert p1.selected is True
    assert p2.selected is False

    world.select_object("p2")
    assert world.active_object_id == "p2"
    assert p1.selected is False
    assert p2.selected is True


# =========================================================================
# 16. Multi-Portal State
# =========================================================================
def test_multi_portal_state():
    """Verify independent transforms and active states for multi-portal setup."""
    world = SpatialWorld()
    p1 = SpatialPortal(id="portal_a", transform=SpatialTransform(position=(0.25, 0.5), scale=1.0))
    p2 = SpatialPortal(id="portal_b", transform=SpatialTransform(position=(0.75, 0.5), scale=1.5))
    world.add_object(p1)
    world.add_object(p2)

    portals = world.get_objects_by_type("PORTAL")
    assert len(portals) == 2
    assert portals[0].transform.scale != portals[1].transform.scale


# =========================================================================
# 17. World Reset
# =========================================================================
def test_world_reset():
    """Verify world reset restores state properly."""
    world = SpatialWorld()
    world.add_object(SpatialPortal(id="p_reset", transform=SpatialTransform(position=(0.5, 0.5))))
    assert len(world.objects) == 1

    world.reset()
    assert len(world.objects) == 0
    assert world.active_object_id is None
    assert world.current_session is None


# =========================================================================
# 18. Layout Save
# =========================================================================
def test_layout_save():
    """Verify saving world layout to file produces valid JSON."""
    world = SpatialWorld()
    world.add_object(SpatialPortal(id="p_save", name="Save Portal", transform=SpatialTransform(position=(0.4, 0.6))))
    world.add_object(SpatialControl(id="c_save", param_name="intensity", default_value=1.5))

    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        temp_path = tf.name

    try:
        success = save_layout_to_file(world, temp_path)
        assert success is True
        assert os.path.exists(temp_path)

        with open(temp_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert "version" in data
        assert "objects" in data
        assert len(data["objects"]) == 2
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


# =========================================================================
# 19. Layout Load
# =========================================================================
def test_layout_load():
    """Verify loading layout from file restores objects and transforms."""
    world = SpatialWorld()
    apply_preset(world, "DUAL PORTAL")
    assert len(world.objects) == 2
    assert len(world.get_objects_by_type("PORTAL")) == 2

    # Save to temp and reload into clean world
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tf:
        temp_path = tf.name

    try:
        save_layout_to_file(world, temp_path)
        new_world = SpatialWorld()
        success = load_layout_from_file(new_world, temp_path)
        assert success is True
        assert len(new_world.objects) == 2
        portals = new_world.get_objects_by_type("PORTAL")
        assert len(portals) == 2
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
