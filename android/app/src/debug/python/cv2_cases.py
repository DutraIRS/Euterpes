"""OpenCV calls as homr and the page readers make them, to compare the app's with the desktop's.

Each case takes a ``cv2`` module and the inputs, and returns what it gives. The desktop runs them
with the real OpenCV and saves inputs and results (``android/make_cv2_cases.py``); the debug
build runs them again with the app's stand-in and compares (``euterpes_selfcheck.py``).
"""

from __future__ import annotations

import base64
import os
import tempfile
from collections.abc import Callable
from typing import Any

import numpy as np

Inputs = dict[str, Any]


def _contours(cv2: Any, d: Inputs) -> list[Any]:
    return list(d["contours"])


def _clahe(cv2: Any, d: Inputs) -> Any:
    return cv2.createCLAHE(clipLimit=1.0, tileGridSize=(8, 8)).apply(d["grey"])


def _lsd(cv2: Any, d: Inputs) -> Any:
    return cv2.createLineSegmentDetector().detect(d["grey"])[0]


def _subdiv(cv2: Any, d: Inputs) -> Any:
    points = d["mesh"]
    x, y, w, h = cv2.boundingRect(points.reshape(-1, 1, 2))
    subdiv = cv2.Subdiv2D((x - 10, y - 10, w + 20, h + 20))
    for point in points:
        subdiv.insert((float(point[0]), float(point[1])))
    return subdiv.getTriangleList()


def _roundtrip(cv2: Any, d: Inputs) -> Any:
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "page.png")
        cv2.imwrite(path, d["bgr"])
        return cv2.imread(path)


def _filled_contour(cv2: Any, d: Inputs) -> Any:
    contour = d["contour"]
    x, y, w, h = cv2.boundingRect(contour)
    mask = np.zeros((h, w), np.uint8)
    cv2.drawContours(mask, [contour - (x, y)], -1, 255, thickness=cv2.FILLED)
    return mask


def _affine(d: Inputs) -> tuple[Any, Any]:
    source = np.array([[10, 10], [200, 30], [40, 180]], np.float32)
    target = np.array([[12, 14], [205, 26], [35, 186]], np.float32)
    return source, target


def _perspective(d: Inputs) -> tuple[Any, Any]:
    """A slanted box of words and the upright one RapidOCR straightens it into."""
    source = np.array([[40, 40], [130, 50], [120, 110], [30, 100]], np.float32)
    target = np.array([[0, 0], [100, 0], [100, 64], [0, 64]], np.float32)
    return source, target


def _maps(d: Inputs) -> tuple[Any, Any]:
    height, width = d["grey"].shape
    x, y = np.meshgrid(np.arange(width), np.arange(height))
    return (x + 2.5 * np.sin(y / 17)).astype(np.float32), (y + 1.5 * np.cos(x / 23)).astype(
        np.float32
    )


_ELLIPSE = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]])

