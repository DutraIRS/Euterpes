"""The part of OpenCV homr uses, on OpenCV's Android library (its Java API), for the camera scan.

OpenCV's Python package has no Android build for Chaquopy's Python, so this module stands in for
it inside the app: each call copies its numpy arrays into OpenCV matrices, runs the same
function of the same OpenCV version the desktop runs (4.14), through Chaquopy's bridge to Java,
and copies the result back. Its names, arguments and results are those of ``cv2``, for the calls
homr, RapidOCR (which reads a page's words) and Euterpes' own readers of a page
(``euterpes.omr_*``) make. The calls that
only draw homr's debugging pictures (text, circles, lines, rectangles, ellipses) leave the
picture as it is: copying a page to Java and back for each mark would cost seconds and change
nothing that is read.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from functools import wraps
from typing import Any

import numpy as np
from java import jarray, jbyte, jclass, jdouble, jfloat, jint, jshort

from cv2 import shapes

jclass("java.lang.System").loadLibrary("opencv_java4")

__version__ = "4.14.0"

_Core = jclass("org.opencv.core.Core")
_CvType = jclass("org.opencv.core.CvType")
_Mat = jclass("org.opencv.core.Mat")
_MatOfFloat6 = jclass("org.opencv.core.MatOfFloat6")
_MatOfInt = jclass("org.opencv.core.MatOfInt")
_MatOfPoint = jclass("org.opencv.core.MatOfPoint")
_MatOfPoint2f = jclass("org.opencv.core.MatOfPoint2f")
_Point = jclass("org.opencv.core.Point")
_Rect = jclass("org.opencv.core.Rect")
_RotatedRect = jclass("org.opencv.core.RotatedRect")
_Scalar = jclass("org.opencv.core.Scalar")
_Size = jclass("org.opencv.core.Size")
_Imgcodecs = jclass("org.opencv.imgcodecs.Imgcodecs")
_Imgproc = jclass("org.opencv.imgproc.Imgproc")
_Subdiv2D = jclass("org.opencv.imgproc.Subdiv2D")
_ArrayList = jclass("java.util.ArrayList")
_Throwable = jclass("java.lang.Throwable")

# The constants homr uses, with the desktop cv2's values.
COLOR_BGRA2BGR, COLOR_RGBA2BGR, COLOR_RGB2BGR, COLOR_BGR2RGB = 1, 3, 4, 4
COLOR_BGR2GRAY, COLOR_RGB2GRAY, COLOR_GRAY2BGR = 6, 7, 8
INTER_NEAREST, INTER_LINEAR, INTER_CUBIC, INTER_AREA, INTER_LANCZOS4 = 0, 1, 2, 3, 4
THRESH_BINARY, THRESH_BINARY_INV, THRESH_TRUNC, THRESH_TOZERO, THRESH_TOZERO_INV = 0, 1, 2, 3, 4
THRESH_OTSU = 8
ADAPTIVE_THRESH_MEAN_C, ADAPTIVE_THRESH_GAUSSIAN_C = 0, 1
MORPH_RECT, MORPH_CROSS, MORPH_ELLIPSE = 0, 1, 2
MORPH_ERODE, MORPH_DILATE, MORPH_OPEN, MORPH_CLOSE = 0, 1, 2, 3
MORPH_GRADIENT, MORPH_TOPHAT, MORPH_BLACKHAT = 4, 5, 6
RETR_EXTERNAL, RETR_LIST, RETR_CCOMP, RETR_TREE = 0, 1, 2, 3
CHAIN_APPROX_NONE, CHAIN_APPROX_SIMPLE = 1, 2
BORDER_CONSTANT, BORDER_REPLICATE, BORDER_REFLECT, BORDER_DEFAULT = 0, 1, 2, 4
CC_STAT_LEFT, CC_STAT_TOP, CC_STAT_WIDTH, CC_STAT_HEIGHT, CC_STAT_AREA = 0, 1, 2, 3, 4
TM_SQDIFF, TM_SQDIFF_NORMED, TM_CCORR, TM_CCORR_NORMED = 0, 1, 2, 3
TM_CCOEFF, TM_CCOEFF_NORMED = 4, 5
INTERSECT_NONE, INTERSECT_PARTIAL, INTERSECT_FULL = 0, 1, 2
FILLED, LINE_4, LINE_8, LINE_AA = -1, 4, 8, 16
FONT_HERSHEY_SIMPLEX, FONT_HERSHEY_PLAIN = 0, 1
IMREAD_UNCHANGED, IMREAD_GRAYSCALE, IMREAD_COLOR = -1, 0, 1
ROTATE_90_CLOCKWISE, ROTATE_180, ROTATE_90_COUNTERCLOCKWISE = 0, 1, 2
CV_8U, CV_8S, CV_16U, CV_16S, CV_32S, CV_32F, CV_64F = 0, 1, 2, 3, 4, 5, 6


class error(Exception):  # noqa: N801 - cv2's own name
    """What OpenCV raises, as ``cv2.error``."""


def _raising_cv_errors[F: Callable[..., Any]](function: F) -> F:
    """Turn a Java exception OpenCV throws into ``cv2.error``, as the desktop's raises."""

    @wraps(function)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return function(*args, **kwargs)
        except _Throwable as exc:
            raise error(str(exc)) from None

    return wrapper  # type: ignore[return-value]


