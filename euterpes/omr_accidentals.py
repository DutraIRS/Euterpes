"""The accidentals of a page, told by their upright strokes, and the head each stands at.

The recogniser says how a note sounds, and guesses it where the sign is rare: a double flat it
passes over nearly always. The signs are plain on the page. A flat has one upright, on its left,
with a bowl low on its right; a double flat has two of them; a natural's left upright goes up from
its two bars and its right one down; those of a sharp stand inside its bars, which stick out at
both sides. A double sharp has none: it is a small square cross.
"""

from __future__ import annotations

import itertools
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from euterpes.omr_beams import Head
from euterpes.omr_picture import closed, opened, runs_of
from euterpes.omr_punches import LEVEL, NEAR, OVER, Punches, height_in, punches_of

Told = Callable[[Head], bool]
"""Whether something is true of a box on the page."""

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
TOUCH = 0.15
"""How far apart the heads are at most that two voices set side by side, in staff spaces."""
CHORD = 4.0
"""How far up or down other heads of a chord and their signs are stepped over, in staff spaces."""
RIM = 0.1
"""How far over and under a head the staff line it touches is left on it, in staff spaces."""
STROKE = 0.6
"""How tall some of the ink is at least that may be a sign, in staff spaces: its upright, or the
bowl of a flat. A slur is thinner."""
INKED = 0.88
"""How much of a sign's ink is there at least where something runs into it."""
MORE = 0.3
"""How much of the paper in it is inked then at most."""
HOLLOW = 0.35
"""How much of what its strokes close in is inked at most: a black head with a stem has the shape of
a flat, but no hole."""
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
    None where it is not to be told. The shape is which pixels of the box are its own; it is that
    of another sign of the page where it was told by laying that over other ink (``is_laid``).
    """

    box: Head
    kind: str | None
    y: float
    shape: Any = field(repr=False, compare=False)
    is_laid: bool = field(default=False, repr=False, compare=False)


def _anything(_box: Head) -> bool:
    return True


def find_accidentals(clear: Any, space: float, of_music: Told = _anything) -> list[Accidental]:
    """The accidentals of a page, and what else on it is as large as one.

    Args:
        clear: The page's ink without its lines (:func:`without_lines`), 255 on 0.
        space: The staff space.
        of_music: Whether a box is by the music, and in none of the page's words.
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
        box = (x, y, x + width, y + height)
        found.append(Accidental(box, kind, y + height_in(kind) * height, shape))
    found = _as_the_others(found, space, of_music)
    crossed = _crossed(labels, stats, found, _punches_on(found, of_music))
    return [each for each in found if each.kind or not _is_under(each, crossed)] + crossed


def _as_the_others(signs: list[Accidental], space: float, of_music: Told) -> list[Accidental]:
    """The signs, each of the kind on its page that it looks like, and like no other.

    A stroke that broke, or that a stem touches, misleads what tells them by their uprights.
    """
    punches, out = _punches_on(signs, of_music), []
    for sign in signs:
        top, bottom = sign.box[1], sign.box[3]
        if bottom - top >= TALL[0] * space and sign.kind not in ("bb", "##"):
            kind = punches.kind_of(sign.shape) or sign.kind
            if kind != sign.kind:
                y = top + height_in(kind) * (bottom - top)
                sign = Accidental(sign.box, kind, y, sign.shape)
        out.append(sign)
    return out


def _punches_on(signs: Sequence[Accidental], of_music: Told) -> Punches:
    """What the signs of a page look like: a letter of its words shows nothing of that."""
    own = [sign for sign in signs if of_music(sign.box) and not sign.is_laid]
    return punches_of({kind: [s.shape for s in own if s.kind == kind] for kind in _CROSSED})


