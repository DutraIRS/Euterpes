"""Octave signs, ``8va`` with its dashed line, which the recogniser does not read.

The notes under one sound, and are written in MusicXML and LilyPond, an octave from where they
stand. homr reads where they stand, so they would all come out an octave off. The word reader
reads the sign; how far its line reaches is followed here, dash by dash.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from euterpes.omr_clefs import grey_picture, staves_of_score
from euterpes.omr_words import Line, Staff

_SIGN = re.compile(r"^\(?(8|15)\s*(va|vb|ma|mb|ba)?\)?\s*[-–—_.]*$", re.IGNORECASE)
_BELOW = frozenset({"vb", "mb", "ba"})
DASHES = 3
"""The fewest dashes that make a line of a bare ``8``, which is else a number like any other."""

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
    matched = [(sign, found) for sign in signs if (found := _SIGN.match(sign.text.strip()))]
    if not matched or not lines:
        return []
    grey = grey_picture(page)
    shifts = []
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
    return shifts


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