CASES: dict[str, Callable[[Any, Inputs], Any]] = {
    "imwrite and imread": _roundtrip,
    "imdecode": lambda cv2, d: cv2.imdecode(d["png"], cv2.IMREAD_GRAYSCALE),
    "imdecode of no picture": lambda cv2, d: cv2.imdecode(
        np.arange(40, dtype=np.uint8), cv2.IMREAD_GRAYSCALE
    ),
    "cvtColor to grey": lambda cv2, d: cv2.cvtColor(d["bgr"], cv2.COLOR_BGR2GRAY),
    "cvtColor to colour": lambda cv2, d: cv2.cvtColor(d["grey"], cv2.COLOR_GRAY2BGR),
    "resize smaller": lambda cv2, d: cv2.resize(d["grey"], (200, 150)),
    "resize colour": lambda cv2, d: cv2.resize(d["bgr"], (480, 360)),
    "resize cubic floats": lambda cv2, d: cv2.resize(
        d["field"], (320, 240), interpolation=cv2.INTER_CUBIC
    ),
    "rotate half a turn": lambda cv2, d: cv2.rotate(d["bgr"], cv2.ROTATE_180),
    "rotate a quarter turn": lambda cv2, d: cv2.rotate(d["grey"], cv2.ROTATE_90_COUNTERCLOCKWISE),
    "copyMakeBorder": lambda cv2, d: cv2.copyMakeBorder(
        d["bgr"], 3, 9, 0, 14, cv2.BORDER_CONSTANT, value=(0, 0, 0)
    ),
    "mean with a mask": lambda cv2, d: cv2.mean(d["field"][2:20, 3:30], d["ones"][:18, :27]),
    "mean": lambda cv2, d: cv2.mean(d["bgr"]),
    "threshold": lambda cv2, d: cv2.threshold(d["grey"], 97, 255, cv2.THRESH_BINARY),
    "threshold a fraction": lambda cv2, d: cv2.threshold(d["ones"], 0.1, 1, cv2.THRESH_BINARY),
    "adaptiveThreshold": lambda cv2, d: cv2.adaptiveThreshold(
        d["grey"], 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
    ),
    "calcHist": lambda cv2, d: cv2.calcHist([d["bgr"]], [0], None, [256], [0, 256]),
    "createCLAHE": _clahe,
    "blur": lambda cv2, d: cv2.blur(d["bgr"], (7, 7)),
    "GaussianBlur": lambda cv2, d: cv2.GaussianBlur(d["field"], (0, 0), 1.2),
    "GaussianBlur of a page": lambda cv2, d: cv2.GaussianBlur(d["grey"], (0, 0), 1.6),
    "matchTemplate": lambda cv2, d: cv2.matchTemplate(
        d["field"], d["field"][5:17, 8:20], cv2.TM_CCOEFF_NORMED
    ),
    "filter2D": lambda cv2, d: cv2.filter2D(d["grey"], cv2.CV_64F, _ELLIPSE),
    "getStructuringElement": lambda cv2, d: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 35)),
    "dilate": lambda cv2, d: cv2.dilate(
        d["ones"], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 3))
    ),
    "erode twice": lambda cv2, d: cv2.erode(d["ones"], np.ones((3, 3), np.uint8), iterations=2),
    "morphologyEx close": lambda cv2, d: cv2.morphologyEx(
        d["ink"], cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)
    ),
    "morphologyEx erode": lambda cv2, d: cv2.morphologyEx(
        d["ink"], cv2.MORPH_ERODE, np.ones((9, 9), np.uint8)
    ),
    "subtract": lambda cv2, d: cv2.subtract(d["grey"], d["shade"]),
    "add": lambda cv2, d: cv2.add(d["grey"], d["shade"]),
    "bitwise_and with a mask": lambda cv2, d: cv2.bitwise_and(d["bgr"], d["bgr"], mask=d["mask"]),
    "bitwise_not": lambda cv2, d: cv2.bitwise_not(d["grey"]),
    "findContours tree": lambda cv2, d: cv2.findContours(
        d["ink"], cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE
    ),
    "findContours outer": lambda cv2, d: cv2.findContours(
        d["ink"], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    ),
    "findContours of nothing": lambda cv2, d: cv2.findContours(
        np.zeros((20, 20), np.uint8), cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE
    ),
    "connectedComponents": lambda cv2, d: cv2.connectedComponents(d["ones"], connectivity=8),
    "connectedComponentsWithStats": lambda cv2, d: cv2.connectedComponentsWithStats(d["ones"]),
    "connectedComponentsWithStats by sides": lambda cv2, d: cv2.connectedComponentsWithStats(
        d["ink"], connectivity=4
    ),
    "moments": lambda cv2, d: sorted(
        cv2.moments(d["ones"][30:80, 40:90], True).items()
    ),
    "contourArea": lambda cv2, d: [cv2.contourArea(c) for c in _contours(cv2, d)],
    "boundingRect": lambda cv2, d: [cv2.boundingRect(c) for c in _contours(cv2, d)],
    "convexHull": lambda cv2, d: cv2.convexHull(d["contour"]),
    "minAreaRect": lambda cv2, d: [cv2.minAreaRect(c) for c in _contours(cv2, d)],
    "minAreaRect of a line": lambda cv2, d: cv2.minAreaRect(np.array([[10, 20], [200, 24]])),
    "boxPoints": lambda cv2, d: [cv2.boxPoints(cv2.minAreaRect(c)) for c in _contours(cv2, d)],
    "fitEllipse": lambda cv2, d: [cv2.fitEllipse(c) for c in _contours(cv2, d) if len(c) >= 5],
    "pointPolygonTest": lambda cv2, d: [
        cv2.pointPolygonTest(d["box"], (float(x), float(y)), False)
        for x, y in [(50, 50), (100, 90), (10, 200), (120, 60)]
    ],
    "intersectConvexConvex": lambda cv2, d: cv2.intersectConvexConvex(
        d["box"].astype(np.float32), (d["box"] + 15).astype(np.float32)
    )[0],
    "rotatedRectangleIntersection": lambda cv2, d: [
        cv2.rotatedRectangleIntersection(((50, 50), (40, 20), 10), other)[0]
        for other in (((60, 55), (40, 20), 80), ((300, 300), (10, 10), 0))
    ],
    "ellipse2Poly": lambda cv2, d: cv2.ellipse2Poly((100, 80), (30, 12), 20, 0, 360, 10),
    "HoughLinesP": lambda cv2, d: cv2.HoughLinesP(
        d["lines"], 1, np.pi / 180, 100, minLineLength=100, maxLineGap=10
    ),
    "createLineSegmentDetector": _lsd,
    "getAffineTransform": lambda cv2, d: cv2.getAffineTransform(*_affine(d)),
    "invertAffineTransform": lambda cv2, d: cv2.invertAffineTransform(
        cv2.getAffineTransform(*_affine(d))
    ),
    "warpAffine": lambda cv2, d: cv2.warpAffine(
        d["grey"],
        cv2.getAffineTransform(*_affine(d)),
        (300, 220),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=255,
    ),
    "getPerspectiveTransform": lambda cv2, d: cv2.getPerspectiveTransform(*_perspective(d)),
    "warpPerspective": lambda cv2, d: cv2.warpPerspective(
        d["bgr"],
        cv2.getPerspectiveTransform(*_perspective(d)),
        (100, 64),
        borderMode=cv2.BORDER_REPLICATE,
        flags=cv2.INTER_CUBIC,
    ),
    "remap": lambda cv2, d: cv2.remap(
        d["bgr"],
        *_maps(d),
        interpolation=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(255, 255, 255),
    ),
    "Subdiv2D": _subdiv,
    "fillPoly": lambda cv2, d: cv2.fillPoly(
        np.ones(d["grey"].shape, np.uint8), [cv2.convexHull(d["contour"])], 0
    ),
    "fillPoly one array": lambda cv2, d: cv2.fillPoly(
        np.zeros((60, 60), np.uint8), np.array([[5, 5], [50, 9], [40, 52]]).reshape(1, -1, 2), 1
    ),
    "fillConvexPoly": lambda cv2, d: cv2.fillConvexPoly(
        np.zeros((60, 60), np.uint8), np.array([[5, 5], [50, 9], [40, 52]], np.int32), 255
    ),
    "drawContours filled": _filled_contour,
}