def _is_under(sign: Accidental, others: Sequence[Accidental]) -> bool:
    """Whether a sign is in one place with another."""
    return any(
        sign.box[0] < x < sign.box[2] and sign.box[1] < y < sign.box[3]
        for x, y in (((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for b in (each.box for each in others))
    )


def _crossed(
    labels: Any, stats: Any, signs: Sequence[Accidental], punches: Punches
) -> list[Accidental]:
    """The signs that a slur, a rest or another sign runs into, told by the page's others.

    All the ink of one of their shapes is there, and hardly any more inside it. That is the shape
    most like the others, or one of middle size where they are few.
    """
    import numpy

    shapes: dict[str, tuple[Any, Any]] = {}
    for kind in _CROSSED:
        own = [(sign.shape, _closed_in(sign.shape)) for sign in signs if sign.kind == kind]
        whole = sorted((each for each in own if each[1].any()), key=lambda each: each[0].size)
        if kind in punches.kinds and (hole := _closed_in(punches.kinds[kind][0])).any():
            shapes[kind] = punches.kinds[kind][0], hole
        elif whole:
            shapes[kind] = whole[len(whole) // 2]
    told = {sign.box for sign in signs if sign.kind}
    found: list[Accidental] = []
    for number, (x, y, width, height, _area) in enumerate(stats.tolist()):
        if number == 0 or (x, y, x + width, y + height) in told:
            continue
        fit = {
            kind: each
            for kind, each in shapes.items()
            if each[0].shape[0] <= height and each[0].shape[1] <= width
        }
        if fit:
            ink = numpy.pad((labels[y : y + height, x : x + width] == number), 1)
            found += _laid_over(ink, fit, (x - 1, y - 1))
    return found


def _closed_in(shape: Any) -> Any:
    """The paper that the strokes of a sign close in."""
    import cv2
    import numpy

    paper = numpy.pad(~shape, 1, constant_values=True).astype(numpy.uint8)
    _count, labels = cv2.connectedComponents(paper)
    return (labels > 0)[1:-1, 1:-1] & (labels != labels[0, 0])[1:-1, 1:-1]


def _laid_over(
    ink: Any, shapes: Mapping[str, tuple[Any, Any]], corner: tuple[int, int]
) -> list[Accidental]:
    """The signs in some ink that has its upper left corner at a place, the likeliest first.

    Of each kind there is the shape and what its strokes close in.
    """
    import cv2
    import numpy

    def share(part: Any) -> Any:
        """How much of a part of a sign is inked, wherever the sign is laid."""
        form = part.astype(numpy.float32)
        return cv2.matchTemplate(ink.astype(numpy.float32), form, cv2.TM_CCORR) / form.sum()

    likely = []
    for kind, (shape, hole) in shapes.items():
        inked, more = share(shape), share(~shape)
        fits = (inked >= INKED) & (more <= MORE) & (share(hole) <= HOLLOW)
        for row, column in numpy.argwhere(fits).tolist():
            likely.append((float(more[row, column] - inked[row, column]), row, column, kind))
    found: list[Accidental] = []
    for _against, row, column, kind in sorted(likely):
        shape, _hole = shapes[kind]
        height, width = shape.shape
        x, y = corner[0] + column, corner[1] + row
        box = (x, y, x + width, y + height)
        sign = Accidental(box, kind, y + height_in(kind) * height, shape, is_laid=True)
        if not _is_under(sign, found):
            found.append(sign)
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
    """The left stroke of a natural stands higher than its right one, that of a sharp never does."""
    (left, high, end), (right, start, low) = uprights
    is_higher = start - high >= 0.1 and low - end >= 0.1
    if left <= 0.35 and right >= 0.65 and is_higher:
        return "N"
    if left <= 0.2 and 0.35 <= right <= 0.65 and _is_bowl(shape[:, 3 * shape.shape[1] // 4 :]):
        return "bb"
    if 0.12 <= left <= 0.48 and 0.52 <= right <= 0.88 and right - left >= 0.25:
        return "N" if is_higher else "#"  # a natural with the end of a slur
    return None


_CROSSED = "#", "N", "b"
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
    columns: Sequence[Sequence[Head]],
    signs: Sequence[Accidental],
    clear: Any,
    space: float,
    letters: Sequence[Head] = (),
    of_music: Told = _anything,
) -> dict[Head, str | None]:
    """What is printed before each head: a sign's kind, PLAIN for nothing, None for what is unclear.

    Args:
        columns: The heads of the page, those over each other in one sequence, from the left.
        signs: What is as large as an accidental on it.
        clear: The page's ink without its lines.
        space: The staff space.
        letters: What looks like a head and is none, as a letter of a dynamic: it is no sign either.
        of_music: Whether a box is by the music, and in none of the page's words.
    """
    bare, rim = clear.copy(), round(RIM * space)
    for left, top, end, bottom in itertools.chain(*columns, letters):
        bare[max(top - rim, 0) : bottom + rim, left:end] = 0
    seen = (sign for sign in signs if sign.kind or _is_on(sign, bare))
    ends = sorted(seen, key=lambda sign: sign.box[2])
    right, punches = [sign.box[2] for sign in ends], _punches_on(signs, of_music)
    out: dict[Head, str | None] = {}
    chord: list[Head] = []
    for heads in columns:
        chord = [*heads, *(chord if _touch(chord, heads, space) else ())]
        first = min(head[0] for head in chord) - ROW * space
        last = max(head[0] for head in heads) + OVER * space
        near = ends[bisect_left(right, first) : bisect_right(right, last)]
        for head in heads:
            sign = _before(head, chord, near, (clear, bare), space)
            if not sign and punches.kinds:
                sign = punches.before(_paper_before(head, clear, space), sign, space)
            out[head] = sign
    return out


def is_a_sign(
    box: Head, before: Mapping[Head, str | None], signs: Sequence[Accidental], space: float
) -> bool:
    """Whether ink that may be something else is the sign of a head, being right before it.

    It may be the bracket around one too: nothing else stands between a sign and its head.

    Args:
        box: The box around it.
        before: What is printed before each head (:func:`signs_at`).
        signs: The page's signs.
        space: The staff space.
    """
    heads = [
        head
        for head in before
        if -OVER * space <= head[0] - box[2] <= NEAR * space and box[1] < _height(head) < box[3]
    ]
    return any(
        before[head]
        or any(
            abs(box[0] - sign.box[2]) <= OVER * space
            and abs(sign.y - _height(head)) <= LEVEL * space
            for sign in signs
            if sign.kind
        )
        for head in heads
    )


def _paper_before(head: Head, clear: Any, space: float) -> Any:
    """The page to the left of a head, with that head at mid height."""
    import numpy

    left, right = round(head[0] - ROW * space), round(head[0] + OVER * space)
    reach = round((TALL[1] + 1) * space)
    top = round(_height(head)) - reach
    paper = clear[max(top, 0) : top + 2 * reach, max(left, 0) : right] > 0
    return numpy.pad(paper, ((max(-top, 0), 0), (max(-left, 0), 0)))


def _touch(chord: Sequence[Head], heads: Sequence[Head], space: float) -> bool:
    """Whether heads stand right beside those before them, as those that two voices set aside do."""
    return any(head[0] - each[2] <= TOUCH * space for each in chord for head in heads)


def _is_on(sign: Accidental, clear: Any) -> bool:
    """Whether most of a sign is still on a page."""
    x, y, right, bottom = sign.box
    return bool(clear[y:bottom, x:right][sign.shape].mean() > 0.5 * 255)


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
    head: Head,
    chord: Sequence[Head],
    signs: Sequence[Accidental],
    ink: tuple[Any, Any],
    space: float,
) -> str | None:
    """What is printed before a head, past the other heads of its chord and their signs.

    The ``ink`` is that of the page without its lines, and then without its heads too.
    """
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
        if _is_inked(*ink, edge, y, [sign.box for sign in signs if sign.kind], space):
            return None
        past = [each[0] for each in beside if each[0] < edge <= each[2] + NEAR * space]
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


def _is_inked(
    clear: Any, bare: Any, edge: float, y: float, known: Sequence[Head], space: float
) -> bool:
    """Whether anything not known that may be a sign stands where one before a head would.

    A stem or a bar line is too tall for one, and the end of a slur too thin. The flag of the note
    before ends over the middle of this one's head, or begins under it, where a sign's strokes
    pass it. That a stem goes on under a head is seen only with the heads there; without them the
    page is ``bare``.
    """
    left, right = max(round(edge - NEAR * space), 0), round(edge - OVER * space / 2)
    top, bottom = max(round(y - LEVEL * space), 0), round(y + LEVEL * space)
    window = bare[top:bottom, left:right].copy()
    rim = round(RIM * space)
    for box in known:
        window[
            max(box[1] - rim - top, 0) : max(box[3] + rim - top, 0),
            max(box[0] - left, 0) : max(box[2] - left, 0),
        ] = 0
    return any(
        STROKE * space <= after - first + 1 <= TALL[1] * space and first <= y <= after
        for column in window.any(axis=0).nonzero()[0]
        for first, after in [_through(clear[:, left + column], top, window[:, column])]
    )


def _through(column: Any, top: int, own: Any) -> tuple[int, int]:
    """From where to where the ink goes on up and down a column from some of its own."""
    first = last = top + int(own.argmax())
    while first > 0 and column[first - 1]:
        first -= 1
    while last + 1 < len(column) and column[last + 1]:
        last += 1
    return first, last
