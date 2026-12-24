"""The ties of a page: which side of its note each takes, how it is bowed and where it ends.

As LilyPond draws them. A tie alone bows away from the stems at its ends, a tied chord's outer
ties bow outwards, and each stands in the free space next to its heads: over them, or between
them where a line of the staff leaves room for the arc.
"""

from __future__ import annotations

import math
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from itertools import pairwise

from euterpes.core.engraving import metrics, tie_shapes
from euterpes.core.engraving.analysis import Analysis, Placed
from euterpes.core.engraving.canvas import Drawn, Head
from euterpes.core.engraving.primitives import Curve
from euterpes.core.model import Event, EventKind

THICKNESS = metrics.default("tieMidpointThickness")
STEM = metrics.default("stemThickness")
HEIGHT = 1.0
"""How far the longest tie bows, in staff spaces: LilyPond's ``height-limit``."""
STEEPNESS = 1 / 3
"""How fast a tie bows as it grows: LilyPond's ``ratio``."""
HEAD_GAP = 0.2
"""The room between a tie and a head beside it, and how far past a head's middle it starts over
it: LilyPond's ``note-head-gap``."""
OVER = 0.75
"""How far from a head's middle a tie over it stands, in staff spaces."""
BESIDE = 0.23
"""How far from a head's middle a tie between two heads stands, in staff spaces."""
INNER_LINES = 2
"""How many steps from the middle the lines of a staff with spaces on both sides go."""
SHORTEST = 1.0
"""The least length of a tie between two heads: LilyPond's ``min-length``."""
TALLEST_BESIDE = 0.67
"""The most a tie between two heads on a line bows, so that it keeps off the next line."""
OPEN_LENGTH = 1.5
r"""How long the tie of ``\laissezVibrer`` and of ``\repeatTie`` is, in staff spaces."""


@dataclass(frozen=True, slots=True)
class _Tie:
    """One tie of an event: where it starts and lands, as line and head, and its note's number."""

    note: int
    source: tuple[int, Head]
    landing: tuple[int, Head]


def draw_ties(analysis: Analysis, drawn: list[Drawn]) -> None:
    """Draw every tie: within a line, or as two halves across a line break."""
    where: dict[tuple[int, int], tuple[int, Head]] = {}
    for number, lines in enumerate(drawn):
        for key, head in lines.heads.items():
            where[key] = (number, head)
    near = analysis.manner.near
    signs = [tie_shapes.Signs.of(lines) for lines in drawn] if near else []
    for item in analysis.placed:
        event = item.event
        if event.kind is not EventKind.NOTE or event.grace:
            continue
        ties = []
        for index, note in enumerate(event.notes):
            source = where.get((event.id, index))
            if source is None:
                continue
            _open(drawn, event, source)
            target = (
                tie_target(item.voice.events, item.index, note.pitch.midi) if note.tie else None
            )
            landing = where.get(target) if target else None
            if landing:
                ties.append(_Tie(index, source, landing))
        ties.sort(key=lambda tie: -tie.source[1].y)
        sides = _sides(analysis, item, ties)
        if near:
            _set(drawn, signs, event.id, ties, sides)
            continue
        for at, (tie, below) in enumerate(zip(ties, sides, strict=True)):
            outer = at == (0 if below else len(ties) - 1)
            _draw(drawn, tie, event.id, below, outer)


def _set(
    drawn: list[Drawn],
    signs: Sequence[tie_shapes.Signs],
    event_id: int,
    ties: Sequence[_Tie],
    sides: Sequence[bool],
) -> None:
    """Draw the ties of an event in a file that places its own lines."""
    ways = []
    for at, (tie, below) in enumerate(zip(ties, sides, strict=True)):
        outer = at == (0 if below else len(ties) - 1)
        ways.append(_way(drawn, signs, event_id, tie, below, outer))
    pieces = [list(way) for way in ways]
    for number in range(max(map(len, pieces), default=0)):
        there = [at for at, piece in enumerate(pieces) if number < len(piece)]
        found = tie_shapes.stands([pieces[at][number] for at in there])
        for at, stand in zip(there, found, strict=True):
            way, tie = pieces[at][number], ties[at]
            line, head = tie.landing if number else tie.source
            y = head.y + (stand.away if sides[at] else -stand.away)
            drawn[line].items.append(tie_shapes.curve(stand.ends(way), y, sides[at], event_id))


