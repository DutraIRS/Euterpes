"""Whether the lines of a scanned page begin with bar numbers, and how those are printed.

A bar number is one to three figures of one height that stand by themselves over the end of the
first staff, before it or over its clef, and the lines of a page all have theirs at one place.
Old prints have none, and a score that would number their lines would not be the page's.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise
from statistics import median
from typing import Any

from euterpes.core.importers.partwise import BarNumbers
from euterpes.core.reading.bar_numbers import are_numbered
from euterpes.omr_picture import grey_picture, ink_of
from euterpes.omr_titles import FIGURE, HEAVY, LEANS, lean_of, stroke_of
from euterpes.omr_words import Staff

BEFORE, AFTER, OVER = 4.0, 3.6, 4.5
"""How far before the staff's left end, past it and over the staff a bar number is looked for, in
staff spaces."""
TALL = 0.8, 2.4
"""How tall a figure of it is, in staff spaces."""
_EVEN = 0.2
"""How much the feet and the heads of a number's figures differ at most, in staff spaces."""

Box = tuple[float, float, float, float]
"""The left, top, right and bottom of a number, in staff spaces from the staff's top left."""


def read_bar_numbers(
    picture: Any, lines: Sequence[Sequence[Staff]], space: float, dpi: float, first_page: bool
) -> BarNumbers | None:
    """How the lines of a page are numbered; None when they do not tell.

    Args:
        picture: The page, in grey, or its file.
        lines: Its lines of music, each its staves.
        space: The distance between two lines of a staff, in pixels.
        dpi: The picture's resolution.
        first_page: Whether the first of the lines is the piece's, which has no number.
    """
    page = grey_picture(picture)
    asked = [line for line in lines if line][1 if first_page else 0 :]
    found = [each for line in asked if (each := _number_over(page, line, space)) is not None]
    numbered = are_numbered(len(found), len(asked))
    if not numbered:
        return None if numbered is None else BarNumbers(shown=False)
    starts, ends = (median(box[side] for box, _ink in found) for side in (0, 2))
    sides = {"left": abs(starts), "right": abs(ends), "center": abs(starts + ends) / 2}
    size = median(box[3] - box[1] for box, _ink in found) / FIGURE
    return BarNumbers(
        shown=True,
        size=round(size * space * 72 / dpi, 2),
        bold=median(stroke_of(ink) for _box, ink in found) >= HEAVY * size * space,
        italic=lean_of([ink for _box, ink in found]) >= LEANS,
        side=min(sides, key=lambda side: sides[side]),
        over=-median(box[3] for box, _ink in found),
    )


def _number_over(page: Any, line: Sequence[Staff], space: float) -> tuple[Box, Any] | None:
    """The number over the beginning of a line of music and its ink; None for none."""
    import cv2

    staff = min(line, key=lambda each: each.top)
    left, top = int(staff.left - BEFORE * space), int(staff.top - OVER * space)
    crop = page[
        max(top, 0) : int(staff.top + space / 2), max(left, 0) : int(staff.left + AFTER * space)
    ]
    if min(crop.shape[:2], default=0) < space:
        return None
    ink = ink_of(crop)
    _count, _labels, found, _middles = cv2.connectedComponentsWithStats(ink, connectivity=8)
    figures = sorted(
        (int(x), int(y), int(x + width), int(y + height))
        for x, y, width, height, _area in found[1:]
        if TALL[0] * space <= height <= TALL[1] * space
        and width <= 1.2 * height
        and y + height < crop.shape[0]  # else the tip of a brace beside the staff
    )
    if not 1 <= len(figures) <= 3 or not _is_a_row(figures, space):
        return None
    edges = (
        figures[0][0],
        min(each[1] for each in figures),
        figures[-1][2],
        max(each[3] for each in figures),
    )
    x, y = staff.left - max(left, 0), staff.top - max(top, 0)
    box = (
        (edges[0] - x) / space,
        (edges[1] - y) / space,
        (edges[2] - x) / space,
        (edges[3] - y) / space,
    )
    return box, ink[edges[1] : edges[3], edges[0] : edges[2]]


def _is_a_row(figures: Sequence[tuple[int, int, int, int]], space: float) -> bool:
    """Whether some figures stand on one line close together, as tall as each other."""
    slack = max(_EVEN * space, 2.0)
    return all(
        abs(one[1] - other[1]) <= slack
        and abs(one[3] - other[3]) <= slack
        and other[0] - one[2] < 0.8 * space
        for one, other in pairwise(figures)
    )
