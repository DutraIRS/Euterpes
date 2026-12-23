"""The slurs of a page, found in its own picture.

homr says of each note whether a slur begins or ends there, and says nothing of many: the longer
the slur, the likelier it is passed over. A slur is easy to follow on the page: a thin line, bent
to one side all its way, that begins at one chord and ends at another.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from math import hypot
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_brackets import bracket_of
from euterpes.omr_fingers import Polyline, along_line
from euterpes.omr_lines import Lines, lines_of
from euterpes.omr_picture import ink_of
from euterpes.omr_staccato import end_of_stem
from euterpes.omr_ties import is_tied, pitch_of
from euterpes.omr_words import Line, Staff, notations_of

# Lengths are in staff spaces: the distance between two lines of a staff.
THICK = 0.65
"""How high the ink of a curve is at most in a column, also where it is steep."""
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
PAST = 1.0
"""How far one the end of a line cuts goes past the last note of the line at least."""
CLOSE = 0.9
"""How far over the middles of its heads, or under them, they are at most."""
AWAY = 1.4
"""How far a curve is from the heads that is no tie, whatever else joins them."""
MIDDLE = 0.07
"""How far inside the middles of its heads the ends of a slur are at most: a tie's are farther."""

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
    """

    notes: tuple[ElementTree.Element, ...]
    staff: tuple[int, int]
    line: int
    points: tuple[Place, ...]
    small: bool = False


@dataclass(frozen=True, eq=False)
class Slur:
    """A curve with the chords it goes from and to; None for an end on another line."""

    curve: Curve
    first: Post | None
    last: Post | None


@dataclass(frozen=True, eq=False)
class Curve:
    """A thin bent line of a page: its places from left to right, and which way it is bent."""

    xs: Any
    ys: Any
    up: bool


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
    """Where straight lines are with nothing on them: a curve that crosses one stays whole."""
    import numpy

    bare = numpy.zeros_like(ink)
    for line in lines:
        x, above, below = along_line(ink, line, 1, space)
        if not len(x):
            continue
        high = below - above + 1
        alone = high <= min(numpy.median(high) + 1, THIN * space)
        for shift in range(int(high[alone].max(initial=0))):
            inside = alone & (above + shift <= below)
            bare[above[inside] + shift, x[inside]] = True
    return bare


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
    likely = []
    for at, (xs, ys, _high) in enumerate(pieces):
        near = range(
            int(numpy.searchsorted(starts, xs[-1], "right")),
            int(numpy.searchsorted(starts, xs[-1] + GAP * space, "right")),
        )
        for other in (order[index] for index in near):
            gap = pieces[other][0][0] - xs[-1]
            rise = pieces[other][1][0] - ys[-1]
            if max(abs(rise - way * gap) for way in (ends[at][1], ends[other][0])) > (
                0.2 * space + 0.35 * gap
            ):
                continue
            off = _off(pieces[at], pieces[other], ink, space)
            if off is not None:
                likely.append((gap / space + off / SMOOTH, at, other))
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


def slurs_of(curves: Sequence[Curve], posts: Sequence[Post], space: float) -> list[Slur]:
    """The curves that go from a chord to another, or on to another line, each with its chords."""
    found = []
    for curve in curves:
        first = _end_at(posts, curve, 0, space)
        last = _end_at(posts, curve, -1, space)
        if first is not None and last is not None and first is not last:
            found.append(Slur(curve, first, last))
        else:
            cut = _cut(posts, curve, first or last, space)
            if cut is not None:
                found.append(cut)
    return found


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


def ties_among(slurs: Sequence[Slur], posts: Sequence[Post], space: float) -> list[Two]:
    """The notes the curves that are ties join, two and two; None for a note on another page."""
    tied = ((slur, _tied_by(slur, space)) for slur in slurs)
    return [_both(two, slur, posts, space) for slur, two in tied if two is not None]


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
    """Whether the ends of a curve are over the middles of its heads, or under them, and near."""
    near = _nearest_heads(slur)
    inside = sum(across for _note, _gap, across in near) / len(near)
    off = max(gap for _note, gap, _across in near)
    return off <= AWAY * space and inside <= MIDDLE * space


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
        same = [each for each in same if _off_the_heads(each) <= AWAY * space]
        ties = [each for each in same if _tied_by(each, space)]
        same.sort(key=_off_the_heads)
        past = _goes_past_a_fellow(slur, posts, space)  # so do not ties to the next line
        for each in same[: max(0 if past else _ties(slur.first, slur.last), len(ties))]:
            left.remove(each)
    return left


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
