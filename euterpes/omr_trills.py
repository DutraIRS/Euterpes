"""The trills of a page: letters over a note, which homr's model misses or takes a digit for.

The reader of words sees the letters of nearly every trill, though it spells them its own way.

A fingering high over the staff, a 4 above an open string, stands where a trill would, and homr's
model, which is told of no fingerings, writes the note one. The digit reader sees what it is. An
edition may print both, though, a trill and how it is fingered, so the trill goes only where the
digit is all that stands over the note.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from euterpes.omr_heads import line_of
from euterpes.omr_ornaments import Ornament
from euterpes.omr_words import Line

_LETTERS = re.compile(r"[tdbf]r\.?")
"""How the letters of a trill are read, whose slanted t looks like other tall ones: no word."""

SURE = 0.9
"""How sure the reading of a digit must be: the letters of a trill are read as one too, but less."""
ACROSS = 1.2
"""How far along from its note a digit over it may stand, in staff spaces."""
OVER = 7.0
"""How far over its note, or over the staff, a trill is looked for."""
SIGN = (0.8, 3.0)
"""How tall the letters of a trill are: more than a dot or a dash, less than a stem."""
WIDE = (0.8, 4.0)
"""How wide they are: less than a slur or a beam over the notes."""


def is_trill(line: Line) -> bool:
    """Whether the letters read are those of a trill and nothing else."""
    return _LETTERS.fullmatch(line.text.strip()) is not None


def trills_read(lines: Sequence[Line]) -> list[Ornament]:
    """The trills among all that was read on a page, each at the middle of its letters."""
    return [
        Ornament("trill-mark", (line.left + line.right) / 2, (line.top + line.bottom) / 2)
        for line in lines
        if is_trill(line)
    ]


def without_digits_as_trills(
    voice: Sequence[Any],
    digits: Sequence[Line],
    tops: Sequence[tuple[float, float]],
    ink: Any,
    space: float,
) -> list[Any]:
    """The symbols of a part, without the trills that are a digit over their note.

    Args:
        voice: The symbols, each note seen at its head.
        digits: The digits read on the page.
        tops: The top and bottom of each of the page's lines of music.
        ink: Where the page is dark.
        space: The staff space.
    """
    return [
        symbol.strip_articulations(["trill"])[1]
        if "trill" in symbol.articulation.split("_")
        and symbol.image_coordinates
        and _is_a_digit(symbol.image_coordinates, digits, tops, ink, space)
        else symbol
        for symbol in voice
    ]


def _is_a_digit(
    note: tuple[float, float],
    digits: Sequence[Line],
    tops: Sequence[tuple[float, float]],
    ink: Any,
    space: float,
) -> bool:
    x, y = note
    staff = tops[line_of(y, tops)][0]
    over = [
        digit
        for digit in digits
        if digit.score >= SURE
        and abs(digit.centre - x) <= ACROSS * space
        and digit.bottom > y - OVER * space
        and (
            (digit.top + digit.bottom) / 2 <= y
            # homr may have seen the note where the digit is, over the staff
            or (digit.bottom <= staff + space / 2 and digit.top <= y + space)
        )
    ]
    if not over:
        return False
    lowest = max(digit.bottom for digit in over)
    floor = min(max(y - space, lowest), staff - space / 4)  # no trill stands in the staff
    return not _a_sign_stands(ink, digits, (x, floor), space)


def _a_sign_stands(
    ink: Any, digits: Sequence[Line], under: tuple[float, float], space: float
) -> bool:
    """Whether something as large as a trill, no digit, stands over a place."""
    import cv2
    import numpy

    x, floor = under
    left, top = max(round(x - 5 * space), 0), max(round(floor - OVER * space), 0)
    part = numpy.array(ink[top : max(round(floor), 0), left : round(x + 5 * space)], numpy.uint8)
    if not part.size:
        return False
    for digit in digits:
        rows = slice(max(round(digit.top) - top, 0), max(round(digit.bottom) - top + 1, 0))
        columns = slice(max(round(digit.left) - left, 0), max(round(digit.right) - left + 1, 0))
        part[rows, columns] = 0
    # the letters of a trill stand apart by less than a line of the staff is from the next
    near = cv2.dilate(part, numpy.ones((1, max(round(space / 3), 1)), numpy.uint8))
    count, _, stats, _ = cv2.connectedComponentsWithStats(near, connectivity=8)
    for at, _down, wide, tall, _area in stats[1:count]:
        middle = left + at + wide / 2
        if (
            SIGN[0] * space <= tall <= SIGN[1] * space
            and WIDE[0] * space <= wide <= WIDE[1] * space
            and abs(middle - x) <= 2 * space
        ):
            return True
    return False
