"""The shape and the place of a slur, as LilyPond sets one.

A slur may start at several heights over its first note and end at several over its last. Each
pair of heights gives a curve, bowed as far as its length asks and as the notes under it need, and
the best of them is drawn: one that starts and ends near its notes, slants about as they do, runs
over every one of them and lies as close to them all as it can.

The rules and their numbers come from slurs that LilyPond 2.26 drew and from what it says they
cost (``debug-slur-scoring``), in staff spaces. Here the slur is always over its notes: heights
grow towards it, from the middle of its staff.
"""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

Point = tuple[float, float]
Points = tuple[Point, Point, Point, Point]

RATIO = 0.25
"""How fast a slur bows as it grows."""
PHRASE_RATIO = 1 / 3
"""The same of a phrasing slur."""
TALLEST = 2.0
"""How far the longest slur bows when nothing stands in its way."""

_HEAD_GAP = 0.5
"""The room between a head, or the end of a stem, and a slur that starts there."""
_STEM_GAP = 0.3
"""The room between a slur and the stem it starts beside."""
_OVER_STEM = 0.28
"""A slur that starts this far past the end of a stem stands over the stem."""
_LINE_NEAR, _LINE_AWAY = 0.1, 0.15
"""An end so near a line of the staff moves away from it by so much."""
_SHORTEST, _STEEPEST = 1.5, 1.1
"""A slur shorter or steeper than this starts over its heads, not beside their stems."""
_RISE = 0.5
"""From one height that an end may have to the next."""
_HIGHEST = 4.0
"""How far an end may stand off its note, if nothing asks for more: the other end, or a mark."""
_CLEAR = 0.3
"""The room between a slur and the notes it runs over."""
_BY_THE_END = 2.5
"""Nearer its ends than this a slur is not bowed out for what stands there."""
_PAST_LINE, _SHORT_OF_LINE = 0.3, 0.2
"""How far the top of a slur keeps from a line of the staff it has crossed, or has not."""
_HALF_THICK = 0.045
"""Half the thickness of a slur, that its top keeps off the lines with."""
_MARK_ROOM = 0.06
"""The part of the room between a slur and a mark that the slur's own thickness takes."""


@dataclass(slots=True)
class Stem:
    """A stem on the side of its note where the slur is.

    ``left`` and ``right`` are the edges of its ink, its flag's included.
    """

    x: float
    left: float
    right: float
    end: float


@dataclass(slots=True)
class End:
    """Where a slur starts or stops: at a note, or in the open where a line of music breaks.

    Attributes:
        middle: The middle of the note's outermost head.
        edge: The height of that head's far edge.
        width: How wide the head is.
        height: The height of its middle.
        staff: How far the middle of its own staff stands over that of the slur's.
        stem: Its stem, if one is drawn on the slur's side.
        sided: Whether its stem points to the slur's side, even if the note prints none.
        beamed: Whether the note is under a beam.
        under_beam: Whether that beam runs on between the note and the slur.
        within: Whether it runs on over the slur instead, which is wholly under it.
        free: Whether there is no note here: the slur goes on in the line before or after.
    """

    middle: float
    edge: float
    width: float = 0.0
    height: float = 0.0
    staff: float = 0.0
    stem: Stem | None = None
    sided: bool = False
    beamed: bool = False
    under_beam: bool = False
    within: bool = False
    free: bool = False

    @property
    def base(self) -> float:
        """The lowest height a slur starts at here."""
        held = self.stem is not None and self.under_beam
        height = _HEAD_GAP + (self.stem.end if held and self.stem else self.edge)
        inside = height - self.staff
        near = any(abs(inside - line) <= _LINE_NEAR for line in range(-2, 3))
        return height + (_LINE_AWAY if near else 0.0)


@dataclass(slots=True)
class Passed:
    """A note or a rest that a slur runs over, by its outermost head and its stem on that side."""

    middle: float
    edge: float
    stem: Point | None = None

    @property
    def top(self) -> Point:
        """What of it comes nearest the slur."""
        return self.stem or (self.middle, self.edge)


