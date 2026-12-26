"""The slurs of a page, found in its own picture.

homr says of each note whether a slur begins or ends there, and says nothing of many: the longer
the slur, the likelier it is passed over. A slur is easy to follow on the page: a thin line, bent
to one side all its way, that begins at one chord and ends at another.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise
from math import hypot
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_brackets import bracket_of
from euterpes.omr_fingers import Polyline, along_line
from euterpes.omr_lines import Lines, lines_of
from euterpes.omr_picture import ink_of
from euterpes.omr_staccato import end_of_stem
from euterpes.omr_ties import Time, is_tied, pitch_of, tie_together, times_of
from euterpes.omr_words import Line, Staff, in_words, notations_of

# Lengths are in staff spaces: the distance between two lines of a staff.
THICK = 0.65
"""How high the ink of a curve is at most in a column, also where it is steep."""
MOST = 90
"""Over how many in a hundred of their columns staff lines are no thicker than a line's steps."""
NEAR = 0.15
"""How far a staff line is at most from where all five of its staff have it."""
STRETCH = 8.0
"""Over how much of a staff line its height is measured at a time."""
SHORT = 0.25
"""How long a piece of a line is at least that is looked at."""
GAP = 3.0
"""Over how much a curve is followed where a stem, a staff line or a beam covers it."""
TAIL = 3.0
"""How much of a piece says how it goes on."""
SMOOTH = 0.07
"""How far off a smooth line two pieces are as unlikely to be one curve as a space apart."""
COVERED = 0.85
"""How much of the way between two pieces of one curve there is ink at least."""
WIDE = 1.2
"""How wide a slur is at least."""
BENT = 0.15
"""How far a slur's middle is bent away from its ends at least."""
ROUND = 0.36
"""The same at most, for its width."""
THIN = 0.4
"""How thick its line is at most over half its way."""
SHOWN = 0.6
"""How much of its way it is seen at least, clear of what covers it."""
UNLIKE = 0.16
"""How far it is off a plain arch at most, for how far it is bent."""
LEVEL = 0.018
"""How far it is bent at least, for its width: a staff line sags."""
ENOUGH = 1.0
"""How far no staff line sags, be it as wide as the page."""
TURN = 0.4
"""How long the stretches of a line are that are compared to find its corners."""
SUDDEN = 3.0
"""How much more a line turns at a corner than it does elsewhere: a bow turns all along."""


INSIDE, OUTSIDE = 1.6, 1.1
"""How far across a slur's end is from its note at most, inside the slur and outside of it."""
FAR = 7.0
"""How far it is from its note's head, or the end of its stem, at most."""
BEHIND = 0.7
"""How far past the middle of its note's head it stands at most, on the side it is bent from."""
UP_TO = 0.8
"""How far one the end of a line cuts ends before the end of its staff at most."""
PAST = 1.0
"""How far one the end of a line cuts goes past the last note of the line at least."""
CLOSE = 0.9
"""How far over the middles of its heads, or under them, they are at most."""
AWAY = 1.4
"""How far a curve is from the heads that is no tie, whatever else joins them."""
HELD = (-0.3, 2.2)
"""How far inside the middle of its note's head a tie begins, or ends."""
OVER = (-0.9, 2.4)
"""How far over the middle of its note's head it does: a stem or a sign may be in its way."""
IN_HEAD = (0.5, 0.45)
"""How far from the middle of a head its ink goes, along the line and over it: no tie ends there."""
LEVEL_ENDS, LEVEL_TIED = 0.5, 1.0
"""How much higher one end of a tie is than the other at most, and where the notes are tied already:
the end of a tie that touches a head is seen at the head's edge."""
LEVEL_WITH = 0.3
"""How much farther from a tie than the nearest head another may be, for one is as near."""
MIDDLE = 0.07
"""How far inside the middles of its heads the ends of a slur are at most: a tie's are farther."""
BENT_MORE, BENT_MOST = 0.13, 0.8
"""How far a slur is bent at least for its width, and how far a tie is at most, however wide."""

Place = tuple[float, float]


Two = tuple[ElementTree.Element | None, ElementTree.Element | None]


@dataclass(frozen=True, eq=False)
class Post:
    """A chord as a slur's end finds it.

    Attributes:
        notes: Its notes.
        staff: Its part, from 0, and its staff in it, from 1.
        line: Which line of music it is on, from 0 on each page.
        points: The middles of its heads, and the end of its stem.
        small: Whether it is a grace note.
        times: When it begins and when it ends, where that is known.
    """

    notes: tuple[ElementTree.Element, ...]
    staff: tuple[int, int]
    line: int
    points: tuple[Place, ...]
    small: bool = False
    times: tuple[Time, Time] | None = None


@dataclass(frozen=True, eq=False)
class Slur:
    """A curve with the chords it goes from and to; None for an end on another line."""

    curve: Curve
    first: Post | None
    last: Post | None
    held: Two | None = None
    """The two notes it holds, where it is the tie of notes among those of other voices."""


