"""The figures and brackets of tuplets in a file that places its own lines, as LilyPond sets them.

A bracket goes from the first note to the last as the ends of their stems do, and keeps off them
all, off the signs at them and off the staff. The figure stands in its middle, or alone past a
beam that joins the same notes.

Heights here are *reaches*: how far something is from the middle line of its staff, on the side
the tuplet is set on. The numbers are LilyPond 2.26's, read from its PDF in staff spaces.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import Placed
from euterpes.core.engraving.canvas import STEM_THICKNESS, Canvas, Head
from euterpes.core.engraving.primitives import Glyph, Line
from euterpes.core.engraving.scripts import ARTICULATION_SIDES, ARTICULATIONS, TURNED

PAD = 1.1
"""The room between a bracket, or a figure alone, and what it stands off."""
STAFF_EDGE = 2.3
"""The least a note counts for: where the staff ends, and a little more."""
HEAD = 0.55
"""How far a head reaches from its middle."""
PAST = 0.2
"""How far a bracket goes past its first and last notes."""
HOOK, WIDE = 0.7, 0.16
"""How long the hooks at its ends are, and how thick its lines."""
FIGURE = 1.25
"""How tall the figure is."""
BEFORE, AFTER = 0.44, 0.64
"""The room between the figure and the line on either side of it."""
STEEPEST, LEVEL = 0.5, 1.37
"""The most a bracket rises for each space it goes across, but for as much of it."""

_SCALE = FIGURE / metrics.box("tuplet3").height
_SIGNS = frozenset(
    {
        *ARTICULATIONS.values(),
        *TURNED.values(),
        *(name for side in ARTICULATION_SIDES.values() for name in side.values()),
        *(f"fingering{digit}" for digit in range(10)),
    }
)
"""The signs at a note that a tuplet keeps off."""


@dataclass(frozen=True, slots=True)
class _Column:
    """A note or a rest of a tuplet: its edges, its stem if it has one, and how far it goes.

    Attributes:
        left: The left edge of its heads.
        right: The right edge.
        stem: Where its stem stands across.
        away: Whether its stem points to the tuplet's side.
        reach: How far it goes to that side.
        place: The step of its furthest head there, or None for a rest.
    """

    left: float
    right: float
    stem: float | None
    away: bool
    reach: float
    place: int | None

    @property
    def x(self) -> float:
        """Where it stands, for how steep a line past it is."""
        return self.left if self.stem is None else self.stem


@dataclass(frozen=True, slots=True)
class _Slant:
    """A straight line: its reach at 0 across, and what it gains for each space."""

    at_zero: float
    slope: float

    def at(self, x: float) -> float:
        """Its reach at a place."""
        return self.at_zero + self.slope * x

    def past(self, points: Iterable[tuple[float, float]]) -> _Slant:
        """The nearest line as steep that is :data:`PAD` or more past every point."""
        needed = [reach + PAD - self.slope * x for x, reach in points]
        return _Slant(max([self.at_zero, *needed]), self.slope)


@dataclass
class TupletLines:
    """Draws the tuplets of one line of music. Those inside others come first.

    Attributes:
        canvas: The line, with every note, beam and sign at a note drawn.
        ends: Where the stems end, or the far edges of their beams, by their events.
    """

    canvas: Canvas
    ends: Mapping[int, float]
    _signs: dict[int, list[Glyph]] | None = None
    _heads: dict[int, list[Head]] = field(default_factory=dict)
    _inner: list[tuple[frozenset[int], bool, list[tuple[float, float]]]] = field(
        default_factory=list
    )
    """What was drawn of each tuplet: its notes, whether over them, and where it reaches."""

    def draw(
        self, members: Sequence[Placed], side: int, up: bool, digits: str, bracket: bool
    ) -> None:
        """Draw one tuplet.

        Args:
            members: Its notes and rests.
            side: The side its file asks for, 1 over the notes and -1 under, or 0.
            up: The side it goes to by itself.
            digits: Its figure, or nothing.
            bracket: Whether it may have a bracket: a beam of its own does without.
        """
        members = sorted(members, key=lambda item: item.event.onset)
        tops = [self.canvas.top(item.staff) for item in members]
        middle = (min(tops) if up else max(tops)) + 2.0  # of the staff it is next to
        beamed = self._own_beam(members)
        columns = self._columns(members, middle, up)
        stems = {column.away for column in columns if column.stem is not None}
        if beamed and len(stems) > 1 and not side:  # out of the way of the stem in the middle
            half = (columns[0].left + columns[-1].right) / 2
            inmost = min(columns, key=lambda column: abs((column.left + column.right) / 2 - half))
            if not inmost.away:
                up = not up
                columns = self._columns(members, middle, up)
        ids = frozenset(item.event.id for item in members)
        if beamed and any(column.away for column in columns):
            slant = self._along_beam(columns)
        else:
            slant = _along_notes(columns, up)
        slant = slant.past(self._signs_of(ids, middle, up)).past(
            point
            for inside, over, points in self._inner
            if inside < ids and over == up
            for point in points
        )
        left, right = _ends(columns)
        away = -1.0 if up else 1.0
        points = [(left, slant.at(left)), (right, slant.at(right))]
        if digits:
            centre = (left + right) / 2
            points.append((centre, slant.at(centre) + FIGURE / 2))
            self._figure(digits, centre, middle + away * slant.at(centre), members[0].event.id)
        self._inner.append((ids, up, points))
        if bracket and not beamed and len(members) > 1:
            self._bracket(left, right, slant, digits, middle, away)

    # What it stands off -----------------------------------------------------------------------

    def _own_beam(self, members: Sequence[Placed]) -> bool:
        """Whether one beam goes from the first of the notes to the last, and no further."""
        first, last = members[0].event.id, members[-1].event.id
        return first != last and any(
            {events[0].id, events[-1].id} == {first, last}
            for _staff, events in self.canvas.analysis.beams
        )

    def _columns(self, members: Sequence[Placed], middle: float, up: bool) -> list[_Column]:
        """What each of the notes and rests takes of the line, those that are drawn."""
        if self._signs is None:
            self._gather()
        away = -1.0 if up else 1.0
        found = []
        for item in members:
            heads = self._heads.get(item.event.id)
            if heads:
                found.append(self._note(item.event.id, heads, middle, up))
                continue
            for glyph in (self._signs or {}).get(item.event.id, ()):
                if glyph.name.startswith("rest"):
                    ink = metrics.box(glyph.name).moved(glyph.x, glyph.y)
                    reach = away * ((ink.top if up else ink.bottom) - middle)
                    found.append(_Column(ink.left, ink.right, None, False, reach, None))
        return found or [_Column(0.0, 0.0, None, False, 0.0, None)]

    def _note(self, event: int, heads: Sequence[Head], middle: float, up: bool) -> _Column:
        """What a note takes."""
        away = -1.0 if up else 1.0
        left, right = min(head.left for head in heads), max(head.right for head in heads)
        furthest = max(heads, key=lambda head: away * head.y)
        points, wide = heads[0].stem, heads[0].right - heads[0].left - STEM_THICKNESS / 2
        stem = None if not points else left + wide if points > 0 else right - wide
        reach = away * (furthest.y - middle) + HEAD
        end = self.ends.get(event)
        past = points == (1 if up else -1)
        if past and end is not None:
            reach = away * (end - middle)
        return _Column(left, right, stem, past, reach, furthest.place)

    def _gather(self) -> None:
        """Sort what is drawn at the notes by the event it belongs to."""
        self._signs = {}
        for item in self.canvas.drawn.items:
            if not isinstance(item, Glyph) or item.event_id is None:
                continue
            if item.name in _SIGNS or item.name.startswith("rest"):
                self._signs.setdefault(item.event_id, []).append(item)
        for (event, _index), head in self.canvas.drawn.heads.items():
            self._heads.setdefault(event, []).append(head)

    def _signs_of(self, ids: Iterable[int], middle: float, up: bool) -> list[tuple[float, float]]:
        """The middle across, and the reach, of each sign at the notes."""
        found = []
        for event in ids:
            for glyph in (self._signs or {}).get(event, ()):
                if glyph.name in _SIGNS:
                    box = metrics.box(glyph.name)
                    across = glyph.x + (box.left + box.right) / 2 * glyph.scale
                    y = glyph.y + (box.top if up else box.bottom) * glyph.scale
                    found.append((across, middle - y if up else y - middle))
        return found

    def _along_beam(self, columns: Sequence[_Column]) -> _Slant:
        """The line past the beam of the notes, which goes as it does."""
        away = [column for column in columns if column.away and column.stem is not None]
        first, last = away[0], away[-1]
        assert first.stem is not None and last.stem is not None
        across = last.stem - first.stem
        slope = (last.reach - first.reach) / across if across else 0.0
        slant = _Slant(first.reach + PAD - slope * first.stem, slope)
        kneed = any(column.stem is not None and not column.away for column in columns)
        if abs(last.reach - first.reach) < 0.01 and slant.at_zero < 2.5 and not kneed:
            return _Slant(math.ceil(slant.at_zero - 0.5) + 0.5, 0.0)  # in a space of the staff
        return slant

    # What it is made of -----------------------------------------------------------------------

    def _figure(self, digits: str, centre: float, y: float, event: int) -> None:
        x = centre - sum(metrics.advance(f"tuplet{digit}") for digit in digits) * _SCALE / 2
        for digit in digits:
            self.canvas.add(Glyph(x, y + FIGURE / 2, f"tuplet{digit}", _SCALE, event))
            x += metrics.advance(f"tuplet{digit}") * _SCALE

    def _bracket(
        self, left: float, right: float, slant: _Slant, digits: str, middle: float, away: float
    ) -> None:
        pieces = [(left, right)]
        if digits:
            half = sum(metrics.advance(f"tuplet{digit}") for digit in digits) * _SCALE / 2
            centre = (left + right) / 2
            pieces = [(left, centre - half - BEFORE), (centre + half + AFTER, right)]
        for start, end in pieces:
            if end > start:
                y1, y2 = (middle + away * slant.at(x) for x in (start, end))
                self.canvas.add(Line(start, y1, end, y2, WIDE))
        for x in (left, right):
            y = middle + away * slant.at(x)
            self.canvas.add(Line(x, y, x, y - away * HOOK, WIDE))


def _along_notes(columns: Sequence[_Column], up: bool) -> _Slant:
    """The line past the ends of the notes.

    It goes as the first and the last of them do, or level where the music goes the other way.
    """
    notes = [column for column in columns if column.place is not None]
    slope = 0.0
    if notes and columns[-1].x > columns[0].x:
        gain = max(notes[-1].reach, STAFF_EDGE) - max(notes[0].reach, STAFF_EDGE)
        steps = (notes[-1].place or 0) - (notes[0].place or 0)
        if gain * (steps if up else -steps) > 0:
            slope = gain / (columns[-1].x - columns[0].x)
            left, right = _ends(columns)
            most = STEEPEST * (1 - LEVEL / (right - left))
            slope = max(-most, min(most, slope))
    points = []
    for column in columns:
        x = column.left
        if slope < 0:
            x = column.right if column.stem is None or not column.away else column.stem
        points.append((x, max(column.reach, STAFF_EDGE)))
    return _Slant(-math.inf, slope).past(points)


def _ends(columns: Sequence[_Column]) -> tuple[float, float]:
    """Where a bracket over the notes, or under them, begins and ends.

    At the edge of a stem that points to it, if the head is inside, else of the head.
    """
    first, last = columns[0], columns[-1]
    left, right = first.left, last.right
    if first.away and first.stem is not None:
        left = first.stem - STEM_THICKNESS / 2
    if last.away and last.stem is not None:
        right = last.stem + STEM_THICKNESS / 2
    return left - PAST, right + PAST
