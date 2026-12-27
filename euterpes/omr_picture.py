"""A page's picture as every reader of a scan opens it.

OpenCV's own way to open a file fails on Windows where the path has letters beyond ASCII, as a
user's folder may, and shows a page with clear paper, black ink on nothing, as all black. Here a
picture is opened from its bytes, turned as its camera says, and clear paper is white.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

_JPEG = b"\xff\xd8"
"""How a JPEG file begins, which has no clear parts."""
ROWS = 256
"""How many rows of a picture on clear paper are put on white at a time."""


def picture_of(path: str | Path) -> Any:
    """A picture file in colour, in OpenCV's order; None when it is no picture."""
    import cv2

    return _opened(path, cv2.IMREAD_COLOR)


def grey_picture(page: Any) -> Any:
    """A page in grey, given as its picture or as its file. A file's is kept, and is not changed."""
    import cv2

    if isinstance(page, str | Path):
        return _grey(str(page), version_of(page))
    return page if page.ndim == 2 else cv2.cvtColor(page, cv2.COLOR_BGR2GRAY)


def version_of(path: str | Path) -> tuple[int, int]:
    """When a file was changed, and its size: two quick writes can bear the same time."""
    stat = Path(path).stat()
    return stat.st_mtime_ns, stat.st_size


def ink_of(grey: Any) -> Any:
    """The ink of a grey picture, 255 on 0: what is darker than Otsu's threshold."""
    import cv2

    return cv2.threshold(grey, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]


def by_columns(ink: Any) -> Any:
    """The same ink kept a column at a time, in which a search down the page is far faster."""
    import numpy

    return numpy.asfortranarray(ink)


def opened(ink: Any, shape: Any) -> Any:
    """What of the ink a shape fits into, all of it where it was.

    OpenCV's own opening moves it by a pixel where a side of the shape is even.
    """
    import cv2

    turned, middle = _turned(shape)
    return cv2.dilate(cv2.erode(ink, shape), turned, anchor=middle)


def closed(ink: Any, shape: Any) -> Any:
    """The ink with the gaps a shape does not fit into, where it was as :func:`opened` has it."""
    import cv2

    turned, middle = _turned(shape)
    return cv2.erode(cv2.dilate(ink, shape), turned, anchor=middle)


def _turned(shape: Any) -> tuple[Any, tuple[int, int]]:
    """A shape turned half round, and where its middle is then, across and down."""
    high, wide = shape.shape
    return shape[::-1, ::-1].copy(), ((wide - 1) // 2, (high - 1) // 2)


def runs_of(flags: Any) -> list[tuple[int, int]]:
    """The runs of true values in a row of flags, each its first and last index."""
    import numpy

    padded = numpy.concatenate(([False], flags.astype(bool), [False]))
    edges = numpy.flatnonzero(padded[1:] != padded[:-1])
    return [(int(start), int(end) - 1) for start, end in zip(edges[::2], edges[1::2], strict=True)]


@lru_cache(maxsize=1)
def _grey(path: str, _version: tuple[int, int]) -> Any:
    """:func:`grey_picture` of a file, known by its version: the last one is kept."""
    import cv2

    picture = _opened(path, cv2.IMREAD_GRAYSCALE)
    if picture is None:
        raise ValueError(f"{Path(path).name} is no picture")
    picture = grey_picture(picture)
    picture.setflags(write=False)
    return picture


def _opened(path: str | Path, how: int) -> Any:
    import cv2
    import numpy

    data = numpy.fromfile(path, numpy.uint8)
    if data[:2].tobytes() != _JPEG:
        picture: Any = cv2.imdecode(data, cv2.IMREAD_UNCHANGED)
        if picture is not None and picture.ndim == 3 and picture.shape[2] == 4:
            return _on_white(picture)
    return cv2.imdecode(data, how)


def _on_white(picture: Any) -> Any:
    """A picture on clear paper as it looks on white, some rows of it at a time.

    What is worked out takes many times the room the picture does, and a score saved as one long
    picture would take up all the memory there is.
    """
    import numpy

    full = numpy.iinfo(picture.dtype).max
    white = numpy.empty((*picture.shape[:2], 3), numpy.uint8)
    for top in range(0, len(picture), ROWS):
        rows = picture[top : top + ROWS]
        seen = rows[..., 3:] / full
        white[top : top + ROWS] = (255 * (rows[..., :3] / full * seen + 1 - seen)).round()
    return white
