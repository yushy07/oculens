"""Coverage for YuNet landmark preservation and polygonal face rendering."""

import numpy as np

from app.core.config import DebugConfig
from app.core.state import MotionState, TrackingState, VisionStatus
from app.rendering.renderer import Renderer
from app.vision.detector import DetectionResult, FaceDetector
from app.vision.face_mesh import build_face_mesh
from app.vision.scene import SceneState, TargetState
from app.vision.tracker import TargetTracker


class _FakeYuNet:
    def setInputSize(self, _size):
        pass

    def detect(self, _frame):
        # bbox, right/left eye, nose, right/left mouth, confidence
        face = np.array(
            [50, 40, 100, 120, 80, 80, 120, 82, 100, 105, 120, 130, 80, 130, 0.96],
            dtype=np.float32,
        )
        return 1, np.asarray([face])


def test_yunet_landmarks_are_scaled_and_rotation_is_extracted():
    detector = FaceDetector(process_max_dim=320, model_path="missing.onnx")
    detector._yunet = _FakeYuNet()
    detector._cascade = None
    result = detector.detect(np.zeros((480, 640, 3), dtype=np.uint8))
    assert result is not None
    assert len(result.face_landmarks) == 5
    assert result.face_landmarks[0] == (160.0, 160.0)
    assert abs(result.rotation_deg) < 5.0


def test_face_mesh_has_stable_polygon_topology():
    landmarks = ((135, 145), (185, 147), (160, 170), (140, 195), (180, 195))
    points, polygons = build_face_mesh((100, 100, 120, 140), landmarks)
    assert len(points) == 21
    assert len(polygons) == 30
    assert all(len(polygon) == 3 for polygon in polygons)
    assert max(max(polygon) for polygon in polygons) < len(points)


def test_tracker_smooths_landmarks_and_builds_mesh():
    tracker = TargetTracker(smoothing_factor=0.7)
    first = DetectionResult(
        target_type="face",
        bounds=(100, 100, 120, 140),
        center=(160, 170),
        confidence=0.9,
        face_landmarks=((135, 145), (185, 145), (160, 170), (140, 195), (180, 195)),
    )
    target1 = tracker.update(first, 1.0, 640, 480)
    moved = DetectionResult(
        target_type="face",
        bounds=(110, 100, 120, 140),
        center=(170, 170),
        confidence=0.92,
        face_landmarks=((145, 145), (195, 145), (170, 170), (150, 195), (190, 195)),
    )
    target2 = tracker.update(moved, 1.1, 640, 480)
    assert target1 is not None and target2 is not None
    assert target1.face_landmarks[0][0] < target2.face_landmarks[0][0] < 145
    assert len(target2.face_mesh_points) == 21
    assert len(target2.face_mesh_polygons) == 30


def test_renderer_draws_polygon_mesh_over_face():
    points, polygons = build_face_mesh(
        (100, 80, 140, 170),
        ((140, 135), (200, 135), (170, 165), (145, 205), (195, 205)),
    )
    target = TargetState(
        id=1,
        target_type="face",
        bounds=(100, 80, 140, 170),
        normalized_bounds=(0.2, 0.2, 0.3, 0.4),
        center=(170, 165),
        normalized_center=(0.4, 0.4),
        size=(140, 170),
        confidence=0.95,
        tracking_state=TrackingState.TRACKING,
        face_mesh_points=points,
        face_mesh_polygons=polygons,
    )
    scene = SceneState(
        frame_id=1,
        timestamp=1.0,
        target=target,
        motion_state=MotionState.STATIONARY,
        vision_status=VisionStatus.LIVE,
        frame_dimensions=(400, 300),
    )
    frame = np.full((300, 400, 3), 60, dtype=np.uint8)
    clean = Renderer().render(frame, scene, DebugConfig(enabled=False))
    debug = Renderer().render(frame, scene, DebugConfig(enabled=True))
    assert clean.shape == frame.shape
    assert np.array_equal(clean, frame)
    assert not np.array_equal(debug, frame)