# numpy arrays and OpenCV matrices -------------------------------------------------------------

# numpy type -> (OpenCV depth, Java element type, the signed type the Java array holds)
_DEPTHS: dict[np.dtype, tuple[int, Any, np.dtype]] = {
    np.dtype(np.uint8): (CV_8U, jbyte, np.dtype(np.int8)),
    np.dtype(np.int8): (CV_8S, jbyte, np.dtype(np.int8)),
    np.dtype(np.uint16): (CV_16U, jshort, np.dtype(np.int16)),
    np.dtype(np.int16): (CV_16S, jshort, np.dtype(np.int16)),
    np.dtype(np.int32): (CV_32S, jint, np.dtype(np.int32)),
    np.dtype(np.float32): (CV_32F, jfloat, np.dtype(np.float32)),
    np.dtype(np.float64): (CV_64F, jdouble, np.dtype(np.float64)),
}
_DTYPES = {depth: dtype for dtype, (depth, _java, _held) in _DEPTHS.items()}
_WIDENED = {
    np.dtype(np.bool_): np.dtype(np.uint8),
    np.dtype(np.int64): np.dtype(np.int32),
    np.dtype(np.uint32): np.dtype(np.int32),
    np.dtype(np.float16): np.dtype(np.float32),
}


def _mat(array: Any) -> Any:
    """An OpenCV matrix holding a copy of an array: rows, columns and channels as cv2 reads it."""
    data = np.asarray(array)
    data = data.astype(_WIDENED.get(data.dtype, data.dtype), copy=False)
    if data.dtype not in _DEPTHS:
        raise error(f"cv2 on Android: no matrix of {data.dtype}")
    depth, java_type, held = _DEPTHS[data.dtype]
    if data.ndim == 0:
        data = data.reshape(1, 1)
    elif data.ndim == 1:
        data = data.reshape(-1, 1)
    rows, cols = data.shape[0], data.shape[1]
    channels = data.shape[2] if data.ndim == 3 else 1
    if data.ndim > 3:
        raise error("cv2 on Android: arrays of more than three dimensions")
    mat = _Mat(rows, cols, _CvType.makeType(depth, channels))
    if data.size:
        flat = np.ascontiguousarray(data).reshape(-1).view(held)
        mat.put(0, 0, _java_array(java_type, flat))
    return mat


def _java_array(java_type: Any, flat: np.ndarray) -> Any:
    """A Java array of the numbers of a flat, contiguous numpy array of the matching type.

    Made empty and then filled: one made of a few numbers takes ten times as long.
    """
    numbers = jarray(java_type)(flat.size)
    memoryview(numbers).cast("B")[:] = memoryview(flat).cast("B")
    return numbers