@dataclass(slots=True)
class Mark:
    """A sign by the notes that a slur goes round: a dot, an accidental, a tie, a shorter slur.

    Attributes:
        x: Where across it is looked at.
        height: Its far edge.
        reach: Where a slur is bowed out to it, and how far.
        span: Its left and right edges.
        weight: What it costs to run through it.
        held: Whether it belongs over a note, so that a slur stopping short of it is by it too.
    """

    x: float
    height: float
    reach: Point
    span: tuple[float, float]
    weight: float = 50.0
    held: bool = False


@dataclass(slots=True)
class Slur:
    """What a slur joins and what it runs over, from left to right.

    ``crossing`` says that not all its notes stand on one staff.
    """

    left: End
    right: End
    passed: Sequence[Passed] = ()
    marks: Sequence[Mark] = ()
    ratio: float = RATIO
    crossing: bool = False

    @property
    def whole(self) -> bool:
        """Whether it is all on one line of music."""
        return not self.left.free and not self.right.free


@dataclass(slots=True)
class _Try:
    """A pair of heights a slur may have, and what its ends alone cost."""

    cost: float
    start: Point
    stop: Point
    unmoved: tuple[Point, Point] = field(default=((0.0, 0.0), (0.0, 0.0)))


def shaped(slur: Slur) -> Points:
    """The points of the best curve for a slur: its start, its two controls and its end."""
    best: Points | None = None
    least = math.inf
    for tried in _tries(slur):
        if tried.cost >= least:
            break
        points, bow = _curve(slur, tried)
        cost = tried.cost + _crowding(slur, tried, points, bow)
        if cost < least:
            best, least = points, cost
    assert best is not None
    return best


# Where the ends may stand --------------------------------------------------------------------


def _tries(slur: Slur) -> Iterator[_Try]:
    """The pairs of heights of the two ends, the cheapest first by what the ends alone cost."""
    first, last = slur.left.base, slur.right.base
    lowest = _try(slur, (first, last), (0, 0))
    if lowest.cost == 0.0:  # often there is nothing to better in it
        yield lowest
    rise = last - first
    line = rise / (lowest.stop[0] - lowest.start[0])
    most = _HIGHEST
    for mark in slur.marks:
        if mark.weight >= 50:  # an end may rise as far as a mark stands over the line of both
            most = max(most, mark.height + _CLEAR - first - line * (mark.x - lowest.start[0]))
    rows, columns = (int(max(most, other) / _RISE + 1e-6) + 1 for other in (rise, -rise))
    tries = [
        _try(slur, (first + row * _RISE, last + column * _RISE), (row, column))
        for row in range(rows)
        for column in range(columns)
    ]
    tries.sort(key=lambda each: each.cost)
    yield from tries


def _try(slur: Slur, heights: tuple[float, float], raised: tuple[int, int]) -> _Try:
    """One pair of heights: where across the ends then stand, and what they cost."""
    (left, right), unmoved = _across(slur, heights)
    start, stop = (left, heights[0]), (right, heights[1])
    rise = stop[1] - start[1]
    slope = rise / (right - left)
    cost = _slant_cost(slur, rise, slope)
    cost += _raise_cost(slur.left, raised[0], -slope) + _raise_cost(slur.right, raised[1], slope)
    return _Try(cost, start, stop, ((unmoved[0], heights[0]), (unmoved[1], heights[1])))


