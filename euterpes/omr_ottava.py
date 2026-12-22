"""Octave signs, ``8va`` with its dashed line, which the recogniser does not read.

The notes under one sound, and are written in MusicXML and LilyPond, an octave from where they
stand. homr reads where they stand, so they would all come out an octave off. The word reader
reads the sign; how far its line reaches is followed here, dash by dash. An ``8`` alone it often
misses: old prints draw a row of dots after it, and such a row is looked for on the page itself.
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable
from dataclasses import dataclass
from itertools import pairwise
from statistics import median
from typing import Any

from euterpes.omr_clefs import grey_picture, staves_of_score
from euterpes.omr_words import Line, Staff

_SIGN = re.compile(r"^\(?(8|15)\s*(va|vb|ma|mb|ba)?\)?\s*[-–—_.]*$", re.IGNORECASE)
_BELOW = frozenset({"vb", "mb", "ba"})
DASHES = 3
"""The fewest dashes that make a line of a bare ``8``, which is else a number like any other."""

DOTS = 10
"""The fewest dots that make a line where no word reader read its sign."""
EVEN = 0.7
"""The least share of a line's dots that stand as far from the last as most do."""

Seen = Callable[[ElementTree.Element], list[tuple[ElementTree.Element, tuple[float, float]]]]
"""The notes of a measure homr wrote, each with where on the picture it saw it."""


@dataclass(frozen=True, slots=True)
class Shift:
    """An octave sign's reach: a stretch of one staff of one line of the page.

    Attributes:
        line: The page's line of music, from 0, top first.
        staff: The staff within that line, from 0, top first.
        left: Where the sign begins, in the picture's pixels.
        right: Where its line ends.
        octaves: How many octaves the notes sound from where they stand: 1 for ``8va``.
    """

    line: int
    staff: int
    left: float
    right: float
    octaves: int


def find_shifts(
    page: Any, signs: list[Line], lines: list[list[Staff]], space: float
) -> list[Shift]:
    """The octave signs among the words read on a page, each with its staff and reach.

    ``page`` is the page's picture or its file; signs and staves are in its pixels.
    """
    if not lines:
        return []
    matched = [(sign, found) for sign in signs if (found := _SIGN.match(sign.text.strip()))]
    grey = grey_picture(page)
    shifts: list[Shift] = []
    for sign, found in matched:
        figure, letters = found[1], (found[2] or "").lower()
        below = letters in _BELOW
        where = _staff_of(sign, lines, below)
        if where is None:
            continue
        right, dashes = dashed_reach(grey, sign, space)
        if not letters and dashes < DASHES:
            continue
        octaves = (2 if figure == "15" else 1) * (-1 if below else 1)
        shifts.append(Shift(*where, sign.left, right, octaves))
    for sign, right, hook in dotted_eights(grey, space):
        middle = (sign.top + sign.bottom) / 2
        staves = [staff for line in lines for staff in line]
        over = min((s.top - middle for s in staves if s.top > middle), default=math.inf)
        under = min((middle - s.bottom for s in staves if s.bottom < middle), default=math.inf)
        # Between two staves it is mostly over the lower one, whose notes stand high.
        below = hook < 0 if hook else under < over / 4
        where = _staff_of(sign, lines, below)
        if where is not None and not any(
            (each.line, each.staff) == where and each.left <= right and sign.left <= each.right
            for each in shifts
        ):
            shifts.append(Shift(*where, sign.left, right, -1 if below else 1))
    return shifts


