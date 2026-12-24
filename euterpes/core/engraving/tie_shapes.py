"""Where a tie stands in a file that places its own lines, as LilyPond's stand.

A tie either goes over the heads it joins, from past the middle of one to short of the middle of the
other, or lies beside them, between their edges. Which, and how far from the heads, follows from
where the lines of the staff are: neither its ends nor the top of its arc may run along one.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

from euterpes.core.engraving import metrics
from euterpes.core.engraving.canvas import Drawn, Head
from euterpes.core.engraving.metrics import Box
from euterpes.core.engraving.primitives import Curve, Glyph

STEM = metrics.default("stemThickness")
THICKNESS = 0.17
"""How thick a tie is in its middle, in staff spaces."""
GAP = 0.2
"""The room before and after a tie, and how far past the middle of a head it starts over it."""
STEEPNESS = 1 / 3
"""How fast a tie bows as it grows, to a height of one space."""
OVER = 0.75
"""How far from the middle of a head on a line a tie over it stands."""
OVER_SPACE = 0.725
"""The same for a head in a space of the staff."""
RAISED = 1.0
"""How far a tie over the heads stands that has to go round a dot or keep off a line."""
RAISED_INSIDE = 1.225
"""The same where the next line of the staff is in its way."""
OUTSIDE = 0.5
"""How far from the middle of its heads a tie beside them stands, outside the staff's lines."""
LONGEST_BESIDE = 5.7
"""How long a tie beside its heads may be before its arc comes too near the next line."""
LONGEST_UNDER = 7.9
"""How long a tie from a space may be before it goes over the next line rather than under it."""
PAST_LINE = 1.8
"""How far from its heads the arc of such a long tie stands in its middle."""
PAST_FROM_LINE = 1.3
"""The same for a long tie from a head on a line that goes on over the end of its line of music."""
LEAST = 0.5
"""How long a tie between two heads on lines is at least; a shorter one goes over them."""
LEAST_AT_EDGE = 1.1
"""The same for one that bows to the last line of the staff, if no stem is on that side."""
LEAST_OUTSIDE = 0.95
"""How long a tie beside heads in spaces is at least."""
_DOT = metrics.box("augmentationDot").right
UNLIKE = 0.5
"""How much longer than the other one outer tie of a chord may be."""


@dataclass(frozen=True, slots=True)
class Way:
    """What one tie runs between.

    Attributes:
        place: How many steps past the middle line its heads stand, on the side it bows to.
        over: Where it starts and ends if it goes over its heads.
        beside: Where it starts and ends if it lies beside them.
        outer: Whether no other head of its chord stands on the side it bows to.
        stemmed: Whether a stem stands on that side.
        dotted: Whether it has to go over its heads and farther out, as round a dot over the first.
        past: Where it starts if it goes past the dots of its chord.
        broken: Whether it goes on over the end of the line.
    """

    place: int
    over: tuple[float, float]
    beside: tuple[float, float]
    outer: bool = True
    stemmed: bool = False
    dotted: bool = False
    past: float | None = None
    broken: bool = False


@dataclass(frozen=True, slots=True)
class Stand:
    """Where a tie stands: over its heads or beside them, and how far from their middle."""

    over: bool
    away: float
    past: bool = False
    """Whether it starts after the dots of its chord."""

    def ends(self, way: Way) -> tuple[float, float]:
        """Where a tie that stands so starts and ends."""
        left, right = way.over if self.over else way.beside
        return (way.past if self.past and way.past is not None else left), right


def bow(length: float) -> float:
    """How far a tie of a length bows from its ends to its control points."""
    return 2 / math.pi * math.atan(math.pi * STEEPNESS * max(length, 0.0) / 2)


def stand(way: Way) -> Stand:
    """Where one tie stands by itself."""
    length = way.beside[1] - way.beside[0]
    on_line = way.place % 2 == 0
    if not way.outer:
        if way.past is not None or not on_line:
            return Stand(False, OVER if on_line else OVER_SPACE, past=True)
        return Stand(False, _off_line(length) if way.place <= 2 else OUTSIDE)
    return _from_line(way, length) if on_line else _from_space(way, length)


def _off_line(length: float) -> float:
    """How far a tie beside heads on a line keeps from it: nearer the higher it bows."""
    return 0.325 - 0.17 * bow(length)


def _from_line(way: Way, length: float) -> Stand:
    """From a head on a line, inside the staff beside it and outside the staff over it."""
    inside = -4 <= way.place <= 2
    least = LEAST_AT_EDGE if way.place == 2 and not (way.stemmed or way.broken) else LEAST
    if way.dotted or (inside and length < least):
        return Stand(True, RAISED_INSIDE if -4 <= way.place <= 0 else RAISED)
    if way.broken:
        if inside and length > LONGEST_BESIDE:
            return Stand(False, PAST_FROM_LINE - 0.75 * bow(length))
        return Stand(False, _off_line(length) if inside else OUTSIDE)
    if inside and length <= LONGEST_BESIDE:
        return Stand(False, _off_line(length))
    return Stand(True, OVER)