def _across(
    slur: Slur, heights: tuple[float, float]
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Where the ends stand across, and where they would if the slur did not slant.

    An end stands over its head, over its stem once it is past it, or else beside the stem. A
    slur that slants hangs a little to one side of what its ends stand over.
    """
    ends = slur.left, slur.right
    places = [
        _place(end, height, end is slur.left) for end, height in zip(ends, heights, strict=True)
    ]
    (left, _), (right, _) = places
    rise = heights[1] - heights[0]
    if right - left < _SHORTEST or abs(rise) > _STEEPEST * (right - left):
        places = [
            (end.middle, True) if end.stem is not None and not end.under_beam else place
            for end, place in zip(ends, places, strict=True)
        ]
        (left, _), (right, _) = places
    lean = rise / math.hypot(right - left, rise) / 3
    moved = [x - end.width * lean * over for end, (x, over) in zip(ends, places, strict=True)]
    return (moved[0], moved[1]), (left, right)


def _place(end: End, height: float, starts: bool) -> tuple[float, bool]:
    """Where an end stands across at a height, and whether that is over its note."""
    stem = end.stem
    if stem is None:
        return end.middle, True
    if end.under_beam or height > stem.end + _OVER_STEM:
        return (stem.left + stem.right) / 2, True
    return (stem.right + _STEM_GAP if starts else stem.left - _STEM_GAP), False


def _raise_cost(end: End, raised: int, slope: float) -> float:
    """What it costs an end to stand off its note, more where the slur makes for the note.

    Less by a stem on that side, which leads the eye along it.
    """
    if not raised:
        return 0.0
    share = 5.0 if end.sided and not (end.under_beam or end.within) else 1.0
    return 4.0 * _RISE * raised * math.exp(1.7 * slope) / share


def _slant_cost(slur: Slur, rise: float, slope: float) -> float:
    """What a slur's slant costs, against that of the notes at its ends."""
    if slur.crossing:
        return 0.0
    cost = 20.0 * max(0.0, abs(slope) - _STEEPEST)
    if not slur.whole:
        return cost
    beamed = slur.left.beamed or slur.right.beamed
    notes = slur.right.height - slur.left.height
    cost += 50.0 * max(0.0, abs(rise) - abs(notes) - (1.2 if beamed else 0.2))
    if abs(notes) < 1e-6 < abs(rise):
        cost += 15.0
    if notes * rise < -1e-6:
        cost += 2.0 if beamed else 20.0
    return cost


# The curve between two ends ------------------------------------------------------------------


def _curve(slur: Slur, tried: _Try) -> tuple[Points, float]:
    """The curve between two ends, and how far it bows."""
    (x0, y0), (x1, y1) = tried.start, tried.stop
    length = math.hypot(x1 - x0, y1 - y0)
    along, up = (x1 - x0) / length, (y1 - y0) / length
    inward = 1 / (1 / (2 * TALLEST) + 3.1 / length)
    plain = 2 * TALLEST / math.pi * math.atan(math.pi * slur.ratio * length / 2 / TALLEST)
    needed = plain
    reaches = [(x, y + _CLEAR) for x, y in (note.top for note in slur.passed)]
    for x, y in (*reaches, *(mark.reach for mark in slur.marks)):
        far = (x - x0) * along + (y - y0) * up
        if _BY_THE_END < far < length - _BY_THE_END:
            off = (y - y0) * along - (x - x0) * up
            share = _share(far, 0.0, inward, length - inward, length)
            needed = max(needed, off / (3 * share * (1 - share)))
    bow = min(needed, max(plain, length / 2 - length / (2.772 + 0.4921 * length)))
    points = (
        (x0, y0),
        (x0 + inward * along - bow * up, y0 + inward * up + bow * along),
        (x1 - inward * along - bow * up, y1 - inward * up + bow * along),
        (x1, y1),
    )
    return (_off_lines(points) if slur.whole and not slur.crossing else points), bow


def _off_lines(points: Points) -> Points:
    """The curve moved so that its top does not run along a line of the staff."""
    a, b, c, d = (y for _x, y in points)
    share = _top_of(a, b, c, d)
    if share is None:
        return points
    rest = 1 - share
    top = _blend(share, a, b, c, d)
    line = max(-2, min(2, round(top)))
    half = _HALF_THICK * 4 * share * rest
    if top >= line:
        move = max(0.0, line + _PAST_LINE + half - top)
    else:
        move = min(0.0, line - _SHORT_OF_LINE - half - top)
    ends = move * (rest**3 + share**3)
    shifts = ends, move + ends, move + ends, ends
    moved = [(x, y + shift) for (x, y), shift in zip(points, shifts, strict=True)]
    return moved[0], moved[1], moved[2], moved[3]


def _top_of(a: float, b: float, c: float, d: float) -> float | None:
    """How far along a curve it is highest, by its points' heights; None if at one of its ends."""
    square, line, flat = d - 3 * c + 3 * b - a, 2 * (a - 2 * b + c), b - a
    if abs(square) < 1e-9:
        places = [-flat / line] if abs(line) > 1e-9 else []
    else:
        under = line * line - 4 * square * flat
        root = math.sqrt(under) if under >= 0 else math.nan
        places = [(-line - root) / (2 * square), (-line + root) / (2 * square)]
    inside = [place for place in places if 0 < place < 1]
    return max(inside, key=lambda place: _blend(place, a, b, c, d), default=None)


def _blend(share: float, a: float, b: float, c: float, d: float) -> float:
    rest = 1 - share
    return rest**3 * a + 3 * rest * share * (rest * b + share * c) + share**3 * d


def _share(x: float, a: float, b: float, c: float, d: float) -> float:
    """How far along a curve it reaches ``x``, by where its points stand across."""
    low, high = 0.0, 1.0
    for _ in range(24):
        middle = (low + high) / 2
        if _blend(middle, a, b, c, d) < x:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def height_at(points: Points, x: float) -> float:
    """How high a curve is at a place across; past its ends, as high as they are."""
    if x <= points[0][0]:
        return points[0][1]
    if x >= points[3][0]:
        return points[3][1]
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = points
    return _blend(_share(x, x0, x1, x2, x3), y0, y1, y2, y3)


# What a curve costs by what it runs over -----------------------------------------------------


def _crowding(slur: Slur, tried: _Try, points: Points, bow: float) -> float:
    """What a curve costs by the notes and marks it runs through, too near or too far from."""
    cost = sum(_mark_cost(mark, tried, points) for mark in slur.marks)
    for end in (slur.left, slur.right):  # its own stems, seen from over its heads
        stem = None if end.under_beam else end.stem
        inside = stem is not None and points[0][0] < stem.x < points[3][0]
        if stem is not None and inside and height_at(points, stem.x) < stem.end:
            cost += 6.0
    notes = list(slur.passed)
    for free, at in ((slur.left.free, 0), (slur.right.free, -1)):  # these stand for its ends
        if free and notes:
            note = notes.pop(at)
            if note.stem is not None and height_at(points, note.stem[0]) <= note.stem[1]:
                cost += 6.0
    return cost + _notes_cost(notes, points, bow)


def _notes_cost(notes: Sequence[Passed], points: Points, bow: float) -> float:
    """What a curve costs by the notes under it.

    To run through one is the worst; the least is to be about as far from each as from the next.
    """
    if not notes:
        return 0.0
    cost, pierced = 0.0, False
    (x0, y0), (x3, y3) = points[0], points[3]
    distances = []
    for note in notes:
        x, top = note.top
        height = height_at(points, x)
        room = height - top
        over_head = room if note.stem is None else height_at(points, note.middle) - note.edge
        if over_head <= 0:
            pierced = True
        if room <= 0:
            cost += 30.0
        elif note.stem is None and room < _CLEAR:
            cost += 1 / room - 1 / _CLEAR
        chord = y0 + (y3 - y0) * (x - x0) / (x3 - x0)
        distances.append(min(abs(room), height - chord))
    if pierced:
        return cost + 30.0
    nearest = min(distances)
    if len(distances) < 3:
        distances.append(bow)
    mean = sum(distances) / len(distances)
    return cost + min(30.0, max(0.0, 10.0 * (mean / (nearest + _CLEAR) - 1)))


def _mark_cost(mark: Mark, tried: _Try, points: Points) -> float:
    """What a curve costs by how near it comes to a mark."""
    (left, first), (right, last) = tried.unmoved
    low, high = mark.span
    if low <= left <= high:
        height = first
    elif low <= right <= high:
        height = last
    elif left <= mark.x <= right:
        height = height_at(points, mark.x)
    elif mark.held:
        height = first if mark.x < left else last
    else:
        return 0.0
    room = min(max(height - mark.height - _MARK_ROOM, 0.0), _CLEAR)
    tight = _CLEAR / 10
    return mark.weight * tight * (_CLEAR - room) / (_CLEAR * (room + tight))
