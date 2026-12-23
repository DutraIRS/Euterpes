"""The note of a metronome mark, which the reader of words cannot read.

A printed ``♩ = 120`` is read as ``= 120``, or with a letter or a sign where the note is drawn.
The note is looked at on the page itself, just left of the ``=``: a head filled or hollow, the
flags on its stem and the dot after it say which value it is. The mark is then spelled with that
note, for the importer to take the tempo from (``core/importers/tempo_text.py``).
"""

from __future__ import annotations

import math
import re
from dataclasses import replace
from typing import Any

from euterpes.omr_words import Line

_MARK = re.compile(r"^(?P<before>[^=]*)=(?P<after>\s*(?:c(?:a)?\.\s*)?\d{2,3}\b.*)$")
"""A line that gives a speed: what stands before the ``=``, and the number after it."""

_UNIT = re.compile(r"(?:(?<=[\s(\[])|^)(?:[^\w\s()\[\]]{1,2}|[A-Za-z])\s*[.·]?\s*$")
"""What the reader made of the drawn note, at the end of what stands before the ``=``."""

HALF_NOTE, QUARTER_NOTE, EIGHTH_NOTE, SIXTEENTH_NOTE = "\U0001d15e", "♩", "♪", "\U0001d161"

TALL = 2.0
"""How tall a note is at least, in the width of the ``=``: a parenthesis is shorter, a digit
shorter still. The line's own height is no measure: the reader's box may or may not take in the
note."""
HEAD = 0.25
"""How wide a note's head is at least, in the note's height."""
HOLLOW = 0.62
"""The share of a head's box that is ink, below which the head is hollow."""
STEM = 0.6
"""How much of a note's height its stem inks, at least."""


def spelled_marks(image: Any, lines: list[Line]) -> list[Line]:
    """The lines that are metronome marks, each spelled with the note drawn on the page.

    A line with no note to be seen before its ``=`` is not among them.

    Args:
        image: The page the lines were read on, grey or in colour.
        lines: What the reader of words found on it.
    """
    out = []
    for line in lines:
        found = _MARK.match(line.text.strip())
        if found is None:
            continue
        note = _note_before_equals(image, line)
        if note:
            before = _UNIT.sub("", found["before"].rstrip()).rstrip()
            gap = "" if not before or before[-1] in "([" else " "
            out.append(replace(line, text=f"{before}{gap}{note} ={found['after']}"))
    return out


def outside_marks(lines: list[Line], marks: list[Line]) -> list[Line]:
    """The lines that stand in no mark.

    The digits of a metronome's number are no fingerings, and the *z* of a dynamic is no 7.
    """
    return [
        line
        for line in lines
        if not any(
            mark.left <= (line.left + line.right) / 2 <= mark.right
            and mark.top <= (line.top + line.bottom) / 2 <= mark.bottom
            for mark in marks
        )
    ]


def _note_before_equals(image: Any, line: Line) -> str:
    """The note drawn before the ``=`` of a line, as its sign, dotted if it is; else empty."""
    import cv2
    import numpy

    high = line.height
    top, left = max(int(line.top - high), 0), max(int(line.left - 2 * high), 0)
    bottom, right = math.ceil(line.bottom + high / 2), math.ceil(line.right)
    crop = image[top:bottom, left:right]
    if crop.size == 0:
        return ""
    grey = crop if crop.ndim == 2 else cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    ink = (grey < 128).astype(numpy.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(ink, connectivity=8)
    boxes = [
        (index, int(x), int(y), int(wide), int(tall))
        for index, (x, y, wide, tall) in enumerate(stats[1:count, :4], 1)
    ]
    found = _equals(boxes)
    if found is None:
        return ""
    equals, stroke = found
    before = [box for box in boxes if box[1] + box[3] <= equals and box[4] >= TALL * stroke]
    for index, x, y, wide, tall in sorted(before, key=lambda box: -box[1]):
        value = _value(labels[y : y + tall, x : x + wide] == index)
        if value:
            dotted = any(_is_dot(box, (x + wide // 2, y + tall), equals, tall) for box in boxes)
            return value + ("." if dotted else "")
    return ""


def _equals(boxes: list[tuple[int, int, int, int, int]]) -> tuple[int, int] | None:
    """Where the leftmost ``=`` begins and how wide it is: two flat strokes, one over the other."""
    flat = sorted((x, y, wide) for _, x, y, wide, tall in boxes if wide >= 2 * tall)
    for place, (x, y, wide) in enumerate(flat):
        for other_x, other_y, other in flat[place + 1 :]:
            alike = abs(other_x - x) <= wide / 4 and abs(other - wide) <= wide / 4
            if alike and abs(other_y - y) < wide:
                return min(x, other_x), wide
    return None


def _value(shape: Any) -> str:
    """The value of the note a piece of ink is, or empty for what is none: a head below a stem.

    The stem goes up from the right of the head, and its flags hang to its right.

    Args:
        shape: The piece's box, True where it is inked.
    """
    import numpy

    tall = shape.shape[0]
    stem = numpy.nonzero(shape.sum(axis=0) >= STEM * tall)[0]
    if not len(stem) or stem[-1] - stem[0] + 1 > HEAD * tall:
        return ""
    head = shape[2 * tall // 3 :, : stem[-1] + 1]
    rows, columns = numpy.nonzero(head)
    if not len(rows) or columns.max() - columns.min() + 1 < HEAD * tall:
        return ""
    if head[rows.min() :, columns.min() :].mean() < HOLLOW:
        return HALF_NOTE
    flags = _flags(shape[: 2 * tall // 3, stem[-1] + 1 :], int(stem[-1] - stem[0] + 1))
    return (QUARTER_NOTE, EIGHTH_NOTE, SIXTEENTH_NOTE)[min(flags, 2)]


def _flags(beside: Any, stem: int) -> int:
    """How many flags hang from a stem: the pieces of ink met going down just right of it.

    Args:
        beside: What is inked right of the stem, over the head.
        stem: How wide the stem is.
    """
    import numpy

    if beside.shape[1] <= 2 * stem or not beside.any():
        return 0
    column = beside[:, stem].astype(numpy.int8)
    return int(numpy.count_nonzero(numpy.diff(column, prepend=0) == 1))


def _is_dot(
    box: tuple[int, int, int, int, int], corner: tuple[int, int], equals: int, tall: int
) -> bool:
    """Whether a piece of ink is the dot after a note: small, round, by the head, before ``=``.

    A flag may reach further right than the dot, so it is sought from the note's middle on.
    """
    _, x, y, wide, high = box
    middle, foot = corner
    return (
        0.08 * tall <= wide <= 0.3 * tall
        and 0.08 * tall <= high <= 0.3 * tall
        and middle < x < min(equals, middle + tall)
        and foot - 0.5 * tall < y + high / 2 <= foot
    )