def _from_space(way: Way, length: float) -> Stand:
    """From a head in a space: over it if a space of the staff is next, otherwise beside it."""
    if -3 <= way.place <= 1:
        whole = way.over[1] - way.over[0]
        if whole <= LONGEST_UNDER:
            return Stand(True, OVER_SPACE)
        return Stand(True, PAST_LINE - 0.75 * bow(whole))
    if way.broken and not way.dotted:
        return Stand(False, OUTSIDE)
    if way.place == -5 and (length < LEAST_OUTSIDE or not way.stemmed):
        return Stand(length <= LONGEST_BESIDE, OVER if length <= LONGEST_BESIDE else OUTSIDE)
    if way.dotted or length < LEAST_OUTSIDE:
        return Stand(True, RAISED)
    return Stand(False, OUTSIDE)


def stands(ways: list[Way]) -> list[Stand]:
    """Where the ties of a note or a chord stand, the lowest first.

    The outer two are not too unlike in length: if one goes over its heads and the other would be
    much shorter beside them, that one goes over them too, and both stand farther out. An outer tie
    with a dot in its way starts after the dot if the other lies beside its heads.
    """
    found = [stand(way) for way in ways]
    if len(ways) < 2:
        return found
    for at, other in ((0, -1), (-1, 0)):
        if ways[at].dotted and found[other].over:
            found[other] = stand(replace(ways[other], dotted=True))
        elif ways[at].dotted and not ways[at].broken:
            found[at] = Stand(True, OVER, past=True)
        elif found[at].over and not found[other].over and _unlike(ways[at], ways[other]):
            found[other] = stand(replace(ways[other], dotted=True))
            found[at] = stand(replace(ways[at], dotted=True))
    return found


def _unlike(over: Way, beside: Way) -> bool:
    """Whether a tie over its heads is much longer than another one beside its own."""
    longer = over.over[1] - over.over[0]
    return longer - (beside.beside[1] - beside.beside[0]) > UNLIKE


def curve(ends: tuple[float, float], y: float, below: bool, event_id: int) -> Curve:
    """The arc of a tie from end to end."""
    left, right = ends
    length = max(right - left, 0.01)
    lift = y + (1.0 if below else -1.0) * bow(length)
    inward = 1 / (1 / 2 + 3.1 / length)
    return Curve(
        (left, y), (left + inward, lift), (right - inward, lift), (right, y), THICKNESS, event_id
    )


@dataclass(slots=True)
class Signs:
    """The dots and the flags of a line, which its ties go round."""

    dots: list[tuple[float, float]] = field(default_factory=list)
    flags: dict[int, Box] = field(default_factory=dict)

    @classmethod
    def of(cls, line: Drawn) -> Signs:
        """The signs of a line that is drawn but for its ties."""
        found = cls()
        for item in line.items:
            if isinstance(item, Glyph):
                if item.name == "augmentationDot":
                    found.dots.append((item.x, item.y))
                elif item.name.startswith("flag") and item.event_id is not None:
                    box = metrics.box(item.name)
                    found.flags[item.event_id] = box.moved(item.x, item.y)
        return found

    def past(self, head: Head) -> float | None:
        """Where a tie starts that goes past the dots after a head, if it has any."""
        after = [x for x, at in self.dots if self._near(head, x) and abs(at - head.y) < 0.6]
        return max(after) + _DOT + GAP if after else None

    @staticmethod
    def _near(head: Head, x: float) -> bool:
        return 0 < x - head.right < 1.5

    def dotted(self, head: Head, below: bool) -> bool:
        """Whether a dot stands in the space next to a head on a line, on one side of it."""
        y = head.y + (0.5 if below else -0.5)
        return any(self._near(head, x) and abs(at - y) < 0.1 for x, at in self.dots)


def starts(head: Head, below: bool, outer: bool, flag: Box | None = None) -> tuple[float, float]:
    """Where a tie from a head starts over it and beside it, past a stem and a flag in its way.

    The stem of a chord runs along all its heads but the last, so it is in the way of every tie but
    the one that bows away from it.
    """
    clear = head.left
    if head.stem == 1 and not (outer and below):
        clear = head.right + STEM + GAP
    if flag and head.stem == (-1 if below else 1):
        clear = max(clear, flag.right + GAP)
    return max((head.left + head.right) / 2 + GAP, clear), max(head.right + GAP, clear)


def lands(head: Head, below: bool, outer: bool) -> tuple[float, float]:
    """Where a tie to a head ends over it and beside it, short of a stem in its way."""
    clear = head.right
    if head.stem == -1 and (below or not outer):
        clear = head.left - STEM - GAP
    return min((head.left + head.right) / 2 - GAP, clear), min(head.left - GAP, clear)