def dotted_eights(grey: Any, space: float) -> list[tuple[Line, float, int]]:
    """Each figure 8 on a page that a row of dots or dashes begins at, and where the row ends.

    With them goes the way the hook at the row's end points, to the notes: 1 for down, -1 for up,
    0 where none is seen.

    It is known by its two holes. Ink often fills one: with one left it is an 8 only where it
    stands alone, not as the last letter of a word a dotted line draws on.
    """
    import cv2
    import numpy

    ink = cv2.threshold(grey, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    _count, labels, stats, _centres = cv2.connectedComponentsWithStats(ink)
    x, y, wide, tall = (stats[1:, column] for column in range(4))
    dots = numpy.flatnonzero((tall <= 0.35 * space) & (wide >= 0.08 * space) & (wide <= 3 * space))
    figures = numpy.flatnonzero(
        (tall >= 1.1 * space)
        & (tall <= 2.6 * space)
        & (wide >= 0.7 * space)
        & (wide <= 2.4 * space)
    )
    letters = numpy.flatnonzero(
        (tall >= 0.6 * space) & (tall <= 3 * space) & (wide >= 0.2 * space) & (wide <= 3 * space)
    )
    found = []
    for left, right, row in _rows(
        [(x[n], y[n] + tall[n] / 2, x[n] + wide[n]) for n in dots], space
    ):
        for n in figures:
            gap = left - (x[n] + wide[n])
            if not (-0.3 * space <= gap <= 1.5 * space and y[n] <= row <= y[n] + tall[n]):
                continue
            shape = labels[y[n] : y[n] + tall[n], x[n] : x[n] + wide[n]] == n + 1
            holes = _holes(shape, 0.02 * space**2)
            alone = not any(
                x[n] - x[m] > 0 and x[n] - (x[m] + wide[m]) <= 0.8 * space
                for m in letters
                if m != n and y[m] < y[n] + tall[n] and y[n] < y[m] + tall[m]
            )
            if holes == 2 or (holes == 1 and alone):
                box = (float(x[n]), float(y[n]), float(x[n] + wide[n]), float(y[n] + tall[n]))
                hook = _hook(stats[1:], right, row, space)
                found.append((Line("8", *box, 1.0), float(right), hook))
                break
    return found


def _hook(shapes: Any, right: float, row: float, space: float) -> int:
    """Which way a row of dots turns at its end: 1 down, -1 up, 0 where it does not."""
    x, y, wide, tall = (shapes[:, column] for column in range(4))
    beside = (abs(x + wide / 2 - right) <= 0.35 * space) & (wide <= 0.35 * space)
    ways = []
    for way in (1, -1):
        off = way * (y + tall / 2 - row)
        ways.append(int(tall[beside & (off > 0.15 * space) & (off <= 1.6 * space)].sum()))
    down, up = ways
    if max(ways) < 0.3 * space or min(ways) > max(ways) / 2:
        return 0
    return 1 if down > up else -1


def _rows(dots: list[tuple[float, float, float]], space: float) -> list[tuple[float, float, float]]:
    """The rows of evenly spaced dots, each its left end, its right end and its height there.

    Each dot is its left, its middle down the page and its right.
    """
    rows: list[list[tuple[float, float, float]]] = []
    going: list[list[tuple[float, float, float]]] = []
    for dot in sorted(dots):
        going = [row for row in going if dot[0] - row[-1][2] <= 1.2 * space]
        near = [
            (abs(dot[1] - row[-1][1]), at)
            for at, row in enumerate(going)
            if dot[0] >= row[-1][2] and abs(dot[1] - row[-1][1]) <= 0.15 * space
        ]
        if near:
            going[min(near)[1]].append(dot)
        else:
            rows.append([dot])
            going.append(rows[-1])
    even = []
    for row in rows:
        if len(row) < DOTS:
            continue
        steps = [after[0] - before[0] for before, after in pairwise(row)]
        usual = median(steps)
        if sum(abs(step - usual) <= 0.3 * usual for step in steps) >= EVEN * len(steps):
            even.append((row[0][0], row[-1][2], row[0][1]))
    return even


def _holes(shape: Any, least: float) -> int:
    """How many holes a shape has, none counted that is smaller than ``least``."""
    import cv2
    import numpy

    around = numpy.pad(~shape, 1, constant_values=True).astype(numpy.uint8)
    _count, _labels, stats, _centres = cv2.connectedComponentsWithStats(around, connectivity=4)
    return sum(1 for area in stats[2:, cv2.CC_STAT_AREA] if area >= least)


def _staff_of(sign: Line, lines: list[list[Staff]], below: bool) -> tuple[int, int] | None:
    """The line and staff a sign stands over, or under for one that sounds lower."""
    middle = (sign.top + sign.bottom) / 2
    near = [
        (middle - staff.bottom if below else staff.top - middle, number, place)
        for number, line in enumerate(lines)
        for place, staff in enumerate(line)
        if staff.left - staff.height <= sign.left <= staff.right
    ]
    over = [item for item in near if item[0] > 0]
    return min(over)[1:] if over else None


def dashed_reach(grey: Any, sign: Line, space: float) -> tuple[float, int]:
    """Where the dashed line after a sign ends, and how many dashes it has."""
    import cv2

    top, left = max(int(sign.top - 0.3 * space), 0), int(sign.left)
    band = grey[top : int(sign.bottom + 0.3 * space)]
    ink = cv2.threshold(band, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    _count, _labels, stats, _centres = cv2.connectedComponentsWithStats(ink)
    dashes = sorted(
        (x, y + height / 2, x + width)
        for x, y, width, height, _area in stats[1:]
        if x > left and height <= 0.35 * space and 0.25 * space <= width <= 3 * space
    )
    best = (sign.right, 0)
    for _x, row, _end in dashes:
        end, count = sign.right, 0
        for x, y, x1 in dashes:
            if abs(y - row) <= 0.25 * space and x1 > end and x - end <= 2.5 * space:
                end, count = x1, count + 1
        if count > best[1]:
            best = (float(end), count)
    return best


def write_shifts(
    score: ElementTree.Element,
    shifts: list[Shift],
    lines: list[list[Staff]],
    seen: Seen,
    line_of: Callable[[float], int],
) -> None:
    """Move the notes under each sign an octave, and write the sign's octave shift.

    The page's staves are matched to the score's in order, top first; a line of another
    number of staves is left alone.
    """
    staves = staves_of_score(score)
    for shift in shifts:
        if len(lines[shift.line]) != len(staves):
            continue
        part, staff = staves[shift.staff]
        reach = (shift.left - lines[shift.line][shift.staff].height / 4, shift.right)
        under = []
        for measure in part.findall("measure"):
            notes = seen(measure)
            if not notes or line_of(notes[0][1][1]) != shift.line:
                continue
            under += [
                (measure, note)
                for note, (x, _y) in notes
                if reach[0] <= x <= reach[1]
                and note.findtext("staff", "1") == staff
                and note.find("pitch") is not None
            ]
        if not under:
            continue
        for _measure, note in under:
            octave = note.find("pitch/octave")
            if octave is not None and octave.text:
                octave.text = str(int(octave.text) + shift.octaves)
        _bracket(under[0], under[-1], shift.octaves, staff)


def _bracket(
    first: tuple[ElementTree.Element, ElementTree.Element],
    last: tuple[ElementTree.Element, ElementTree.Element],
    octaves: int,
    staff: str,
) -> None:
    """Write an octave shift before the first note and its stop after the last."""
    size = "15" if abs(octaves) == 2 else "8"
    # MusicXML names the way the notes are written from where they sound: "down" for 8va.
    first[0].insert(
        list(first[0]).index(first[1]), _shift("down" if octaves > 0 else "up", size, staff)
    )
    measure, note = last
    at = list(measure).index(note) + 1
    while at < len(measure) and measure[at].tag == "note" and measure[at].find("chord") is not None:
        at += 1
    measure.insert(at, _shift("stop", size, staff))


def _shift(kind: str, size: str, staff: str) -> ElementTree.Element:
    direction = ElementTree.Element("direction")
    holder = ElementTree.SubElement(direction, "direction-type")
    ElementTree.SubElement(holder, "octave-shift", type=kind, size=size)
    ElementTree.SubElement(direction, "staff").text = staff
    return direction