def _way(
    drawn: list[Drawn],
    signs: Sequence[tie_shapes.Signs],
    event_id: int,
    tie: _Tie,
    below: bool,
    outer: bool,
) -> list[tie_shapes.Way]:
    """What a tie runs between: its heads, or each and the end or the start of its line."""
    (first, start), (last, end) = tie.source, tie.landing
    far = -1 if below else 1
    leaves = tie_shapes.starts(start, below, outer, signs[first].flags.get(event_id))
    comes = tie_shapes.lands(end, below, outer)
    dotted = start.place % 2 == 0 and signs[first].dotted(start, below)
    past = signs[first].past(start)
    if first == last:
        stemmed = start.stem == far == 1 or end.stem == far == -1
        over, beside = zip(leaves, comes, strict=True)
        return [tie_shapes.Way(start.place * far, over, beside, outer, stemmed, dotted, past)]
    edge, begins = drawn[first].ties[1], drawn[last].ties[0]
    over, beside = ((left, max(edge, left + SHORTEST)) for left in leaves)
    before = tie_shapes.Way(start.place * far, over, beside, outer, False, dotted, past, True)
    over, beside = ((min(begins, right - SHORTEST), right) for right in comes)
    after = tie_shapes.Way(end.place * far, over, beside, outer, broken=True)
    return [before, after]


def _open(drawn: list[Drawn], event: Event, found: tuple[int, Head]) -> None:
    r"""``\laissezVibrer`` and ``\repeatTie``: a short tie after or before a head."""
    number, head = found
    after = (head.right + 0.1, head.right + 0.1 + OPEN_LENGTH)
    before = (head.left - 0.1 - OPEN_LENGTH, head.left - 0.1)
    y = head.y + (0.45 if head.below else -0.45)
    for name, (left, right) in (("laissez-vibrer", after), ("repeat-tie", before)):
        if name in event.articulations:
            arc = _curve(left, right, y, head.below, event.id)
            drawn[number].items.append(arc.moved(*event.tie_shift))


def tie_target(events: Sequence[Event], index: int, midi: int) -> tuple[int, int] | None:
    """Where a tie from a note lands: the same pitch in the next main event, if it touches."""
    current = events[index]
    following = next((later for later in events[index + 1 :] if not later.grace), None)
    if following is None or following.kind is not EventKind.NOTE or following.onset != current.end:
        return None
    for number, note in enumerate(following.notes):
        if note.pitch.midi == midi:
            return following.id, number
    return None


def _sides(analysis: Analysis, item: Placed, ties: Sequence[_Tie]) -> list[bool]:
    """Whether each of an event's ties bows below, the lowest note's first.

    The side written with the note wins.
    """
    own = own_sides(
        [tie.source[1].place for tie in ties],
        [(tie.source[1].stem, tie.landing[1].stem) for tie in ties],
        among(analysis, item),
    )
    written = [item.event.notes[tie.note].tie_up for tie in ties]
    return [side if up is None else not up for side, up in zip(own, written, strict=True)]


def among(analysis: Analysis, item: Placed) -> int:
    """The side the ties of a voice among several are on, its stems': 1 over, -1 under, else 0."""
    if not item.number:
        return 0
    return 1 if analysis.up.get(item.event.id, True) else -1


