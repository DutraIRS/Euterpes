"""The accidentals of a page, told by their upright strokes, and the head each stands at.

The recogniser says how a note sounds, and guesses it where the sign is rare: a double flat it
passes over nearly always. The signs are plain on the page. A flat has one upright, on its left,
with a bowl low on its right; a double flat has two of them; a natural's left upright goes up from
its two bars and its right one down; those of a sharp stand inside its bars, which stick out at
both sides. A double sharp has none: it is a small square cross.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from euterpes.omr_beams import Head
from euterpes.omr_picture import closed, opened, runs_of

WIDE, TALL = (0.5, 2.0), (1.8, 3.7)
"""How wide and tall a sign with uprights is, in staff spaces."""
UPRIGHT = 0.6
"""How much of the height of its sign an upright is at least."""
CROSS = 0.55, 1.45
"""How wide and tall a double sharp is, in staff spaces."""
FILLED = 0.3
"""How much of each corner of a double sharp is ink at least, and of its middle."""
NOTCH = 0.14
"""How deep the notches in its top and its bottom are at least, over its height."""
MIRRORED = 0.65
"""How much of its ink stays in place at least where it is mirrored."""
BOWL = 0.72
"""How far down a flat the line or space it stands on is, over its height."""
NEAR = 0.9
"""How far left of a head, or of another sign before it, a sign ends at most, in staff spaces."""
OVER = 0.35
"""How far past the left end of a head its sign may go, in staff spaces."""
LEVEL = 0.3
"""How far up or down from its head a sign stands at most, in staff spaces: another note's, a step
off, is half a space away."""
CHORD = 4.0
"""How far up or down other heads of a chord and their signs are stepped over, in staff spaces."""
RIM = 0.1
"""How far over and under a head the staff line it touches is left on it, in staff spaces."""
ROW = 6.0
"""How far left of a chord its signs begin at most, in staff spaces."""
CENTRED = 0.3
"""How far to the side of the middle of its note an accidental set over it is, in staff spaces."""
CLOSE = 1.5
"""How far over the staff it stands at most, or over its note where that is higher."""
PLAIN = ""
"""What is said of a head with no ink before it that may be a sign."""


@dataclass(frozen=True, slots=True)
class Accidental:
    """A sign on the picture, or ink as large as one: its box, its kind, and the height it alters.

    The kind is written as homr writes how a note is altered: ``#``, ``b``, ``N``, ``##``, ``bb``;
    None where it is not to be told. The shape is which pixels of the box are its own.
    """

    box: Head
    kind: str | None
    y: float
    shape: Any = field(repr=False, compare=False)


def find_accidentals(clear: Any, space: float) -> list[Accidental]:
    """The accidentals of a page, and what else on it is as large as one.

    Args:
        clear: The page's ink without its lines (:func:`without_lines`), 255 on 0.
        space: The staff space.
    """
    import cv2

    count, labels, stats, _centres = cv2.connectedComponentsWithStats(clear)
    found = []
    for number in range(1, count):
        x, y, width, height, _area = (int(value) for value in stats[number])
        wide, tall = width / space, height / space
        cross = all(CROSS[0] <= side <= CROSS[1] for side in (wide, tall))
        if not cross and not (WIDE[0] <= wide <= WIDE[1] and TALL[0] <= tall <= TALL[1]):
            continue
        shape = labels[y : y + height, x : x + width] == number
        kind = ("##" if _is_cross(shape) else None) if cross else _by_its_uprights(shape)
        at = BOWL if kind in ("b", "bb") else 0.5
        found.append(Accidental((x, y, x + width, y + height), kind, y + at * height, shape))
    return found


def _by_its_uprights(shape: Any) -> str | None:
    """Which sign a shape is, by where its uprights stand and how far up and down they go."""
    height, width = shape.shape
    longest = [max(runs_of(column), key=lambda run: run[1] - run[0]) for column in shape.T]
    long = [(last - first + 1) / height >= UPRIGHT for first, last in longest]
    uprights = []
    for first, last in _groups(long):
        rows = [longest[at] for at in range(first, last + 1)]
        top, bottom = min(row[0] for row in rows), max(row[1] for row in rows)
        uprights.append(((first + last + 1) / 2 / width, top / height, (bottom + 1) / height))
    return _KINDS.get(len(uprights), _none)(shape, uprights)


def _groups(flags: Sequence[bool]) -> list[tuple[int, int]]:
    import numpy

    return runs_of(numpy.array(flags))


def _none(_shape: Any, _uprights: Any) -> None:
    return None


def _with_one(shape: Any, uprights: Any) -> str | None:
    ((at, top, bottom),) = uprights
    if at <= 0.35 and top <= 0.1 and bottom >= 0.85 and _is_bowl(shape[:, shape.shape[1] // 2 :]):
        return "b"
    return None


def _with_two(shape: Any, uprights: Any) -> str | None:
    (left, high, _end), (right, start, low) = uprights
    if left <= 0.35 and right >= 0.65 and start - high >= 0.1 and low - _end >= 0.1:
        return "N"
    if left <= 0.2 and 0.35 <= right <= 0.65 and _is_bowl(shape[:, 3 * shape.shape[1] // 4 :]):
        return "bb"
    if 0.12 <= left <= 0.48 and 0.52 <= right <= 0.88 and right - left >= 0.25:
        return "#"
    return None


_KINDS = {1: _with_one, 2: _with_two}


def _is_bowl(side: Any) -> bool:
    """Whether the right side of a shape is blank at the top and has ink at mid height."""
    height = len(side)
    return not side[: round(0.35 * height)].any() and bool(
        side[round(0.45 * height) : round(0.85 * height)].any()
    )


def _is_cross(shape: Any) -> bool:
    """Whether a shape is symmetric, fills its corners and middle, and is notched top and bottom."""
    mirrored = (shape[:, ::-1], shape[::-1])  # a digit 2 passes the rest, but not this
    if any((shape & other).sum() < MIRRORED * (shape | other).sum() for other in mirrored):
        return False
    height, width = shape.shape
    rows = [0, round(height / 3), round(2 * height / 3), height]
    columns = [0, round(width / 3), round(2 * width / 3), width]
    parts = [(0, 0), (0, 2), (1, 1), (2, 0), (2, 2)]  # the corners and the middle
    if any(
        shape[rows[r] : rows[r + 1], columns[c] : columns[c + 1]].mean() < FILLED for r, c in parts
    ):
        return False
    middle = shape[:, columns[1] : columns[2]]
    middle = middle[:, middle.any(axis=0)]
    if not middle.size:
        return False
    above = middle.argmax(axis=0).max()  # how far down the ink of a column starts, at most
    below = middle[::-1].argmax(axis=0).max()
    return bool(min(above, below) >= NOTCH * height)


def without_lines(ink: Any, space: float) -> Any:
    """The ink without its staff and ledger lines: long, and thin from top to bottom."""
    import cv2
    import numpy

    long = numpy.ones((1, max(int(1.6 * space), 2)), numpy.uint8)
    lines = opened(ink, long)
    thick = numpy.ones((max(int(0.4 * space), 2), 1), numpy.uint8)
    upright = opened(ink, thick)
    clear = cv2.bitwise_and(ink, cv2.bitwise_not(cv2.subtract(lines, upright)))
    mend = numpy.ones((max(int(0.2 * space), 2), 1), numpy.uint8)
    return closed(clear, mend)


def rubbed_out(ink: Any, signs: Sequence[Accidental]) -> Any:
    """The ink without the accidentals: the square in a sharp looks like a white head."""
    left = ink.copy()
    for sign in signs:
        if sign.kind:
            x, y, right, bottom = sign.box
            left[y:bottom, x:right][sign.shape] = 0
    return left


def signs_at(
    columns: Sequence[Sequence[Head]], signs: Sequence[Accidental], clear: Any, space: float
) -> dict[Head, str | None]:
    """What is printed before each head: a sign's kind, PLAIN for nothing, None for what is unclear.

    Args:
        columns: The heads of the page, those over each other in one sequence.
        signs: What is as large as an accidental on it.
        clear: The page's ink without its lines.
        space: The staff space.
    """
    ends = sorted(signs, key=lambda sign: sign.box[2])
    right = [sign.box[2] for sign in ends]
    out: dict[Head, str | None] = {}
    for heads in columns:
        first = min(head[0] for head in heads) - ROW * space
        last = max(head[0] for head in heads) + OVER * space
        near = ends[bisect_left(right, first) : bisect_right(right, last)]
        for head in heads:
            out[head] = _before(head, heads, near, clear, space)
    return out


def signs_over(
    columns: Sequence[Sequence[Head]],
    signs: Sequence[Accidental],
    staves: Sequence[tuple[float, float]],
    space: float,
) -> dict[Head, Accidental]:
    """The accidentals that are printed right over a note, clear of the staff, by the note's head.

    So an editor of old music adds one that the source does not have. It is of the note under it
    alone: the other notes of the bar are as they were.

    Args:
        columns: The heads of one line of music, those over each other in one sequence.
        signs: What is as large as an accidental on the page.
        staves: The top and the bottom of each staff of the line.
        space: The staff space.
    """
    out: dict[Head, Accidental] = {}
    for sign in signs:
        left, _top, right, bottom = sign.box
        under = [
            head
            for heads in columns
            for head in heads
            if abs(head[0] + head[2] - left - right) <= 2 * CENTRED * space and head[1] >= bottom
        ]
        if sign.kind and under:
            first = min(under, key=lambda head: head[1])
            y = _height(first)
            staff, _end = min(staves, key=lambda each: max(each[0] - y, y - each[1], 0))
            if 0 <= min(first[1], staff) - bottom <= CLOSE * space:
                out[first] = sign
    return out


def _before(
    head: Head, chord: Sequence[Head], signs: Sequence[Accidental], clear: Any, space: float
) -> str | None:
    """What is printed before a head, past the other heads of its chord and their signs."""
    y, edge = _height(head), float(head[0])
    level = [sign for sign in signs if abs(sign.y - y) <= LEVEL * space]
    beside = [
        each
        for each in (*chord, *(sign.box for sign in signs))
        if abs(_height(each) - y) <= CHORD * space
    ]
    while True:
        own = [sign for sign in level if _ends_at(sign.box, edge, space)]
        if own:
            return _of_two_flats(own[-1], level, space)
        if _is_inked(clear, edge, y, [*chord, *(sign.box for sign in signs)], space):
            return None
        past = [each[0] for each in beside if each[0] < edge and _ends_at(each, edge, space)]
        if not past:
            return PLAIN
        edge = min(past)


def _height(box: Head) -> float:
    return (box[1] + box[3]) / 2


def _ends_at(box: Head, edge: float, space: float) -> bool:
    return edge - NEAR * space <= box[2] <= edge + OVER * space


def _of_two_flats(sign: Accidental, level: Sequence[Accidental], space: float) -> str | None:
    """The kind of a sign; of a flat with another right before it, that of a double flat."""
    if sign.kind == "b" and any(
        each.kind == "b" and abs(each.box[2] - sign.box[0]) <= OVER * space for each in level
    ):
        return "bb"
    return sign.kind


def _is_inked(clear: Any, edge: float, y: float, known: Sequence[Head], space: float) -> bool:
    """Whether anything not known stands where a sign before a head would."""
    left, right = max(round(edge - NEAR * space), 0), round(edge - OVER * space / 2)
    top, bottom = max(round(y - LEVEL * space), 0), round(y + LEVEL * space)
    window = clear[top:bottom, left:right].copy()
    rim = round(RIM * space)
    for box in known:
        window[
            max(box[1] - rim - top, 0) : max(box[3] + rim - top, 0),
            max(box[0] - left, 0) : max(box[2] - left, 0),
        ] = 0
    return bool(window.any())