def inputs(cv2: Any) -> Inputs:
    """The pictures and shapes the cases read: a small page of lines, blobs and noise."""
    rng = np.random.default_rng(7)
    height, width = 240, 320
    grey = np.full((height, width), 232, np.uint8)
    for top in range(40, 200, 8):
        grey[top : top + 2, 20:300] = 25
    y, x = np.mgrid[0:height, 0:width]
    for _blob in range(18):
        cx, cy = rng.integers(30, 290), rng.integers(30, 210)
        rx, ry = rng.integers(3, 14), rng.integers(2, 9)
        grey[((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1] = 15
    grey = np.clip(grey.astype(np.int16) + rng.integers(-12, 12, grey.shape), 0, 255)
    grey = grey.astype(np.uint8)
    bgr = np.dstack([grey, np.clip(grey.astype(np.int16) + 9, 0, 255).astype(np.uint8), grey])
    ink = (grey < 100).astype(np.uint8) * 255
    contours, _ = cv2.findContours(ink, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    contours = [c for c in contours if len(c) >= 3][:12]
    lines = np.zeros((height, width), np.uint8)
    lines[50, 10:300] = 255
    lines[120:123, 40:280] = 255
    lines[20:200, 160] = 255
    mesh = np.array(
        [[x0, y0] for x0 in range(20, 300, 70) for y0 in range(20, 220, 60)], np.float32
    )
    mesh += rng.uniform(-5, 5, mesh.shape).astype(np.float32)
    return {
        "grey": grey,
        "png": cv2.imencode(".png", bgr)[1].reshape(-1),
        "bgr": bgr,
        "ink": ink,
        "ones": (ink > 0).astype(np.uint8),
        "shade": rng.integers(0, 60, grey.shape).astype(np.uint8),
        "mask": (x + y < 300).astype(np.uint8),
        "field": rng.normal(0, 3, (24, 32)).astype(np.float32),
        "contours": contours,
        "contour": max(contours, key=len),
        "box": np.array([[40, 40], [130, 50], [120, 110], [30, 100]], np.int64),
        "lines": lines,
        "mesh": mesh,
    }


def encode(value: Any) -> Any:
    """A value as JSON can hold it: arrays by type, shape and bytes; tuples marked as such.

    JSON, not pickle: the desktop's numpy pickles name modules the phone's older numpy lacks.
    """
    if isinstance(value, np.ndarray):
        data = np.ascontiguousarray(value)
        return {
            "array": data.dtype.str,
            "shape": list(data.shape),
            "bytes": base64.b64encode(data.tobytes()).decode("ascii"),
        }
    if isinstance(value, tuple):
        return {"tuple": [encode(part) for part in value]}
    if isinstance(value, list):
        return [encode(part) for part in value]
    if isinstance(value, dict):
        return {"dict": {key: encode(part) for key, part in value.items()}}
    if isinstance(value, np.generic):
        return value.item()
    return value


def decode(value: Any) -> Any:
    """What :func:`encode` made, as it was."""
    if isinstance(value, list):
        return [decode(part) for part in value]
    if isinstance(value, dict):
        if "array" in value:
            data = np.frombuffer(base64.b64decode(value["bytes"]), dtype=np.dtype(value["array"]))
            return data.reshape(value["shape"]).copy()
        if "tuple" in value:
            return tuple(decode(part) for part in value["tuple"])
        return {key: decode(part) for key, part in value["dict"].items()}
    return value


def differences(got: Any, wanted: Any, where: str = "") -> list[str]:
    """How a result differs from the desktop's: nothing for the same, numbers within 1e-3."""
    if isinstance(wanted, np.ndarray):
        if not isinstance(got, np.ndarray):
            return [f"{where}: {type(got).__name__}, not an array"]
        if got.shape != wanted.shape or got.dtype != wanted.dtype:
            return [f"{where}: {got.dtype}{got.shape}, not {wanted.dtype}{wanted.shape}"]
        if np.issubdtype(wanted.dtype, np.floating):
            off = ~np.isclose(got, wanted, rtol=1e-4, atol=1e-3)
        else:
            off = got != wanted
        count = int(np.count_nonzero(off))
        return [f"{where}: {count} of {wanted.size} values differ"] if count else []
    if isinstance(wanted, (tuple, list)):
        if not isinstance(got, (tuple, list)) or len(got) != len(wanted):
            size = len(got) if isinstance(got, (tuple, list)) else type(got).__name__
            return [f"{where}: {size} items, not {len(wanted)}"]
        found: list[str] = []
        for index, (part, other) in enumerate(zip(got, wanted, strict=True)):
            found += differences(part, other, f"{where}[{index}]")
        return found
    if isinstance(wanted, float):
        return (
            []
            if abs(float(got) - wanted) <= 1e-3 + 1e-4 * abs(wanted)
            else [f"{where}: {got} not {wanted}"]
        )
    return [] if got == wanted else [f"{where}: {got!r} not {wanted!r}"]