def _array(mat: Any) -> np.ndarray:
    """A numpy copy of an OpenCV matrix: two dimensions for one channel, three for more."""
    if not mat.isContinuous():
        mat = mat.clone()
    rows, cols, channels = int(mat.rows()), int(mat.cols()), int(mat.channels())
    dtype = _DTYPES[int(mat.depth())]
    _depth, java_type, held = _DEPTHS[dtype]
    count = rows * cols * channels
    shape = (rows, cols) if channels == 1 else (rows, cols, channels)
    if count == 0:
        return np.zeros(shape, dtype)
    numbers = jarray(java_type)(count)
    mat.get(0, 0, numbers)
    try:
        flat = np.frombuffer(memoryview(numbers), dtype=held)  # type: ignore[arg-type]
    except TypeError:
        flat = np.array(bytes(numbers) if java_type is jbyte else list(numbers), dtype=held)
    return flat.view(dtype).reshape(shape).copy()


def _into(target: np.ndarray, mat: Any) -> np.ndarray:
    """Write a matrix back into the array a drawing call was given, as cv2 draws in place."""
    target[...] = _array(mat).reshape(target.shape)
    return target


def _points(points: Any, floats: bool = False) -> Any:
    """A list of points, as OpenCV's ``MatOfPoint`` (or ``MatOfPoint2f`` with ``floats``)."""
    pairs = np.asarray(points).reshape(-1, 2)
    mat = _MatOfPoint2f() if floats else _MatOfPoint()
    if len(pairs):
        mat.alloc(len(pairs))
        flat = (pairs if floats else np.rint(pairs)).astype(np.float32 if floats else np.int32)
        mat.put(0, 0, _java_array(jfloat if floats else jint, np.ravel(flat)))
    return mat


def _point_lists(polygons: Any) -> Any:
    """Polygons, each a list of points (a list of arrays, or one array of them), as Java's."""
    if isinstance(polygons, np.ndarray) and polygons.ndim == 3 and polygons.shape[-1] == 2:
        polygons = list(polygons)
    found = _ArrayList()
    for polygon in polygons:
        found.add(_points(polygon))
    return found


def _contour(points: Any) -> np.ndarray:
    """A Java list of points as cv2 gives a contour: an (n, 1, 2) array of int32."""
    return _array(points).reshape(-1, 1, 2).astype(np.int32)


def _scalar(value: Any) -> Any:
    numbers = [float(value)] if np.isscalar(value) else [float(part) for part in value]
    return _Scalar(*(numbers + [0.0] * (4 - len(numbers)))[:4])


def _size(size: Sequence[float] | None) -> Any:
    return _Size(0.0, 0.0) if size is None else _Size(float(size[0]), float(size[1]))


def _rotated(box: Any) -> Any:
    (cx, cy), (width, height), angle = box
    return _RotatedRect(
        _Point(float(cx), float(cy)), _Size(float(width), float(height)), float(angle)
    )


def _box(rect: Any) -> tuple[tuple[float, float], tuple[float, float], float]:
    return (
        (float(rect.center.x), float(rect.center.y)),
        (float(rect.size.width), float(rect.size.height)),
        float(rect.angle),
    )


def _unary(call: Callable[[Any, Any], None], src: Any) -> np.ndarray:
    out = _Mat()
    call(_mat(src), out)
    return _array(out)


# Reading and writing pictures -----------------------------------------------------------------


@_raising_cv_errors
def imdecode(buf: Any, flags: int) -> np.ndarray | None:
    page = _Imgcodecs.imdecode(_mat(np.asarray(buf, np.uint8).reshape(1, -1)), int(flags))
    return None if page.empty() else _array(page)


@_raising_cv_errors
def imread(filename: str, flags: int = IMREAD_COLOR) -> np.ndarray | None:
    mat = _Imgcodecs.imread(str(filename), int(flags))
    return None if mat.empty() else _array(mat)


