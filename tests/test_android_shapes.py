"""The Android app's own answers about small shapes are the desktop OpenCV's, to the last bit."""

import importlib.util
import random
from pathlib import Path

import cv2
import numpy as np
import pytest

FILE = Path(__file__).parents[1] / "android/app/src/main/python/cv2/shapes.py"
_spec = importlib.util.spec_from_file_location("android_shapes", FILE)
shapes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shapes)

MANY = 4000


@pytest.fixture
def chance():
    return random.Random(7)


def _box(chance, spread=60.0):
    """A tilted box near the others, some of them flat, upright or of whole numbers."""
    sizes = [chance.choice([0.0, 1.0, chance.uniform(0, 40), chance.uniform(0, 300)]) for _ in "wh"]
    angle = chance.choice([0.0, 90.0, 45.0, chance.uniform(-90, 90)])
    middle = chance.uniform(0, spread), chance.uniform(0, spread)
    if chance.random() < 0.3:
        middle = tuple(map(round, middle))
    return middle, tuple(sizes), angle


def test_a_tilted_box_has_its_corners_where_opencv_puts_them(chance):
    for _ in range(MANY):
        box = _box(chance, 3000.0)
        assert np.array_equal(shapes.box_points(box), cv2.boxPoints(box)), box


@pytest.mark.parametrize("whole", [True, False])
def test_a_point_is_in_a_polygon_on_its_edge_or_outside_as_opencv_says(chance, whole):
    seen = set()
    for _ in range(MANY):
        corners = cv2.boxPoints(_box(chance)) if chance.random() < 0.5 else None
        if corners is None:
            corners = [[chance.uniform(0, 9) for _ in "xy"] for _ in range(chance.randint(1, 9))]
        polygon = np.array(corners, np.float32)
        point = [chance.uniform(0, 9), chance.uniform(0, 9)]
        if whole:
            polygon, point = polygon.astype(np.int32), [float(round(part)) for part in point]
        elif chance.random() < 0.3:
            point = [float(part) for part in polygon[0]]  # on a corner
        wanted = cv2.pointPolygonTest(polygon, point, False)
        assert shapes.point_polygon_test(polygon, point) == wanted, (polygon.tolist(), point)
        seen.add(wanted)
    assert seen == {-1.0, 0.0, 1.0}


def test_whole_numbers_of_sixty_four_bits_are_read_as_homr_gives_them():
    corners = np.array([[10, 10], [30, 10], [30, 20], [10, 20]], np.int64)
    answers = [shapes.point_polygon_test(corners, at) for at in ((20, 15), (30, 15), (31, 15))]
    assert answers == [1.0, 0.0, -1.0]


@pytest.mark.parametrize("kind", [np.int32, np.float32])
def test_the_upright_box_around_points_is_opencvs(chance, kind):
    for _ in range(MANY):
        points = [[chance.uniform(-50, 900) for _ in "xy"] for _ in range(chance.randint(1, 9))]
        points = np.array(points, kind).reshape(-1, 1, 2)
        assert shapes.bounding_rect(points) == cv2.boundingRect(points)


def test_three_points_are_taken_to_three_others_by_opencvs_matrix(chance):
    for _ in range(MANY):
        spread = chance.choice([9, 900, 3000])
        source, target = (
            np.array([[chance.uniform(0, spread) for _ in "xy"] for _ in range(3)], np.float32)
            for _ in range(2)
        )
        if chance.random() < 0.3:
            source = np.rint(source)  # some of these are the same twice, or on one line
        wanted = cv2.getAffineTransform(source, target)
        assert np.array_equal(shapes.affine_transform(source, target), wanted), source


def test_boxes_said_to_be_apart_are_apart_for_opencv(chance):
    apart = 0
    for _ in range(MANY):
        one, other = _box(chance, 400.0), _box(chance, 400.0)
        kind, region = cv2.rotatedRectangleIntersection(one, other)
        if shapes.boxes_apart(one, other):
            apart += 1
            assert (kind, region) == (cv2.INTERSECT_NONE, None), (one, other)
    assert apart > MANY / 4


def test_polygons_said_to_be_apart_are_apart_for_opencv(chance):
    apart = 0
    for _ in range(MANY):
        one, other = (cv2.boxPoints(_box(chance, 400.0)) for _ in range(2))
        if shapes.polygons_apart(one, other):
            apart += 1
            assert cv2.intersectConvexConvex(one, other)[0] == 0.0  # its points say nothing
    assert apart > MANY / 8
