"""What a run of bars holds, as every line of music made of them needs it.

A line is drawn more than once: roughly, to see how far its staves must move apart, then as it
prints, and again for each size of staff tried until the page holds it. What depends on its notes
alone, and not on where they stand along the line, is found here the first time and kept with
the score's analysis.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from fractions import Fraction

from euterpes.core.engraving.analysis import Analysis, Placed, positions
from euterpes.core.engraving.notation import has_stem, y_of
from euterpes.core.model import Event, EventKind, Staff

_NEAR = Fraction(1, 8)  # how long after a note another is close enough to meet it
_STAFF_AIR = 1.0  # between the lowest ink of a staff and the highest of the next
_DYNAMIC_ROOM = 6.0  # a dynamic's height, the marks on the notes and the air around it
_MOST_ROOM = 14.0  # the staves are never pushed further apart than this for a dynamic
_STEM_ROOM = 3.0


def _written_under(event: Event) -> bool:
    """Whether an event has a dynamic or words that stand under its staff."""
    return bool(event.dynamic) or _worded_under(event)


def _worded_under(event: Event) -> bool:
    return any(mark.below and mark.over_bar is None for mark in event.texts)


class Passage:
    """The music of a run of bars, staff by staff."""

    def __init__(self, analysis: Analysis, first: int, last: int) -> None:
        score = analysis.score
        start, end = score.bars[first].start, score.bars[last].end
        self._analysis = analysis
        self._events = {
            staff.number: analysis.events_between(staff.number, start, end)
            for staff in score.staves
        }
        self._rooms: dict[tuple[int, int], float] = {}
        """The room between two staves that were asked for, by their numbers."""
        self.sounding = {
            number
            for number, events in self._events.items()
            if any(item.event.kind is EventKind.NOTE for item in events)
        }
        """The staves that have a note in it."""
        self.pedalled = {
            number
            for number, events in self._events.items()
            if any(item.event.pedal for item in events)
        }
        """The staves that have a pedal sign in it."""

    def events(self, staff: int) -> list[Placed]:
        """The events of a staff that start in it, by onset. Callers must not change the list."""
        return self._events.get(staff, [])

    def room_between(self, upper: Staff, lower: Staff) -> float:
        """The stride that keeps two staves' notes apart, and their dynamics between them."""
        pair = upper.number, lower.number
        if pair not in self._rooms:
            self._rooms[pair] = self._found_room(upper, lower)
        return self._rooms[pair]

    def _found_room(self, upper: Staff, lower: Staff) -> float:
        notes = (item for item in self.events(lower.number) if item.event.kind is EventKind.NOTE)
        if not any(self._reach(item)[0] < 0 for item in notes):
            return 0.0  # none reaches over its staff
        here = sorted(
            (
                item
                for staff in (upper, lower)
                for item in self.events(staff.number)
                if item.event.kind is EventKind.NOTE or _written_under(item.event)
            ),
            key=lambda item: item.event.onset,
        )
        onsets = [item.event.onset for item in here]
        room = 0.0
        for item in here:
            if item.staff is not upper:
                continue
            onset = item.event.onset
            reach = _NEAR * (4 if _worded_under(item.event) else 1)  # words run past the notes
            near = [
                other
                for other in here[bisect_left(onsets, onset) : bisect_right(onsets, onset + reach)]
                if other.event.kind is EventKind.NOTE
            ]
            depth = max((self._reach(o)[1] - 4 for o in near if o.staff is upper), default=0.0)
            rise = max((-self._reach(o)[0] for o in near if o.staff is lower), default=0.0)
            written = _written_under(item.event)
            if rise > 0 and (depth > 0 or written):
                depth = max(depth, 0.0)
                air = _DYNAMIC_ROOM if written else _STAFF_AIR
                room = max(room, 4 + min(depth + rise + air, _MOST_ROOM))
        return room

    def _reach(self, item: Placed) -> tuple[float, float]:
        """How high and how low a note reaches with its stem, from its staff's top line.

        The stem of a beam that crosses staves is left out: it is meant to reach the other.
        """
        places = positions(item.event, item.staff)
        high, low = y_of(max(places), 0.0) - 0.5, y_of(min(places), 0.0) + 0.5
        if has_stem(item.event.duration) and item.event.id not in self._analysis.crossing:
            if self._analysis.up[item.event.id]:
                high -= _STEM_ROOM
            else:
                low += _STEM_ROOM
        return high, low


def passage_of(analysis: Analysis, bars: Sequence[int]) -> Passage:
    """The music of the bars of a line, by their indices: found once for the score."""
    ends = bars[0], bars[-1]
    if ends not in analysis.passages:
        analysis.passages[ends] = Passage(analysis, *ends)
    return analysis.passages[ends]
