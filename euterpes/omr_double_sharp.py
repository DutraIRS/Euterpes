"""The double sharps of a page, which the recogniser often reads as naturals.

The sign is a small square cross: ink in its four corners and its middle, notched halfway along
its top and bottom (a coarse scan closes the notches in its sides). No note head, rest, digit
or other accidental is shaped so. Each sign raises the note after it, and the same note to the
end of its bar.
"""

from __future__ import annotations

import xml.etree.ElementTree as ElementTree
from dataclasses import dataclass
from typing import Any

from euterpes.omr_clefs import grey_picture
from euterpes.omr_tremolo import Seen

_SIZE = (0.55, 1.45)
"""The least and greatest width and height of the sign, in staff spaces."""
_SQUARE = (0.7, 1.45)
"""Its width over its height."""
_FILLED = 0.3
"""The least share of each corner of the sign, and of its middle, that is inked."""
_NOTCH = 0.14
"""The least depth of the notches in its top and bottom, over its height."""
_MIRRORED = 0.65
"""The least share of its ink it keeps in place when mirrored, left to right or top to bottom."""
_BEFORE = (0.3, 3.0)
"""How far right of a sign the middle of its note stands, in staff spaces."""
_LEVEL = 0.75
"""How far above or below a sign its note is seen at most, in staff spaces.

The recogniser places its notes roughly; of those in reach the most level one is taken.
"""


@dataclass(frozen=True, slots=True)
class DoubleSharp:
    """The middle of a double sharp on the picture."""

    x: float
    y: float


def find_double_sharps(page: Any, space: float) -> list[DoubleSharp]:
    """The double sharps of a page's picture, given as one or as its file."""
    import cv2

    ink = cv2.threshold(grey_picture(page), 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    clear = _without_lines(ink, space)
    count, labels, stats, _centres = cv2.connectedComponentsWithStats(clear)
    found = []
    for number in range(1, count):
        x, y, width, height, _area = (int(value) for value in stats[number])
        if not all(_SIZE[0] * space <= side <= _SIZE[1] * space for side in (width, height)):
            continue
        if _SQUARE[0] <= width / height <= _SQUARE[1] and _is_cross(
            labels[y : y + height, x : x + width] == number
        ):
            found.append(DoubleSharp(x + width / 2, y + height / 2))
    return found


def _without_lines(ink: Any, space: float) -> Any:
    """The ink without its staff and ledger lines: long, and thin from top to bottom."""
    import cv2
    import numpy

    long = numpy.ones((1, max(int(1.6 * space), 2)), numpy.uint8)
    lines = cv2.morphologyEx(ink, cv2.MORPH_OPEN, long)
    thick = numpy.ones((max(int(0.4 * space), 2), 1), numpy.uint8)
    upright = cv2.morphologyEx(ink, cv2.MORPH_OPEN, thick)
    clear = cv2.bitwise_and(ink, cv2.bitwise_not(cv2.subtract(lines, upright)))
    mend = numpy.ones((max(int(0.2 * space), 2), 1), numpy.uint8)
    return cv2.morphologyEx(clear, cv2.MORPH_CLOSE, mend)


def _is_cross(shape: Any) -> bool:
    """Whether a shape fills its corners and middle, is notched above and below, and is symmetric."""
    mirrored = (shape[:, ::-1], shape[::-1])  # a digit 2 passes the rest, but not this
    if any((shape & other).sum() < _MIRRORED * (shape | other).sum() for other in mirrored):
        return False
    height, width = shape.shape
    rows = [0, round(height / 3), round(2 * height / 3), height]
    columns = [0, round(width / 3), round(2 * width / 3), width]
    parts = [(0, 0), (0, 2), (1, 1), (2, 0), (2, 2)]  # the corners and the middle
    if any(
        shape[rows[r] : rows[r + 1], columns[c] : columns[c + 1]].mean() < _FILLED for r, c in parts
    ):
        return False
    middle = shape[:, columns[1] : columns[2]]
    middle = middle[:, middle.any(axis=0)]
    if not middle.size:
        return False
    above = middle.argmax(axis=0).max()  # how far down the ink of a column starts, at most
    below = middle[::-1].argmax(axis=0).max()
    return bool(min(above, below) >= _NOTCH * height)


def write_double_sharps(
    score: ElementTree.Element, signs: list[DoubleSharp], space: float, seen: Seen
) -> None:
    """Raise the note after each sign, and the same note after it in its bar, twice."""
    where = {id(note): at for note, at in seen(score) if note.find("pitch") is not None}
    for measure in score.iter("measure"):
        notes = [note for note in measure.findall("note") if id(note) in where]
        for sign in signs:
            near = [
                (where[id(note)][0] - sign.x + 4 * abs(where[id(note)][1] - sign.y), at)
                for at, note in enumerate(notes)
                if _BEFORE[0] * space <= where[id(note)][0] - sign.x <= _BEFORE[1] * space
                and abs(where[id(note)][1] - sign.y) <= _LEVEL * space
            ]
            if near:
                _raise(notes, notes[min(near)[1]], where)


def _raise(
    notes: list[ElementTree.Element],
    first: ElementTree.Element,
    where: dict[int, tuple[float, float]],
) -> None:
    """Give a note its double sharp, and the later notes of the bar read as it was."""
    read = _pitch(first)
    for note in notes:
        pitch = note.find("pitch")
        if pitch is not None and _pitch(note) == read and where[id(note)][0] >= where[id(first)][0]:
            alter = pitch.find("alter")
            if alter is None:
                alter = ElementTree.Element("alter")
                pitch.insert(1, alter)
            alter.text = "2"


def _pitch(note: ElementTree.Element) -> tuple[str | None, ...]:
    return tuple(
        note.findtext(name) for name in ("staff", "pitch/step", "pitch/alter", "pitch/octave")
    )