@_raising_cv_errors
def imwrite(filename: str, img: Any, params: Any = None) -> bool:
    return bool(_Imgcodecs.imwrite(str(filename), _mat(img)))


# Colour, size and thresholds ------------------------------------------------------------------


@_raising_cv_errors
def cvtColor(src: Any, code: int, dst: Any = None, dstCn: int = 0) -> np.ndarray:
    return _unary(lambda a, b: _Imgproc.cvtColor(a, b, int(code), int(dstCn)), src)


@_raising_cv_errors
def resize(
    src: Any,
    dsize: Sequence[int] | None,
    dst: Any = None,
    fx: float = 0,
    fy: float = 0,
    interpolation: int = INTER_LINEAR,
) -> np.ndarray:
    size = _size(dsize)
    return _unary(
        lambda a, b: _Imgproc.resize(a, b, size, float(fx), float(fy), int(interpolation)), src
    )


@_raising_cv_errors
def rotate(src: Any, rotateCode: int, dst: Any = None) -> np.ndarray:
    return _unary(lambda a, b: _Core.rotate(a, b, int(rotateCode)), src)


@_raising_cv_errors
def copyMakeBorder(
    src: Any,
    top: int,
    bottom: int,
    left: int,
    right: int,
    borderType: int,
    dst: Any = None,
    value: Any = 0,
) -> np.ndarray:
    fill = _scalar(value)
    return _unary(
        lambda a, b: _Core.copyMakeBorder(
            a, b, int(top), int(bottom), int(left), int(right), int(borderType), fill
        ),
        src,
    )


@_raising_cv_errors
def threshold(
    src: Any, thresh: float, maxval: float, type: int, dst: Any = None
) -> tuple[float, np.ndarray]:
    out = _Mat()
    found = _Imgproc.threshold(_mat(src), out, float(thresh), float(maxval), int(type))
    return float(found), _array(out)


@_raising_cv_errors
def adaptiveThreshold(
    src: Any,
    maxValue: float,
    adaptiveMethod: int,
    thresholdType: int,
    blockSize: int,
    C: float,
    dst: Any = None,
) -> np.ndarray:
    return _unary(
        lambda a, b: _Imgproc.adaptiveThreshold(
            a, b, float(maxValue), int(adaptiveMethod), int(thresholdType), int(blockSize), float(C)
        ),
        src,
    )


def calcHist(
    images: Sequence[Any],
    channels: Sequence[int],
    mask: Any,
    histSize: Sequence[int],
    ranges: Sequence[float],
    hist: Any = None,
    accumulate: bool = False,
) -> np.ndarray:
    """The one-channel histogram of 8-bit pictures homr asks for, counted by numpy."""
    image = np.asarray(images[0])
    channel = image if image.ndim == 2 else image[..., channels[0]]
    if mask is not None:
        channel = channel[np.asarray(mask) > 0]
    low, high = float(ranges[0]), float(ranges[1])
    counts, _edges = np.histogram(channel, bins=int(histSize[0]), range=(low, high))
    return counts.astype(np.float32).reshape(-1, 1)


class _Clahe:
    def __init__(self, clahe: Any) -> None:
        self._clahe = clahe

    @_raising_cv_errors
    def apply(self, src: Any, dst: Any = None) -> np.ndarray:
        return _unary(self._clahe.apply, src)


@_raising_cv_errors
def createCLAHE(clipLimit: float = 40.0, tileGridSize: Sequence[int] = (8, 8)) -> _Clahe:
    return _Clahe(_Imgproc.createCLAHE(float(clipLimit), _size(tileGridSize)))


# Filters and morphology -----------------------------------------------------------------------


@_raising_cv_errors
def blur(
    src: Any,
    ksize: Sequence[int],
    dst: Any = None,
    anchor: Any = None,
    borderType: int = BORDER_DEFAULT,
) -> np.ndarray:
    size = _size(ksize)
    return _unary(lambda a, b: _Imgproc.blur(a, b, size), src)