def own_sides(
    places: Sequence[int], stems: Sequence[Collection[int]], voice: int = 0
) -> list[bool]:
    """Whether each tie of a note or a chord bows below where no side is asked for.

    The side of the voice among several voices wins. Of a chord's, the lowest then bows below and
    the highest above, and so do the two of a second; each other goes with the half of the staff
    it stands in.

    Args:
        places: How many steps over the middle line of the staff each stands, the lowest first.
        stems: Which way the stems of the two notes of each go: 1 up, -1 down, 0 without one.
        voice: The side of the voice (:func:`among`).
    """
    if voice:
        return [voice < 0] * len(places)
    if len(places) == 1:
        return [_alone(places[0], stems[0])]
    sides: list[bool | None] = [None] * len(places)
    if sides:
        sides[0], sides[-1] = True, False
    for at, (lower, upper) in enumerate(pairwise(places)):
        if upper - lower <= 1:
            sides[at] = True if sides[at] is None else sides[at]
            sides[at + 1] = False if sides[at + 1] is None else sides[at + 1]
    return [place <= 0 if side is None else side for place, side in zip(places, sides, strict=True)]


def _alone(place: int, stems: Collection[int]) -> bool:
    """Whether a tie alone bows below: away from the stems, or into its half of the staff.

    A note without a stem leaves it to the other; two stems that differ leave it to the staff.
    """
    ways = set(stems) - {0}
    return ways == {1} if len(ways) == 1 else place < 0


def _draw(drawn: list[Drawn], tie: _Tie, event_id: int, below: bool, outer: bool) -> None:
    """Draw one tie; ``outer`` says that no head of its chord stands on the side it bows to."""
    (first, start), (last, end) = tie.source, tie.landing
    if first == last:
        between = end.left - start.right - 2 * HEAD_GAP
        over = _stands_over(start, between, outer)
        left, right = _after(start, below, over and outer), _before(end, below, over and outer)
        arc = _curve(left, right, _height(start, below, over), below, event_id)
        drawn[first].items.append(arc)
        return
    over = _stands_over(start, 0.0, outer)
    left = _after(start, below, over and outer)
    edge = max(drawn[first].ties[1], left + SHORTEST)
    drawn[first].items.append(_curve(left, edge, _height(start, below, over), below, event_id))
    right = _before(end, below, over and outer)
    begins = min(drawn[last].ties[0], right - SHORTEST)
    drawn[last].items.append(_curve(begins, right, _height(end, below, over), below, event_id))


def _stands_over(head: Head, between: float, outer: bool) -> bool:
    """Whether a tie stands over its heads, or between them.

    It stands between two heads on an inner line of the staff, when the arc fits in the space
    next to it: the line would run along an arc over them.
    """
    if head.place % 2 or abs(head.place) > INNER_LINES:
        return True
    if not outer:
        return False
    return between < SHORTEST or _bow(between) > TALLEST_BESIDE


def _height(head: Head, below: bool, over: bool) -> float:
    return head.y + (1.0 if below else -1.0) * (OVER if over else BESIDE)


def _after(head: Head, below: bool, over: bool) -> float:
    """Where a tie from a head starts, past the stem that stands on its side."""
    if head.stem == 1 and not below:
        return head.right + STEM + HEAD_GAP
    return (head.left + head.right) / 2 + HEAD_GAP if over else head.right + HEAD_GAP


def _before(head: Head, below: bool, over: bool) -> float:
    """Where a tie to a head ends, short of the stem that stands on its side."""
    if head.stem == -1 and below:
        return head.left - STEM - HEAD_GAP
    return (head.left + head.right) / 2 - HEAD_GAP if over else head.left - HEAD_GAP


def _bow(length: float) -> float:
    """How far a tie of a length bows from its ends to its control points."""
    return HEIGHT * 2 / math.pi * math.atan(math.pi * STEEPNESS * max(length, 0.0) / 2 / HEIGHT)


def _curve(left: float, right: float, y: float, below: bool, event_id: int) -> Curve:
    length = right - left
    lift = y + (1.0 if below else -1.0) * _bow(length)
    inward = 2 * HEIGHT * length / (length + 6 * HEIGHT)
    return Curve(
        (left, y), (left + inward, lift), (right - inward, lift), (right, y), THICKNESS, event_id
    )