@dataclass(frozen=True, eq=False)
class Curve:
    """A thin bent line of a page: its places from left to right, and which way it is bent."""

    xs: Any
    ys: Any
    up: bool


def is_of_words(curve: Curve, words: Sequence[Line]) -> bool:
    """Whether a curve is part of the words of a page: both its ends are in them.

    One letter or figure alone may be a head taken for one, with the end of a tie over it. The
    bar of an *A* is in the middle of its height.
    """
    middle = float(curve.ys[len(curve.ys) // 2])
    around = [
        word
        for word in words
        if sum(map(str.isalpha, word.text)) > 1
        or abs(2 * middle - word.top - word.bottom) <= (word.bottom - word.top) / 2
    ]
    return all(in_words((curve.xs[end], curve.ys[end]), around) for end in (0, -1))


def find_curves(
    grey: Any, staves: Sequence[Staff], space: float, figures: Sequence[Line] = ()
) -> list[Curve]:
    """The curves of a page that may be slurs, ties among them.

    Args:
        grey: The page's picture, in grey.
        staves: The boxes of its staves, in the same pixels.
        space: The staff space.
        figures: The figures of its tuplets, whose brackets are taken away.
    """
    ink = ink_of(grey) > 0
    lines = [
        _settled(ink, line, space)
        for staff in lines_of(ink, staves, space)
        for line in _five(staff)
    ]
    for bracket in (bracket_of(ink, figure, space) for figure in figures):
        if bracket is not None:
            left, right = bracket.heights
            lines.append([(bracket.left, left), (bracket.right, right)])
    clear = ink & ~_bare(ink, lines, space)
    pieces = [each for each in _pieces(clear, THICK * space) if len(each[0]) >= SHORT * space]
    return [
        Curve(part[0], part[1], _is_up(part))
        for line in _joined(pieces, ink, space)
        for part in _arches(line, space)
    ]


def _arches(line: _Piece, space: float) -> list[_Piece]:
    """The arches of a line: itself, or what is on each side of its sharpest corner.

    Two slurs may meet where the one ends and the other begins, and one may touch a figure or a
    head there.
    """
    if _is_curve(line, space):
        return [line]
    at = _corner(line, space)
    if at is None:
        return []
    xs, ys, high = line
    parts = (xs[:at], ys[:at], high[:at]), (xs[at:], ys[at:], high[at:])
    return [arch for part in parts for arch in _arches(part, space)]


def _corner(line: _Piece, space: float) -> int | None:
    """Where a line turns the most from one stretch to the next; None where it has no corner."""
    import numpy

    xs, ys, _high = line
    step = max(round(TURN * space), 2)
    if len(xs) < WIDE * space + 2 * step:
        return None
    slopes = numpy.arctan2(ys[step:] - ys[:-step], xs[step:] - xs[:-step])
    turns = abs(slopes[step:] - slopes[:-step])
    if turns.max() <= SUDDEN * numpy.median(turns):
        return None
    return int(turns.argmax()) + step


def _is_up(line: _Piece) -> bool:
    """Whether a line's middle is higher than its ends."""
    return bool(_bend(line).sum() < 0)


def _bend(line: _Piece) -> Any:
    """How far under the straight way between its ends a line is, at each of its places."""
    import numpy

    xs, ys, _high = line
    return ys - numpy.interp(xs, [xs[0], xs[-1]], [ys[0], ys[-1]])


def _is_curve(line: _Piece, space: float) -> bool:
    """Whether a line is one that a slur or a tie may be: thin, smooth, and bent to one side.

    Two beams with a staff line between them are thicker, a ledger line goes on behind its note's
    head, the bow of a fermata is half a circle, and the lines of two hairpins meet at an angle.
    """
    import numpy

    xs, ys, high = line
    wide = xs[-1] - xs[0]
    if wide < WIDE * space or len(xs) < SHOWN * wide:
        return False
    steep = numpy.gradient(ys, xs)
    if numpy.median(high / numpy.hypot(1, steep)) > THIN * space:
        return False
    off = _bend(line)
    at = int(abs(off).argmax())
    far = off[at]
    least = max(BENT * space, min(LEVEL * wide, ENOUGH * space))
    if not least <= abs(far) <= ROUND * wide:
        return False
    along = (xs - xs[0]) / wide
    arch = numpy.polyval(numpy.polyfit(along, ys, 2), along)
    angle = numpy.interp(xs, [xs[0], xs[at], xs[-1]], [ys[0], ys[at], ys[-1]])
    unlike, as_angle = (float(((each - ys) ** 2).mean()) for each in (arch, angle))
    return bool(unlike <= (UNLIKE * far) ** 2 and unlike < as_angle)


def _bare(ink: Any, lines: Sequence[Polyline], space: float) -> Any:
    """Where straight lines are with nothing on them: a curve that crosses one stays whole.

    A line that leans is drawn in steps in a coarse scan, and is thicker at each: on the whole
    page, not on one line, where a curve may run along it.
    """
    import numpy

    bare = numpy.zeros_like(ink)
    runs = [(x, above, below) for x, above, below in _runs_of(ink, lines, space) if len(x)]
    usual = [float(numpy.median(below - above + 1)) for _x, above, below in runs]
    more = [below - above + 1 - line for (_x, above, below), line in zip(runs, usual, strict=True)]
    steps = max(float(numpy.percentile(numpy.concatenate(more), MOST)), 1.0) if more else 1.0
    for (x, above, below), line in zip(runs, usual, strict=True):
        alone = below - above + 1 <= min(line + steps, THIN * space)
        for shift in range(int((below - above + 1)[alone].max(initial=0))):
            inside = alone & (above + shift <= below)
            bare[above[inside] + shift, x[inside]] = True
    return bare


def _runs_of(ink: Any, lines: Sequence[Polyline], space: float) -> Iterable[tuple[Any, Any, Any]]:
    """The ink of each line where it is no thicker than a line: its columns, first and last rows."""
    for line in lines:
        x, above, below = along_line(ink, line, 1, space)
        thin = below - above + 1 <= THIN * space
        yield x[thin], above[thin], below[thin]


def _five(staff: Lines) -> list[Polyline]:
    """The five lines of a staff, from its left end to its right one."""
    xs = [staff.staff.left, *staff.middles, staff.staff.right]
    tops = [staff.tops[0], *staff.tops, staff.tops[-1]]
    return [
        [(x, top + down * staff.space) for x, top in zip(xs, tops, strict=True)]
        for down in range(5)
    ]


def _settled(ink: Any, line: Polyline, space: float) -> Polyline:
    """A staff line where most of its ink is, a stretch at a time."""
    import numpy

    x, above, below = along_line(ink, line, max(round(NEAR * space), 1), space)
    middle = (above + below) / 2
    thin = below - above < THIN * space
    if not len(x):
        return line
    ends = numpy.arange(x[0], x[-1] + STRETCH * space, STRETCH * space)
    parts = [thin & (x >= left) & (x < left + STRETCH * space) for left in ends]
    places = [(float(x[p].mean()), float(numpy.median(middle[p]))) for p in parts if p.any()]
    if len(places) < 2:
        return line
    return [*_followed(ink, places[::-1], space)[::-1], *places, *_followed(ink, places, space)]


def _followed(ink: Any, places: Polyline, space: float) -> Polyline:
    """How a staff line goes on after the last of its places, as far as its ink does.

    homr traces some staves for a part of their way only.
    """
    import numpy

    (x0, y0), (x1, y1) = places[-2:]
    slope, way = (y1 - y0) / (x1 - x0), 1 if x1 > x0 else -1
    found: Polyline = []
    while True:
        xs = numpy.rint(x1 + way * numpy.arange(1, STRETCH * space)).astype(int)
        xs = xs[(xs >= 0) & (xs < ink.shape[1])]
        rows = numpy.rint(y1 + slope * (xs - x1)).astype(int).clip(1, len(ink) - 2)
        seen = ink[rows - 1, xs] | ink[rows, xs] | ink[rows + 1, xs]
        on = int(seen.sum()) if seen.all() else int(seen.argmin())
        if on:
            x1, y1 = float(xs[on - 1]), float(y1 + slope * (xs[on - 1] - x1))
            found.append((x1, y1))
        if on < STRETCH * space - 2:
            return found


_Piece = tuple[Any, Any, Any]
"""A piece of a line: its columns, and in each where the middle of its ink is, and how thick."""


def _pieces(ink: Any, thick: float) -> list[_Piece]:
    """The thin lines of a page from left to right, each up to where another meets it."""
    import numpy

    tall = ink.T
    edges = numpy.diff(numpy.pad(tall, ((0, 0), (1, 1))).astype("int8"), axis=1)
    x, first = numpy.nonzero(edges == 1)
    last = numpy.nonzero(edges == -1)[1] - 1
    kept = last - first < thick
    after = _next_runs(x, first, last)
    before = numpy.full(len(x), -1)
    before[after[after >= 0]] = numpy.flatnonzero(after >= 0)
    joined = (after >= 0) & kept
    joined[joined] = kept[after[joined]]
    begins = kept & ((before < 0) | ~joined[before])
    pieces = []
    for run in numpy.flatnonzero(begins).tolist():
        runs = [run]
        while joined[runs[-1]]:
            runs.append(int(after[runs[-1]]))
        pieces.append((x[runs], (first[runs] + last[runs]) / 2, last[runs] - first[runs] + 1))
    return pieces


def _next_runs(x: Any, first: Any, last: Any) -> Any:
    """For each run of ink of a column, the one run of the next that touches it alone, or -1."""
    import numpy

    high = int(last.max(initial=0)) + 4
    begins, ends = x * high + first, x * high + last  # the runs in one order, column by column
    low = numpy.searchsorted(ends, begins + high - 1)
    top = numpy.searchsorted(begins, ends + high + 1, "right")
    touched = numpy.zeros(len(x) + 1, int)
    numpy.add.at(touched, low[top > low], 1)
    numpy.add.at(touched, top[top > low], -1)
    alone = (top - low == 1) & (touched.cumsum()[low] == 1)
    return numpy.where(alone, low, -1)


def _joined(pieces: Sequence[_Piece], ink: Any, space: float) -> list[_Piece]:
    """The lines whose pieces go on one from the other, put together."""
    import numpy

    order = sorted(range(len(pieces)), key=lambda at: pieces[at][0][0])
    starts = numpy.array([pieces[at][0][0] for at in order])
    ends = [_slopes(piece, space) for piece in pieces]
    heights = numpy.array([pieces[at][1][0] for at in order])  # where each begins, in that order
    slopes = numpy.array([ends[at][0] for at in order])  # and how steeply
    likely = []
    for at, (xs, ys, _high) in enumerate(pieces):
        first = int(numpy.searchsorted(starts, xs[-1], "right"))
        last = int(numpy.searchsorted(starts, xs[-1] + GAP * space, "right"))
        gaps = starts[first:last] - xs[-1]  # to all that begin near its end, at once
        rises = heights[first:last] - ys[-1]
        own, others = abs(rises - ends[at][1] * gaps), abs(rises - slopes[first:last] * gaps)
        apart = numpy.where(others > own, others, own) > 0.25 * space + 0.35 * gaps
        for index in numpy.flatnonzero(~apart).tolist():
            other = order[first + index]
            off = _off(pieces[at], pieces[other], ink, space)
            if off is not None:
                likely.append((gaps[index] / space + off / SMOOTH, at, other))
    after: dict[int, int] = {}
    before: dict[int, int] = {}
    for _cost, at, other in sorted(likely):
        if at not in after and other not in before:
            after[at], before[other] = other, at
    made = []
    for at in range(len(pieces)):
        if at in before:
            continue
        line = [at]
        while line[-1] in after:
            line.append(after[line[-1]])
        xs, ys, high = (numpy.concatenate([pieces[k][part] for k in line]) for part in range(3))
        made.append((xs, ys, high))
    return made


def _slopes(piece: _Piece, space: float) -> tuple[float, float]:
    """How steeply a piece goes down at its left end and at its right one."""
    xs, ys, _high = piece
    near = min(max(round(0.8 * space), 2), len(xs)) - 1
    if near < 1:
        return 0.0, 0.0
    return float((ys[near] - ys[0]) / near), float((ys[-1] - ys[-1 - near]) / near)


def _off(left: _Piece, right: _Piece, ink: Any, space: float) -> float | None:
    """How far two pieces are off one smooth line, in staff spaces; None when they are not one."""
    import numpy

    end, begin = left[0][-1], right[0][0]
    one, two = left[0] > end - TAIL * space, right[0] < begin + TAIL * space
    xs = numpy.concatenate((left[0][one], right[0][two])) - end
    ys = numpy.concatenate((left[1][one], right[1][two]))
    shape = numpy.polyfit(xs / space, ys, 3 if xs[-1] - xs[0] > 2 * space else 2)
    off = float(numpy.sqrt(((numpy.polyval(shape, xs / space) - ys) ** 2).mean())) / space
    way = numpy.arange(end + 1, begin)
    rows = numpy.rint(numpy.polyval(shape, (way - end) / space)).astype(int)
    if len(way) and ((rows < 1) | (rows >= len(ink) - 1)).any():
        return None
    seen = ink[rows - 1, way] | ink[rows, way] | ink[rows + 1, way]
    return off if not len(way) or seen.mean() >= COVERED else None


def posts_of(
    score: ElementTree.Element,
    seen: Sequence[tuple[ElementTree.Element, Place]],
    ink: Any,
    space: float,
) -> list[Post]:
    """The chords of a page as the ends of its slurs find them, in the order they are written.

    Args:
        score: The page's score.
        seen: Its notes and rests, each with where on the page it is.
        ink: Which of the page's pixels are ink.
        space: The staff space.
    """
    where = dict(seen)
    times = times_of(score)
    posts = []
    for number, part in enumerate(score.iter("part")):
        line, before = -1, float("inf")
        for measure in part.iter("measure"):
            chords: list[list[ElementTree.Element]] = []
            for note in measure.iter("note"):
                if note not in where or note.find("rest") is not None:
                    continue
                if note.find("chord") is not None and chords:
                    chords[-1].append(note)
                else:
                    chords.append([note])
            if not chords:
                continue
            begin = min(where[chord[0]][0] for chord in chords)
            line, before = line + (begin < before + space), begin
            for chord in chords:
                heads = [where[note] for note in chord]
                posts.append(
                    Post(
                        tuple(chord),
                        (number, int(chord[0].findtext("staff", "1"))),
                        line,
                        (*heads, *_stem(heads, ink, space)),
                        chord[0].find("grace") is not None,
                        times.get(chord[0]),
                    )
                )
    return posts


def _stem(heads: Sequence[Place], ink: Any, space: float) -> list[Place]:
    """Where the stem of a chord ends, over its heads or under them; nothing without one."""
    x = sum(across for across, _down in heads) / len(heads)
    found = []
    for way, y in ((-1, min(y for _x, y in heads)), (1, max(y for _x, y in heads))):
        end = end_of_stem(x, y, way, ink, space)
        if end is not None:
            found.append((x - way * 0.5 * space, float(end)))
    return found


def slurs_of(
    curves: Sequence[Curve], posts: Sequence[Post], space: float, staves: Sequence[Staff] = ()
) -> list[Slur]:
    """The curves that go from a chord to another, or on to another line, each with its chords.

    Args:
        curves: The curves.
        posts: The chords.
        space: The staff space.
        staves: The boxes of the page's staves: a curve up to the end of one is cut there.
    """
    found = []
    for curve in curves:
        first = _end_at(posts, curve, 0, space)
        last = _end_at(posts, curve, -1, space)
        if first is not None and _is_at_the_end(curve, first, staves, space):
            found.append(Slur(curve, first, None))
            continue
        held = _held(posts, curve, curve, space)
        if held is not None:
            found.append(Slur(curve, held[0], held[1], held[2]))
        elif first is not None and last is not None and first is not last:
            found.append(Slur(curve, first, last))
        else:
            cut = _cut(posts, curve, first or last, space)
            if cut is not None:
                found.append(cut)
    return _held_over_the_lines(found, posts, space)


def _held_over_the_lines(slurs: list[Slur], posts: Sequence[Post], space: float) -> list[Slur]:
    """The slurs, with the two pieces of each tie the end of a line cuts told from a slur's."""
    halves = [
        (at, other, held)
        for at, one in enumerate(slurs)
        for other, rest in enumerate(slurs)
        if one.last is None
        and rest.first is None
        and one.curve.up == rest.curve.up
        and (held := _held(posts, one.curve, rest.curve, space)) is not None
    ]
    for at, other, (first, last, two) in halves:
        slurs[at] = Slur(slurs[at].curve, first, None, two)
        slurs[other] = Slur(slurs[other].curve, None, last, two)
    return slurs


def _end_at(posts: Sequence[Post], curve: Curve, end: int, space: float) -> Post | None:
    """The chord a curve's left end (0) or its right one (-1) stands at: the nearest.

    A slur bends away from its notes: none stands on the other side of its ends.
    """
    x, y = float(curve.xs[end]), float(curve.ys[end])
    side, way = (1 if end == 0 else -1), (1 if curve.up else -1)
    best: tuple[float, Post] | None = None
    for post in posts:
        inside = [side * (x - across) for across, _ in post.points]
        if max(inside) < -OUTSIDE * space or min(inside) > INSIDE * space:
            continue
        gaps = [
            hypot(across - x, down - y)
            for across, down in post.points
            if way * (down - y) > -BEHIND * space
        ]
        if gaps and min(gaps) <= FAR * space and (best is None or min(gaps) < best[0]):
            best = (min(gaps), post)
    return None if best is None else best[1]


def _is_at_the_end(curve: Curve, first: Post, staves: Sequence[Staff], space: float) -> bool:
    """Whether a curve goes up to the end of the staff it begins on: no note stands so near it."""
    if not staves:
        return False
    y = first.points[0][1]
    staff = min(staves, key=lambda each: max(each.top - y, y - each.bottom, 0.0))
    return bool(staff.right - UP_TO * space <= curve.xs[-1])


def _held(
    posts: Sequence[Post], curve: Curve, rest: Curve, space: float
) -> tuple[Post, Post, Two] | None:
    """The chords of a curve that is the tie of a note, and the two notes it holds.

    A tie is level, and joins two notes of one pitch of which one begins as the other ends, whatever
    notes of other voices are nearer. No other head is between it and theirs.

    Args:
        posts: The chords.
        curve: The curve, or its piece before the end of a line that cuts it.
        rest: The same curve, or its piece on the next line.
        space: The staff space.
    """
    whole = curve is rest
    fall = abs(float(curve.ys[-1] - curve.ys[0])) / space if whole else 0.0
    lefts, rights = _heads_at(posts, curve, 0, space), _heads_at(posts, rest, -1, space)
    found = [
        (left.far + right.far, at, other)
        for at, left in enumerate(lefts)
        for other, right in enumerate(rights)
        if _follow(left.post, right.post)
        and pitch_of(left.note) == pitch_of(right.note)
        and fall <= (LEVEL_TIED if _are_tied(left.note, right.note) else LEVEL_ENDS)
        and not _is_a_slurs(curve if whole else None, (left.inside, right.inside), space)
    ]
    if not found:
        return None
    _far, at, other = min(found)
    left, right = lefts[at], rights[other]
    return left.post, right.post, (left.note, right.note)


def _are_tied(first: ElementTree.Element, last: ElementTree.Element) -> bool:
    """Whether a tie is written from a note and one to another."""
    return is_tied(first, "start") and is_tied(last, "stop")


def _follow(first: Post, last: Post) -> bool:
    """Whether a chord begins on the staff of another as that one ends."""
    if first.times is None or last.times is None or first.staff != last.staff:
        return False
    return first.times[1] == last.times[0]


@dataclass(frozen=True)
class _Head:
    """A note whose head a curve's end is over, or under, or beside.

    Attributes:
        far: How far its middle is from the end.
        inside: How far the end is from its middle towards the curve's other end.
        post: Its chord.
        note: The note.
    """

    far: float
    inside: float
    post: Post
    note: ElementTree.Element


def _heads_at(posts: Sequence[Post], curve: Curve, end: int, space: float) -> list[_Head]:
    """The notes a curve's end may hold: none has another's head between it and the end."""
    x, y = float(curve.xs[end]), float(curve.ys[end])
    side, way = (1 if end == 0 else -1), (1 if curve.up else -1)
    found = []
    for post in posts:
        for note, (across, down) in zip(post.notes, post.points, strict=False):
            inside, over = side * (x - across) / space, way * (down - y) / space
            in_head = abs(inside) < IN_HEAD[0] and abs(over) < IN_HEAD[1]
            if HELD[0] <= inside <= HELD[1] and OVER[0] <= over <= OVER[1] and not in_head:
                found.append((over, _Head(hypot(across - x, down - y), inside, post, note)))
    nearest = min((over for over, _head in found if over > 0), default=0.0)
    return [head for over, head in found if over <= nearest + LEVEL_WITH]


def _is_a_slurs(curve: Curve | None, inside: Sequence[float], space: float) -> bool:
    """Whether a curve over two heads of one pitch is a slur and no tie, by its shape.

    A slur ends over the middles of the heads and is bent the more the longer it is; a tie's ends
    are nearer to one another, and it stays flat.

    Args:
        curve: The curve; None for one that a line's end cuts, whose bend is not known.
        inside: How far its ends are inside the middles of the two heads.
        space: The staff space.
    """
    if curve is None:
        return max(inside) <= MIDDLE
    wide = float(curve.xs[-1] - curve.xs[0]) / space
    bend = float(abs(_bend((curve.xs, curve.ys, None))).max()) / space
    return min(inside) <= MIDDLE and bend >= min(BENT_MOST, BENT_MORE * wide)


def _cut(posts: Sequence[Post], curve: Curve, known: Post | None, space: float) -> Slur | None:
    """The slur a curve is a piece of that the end of a line cuts; None when it is none.

    ``known`` is the chord at one of its ends. The curve goes on from there past all the others of
    the line, or comes from before the first. A fermata's bow is rounder than any slur.
    """
    if known is None:
        return None
    beside = [post.points[0][0] for post in posts if post.line == known.line]
    if float(curve.xs[-1]) > max(beside) + PAST * space:
        return Slur(curve, known, None)
    if float(curve.xs[0]) < min(beside) - PAST * space:
        return Slur(curve, None, known)
    return None


def ties_among(
    slurs: Sequence[Slur], posts: Sequence[Post], space: float
) -> list[tuple[Two, bool]]:
    """The notes the curves that are ties join, two and two; None for a note on another page.

    With each two is whether their tie is under them.
    """
    tied = ((slur, _tied_by(slur, space)) for slur in slurs)
    return [
        (_both(two, slur, posts, space), not slur.curve.up) for slur, two in tied if two is not None
    ]


def _both(two: Two, slur: Slur, posts: Sequence[Post], space: float) -> Two:
    """The two notes a curve joins, also where one is on another line of the page."""
    first, last = two
    if first is None and slur.last is not None and last is not None:
        first = _over_the_line(last, slur.last, posts, -1, space)
    elif last is None and slur.first is not None and first is not None:
        last = _over_the_line(first, slur.first, posts, 1, space)
    return first, last


def _tied_by(slur: Slur, space: float) -> Two | None:
    """The two notes a curve is the tie of; None for a slur.

    A tie lies between its heads, right beside them; a slur is farther from its notes.
    """
    if slur.held is not None:
        return slur.held
    curve = slur.curve
    lefts, rights = _beside(slur.first, curve, 0, space), _beside(slur.last, curve, -1, space)
    both = [
        (left, right)
        for left in lefts
        for right in rights
        if left is None or right is None or pitch_of(left) == pitch_of(right)
    ]
    return both[0] if both else None


def _beside(
    post: Post | None, curve: Curve, end: int, space: float
) -> list[ElementTree.Element | None]:
    """The notes of a chord whose heads a curve's end is right beside, the nearest first."""
    if post is None:
        return [None]
    y = float(curve.ys[end])
    heads = enumerate(post.points[: len(post.notes)])
    near = [(abs(down - y), at) for at, (_x, down) in heads if abs(down - y) <= CLOSE * space]
    return [post.notes[at] for _gap, at in sorted(near)]


def _over_the_line(
    note: ElementTree.Element, post: Post, posts: Sequence[Post], way: int, space: float
) -> ElementTree.Element | None:
    """The note of the same pitch that begins the next line of music, or ends the one before."""
    for each in _at_the_edge(post.staff, post.line + way, posts, way, space):
        for other in each.notes:
            if pitch_of(other) == pitch_of(note):
                return other
    return None


def _at_the_edge(
    staff: tuple[int, int], line: int, posts: Sequence[Post], way: int, space: float
) -> list[Post]:
    """The chords that begin a staff on a line of music (1), or that end it (-1)."""
    there = [each for each in posts if (each.staff, each.line) == (staff, line)]
    edge = min((way * each.points[0][0] for each in there), default=0.0)
    return [each for each in there if way * each.points[0][0] <= edge + space]


def slurs_for_ties(slurs: Sequence[Slur], posts: Sequence[Post], space: float) -> list[Two]:
    """The notes that are tied for a slur between them, two and two; None as for the ties.

    Over two notes of one pitch a slur looks like a tie, but for its ends: they are over the
    middles of the heads, and a tie's a little nearer to one another. A tie under such a slur
    would leave no room between it and the heads.
    """
    found = []
    for slur in slurs:
        if not _is_over_the_middles(slur, space) or _goes_past_a_fellow(slur, posts, space):
            continue
        near = [note for note, _gap, _across in _nearest_heads(slur)]
        two = near[0] if slur.first else None, near[-1] if slur.last else None
        first, last = _both(two, slur, posts, space)
        if first is None or last is None or pitch_of(first) == pitch_of(last):
            found.append((first, last))
    return found


def _goes_past_a_fellow(slur: Slur, posts: Sequence[Post], space: float) -> bool:
    """Whether there is another note of the pitch between a slur's two, or its one and a line's end.

    A tie from the one, or to the other, is then not between them.
    """
    ends = [post for post in (slur.first, slur.last) if post is not None]
    pitches = {pitch_of(note) for note, _gap, _across in _nearest_heads(slur)}
    left = slur.first.points[0][0] if slur.first else float("-inf")
    right = slur.last.points[0][0] if slur.last else float("inf")
    return any(
        left + space < post.points[0][0] < right - space
        and (post.staff, post.line) == (ends[0].staff, ends[0].line)
        and any(pitch_of(note) in pitches for note in post.notes)
        for post in posts
    )


def _is_over_the_middles(slur: Slur, space: float) -> bool:
    """Whether a curve is a slur over its heads, or under them, and near."""
    near = _nearest_heads(slur)
    inside = [across / space for _note, _gap, across in near]
    off = max(gap for _note, gap, _across in near)
    return off <= AWAY * space and _is_a_slurs(slur.curve, inside, space)


def _nearest_heads(slur: Slur) -> list[tuple[ElementTree.Element, float, float]]:
    """The note whose head is the nearest in height to each end that is at a chord.

    With each is how far over or under its middle the end is, and how far inside.
    """
    found = []
    for post, end, side in ((slur.first, 0, 1), (slur.last, -1, -1)):
        if post is not None:
            x, y = float(slur.curve.xs[end]), float(slur.curve.ys[end])
            heads = post.points[: len(post.notes)]
            gap, at = min((abs(down - y), at) for at, (_x, down) in enumerate(heads))
            found.append((post.notes[at], gap, side * (x - heads[at][0])))
    return found


def without_ties(slurs: Sequence[Slur], posts: Sequence[Post], space: float) -> list[Slur]:
    """The slurs but for the curves that are the ties written between their chords.

    Of several curves from one chord to another the ties are those nearest to the heads.
    """
    left = list(slurs)
    seen: set[tuple[int, int]] = set()
    for slur in slurs:
        between = id(slur.first), id(slur.last)
        if between in seen:
            continue
        seen.add(between)
        same = [each for each in left if (id(each.first), id(each.last)) == between]
        same = [each for each in same if each.held or _off_the_heads(each) <= AWAY * space]
        ties = [each for each in same if _tied_by(each, space)]
        same.sort(key=_off_the_heads)
        past = _goes_past_a_fellow(slur, posts, space)  # so do not ties to the next line
        for each in same[: max(0 if past else _ties(slur.first, slur.last), len(ties))]:
            left.remove(each)
    return left


def slurs_read_as_ties(
    slurs: Sequence[Slur],
    ties: Sequence[tuple[ElementTree.Element, ElementTree.Element]],
    posts: Sequence[Post],
) -> list[tuple[ElementTree.Element, ElementTree.Element]]:
    """The ties, among some no curve was found for, that a slur from or to a note of theirs is.

    homr sees that a curve begins at a note, and takes it for the tie of the next one of its pitch.
    The curve must be seen to go elsewhere: cut by the line's end it may be half of a tie over it.
    """
    line = {note: post.line for post in posts for note in post.notes}

    def elsewhere(post: Post | None, two: tuple[ElementTree.Element, ElementTree.Element]) -> bool:
        if post is None:
            return line.get(two[0]) == line.get(two[1])
        return not any(note in post.notes for note in two)

    return [
        two
        for two in ties
        if any(
            (slur.first and two[0] in slur.first.notes and elsewhere(slur.last, two))
            or (slur.last and two[1] in slur.last.notes and elsewhere(slur.first, two))
            for slur in slurs
        )
    ]


def _off_the_heads(slur: Slur) -> float:
    """How far a curve's ends are over the heads of its chords, or under them, the nearest."""
    return max(gap for _note, gap, _across in _nearest_heads(slur))


def _ties(first: Post | None, last: Post | None) -> int:
    """How many ties are written from a chord to another; None stands for another line's."""
    starts = [pitch_of(note) for note in first.notes if is_tied(note, "start")] if first else []
    stops = [pitch_of(note) for note in last.notes if is_tied(note, "stop")] if last else []
    if first is None or last is None:
        return len(starts) + len(stops)
    return len([pitch for pitch in starts if pitch in stops])


WITHIN = 8
"""How many slurs are open at once at most; those that go on to the next page are numbered on."""


def write_slurs(score: ElementTree.Element, slurs: Sequence[Slur]) -> None:
    """Write the slurs of a page into its score, in the place of homr's."""
    for notations in score.iter("notations"):
        for old in notations.findall("slur"):
            notations.remove(old)
    until: dict[tuple[int, int], Place] = {}  # where the last slur of each part and number ends
    for slur in sorted(_over_the_lines(slurs), key=_begin):
        ends = [(post, kind) for post, kind in ((slur.first, "start"), (slur.last, "stop")) if post]
        part, staff = ends[0][0].staff
        number = WITHIN + staff
        if len(ends) == 2:
            numbers = range(1, WITHIN + 1)
            free = (n for n in numbers if until.get((part, n), (-1.0, 0.0)) <= _begin(slur))
            number = next(free, WITHIN)
            until[part, number] = _when(ends[1][0])
        for post, kind in ends:
            made = ElementTree.Element("slur", type=kind, number=str(number))
            if kind == "start":
                made.set("placement", "above" if slur.curve.up else "below")
            notations_of(post.notes[0]).append(made)


def _begin(slur: Slur) -> Place:
    """Where a slur begins, as its line of music and how far along it."""
    if slur.first is None:
        return -1.0, 0.0
    return _when(slur.first)


def _when(post: Post) -> Place:
    return float(post.line), post.points[0][0]


def _over_the_lines(slurs: Sequence[Slur]) -> list[Slur]:
    """The slurs with the two pieces of each that the end of a line cuts made one."""
    whole = [slur for slur in slurs if slur.first and slur.last]
    ended = [slur for slur in slurs if slur.first is None]
    for slur in slurs:
        if slur.first is None or slur.last is not None:
            continue
        staff, line = slur.first.staff, slur.first.line
        rest = [each for each in ended if each.last and each.last.staff == staff]
        rest = [each for each in rest if each.last and each.last.line == line + 1]
        if rest:
            ended.remove(rest[0])
            slur = replace(slur, last=rest[0].last)
        whole.append(slur)
    return whole + ended


def join_curves(pages: Sequence[ElementTree.Element]) -> None:
    """Make a tie of each curve the end of a page cuts that is one's on this page or the next.

    Of a piece alone it is not always told: far from its head it looks like a slur's. The other
    piece holds a note of the same pitch, and the two are one.
    """
    for before, after in pairwise(pages):
        for one, rest in zip(before.findall("part"), after.findall("part"), strict=False):
            slurs = _cut_slurs(one, "start"), _cut_slurs(rest, "stop")
            ties = _cut_ties(one, "start"), _cut_ties(rest, "stop")
            for here, kind in ((0, "start"), (1, "stop")):
                for slur, chord in slurs[here]:
                    held = [
                        note for note in chord if _of(note) in ties[1 - here].keys() - ties[here]
                    ]
                    if held and not _has_its_rest(slur, slurs[1 - here]):
                        notations_of(chord[0]).remove(slur)
                        tie_together(*((held[0], None) if kind == "start" else (None, held[0])))


_Cut = tuple[ElementTree.Element, list[ElementTree.Element]]


def _cut_slurs(part: ElementTree.Element, kind: str) -> list[_Cut]:
    """The slurs of a part that go on to the next page ("start"), or come from the one before.

    Each is with the notes of its chord.
    """
    chords: list[list[ElementTree.Element]] = []
    for note in part.iter("note"):
        if note.find("chord") is None or not chords:
            chords.append([])
        chords[-1].append(note)
    return [
        (slur, chord)
        for chord in chords
        for slur in chord[0].findall(f"notations/slur[@type='{kind}']")
        if int(slur.get("number", "1")) > WITHIN
    ]


def _has_its_rest(slur: ElementTree.Element, others: Sequence[_Cut]) -> bool:
    """Whether the other page has the other piece of a slur, by the number of its staff."""
    return any(other.get("number") == slur.get("number") for other, _chord in others)


def _cut_ties(
    part: ElementTree.Element, kind: str
) -> dict[tuple[object, object], ElementTree.Element]:
    """The notes of a part whose tie goes on to the next page, or comes from the one before."""
    notes = list(part.iter("note"))
    ends = "start", "stop"
    other = ends[1 - ends.index(kind)]
    left: dict[tuple[object, object], ElementTree.Element] = {}
    for note in notes if kind == "start" else reversed(notes):
        if is_tied(note, other):
            left.pop(_of(note), None)
        if is_tied(note, kind):
            left[_of(note)] = note
    return left


def _of(note: ElementTree.Element) -> tuple[object, object]:
    """A note's staff and its pitch."""
    return note.findtext("staff"), pitch_of(note)