@_raising_cv_errors
def GaussianBlur(
    src: Any,
    ksize: Sequence[int],
    sigmaX: float,
    dst: Any = None,
    sigmaY: float = 0,
    borderType: int = BORDER_DEFAULT,
) -> np.ndarray:
    size = _size(ksize)
    return _unary(lambda a, b: _Imgproc.GaussianBlur(a, b, size, float(sigmaX), float(sigmaY)), src)


@_raising_cv_errors
def matchTemplate(
    image: Any, templ: Any, method: int, result: Any = None, mask: Any = None
) -> np.ndarray:
    drawn = _mat(templ)
    return _unary(lambda a, b: _Imgproc.matchTemplate(a, drawn, b, int(method)), image)


@_raising_cv_errors
def filter2D(
    src: Any,
    ddepth: int,
    kernel: Any,
    dst: Any = None,
    anchor: Any = None,
    delta: float = 0,
    borderType: int = BORDER_DEFAULT,
) -> np.ndarray:
    weights = _mat(np.asarray(kernel, dtype=np.float64))
    return _unary(lambda a, b: _Imgproc.filter2D(a, b, int(ddepth), weights), src)


@_raising_cv_errors
def getStructuringElement(shape: int, ksize: Sequence[int], anchor: Any = None) -> np.ndarray:
    return _array(_Imgproc.getStructuringElement(int(shape), _size(ksize)))


def _anchor(anchor: Any) -> Any:
    return _Point(-1.0, -1.0) if anchor is None else _Point(float(anchor[0]), float(anchor[1]))


@_raising_cv_errors
def dilate(
    src: Any,
    kernel: Any,
    dst: Any = None,
    anchor: Any = None,
    iterations: int = 1,
    borderType: int = BORDER_CONSTANT,
    borderValue: Any = None,
) -> np.ndarray:
    shape = _mat(kernel)
    return _unary(lambda a, b: _Imgproc.dilate(a, b, shape, _anchor(anchor), int(iterations)), src)


@_raising_cv_errors
def erode(
    src: Any,
    kernel: Any,
    dst: Any = None,
    anchor: Any = None,
    iterations: int = 1,
    borderType: int = BORDER_CONSTANT,
    borderValue: Any = None,
) -> np.ndarray:
    shape = _mat(kernel)
    return _unary(lambda a, b: _Imgproc.erode(a, b, shape, _anchor(anchor), int(iterations)), src)


@_raising_cv_errors
def morphologyEx(
    src: Any,
    op: int,
    kernel: Any,
    dst: Any = None,
    anchor: Any = None,
    iterations: int = 1,
    borderType: int = BORDER_CONSTANT,
    borderValue: Any = None,
) -> np.ndarray:
    shape = _mat(kernel)
    return _unary(
        lambda a, b: _Imgproc.morphologyEx(a, b, int(op), shape, _anchor(anchor), int(iterations)),
        src,
    )


# Arithmetic -----------------------------------------------------------------------------------


def _binary(call: Callable[..., None], src1: Any, src2: Any, mask: Any) -> np.ndarray:
    out = _Mat()
    if mask is None:
        call(_mat(src1), _mat(src2), out)
    else:
        call(_mat(src1), _mat(src2), out, _mat(mask))
    return _array(out)


@_raising_cv_errors
def add(src1: Any, src2: Any, dst: Any = None, mask: Any = None, dtype: int = -1) -> np.ndarray:
    return _binary(_Core.add, src1, src2, mask)


@_raising_cv_errors
def subtract(
    src1: Any, src2: Any, dst: Any = None, mask: Any = None, dtype: int = -1
) -> np.ndarray:
    return _binary(_Core.subtract, src1, src2, mask)


@_raising_cv_errors
def bitwise_and(src1: Any, src2: Any, dst: Any = None, mask: Any = None) -> np.ndarray:
    return _binary(_Core.bitwise_and, src1, src2, mask)


