"""Lightweight polygonal face mesh derived from detector landmarks."""

from __future__ import annotations

import math
from typing import Sequence, Tuple


Point = Tuple[int, int]
Polygon = Tuple[int, int, int]


def build_face_mesh(
    bounds: Tuple[float, float, float, float],
    landmarks: Sequence[Tuple[float, float]] = (),
) -> Tuple[Tuple[Point, ...], Tuple[Polygon, ...]]:
    """Build a stable triangular surface from YuNet's five facial anchors.

    YuNet returns right eye, left eye, nose, right mouth, and left mouth.
    When those anchors are unavailable (Haar fallback), reasonable points are
    inferred from the detected face bounds so the polygon mask still works.
    """
    x, y, width, height = bounds
    if width <= 1.0 or height <= 1.0:
        return (), ()

    if len(landmarks) >= 5:
        eye_a, eye_b, nose, mouth_a, mouth_b = landmarks[:5]
        left_eye, right_eye = sorted((eye_a, eye_b), key=lambda point: point[0])
        left_mouth, right_mouth = sorted((mouth_a, mouth_b), key=lambda point: point[0])
    else:
        left_eye = (x + width * 0.34, y + height * 0.38)
        right_eye = (x + width * 0.66, y + height * 0.38)
        nose = (x + width * 0.50, y + height * 0.58)
        left_mouth = (x + width * 0.38, y + height * 0.75)
        right_mouth = (x + width * 0.62, y + height * 0.75)

    eye_dx = right_eye[0] - left_eye[0]
    eye_dy = right_eye[1] - left_eye[1]
    rotation = math.atan2(eye_dy, eye_dx)
    cos_a = math.cos(rotation)
    sin_a = math.sin(rotation)
    center_x = x + width * 0.5
    center_y = y + height * 0.51

    # Ten oval anchors form the face silhouette. Rotating this outline by the
    # eye line makes the mesh follow moderate head tilt without a dense model.
    outline_template = (
        (-0.29, -0.43), (0.00, -0.49), (0.29, -0.43),
        (0.45, -0.24), (0.49, 0.03), (0.39, 0.31),
        (0.00, 0.49), (-0.39, 0.31), (-0.49, 0.03), (-0.45, -0.24),
    )
    points = []
    for norm_x, norm_y in outline_template:
        local_x = norm_x * width
        local_y = norm_y * height
        rotated_x = local_x * cos_a - local_y * sin_a
        rotated_y = local_x * sin_a + local_y * cos_a
        points.append((int(round(center_x + rotated_x)), int(round(center_y + rotated_y))))

    points.extend(
        (int(round(px)), int(round(py)))
        for px, py in (left_eye, right_eye, nose, left_mouth, right_mouth)
    )

    points.extend(
        [
            (int(round((left_eye[0] + right_eye[0]) * 0.5)), int(round(y + height * 0.20))),
            (int(round(left_eye[0])), int(round(left_eye[1] - height * 0.10))),
            (int(round(right_eye[0])), int(round(right_eye[1] - height * 0.10))),
            (
                int(round((points[8][0] + nose[0] + left_mouth[0]) / 3.0)),
                int(round((points[8][1] + nose[1] + left_mouth[1]) / 3.0)),
            ),
            (
                int(round((points[4][0] + nose[0] + right_mouth[0]) / 3.0)),
                int(round((points[4][1] + nose[1] + right_mouth[1]) / 3.0)),
            ),
            (
                int(round((left_mouth[0] + right_mouth[0]) * 0.5)),
                int(round((left_mouth[1] + right_mouth[1]) * 0.5 + height * 0.12)),
            ),
        ]
    )

    # Surface topology: a nose-centered facial fan plus feature triangles for
    # the eyes, cheeks, and mouth. Shared edges make the result read as a mesh.
    polygons = [
        # Forehead and brows
        (0, 1, 15), (1, 2, 15), (0, 15, 16), (2, 17, 15),
        (0, 16, 9), (2, 3, 17),
        # Eyes and bridge
        (16, 15, 10), (15, 17, 11), (10, 15, 12), (15, 11, 12),
        # Left cheek
        (9, 16, 10), (9, 10, 8), (8, 10, 18), (10, 12, 18),
        # Right cheek
        (11, 17, 3), (11, 3, 4), (11, 19, 4), (11, 12, 19),
        # Nose and mouth
        (18, 12, 13), (12, 19, 14), (12, 14, 13),
        (18, 13, 20), (13, 14, 20), (14, 19, 20),
        # Jaw and chin
        (8, 18, 7), (7, 18, 20), (7, 20, 6),
        (6, 20, 5), (20, 19, 5), (19, 4, 5),
    ]
    return tuple(points), tuple(polygons)
