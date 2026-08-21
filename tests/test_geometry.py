"""
Unit tests for Geometry module.
"""

import numpy as np
import pytest

from app.vision.geometry import Geometry


def test_normalize_denormalize_coordinates():
    fw, fh = 1280, 720

    # Normalization
    nx, ny = Geometry.normalize_coordinates(640, 360, fw, fh)
    assert pytest.approx(nx, 0.01) == 0.5
    assert pytest.approx(ny, 0.01) == 0.5

    # Out of bounds clamping during normalization
    nx_neg, ny_neg = Geometry.normalize_coordinates(-50, -50, fw, fh)
    assert nx_neg == 0.0
    assert ny_neg == 0.0

    nx_over, ny_over = Geometry.normalize_coordinates(2000, 1000, fw, fh)
    assert nx_over == 1.0
    assert ny_over == 1.0

    # Denormalization
    dx, dy = Geometry.denormalize_coordinates(0.5, 0.5, fw, fh)
    assert dx == 640
    assert dy == 360


def test_clamp_bounds():
    fw, fh = 640, 480

    # Perfectly inside
    cx, cy, cw, ch = Geometry.clamp_bounds((100, 100, 200, 150), fw, fh)
    assert (cx, cy, cw, ch) == (100, 100, 200, 150)

    # Negative coordinates
    cx, cy, cw, ch = Geometry.clamp_bounds((-50, -30, 200, 100), fw, fh)
    assert cx == 0
    assert cy == 0
    assert cw == 150
    assert ch == 70

    # Exceeding frame dimensions
    cx, cy, cw, ch = Geometry.clamp_bounds((500, 400, 300, 200), fw, fh)
    assert cx == 500
    assert cy == 400
    assert cw == 140
    assert ch == 80


def test_scale_bounds():
    fw, fh = 1000, 1000
    base = (400, 400, 200, 200)

    # 1.5x scale
    sx, sy, sw, sh = Geometry.scale_bounds(base, 1.5, fw, fh)
    assert sw == 300
    assert sh == 300
    assert sx == 350
    assert sy == 350


def test_extract_region():
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    frame[100:200, 100:200] = 255

    region, bounds = Geometry.extract_region(frame, (100, 100, 100, 100))
    assert region is not None
    assert region.shape == (100, 100, 3)
    assert np.all(region == 255)
    assert bounds == (100, 100, 100, 100)

    # Out of bounds region
    region_oob, _ = Geometry.extract_region(frame, (700, 700, 100, 100))
    assert region_oob is None


def test_perspective_quad_and_warp():
    bounds = (50, 50, 100, 100)
    quad = Geometry.compute_perspective_quad(bounds, rotation_deg=0.0, tilt_x=10.0, tilt_y=5.0)
    assert quad.shape == (4, 2)

    image = np.ones((100, 100, 3), dtype=np.uint8) * 128
    src_quad = np.array([[0, 0], [100, 0], [100, 100], [0, 100]], dtype=np.float32)
    dst_quad = np.array([[10, 5], [90, -5], [110, 105], [-10, 95]], dtype=np.float32)

    warped = Geometry.warp_perspective(image, src_quad, dst_quad, (100, 100))
    assert warped.shape == (100, 100, 3)