@_raising_cv_errors
def bitwise_not(src: Any, dst: Any = None, mask: Any = None) -> np.ndarray:
    out = _Mat()
    if mask is None:
        _Core.bitwise_not(_mat(src), out)
    else:
        _Core.bitwise_not(_mat(src), out, _mat(mask))
    return _array(out)


@_raising_cv_errors
def mean(src: Any, mask: Any = None) -> tuple[float, float, float, float]:
    found = _Core.mean(_mat(src)) if mask is None else _Core.mean(_mat(src), _mat(mask))
    return tuple(float(part) for part in found.val)  # type: ignore[return-value]


# Contours and shapes --------------------------------------------------------------------------


@_raising_cv_errors
def findContours(
    image: Any,
    mode: int,
    method: int,
    contours: Any = None,
    hierarchy: Any = None,
    offset: Any = None,
) -> tuple[tuple[np.ndarray, ...], np.ndarray | None]:
    found = _ArrayList()
    tree = _Mat()
    _Imgproc.findContours(_mat(image), found, tree, int(mode), int(method))
    shapes = tuple(_contour(found.get(index)) for index in range(int(found.size())))
    if not shapes:
        return (), None
    return shapes, _array(tree).reshape(1, -1, 4).astype(np.int32)


@_raising_cv_errors
def connectedComponents(
    image: Any, labels: Any = None, connectivity: int = 8, ltype: int = CV_32S
) -> tuple[int, np.ndarray]:
    found = _Mat()
    count = _Imgproc.connectedComponents(_mat(image), found, int(connectivity), int(ltype))
    return int(count), _array(found)


@_raising_cv_errors
def connectedComponentsWithStats(
    image: Any,
    labels: Any = None,
    stats: Any = None,
    centroids: Any = None,
    connectivity: int = 8,
    ltype: int = CV_32S,
) -> tuple[int, np.ndarray, np.ndarray, np.ndarray]:
    found, boxes, middles = _Mat(), _Mat(), _Mat()
    count = _Imgproc.connectedComponentsWithStats(
        _mat(image), found, boxes, middles, int(connectivity), int(ltype)
    )
    return int(count), _array(found), _array(boxes), _array(middles)


_MOMENTS = (
    *("m00", "m10", "m01", "m20", "m11", "m02", "m30", "m21", "m12", "m03"),
    *("mu20", "mu11", "mu02", "mu30", "mu21", "mu12", "mu03"),
    *("nu20", "nu11", "nu02", "nu30", "nu21", "nu12", "nu03"),
)


@_raising_cv_errors
def moments(array: Any, binaryImage: bool = False) -> dict[str, float]:
    found = _Imgproc.moments(_mat(array), bool(binaryImage))
    return {name: float(getattr(found, name)) for name in _MOMENTS}


@_raising_cv_errors
def contourArea(contour: Any, oriented: bool = False) -> float:
    return float(_Imgproc.contourArea(_points(contour, floats=True), bool(oriented)))


@_raising_cv_errors
def boundingRect(array: Any) -> tuple[int, int, int, int]:
    return shapes.bounding_rect(array)


@_raising_cv_errors
def convexHull(
    points: Any, hull: Any = None, clockwise: bool = False, returnPoints: bool = True
) -> np.ndarray:
    data = np.asarray(points).reshape(-1, 2)
    indices = _MatOfInt()
    _Imgproc.convexHull(_points(data), indices, bool(clockwise))
    chosen = _array(indices).reshape(-1)
    if not returnPoints:
        return chosen.reshape(-1, 1).astype(np.int32)
    return data[chosen].reshape(-1, 1, 2)


@_raising_cv_errors
def minAreaRect(points: Any) -> tuple[tuple[float, float], tuple[float, float], float]:
    return _box(_Imgproc.minAreaRect(_points(points, floats=True)))


@_raising_cv_errors
def fitEllipse(points: Any) -> tuple[tuple[float, float], tuple[float, float], float]:
    return _box(_Imgproc.fitEllipse(_points(points, floats=True)))


@_raising_cv_errors
def boxPoints(box: Any, points: Any = None) -> np.ndarray:
    return shapes.box_points(box)


