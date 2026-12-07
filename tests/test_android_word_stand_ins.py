"""The phone's stand-ins for pyclipper and shapely grow RapidOCR's boxes as the real ones do.

RapidOCR grows each box of words it finds by its area times 1.6 over its perimeter, with round
corners, and keeps the smallest rectangle around the grown shape (``DBPostProcess.unclip`` and
``get_mini_boxes``). The app's stand-ins (``android/app/src/main/python``) must give that
rectangle exactly, for boxes of every size, slant and winding.
"""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import cv2
import numpy as np
import pyclipper
import pytest
from shapely.geometry import Polygon

STAND_INS = Path(__file__).resolve().parents[1] / "android" / "app" / "src" / "main" / "python"


def _load(name: str, path: Path) -> ModuleType:
    """A stand-in module under a name of its own, beside the real one."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


phone_clipper = _load("phone_pyclipper", STAND_INS / "pyclipper" / "__init__.py")
phone_geometry = _load("phone_shapely_geometry", STAND_INS / "shapely" / "geometry.py")


def _unclip(clipper: ModuleType, polygon: type, box: np.ndarray) -> tuple[float, np.ndarray]:
    """RapidOCR's ``unclip``, with the given packages."""
    poly = polygon(box)
    distance = poly.area * 1.6 / poly.length
    offset = clipper.PyclipperOffset()
    offset.AddPath(box, clipper.JT_ROUND, clipper.ET_CLOSEDPOLYGON)
    return distance, np.array(offset.Execute(distance)).reshape((-1, 1, 2))


def _boxes() -> list[np.ndarray]:
    rng = np.random.default_rng(3)
    boxes = []
    for _trial in range(600):
        cx, cy = rng.uniform(20, 900, 2)
        width, height = rng.uniform(2, 300), rng.uniform(2, 60)
        angle = rng.choice([0.0, 90.0, rng.uniform(-45, 45)])
        box = cv2.boxPoints(((cx, cy), (width, height), angle))
        boxes.append(box[::-1].copy() if rng.random() < 0.5 else box)
    return boxes


def test_a_box_grows_into_the_rectangle_the_real_packages_give() -> None:
    for box in _boxes():
        real_distance, real = _unclip(pyclipper, Polygon, box)
        phone_distance, phone = _unclip(phone_clipper, phone_geometry.Polygon, box)
        assert phone_distance == pytest.approx(real_distance)
        real_corners = np.sort(cv2.boxPoints(cv2.minAreaRect(real)), axis=0)
        phone_corners = np.sort(cv2.boxPoints(cv2.minAreaRect(phone)), axis=0)
        np.testing.assert_allclose(phone_corners, real_corners, atol=1e-3)


def test_a_polygons_area_and_perimeter() -> None:
    square = phone_geometry.Polygon([(0, 0), (4, 0), (4, 3), (0, 3), (0, 0)])
    assert (square.area, square.length) == (12.0, 14.0)
    assert phone_geometry.Polygon([(0, 0), (0, 3), (4, 3), (4, 0)]).area == 12.0


def test_only_what_rapidocr_asks_for_is_offered() -> None:
    offset = phone_clipper.PyclipperOffset()
    with pytest.raises(NotImplementedError):
        offset.AddPath([(0, 0), (4, 0), (4, 3)], phone_clipper.JT_MITER, 0)
