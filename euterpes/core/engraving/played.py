r"""Where practice draws on an engraved score: the notes played, and how long notes last.

A played note is placed on the staff it sits nearest the middle of, at the pitch and the moment
it was played; a duration bar runs from the left edge of its note's chord to where the note ends
on the line. All in staff spaces of the layout, for each interface to paint.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from typing import NamedTuple

from euterpes.core.engraving.layout import Layout
from euterpes.core.engraving.metrics import Box
from euterpes.core.engraving.notation import staff_position, y_of
from euterpes.core.model import Event, Staff
from euterpes.core.pitch import Pitch

_SHARP_SPELLING = (
    (0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (3, 0), (3, 1), (4, 0), (4, 1), (5, 0), (5, 1), (6, 0),
)  # fmt: skip


@dataclass(frozen=True, slots=True)
class PlayedPlace:
    """Where a played note is drawn.

    Attributes:
        system: The line of music it is on.
        x: Where it was played.
        y: The height of its pitch.
        end: Where it was let go on that line, or None while it is held.
        steps: Its staff position from the middle line; beyond 5 it needs a ledger line.
    """

    system: int
    x: float
    y: float
    end: float | None
    steps: int


def spell_midi(midi: int) -> Pitch:
    """A MIDI number as a pitch, with sharps: enough to place a played note on the staff."""
    step, alter = _SHARP_SPELLING[midi % 12]
    return Pitch(step, alter, midi // 12 - 1)


def nearest_staff(midi: int, staves: Iterable[Staff], position: Fraction) -> Staff | None:
    """The staff a played pitch sits nearest the middle of, in its clef at a moment."""
    pitch = spell_midi(midi)
    return min(
        staves,
        key=lambda staff: abs(staff_position(pitch, staff.clef_at(position))),
        default=None,
    )


def played_place(
    layout: Layout, staves: Iterable[Staff], pitch: int, start: Fraction, end: Fraction | None
) -> PlayedPlace | None:
    """Where a note played from ``start`` to ``end`` is drawn, or None if nowhere shows it."""
    index = layout.system_of(start)
    place = layout.cursor(start)
    staff = nearest_staff(pitch, staves, start)
    if index is None or place is None or staff is None:
        return None
    system = layout.systems[index]
    numbers = system.staff_numbers or tuple(range(len(system.staff_tops)))
    if staff.number not in numbers:
        return None
    top = system.staff_tops[numbers.index(staff.number)]
    steps = staff_position(spell_midi(pitch), staff.clef_at(start))
    return PlayedPlace(index, place.x, y_of(steps, top), _held_until(layout, end, index), steps)


class PlayedPlaces:
    """:func:`played_place`, remembered, so a long run is not placed anew every frame.

    A finished note stays where it is until the score is laid out again or other staves are
    practiced. A key still held is placed afresh each time: its end moves with the music.
    """

    LIMIT = 2048
    """How many places are kept before starting over; far above the notes shown at once."""

    def __init__(self) -> None:
        self._layout: Layout | None = None
        self._staves: tuple[int, ...] = ()
        self._kept: dict[tuple[int, Fraction, Fraction], PlayedPlace | None] = {}

    def place(
        self,
        layout: Layout,
        staves: Sequence[Staff],
        pitch: int,
        start: Fraction,
        end: Fraction | None,
        held: bool,
    ) -> PlayedPlace | None:
        """As :func:`played_place`; ``held`` for a note that is not yet let go."""
        if held or end is None:
            return played_place(layout, staves, pitch, start, end)
        numbers = tuple(staff.number for staff in staves)
        if layout is not self._layout or numbers != self._staves or len(self._kept) >= self.LIMIT:
            self._layout, self._staves = layout, numbers
            self._kept.clear()
        key = (pitch, start, end)
        if key not in self._kept:
            self._kept[key] = played_place(layout, staves, pitch, start, end)
        return self._kept[key]


def _held_until(layout: Layout, end: Fraction | None, system: int) -> float | None:
    """Where a played note was let go, on its own line; None if not yet."""
    if end is None:
        return None
    line = layout.systems[system]
    if end >= line.end:
        return line.stops[-1].x
    place = layout.cursor(end)
    return None if place is None else place.x


LINE_END_GAP = 0.8
"""How far, in staff spaces, a bar that runs to its line's end stops short of the last stop."""
COLUMN_GAP = 0.5
"""How far, in staff spaces, a bar stops short of the column where the next note begins."""


def bar_end(layout: Layout, event: Event) -> float | None:
    """Where a note ends on its line: before the next column, or the line's end.

    The end stands :data:`LINE_END_GAP` short of the line's last stop, or :data:`COLUMN_GAP`
    short of the column the note ends at.
    """
    index = layout.system_of(event.onset)
    if index is None:
        return None
    system = layout.systems[index]
    if event.end >= system.end:
        return system.stops[-1].x - LINE_END_GAP
    place = layout.cursor(event.end)
    return None if place is None else place.x - COLUMN_GAP


STAFF_REACH = 12.0
"""How far above or below a note, in staff spaces, a later note is still on its staff."""
SHORTEST_BAR = 0.4
"""How far past its note head, in staff spaces, a note must end for its bar to be drawn."""


class NoteBar(NamedTuple):
    """Where the duration bar of one note head lies on a layout, in staff spaces.

    Attributes:
        event_id: The note's event, whose verdict colours the bar.
        box: The note head: the bar is as thick as the head is high.
        left: Where the bar begins: the left edge of its chord.
        right: Where it ends: where the note ends on its line, or on the bar that follows.
    """

    event_id: int
    box: Box
    left: float
    right: float


def note_bars(layout: Layout, events: Mapping[int, Event]) -> list[NoteBar]:
    """The bar of every note head of a layout that has room for one, in the order drawn."""
    columns = _Columns(layout, events)
    found = []
    for box, event_id, note in layout.targets:
        event = events.get(event_id)
        if note is None or event is None:
            continue
        ends = bar_end(layout, event)
        if ends is None or ends - box.right < SHORTEST_BAR:
            continue
        right = _meeting(columns, box, event, ends)
        found.append(NoteBar(event_id, box, columns.left[event_id], right))
    return found


class _Columns:
    """Where each chord's bars begin, and which chords begin at each moment, on one layout."""

    def __init__(self, layout: Layout, events: Mapping[int, Event]) -> None:
        self.left: dict[int, float] = {}
        middles: dict[int, float] = {}
        for box, event_id, note in layout.targets:
            if note is not None:
                self.left[event_id] = min(box.left, self.left.get(event_id, box.left))
                middles[event_id] = box.middle
        self.starts: dict[Fraction, list[tuple[float, float]]] = {}
        for event_id, left in self.left.items():
            event = events.get(event_id)
            if event is not None:
                self.starts.setdefault(event.onset, []).append((left, middles[event_id]))


def _meeting(columns: _Columns, box: Box, event: Event, ends: float) -> float:
    """Where a duration bar ends: on the left edge of the bar that follows it.

    The bar stops exactly where the next note's bar begins, so the two share one border with
    no gap and no overlap. With no note following nearby (a rest, the end of a line), the end
    the layout gives stands.
    """
    middle = box.middle
    lefts = [
        left
        for left, other_middle in columns.starts.get(event.end, ())
        if left > columns.left[event.id] and abs(other_middle - middle) < STAFF_REACH
    ]
    return min(lefts) if lefts else ends