@_raising_cv_errors
def pointPolygonTest(contour: Any, pt: Sequence[float], measureDist: bool) -> float:
    if not measureDist:
        return shapes.point_polygon_test(contour, pt)
    point = _Point(float(pt[0]), float(pt[1]))
    return float(_Imgproc.pointPolygonTest(_points(contour, floats=True), point, bool(measureDist)))


@_raising_cv_errors
def intersectConvexConvex(
    p1: Any, p2: Any, p12: Any = None, handleNested: bool = True
) -> tuple[float, np.ndarray | None]:
    if shapes.polygons_apart(p1, p2):
        return 0.0, None
    out = _Mat()
    area = _Imgproc.intersectConvexConvex(
        _points(p1, floats=True), _points(p2, floats=True), out, bool(handleNested)
    )
    return float(area), (None if out.empty() else _array(out).reshape(-1, 1, 2))


@_raising_cv_errors
def rotatedRectangleIntersection(
    rect1: Any, rect2: Any, intersectingRegion: Any = None
) -> tuple[int, np.ndarray | None]:
    if shapes.boxes_apart(rect1, rect2):
        return INTERSECT_NONE, None
    out = _Mat()
    kind = _Imgproc.rotatedRectangleIntersection(_rotated(rect1), _rotated(rect2), out)
    return int(kind), (None if out.empty() else _array(out).reshape(-1, 1, 2))


@_raising_cv_errors
def ellipse2Poly(
    center: Sequence[int], axes: Sequence[int], angle: int, arcStart: int, arcEnd: int, delta: int
) -> np.ndarray:
    out = _MatOfPoint()
    _Imgproc.ellipse2Poly(
        _Point(float(center[0]), float(center[1])),
        _size(axes),
        int(angle),
        int(arcStart),
        int(arcEnd),
        int(delta),
        out,
    )
    return _array(out).reshape(-1, 2).astype(np.int32)


@_raising_cv_errors
def HoughLinesP(
    image: Any,
    rho: float,
    theta: float,
    threshold: int,
    lines: Any = None,
    minLineLength: float = 0,
    maxLineGap: float = 0,
) -> np.ndarray | None:
    out = _Mat()
    _Imgproc.HoughLinesP(
        _mat(image),
        out,
        float(rho),
        float(theta),
        int(threshold),
        float(minLineLength),
        float(maxLineGap),
    )
    return None if out.empty() else _array(out).reshape(-1, 1, 4).astype(np.int32)


class _LineSegmentDetector:
    def __init__(self, detector: Any) -> None:
        self._detector = detector

    @_raising_cv_errors
    def detect(
        self, image: Any, lines: Any = None, width: Any = None, prec: Any = None, nfa: Any = None
    ) -> tuple[np.ndarray | None, None, None, None]:
        out = _Mat()
        self._detector.detect(_mat(image), out)
        found = None if out.empty() else _array(out).reshape(-1, 1, 4).astype(np.float32)
        return found, None, None, None


@_raising_cv_errors
def createLineSegmentDetector(*_args: Any, **_kwargs: Any) -> _LineSegmentDetector:
    return _LineSegmentDetector(_Imgproc.createLineSegmentDetector())


# Geometric transforms -------------------------------------------------------------------------


@_raising_cv_errors
def getAffineTransform(src: Any, dst: Any) -> np.ndarray:
    return shapes.affine_transform(src, dst)


@_raising_cv_errors
def invertAffineTransform(M: Any, iM: Any = None) -> np.ndarray:
    out = _Mat()
    _Imgproc.invertAffineTransform(_mat(np.asarray(M, dtype=np.float64)), out)
    return _array(out)


@_raising_cv_errors
def warpAffine(
    src: Any,
    M: Any,
    dsize: Sequence[int],
    dst: Any = None,
    flags: int = INTER_LINEAR,
    borderMode: int = BORDER_CONSTANT,
    borderValue: Any = 0,
) -> np.ndarray:
    matrix = _mat(np.asarray(M, dtype=np.float64))
    size, fill = _size(dsize), _scalar(borderValue)
    return _unary(
        lambda a, b: _Imgproc.warpAffine(a, b, matrix, size, int(flags), int(borderMode), fill), src
    )


@_raising_cv_errors
def getPerspectiveTransform(src: Any, dst: Any, solveMethod: int = 0) -> np.ndarray:
    return _array(
        _Imgproc.getPerspectiveTransform(
            _points(src, floats=True), _points(dst, floats=True), int(solveMethod)
        )
    )


@_raising_cv_errors
def warpPerspective(
    src: Any,
    M: Any,
    dsize: Sequence[int],
    dst: Any = None,
    flags: int = INTER_LINEAR,
    borderMode: int = BORDER_CONSTANT,
    borderValue: Any = 0,
) -> np.ndarray:
    matrix = _mat(np.asarray(M, dtype=np.float64))
    size, fill = _size(dsize), _scalar(borderValue)
    return _unary(
        lambda a, b: _Imgproc.warpPerspective(
            a, b, matrix, size, int(flags), int(borderMode), fill
        ),
        src,
    )


@_raising_cv_errors
def remap(
    src: Any,
    map1: Any,
    map2: Any,
    interpolation: int,
    dst: Any = None,
    borderMode: int = BORDER_CONSTANT,
    borderValue: Any = 0,
) -> np.ndarray:
    first, second, fill = _mat(map1), _mat(map2), _scalar(borderValue)
    return _unary(
        lambda a, b: _Imgproc.remap(a, b, first, second, int(interpolation), int(borderMode), fill),
        src,
    )


class Subdiv2D:
    """Delaunay triangulation of points, as homr's dewarping asks for it."""

    @_raising_cv_errors
    def __init__(self, rect: Sequence[int]) -> None:
        x, y, width, height = (int(part) for part in rect)
        self._subdiv = _Subdiv2D(_Rect(x, y, width, height))

    @_raising_cv_errors
    def insert(self, pt: Sequence[float]) -> int:
        return int(self._subdiv.insert(_Point(float(pt[0]), float(pt[1]))))

    @_raising_cv_errors
    def getTriangleList(self) -> np.ndarray:
        out = _MatOfFloat6()
        self._subdiv.getTriangleList(out)
        return _array(out).reshape(-1, 6).astype(np.float32)


# Filling shapes, which homr uses for masks ----------------------------------------------------


@_raising_cv_errors
def fillPoly(
    img: np.ndarray,
    pts: Any,
    color: Any,
    lineType: int = LINE_8,
    shift: int = 0,
    offset: Any = None,
) -> np.ndarray:
    mat = _mat(img)
    _Imgproc.fillPoly(mat, _point_lists(pts), _scalar(color), int(lineType), int(shift))
    return _into(img, mat)


@_raising_cv_errors
def fillConvexPoly(
    img: np.ndarray, points: Any, color: Any, lineType: int = LINE_8, shift: int = 0
) -> np.ndarray:
    mat = _mat(img)
    _Imgproc.fillConvexPoly(mat, _points(points), _scalar(color), int(lineType), int(shift))
    return _into(img, mat)


@_raising_cv_errors
def drawContours(
    image: np.ndarray,
    contours: Iterable[Any],
    contourIdx: int,
    color: Any,
    thickness: int = 1,
    lineType: int = LINE_8,
    hierarchy: Any = None,
    maxLevel: int = 2**31 - 1,
    offset: Any = None,
) -> np.ndarray:
    mat = _mat(image)
    _Imgproc.drawContours(
        mat, _point_lists(contours), int(contourIdx), _scalar(color), int(thickness), int(lineType)
    )
    return _into(image, mat)


# Drawing for homr's debugging pictures only: left as they are ---------------------------------


def _unchanged(img: np.ndarray, *_args: Any, **_kwargs: Any) -> np.ndarray:
    return img


putText = circle = line = rectangle = ellipse = polylines = _unchanged
