"""What the engraver works out before it places anything.

Which accidentals print, which way stems point, which notes share a beam, and the columns of
each bar: the moments where something starts, with the room each needs. All of this depends on
the music alone, not on the width of the page.
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import groupby
from typing import TYPE_CHECKING, NamedTuple

from euterpes.core.engraving import metrics
from euterpes.core.engraving.beam_quanting import BeamedStem
from euterpes.core.engraving.knees import beam_stems, beam_up
from euterpes.core.engraving.long_rests import more_room
from euterpes.core.engraving.manner import HOUSE, Manner, manner_of
from euterpes.core.engraving.notation import (
    CLEF_GLYPHS,
    Accidentals,
    Reminders,
    beam_count,
    beam_groups,
    flag_glyph,
    has_stem,
    notehead,
    rest_glyph,
    second_sides,
    staff_position,
    stem_up,
    tied_over,
)
from euterpes.core.lyrics import Sung, sung
from euterpes.core.model import (
    Bar,
    Barline,
    Clef,
    ClefChange,
    Event,
    EventKind,
    OverBar,
    Score,
    Staff,
    TextMark,
    Voice,
)
from euterpes.core.pitch import Key

if TYPE_CHECKING:
    from euterpes.core.engraving.passages import Passage

DEFAULT_SHORTEST = Fraction(1, 8)
"""The common shortest note taken for a piece that has none to measure (an eighth)."""

SPRING_SPACE = 2.0
"""The spring of a column whose time to the next is the piece's common shortest note, in
increments (LilyPond's ``shortest-duration-space``)."""

SPRING_INCREMENT = 1.2
"""The room a doubling of the time to the next column adds, in staff spaces."""

SPRING_OFFSET = 0.104
"""What LilyPond's measured steps stand beyond its springs, in staff spaces."""

NATURAL_FLOOR = (
    (Fraction(1, 16), 1.804),
    (Fraction(1, 12), 1.838),
    (Fraction(1, 8), 2.104),
    (Fraction(1, 6), 2.371),
    (Fraction(3, 16), 2.604),
    (Fraction(1, 4), 3.002),
    (Fraction(3, 8), 3.704),
    (Fraction(1, 2), 4.276),
    (Fraction(3, 4), 4.977),
    (Fraction(1), 6.06),
)
"""The least room after a note of each length (LilyPond's rod), in staff spaces, however short
the piece's common shortest note; between the lengths it grows in a straight line.

SPRING_*, NATURAL_FLOOR and the rule of :func:`space` are fitted to LilyPond 2.26 by
``tools/fidelity/spacing_curve.py``; the numbers are in ``tests/fixtures/spacing/lilypond.json``."""

SMALLEST_ROOM = 1.2
GRACE_ROOM = 1.3
"""The room each grace note takes before its main note."""
GRACE_ACCIDENTAL = 0.8
"""The room more for a grace note with an accidental."""
GRACE_GAP = 0.6
"""The clear room between the last grace note (its flag and slash) and its main note."""


def lyric_width(text: str, size: float) -> float:
    """About how wide a syllable is set, in staff spaces: an average letter is half its size."""
    return len(text) * size * 0.52


ACCIDENTAL_ROOM = 1.15
DOT_ROOM = 0.5


@dataclass(frozen=True, slots=True)
class Column:
    """A moment of a bar where something starts, on any staff.

    Attributes:
        onset: The written position.
        lead: The room it needs left of the note-head centre line.
        tail: The room it needs right of that line.
        room: The room the time to the next column asks for.
    """

    onset: Fraction
    lead: float
    tail: float
    room: float
    clef: float = 0.0
    """The part of ``lead`` taken by a small clef when the clef changes here, leftmost."""
    sign: float = 0.0
    """The part of ``lead`` taken, after the clef, by a repeat sign inside the bar."""
    closing: float = 0.0
    """How wide the clef is that stands after the bar's last column, for the bar after it."""
    head: float = 0.6
    """The part of ``lead`` that is half the head of its note, or half its rest."""
    own: float = 0.6
    """The part of ``lead`` that its notes take with their accidentals, without their words."""
    grace_rooms: tuple[tuple[Fraction, float], ...] = ()
    """The rooms of the grace notes before it, from the left: how long before it, and how wide."""

    @property
    def graces(self) -> float:
        """The part of ``lead`` taken by the grace notes before it."""
        rooms = [room for _ahead, room in self.grace_rooms]
        return sum(rooms) + GRACE_GAP if rooms else 0.0

    def grace_ends(self, group: Iterable[Event]) -> dict[int, float]:
        """How far into the graces' room that of each of one voice's ends, by the event's id."""
        return {
            event.id: sum(room for time, room in self.grace_rooms if time >= ahead)
            for event, ahead in _ahead(group)
        }


@dataclass(frozen=True, slots=True)
class Placed:
    """An event with the voice and staff it is in, and its place in that voice."""

    event: Event
    staff: Staff
    voice: Voice
    index: int

    @property
    def number(self) -> int:
        """The number of its voice there: 0 where the voice has the staff to itself."""
        return self.voice.number_at(self.event)


@dataclass
class Analysis:
    """Everything about a score the layout needs before it places things."""

    score: Score
    manner: Manner = HOUSE
    """How the score's words are set."""
    shown: dict[tuple[int, int], int] = field(default_factory=dict)
    """The alteration to print before a note, by (event id, note index)."""
    courtesy: set[tuple[int, int]] = field(default_factory=set)
    """The reminders among those that the score's style prints in brackets."""
    up: dict[int, bool] = field(default_factory=dict)
    """Whether the stem of an event points up, by event id."""
    beams: list[tuple[Staff, list[Event]]] = field(default_factory=list)
    """Every group of notes joined by a beam, with its staff."""
    beamed: set[int] = field(default_factory=set)
    """The ids of the events under a beam."""
    crossing: set[int] = field(default_factory=set)
    r"""The ids of the events under a beam that runs from one staff to another
    (``\change Staff``): their stems and beam join the staves rather than crowd them."""
    columns: list[list[Column]] = field(default_factory=list)
    """The columns of each bar, by bar index."""
    shortest: Fraction = DEFAULT_SHORTEST
    """The piece's common shortest note: what the spacing of every column is measured from."""
    placed: list[Placed] = field(default_factory=list)
    """Every event, with its staff and voice."""
    _by_bar: tuple[int, dict[int, list[Placed]]] | None = field(default=None, repr=False)
    _verses: tuple[int, dict[int, int]] | None = field(default=None, repr=False)
    _sung: tuple[int, dict[int, list[Sung]]] | None = field(default=None, repr=False)
    _timed: tuple[int, dict[int, tuple[list[Placed], list[Fraction]]]] | None = field(
        default=None, repr=False
    )
    _grouped: tuple[int, dict[int, list[int]]] | None = field(default=None, repr=False)
    _over: tuple[int, list[tuple[Event, TextMark, OverBar]]] | None = field(
        default=None, repr=False
    )
    _hairpins: tuple[int, list[tuple[Placed, Placed]]] | None = field(default=None, repr=False)
    _doubled: set[tuple[int, int]] | None = field(default=None, repr=False)
    rest_places: dict[int, int] = field(default_factory=dict, repr=False)
    """Where the rests stand that were drawn, by event id
    (:func:`~euterpes.core.engraving.rest_places.rest_place`)."""
    passages: dict[tuple[int, int], Passage] = field(default_factory=dict, repr=False)
    """The music of the runs of bars that were set on a line, by the first and the last of them
    (:func:`~euterpes.core.engraving.passages.passage_of`)."""
    beam_places: dict[tuple[tuple[BeamedStem, ...], float], tuple[float, float]] = field(
        default_factory=dict, repr=False
    )
    """Where the beams already placed lie, by their stems and their span: a line that is drawn
    again as it was asks for the same ones."""

    def hairpins(self) -> list[tuple[Placed, Placed]]:
        """Each event that begins a hairpin with the one that closes it, as :attr:`placed` has them.

        A hairpin closes at the first end after it on its staff: its own voice's, another
        voice's only when its own has none. One that never closes is left out. Found once for
        the whole score, however many lines ask.
        """
        if self._hairpins is None or self._hairpins[0] != len(self.placed):
            ending: dict[int, list[Placed]] = {}
            ends = (item for item in self.placed if item.event.hairpin_end)
            for item in sorted(ends, key=lambda each: each.event.onset):
                ending.setdefault(item.staff.number, []).append(item)
            found = [
                (item, closing)
                for item in self.placed
                if item.event.hairpin_start
                and (closing := _hairpin_close(item, ending.get(item.staff.number, [])))
            ]
            self._hairpins = (len(self.placed), found)
        return self._hairpins[1]

    def over_bars(self) -> list[tuple[Event, TextMark, OverBar]]:
        r"""The marks written with ``\mark`` and the event each came with. Found once."""
        if self._over is None or self._over[0] != len(self.placed):
            found = [
                (item.event, mark, mark.over_bar)
                for item in self.placed
                for mark in item.event.texts
                if mark.over_bar is not None
            ]
            self._over = (len(self.placed), sorted(found, key=lambda each: each[2].moment))
        return self._over[1]

    def doubled(self) -> set[tuple[int, int]]:
        """The heads that another event draws, by (event id, note index). Found once.

        Voices that have one head at one place share it. The first of them draws it, or the
        first with an accidental there, if any has one. Grace notes follow each other, sharing
        none.
        """
        if self._doubled is None:
            owners: dict[_HeadKey, tuple[int, int]] = {}
            heads: list[tuple[_HeadKey, tuple[int, int]]] = []
            notes = (item for item in self.placed if item.event.kind is EventKind.NOTE)
            for item in sorted(notes, key=lambda each: each.event.onset):
                if item.event.grace:
                    continue
                for index, key in enumerate(_head_keys(item)):
                    head = item.event.id, index
                    heads.append((key, head))
                    if key not in owners or (head in self.shown and owners[key] not in self.shown):
                        owners[key] = head
            self._doubled = {head for key, head in heads if owners[key][0] != head[0]}
        return self._doubled

    def beams_of(self, ids: Iterable[int]) -> list[tuple[Staff, list[Event]]]:
        """The beam groups that hold any of these events, in the order of :attr:`beams`.

        A line asks for its own, instead of going through those of the whole score.
        """
        if self._grouped is None or self._grouped[0] != len(self.beams):
            where: dict[int, list[int]] = {}
            for index, (_staff, group) in enumerate(self.beams):
                for event in group:
                    where.setdefault(event.id, []).append(index)
            self._grouped = (len(self.beams), where)
        found = {index for each in ids for index in self._grouped[1].get(each, ())}
        return [self.beams[index] for index in sorted(found)]

    def events_between(self, staff: int, start: Fraction, end: Fraction) -> list[Placed]:
        """The events of a staff that start from ``start`` up to ``end``, by onset.

        Found by bisecting a list sorted once for the whole score, however many lines ask.
        """
        if self._timed is None or self._timed[0] != len(self.placed):
            grouped: dict[int, list[Placed]] = {}
            for item in sorted(self.placed, key=lambda each: each.event.onset):
                grouped.setdefault(item.staff.number, []).append(item)
            self._timed = (
                len(self.placed),
                {
                    number: (items, [item.event.onset for item in items])
                    for number, items in grouped.items()
                },
            )
        items, onsets = self._timed[1].get(staff, ([], []))
        return items[bisect_left(onsets, start) : bisect_left(onsets, end)]

    def verses(self) -> dict[int, int]:
        """How many verses of lyrics each staff has, by its number, over the whole score."""
        if self._verses is None or self._verses[0] != len(self.placed):
            found: dict[int, int] = {}
            for item in self.placed:
                for syllable in item.event.lyrics:
                    number = item.staff.number
                    found[number] = max(found.get(number, 0), syllable.verse + 1)
            self._verses = (len(self.placed), found)
        return self._verses[1]

    def sung(self, staff: Staff) -> list[Sung]:
        """The syllables under a staff, with the notes each is held over, by onset. Found once."""
        if self._sung is None or self._sung[0] != len(self.placed):
            self._sung = (
                len(self.placed),
                {
                    each.number: sorted(
                        (syllable for voice in each.voices for syllable in sung(voice.events)),
                        key=lambda syllable: syllable.event.onset,
                    )
                    for each in self.score.staves
                },
            )
        return self._sung[1].get(staff.number, [])

    def sung_on(self, staff: Staff) -> set[int]:
        """The ids of the notes whose syllable is held over the next ones too."""
        return {each.event.id for each in self.sung(staff) if each.held}

    def events_in(self, bar: Bar) -> Iterator[Placed]:
        """The events that start in a bar, staff by staff."""
        if self._by_bar is None or self._by_bar[0] != len(self.placed):
            starts = [each.start for each in self.score.bars]
            grouped: dict[int, list[Placed]] = {}
            for item in self.placed:
                index = bisect_right(starts, item.event.onset) - 1
                if 0 <= index < len(starts) and item.event.onset < self.score.bars[index].end:
                    grouped.setdefault(index, []).append(item)
            self._by_bar = (len(self.placed), grouped)
        return iter(self._by_bar[1].get(bar.index, ()))


_HeadKey = tuple[int, Fraction, str, int, Fraction]
"""A place where a head can stand once: staff, time, shape, height and alteration."""


def _head_keys(item: Placed) -> list[_HeadKey]:
    """The place of each head of a note."""
    event = item.event
    shape = notehead(event.duration)
    return [  # an 8va line moves where they stand
        (item.staff.number, event.onset, shape, height, Fraction(note.pitch.alter))
        for height, note in zip(positions(event, item.staff), event.notes, strict=True)
    ]


def _hairpin_close(item: Placed, ending: list[Placed]) -> Placed | None:
    """Where a hairpin begun at ``item`` ends, among its staff's ends sorted by onset.

    Its own voice's, the first in time; another voice's only when it has none.
    """
    first = bisect_right(ending, item.event.onset, key=lambda each: each.event.onset)
    later = ending[first:]
    return next((each for each in later if each.voice is item.voice), None) or next(
        iter(later), None
    )


def analyse(score: Score, manner: Manner | None = None) -> Analysis:
    """Work out accidentals, stems, beams and columns for a score.

    Its words are set in ``manner``, or in the one its file asks for (:func:`manner_of`).
    """
    analysis = Analysis(score, manner or manner_of(score))
    _place_all(analysis)
    _all_accidentals(analysis)
    analysis.shortest = common_shortest(analysis)
    analysis.columns = [_columns(analysis, bar) for bar in score.bars]
    return analysis


def turned(score: Score) -> Analysis:
    """The notes of a score with the way their stems and beams go, and nothing else worked out."""
    analysis = Analysis(score, HOUSE)
    _place_all(analysis)
    return analysis


def _place_all(analysis: Analysis) -> None:
    """Hold every event with its staff, and decide the stems and the beams."""
    for staff in analysis.score.staves:
        for voice in staff.voices:
            analysis.placed.extend(
                Placed(event, staff, voice, index) for index, event in enumerate(voice.events)
            )
    _cross_staff_beams(analysis)
    for staff in analysis.score.staves:
        _stems(analysis, staff)


_found: ContextVar[dict[tuple[int, int], tuple[Event, Staff, tuple[int, ...]]] | None] = ContextVar(
    "positions", default=None
)


@contextmanager
def positions_kept() -> Iterator[None]:
    """Work out each event's staff positions once while the block runs: a layout asks often.

    A block within another shares what that one keeps.
    """
    if _found.get() is not None:
        yield
        return
    token = _found.set({})
    try:
        yield
    finally:
        _found.reset(token)


def positions(event: Event, staff: Staff) -> list[int]:
    """The staff positions of the notes of an event, read in the clef in force where it starts.

    A note before a change of clef is read in the clef it was written under, however low or
    high it goes; the change applies from its own position on. On a staff of one line every note
    stands on the line.
    """
    if staff.rhythm:
        return [0] * len(event.notes)
    found = _found.get()
    # What is kept holds its event and staff, so no other object can take their ids meanwhile.
    kept = None if found is None else found.get((id(event), id(staff)))
    if kept is not None:
        return list(kept[2])
    clef = staff.clef_at(event.onset)
    places = [staff_position(note.pitch, clef) - 7 * event.ottava for note in event.notes]
    if found is not None:
        found[id(event), id(staff)] = (event, staff, tuple(places))
    return places


def _floor(time: Fraction) -> float:
    """The least room after a note of this length: NATURAL_FLOOR, in a straight line between."""
    table = NATURAL_FLOOR
    if time <= table[0][0]:
        return table[0][1]
    above = bisect_right(table, time, key=lambda row: row[0])
    above = min(above, len(table) - 1)  # longer than the longest: its slope goes on
    (low, near), (high, far) = table[above - 1], table[above]
    if high <= low:  # a table whose keys do not rise has no slope: take the longer's room
        return far
    return near + (far - near) * float((time - low) / (high - low))


def space(time: Fraction, shortest: Fraction = DEFAULT_SHORTEST) -> float:
    """The room the time between two columns asks for, in staff spaces.

    As LilyPond sets it: a spring that grows by one increment for each doubling of the time
    over the piece's common ``shortest`` note, kept to a floor that depends on the time alone.
    """
    if time <= 0:
        return SMALLEST_ROOM
    ratio = float(time / shortest)
    if ratio >= 1:
        spring = (SPRING_SPACE + math.log2(ratio)) * SPRING_INCREMENT
    else:  # a note shorter than the common shortest is squeezed, never below one increment
        spring = (SPRING_SPACE - 1 + ratio) * SPRING_INCREMENT
    return max(spring + SPRING_OFFSET, _floor(time), SMALLEST_ROOM)


def common_shortest(analysis: Analysis) -> Fraction:
    """The shortest note that most bars hold, as LilyPond finds it for its spacing.

    Each bar has a shortest note; the one that is the shortest of the most bars is the
    piece's, the shorter of two that tie. Grace notes do not count.
    """
    counts: dict[Fraction, int] = {}
    for bar in analysis.score.bars:
        lengths = [
            item.event.length
            for item in analysis.events_in(bar)
            if not item.event.grace and item.event.length > 0
        ]
        if lengths:
            counts[min(lengths)] = counts.get(min(lengths), 0) + 1
    return min(counts, key=lambda length: (-counts[length], length)) if counts else DEFAULT_SHORTEST


def _all_accidentals(analysis: Analysis) -> None:
    """Decide the printed accidentals: each staff's own, then the reminders of the style."""
    style = analysis.score.accidental_style
    pitched = [staff for staff in analysis.score.staves if not staff.rhythm]
    for staff in pitched:
        _accidentals(analysis, staff)
    if style.startswith("piano"):
        _reminders(analysis, pitched)
    elif style.startswith("modern"):
        for staff in pitched:
            _reminders(analysis, [staff])


def _reminders(analysis: Analysis, staves: list[Staff]) -> None:
    """Add the reminders of staves that share a memory, moment by moment."""
    notes = sorted(
        (
            item
            for item in analysis.placed
            if item.event.kind is EventKind.NOTE and any(item.staff is staff for staff in staves)
        ),
        key=lambda item: (item.event.onset, not item.event.grace),
    )
    memory = Reminders()
    bars = iter(analysis.score.bars)
    bar = next(bars, None)
    for (onset, _), together in groupby(
        notes, key=lambda item: (item.event.onset, not item.event.grace)
    ):
        while bar is not None and onset >= bar.end:
            bar = next(bars, None)
            if bar is None or not bar.goes_on:
                memory.new_bar()
        moment = list(together)  # what sounds at once does not remind of itself
        for item in moment:
            for index, note in enumerate(item.event.notes):
                place = (item.event.id, index)
                tied = tied_over(item.voice.events, item.index, note)
                if place not in analysis.shown and not tied and memory.due(note):
                    analysis.shown[place] = note.pitch.alter
                    if analysis.score.accidental_style.endswith("-cautionary"):
                        analysis.courtesy.add(place)
        for item in moment:
            for note in item.event.notes:
                memory.keep(note)


def _accidentals(analysis: Analysis, staff: Staff) -> None:
    """Decide the printed accidentals of one staff, in time order across its voices."""
    notes = sorted(
        (
            item
            for item in analysis.placed
            if item.staff is staff and item.event.kind is EventKind.NOTE
        ),
        key=lambda item: (item.event.onset, not item.event.grace, item.number),
    )
    rule = Accidentals(staff.key_at(Fraction(0)))
    bars = iter(analysis.score.bars)
    bar = next(bars, None)
    key = rule.key
    for item in notes:
        while bar is not None and item.event.onset >= bar.end:
            bar = next(bars, None)
            if bar is None or not bar.goes_on:
                rule.new_bar()
        if staff.key_at(item.event.onset) != key:
            key = staff.key_at(item.event.onset)
            rule.new_key(key)
        for index, note in enumerate(item.event.notes):
            shown = rule.shown(note, tied_over(item.voice.events, item.index, note))
            if shown is not None:
                analysis.shown[(item.event.id, index)] = shown


def _cross_staff_beams(analysis: Analysis) -> None:
    r"""The beams of a voice that ``\change Staff`` moves from one staff to another.

    The voice is followed as it was written, across the staves, so a beam begun on one staff
    ends on the other. Its stems go the way the voice asks (``\stemUp``); else the beam lies
    between the staves, the stems of the upper staff's notes down to it and the lower's up.
    """
    lanes: dict[tuple[int, int], list[Placed]] = {}
    for item in analysis.placed:
        if item.event.slur_voice:
            lanes.setdefault((item.event.slur_voice, item.number), []).append(item)
    for items in lanes.values():
        if len({item.staff.number for item in items}) < 2:
            continue
        items.sort(key=lambda item: (item.event.onset, not item.event.grace))
        moments = [(item.event.onset, item.event.grace) for item in items]
        if len(set(moments)) < len(moments):
            continue  # notes at once on both staves: not one voice moving between them
        where = {item.event.id: item.staff for item in items}
        for group in beam_groups([item.event for item in items], analysis.score):
            staves = {where[event.id].number for event in group}
            if len(staves) < 2:
                continue  # left to its staff
            asked = {event.stem for event in group if event.kind is EventKind.NOTE}
            forced = asked.pop() if len(asked) == 1 else 0
            analysis.beams.append((where[group[0].id], group))
            for event in group:
                below = where[event.id].number != min(staves)
                analysis.up[event.id] = forced > 0 if forced else below
                analysis.beamed.add(event.id)
                analysis.crossing.add(event.id)


def _stems(analysis: Analysis, staff: Staff) -> None:
    """Decide stem directions: a beam group as a whole, other notes one by one."""
    for voice in staff.voices:
        runs = [
            list(run)
            for apart, run in groupby(voice.events, key=lambda e: e.id in analysis.beamed)
            if not apart
        ]  # the notes a beam to another staff took are not beamed again
        for group in (group for run in runs for group in beam_groups(run, analysis.score)):
            places = [positions(event, staff) for event in group]
            sides = [0 if event.stem_free else voice.number_at(event) for event in group]
            asked = [
                event.stem or (0 if not side else 1 if side % 2 else -1)
                for event, side in zip(group, sides, strict=True)
            ]
            usual = stem_up([place for each in places for place in each], sides[0])
            if analysis.manner.near and not any(asked):
                usual = beam_up(places, usual)
            beams = max(beam_count(event.duration) for event in group)
            analysis.beams.append((staff, group))
            for event, up in zip(group, beam_stems(places, asked, usual, beams), strict=True):
                analysis.up[event.id] = up
                analysis.beamed.add(event.id)
        for event in voice.events:
            if event.kind is not EventKind.NOTE or event.id in analysis.up:
                continue
            number = voice.number_at(event)
            if event.grace:  # up, wherever it sits, unless it is a lower voice's
                analysis.up[event.id] = number == 0 or number % 2 == 1
            elif event.stem:
                analysis.up[event.id] = event.stem > 0
            else:
                side = 0 if event.stem_free else number
                analysis.up[event.id] = stem_up(positions(event, staff), side)


def grace_room(analysis: Analysis, event: Event) -> float:
    """The room a grace note takes, with the room of an accidental before it."""
    marked = any((event.id, index) in analysis.shown for index in range(len(event.notes)))
    return GRACE_ROOM + (GRACE_ACCIDENTAL if marked else 0.0)


def _ahead(group: Iterable[Event]) -> Iterator[tuple[Event, Fraction]]:
    """One voice's grace notes before a beat, from the last, with how long before it each begins."""
    ahead = Fraction(0)
    for event in reversed(list(group)):
        ahead += event.duration.length * event.tuplet_ratio
        yield event, ahead


def _grace_rooms(
    analysis: Analysis, items: Iterable[Placed]
) -> dict[Fraction, tuple[tuple[Fraction, float], ...]]:
    """The rooms of grace notes (:attr:`Column.grace_rooms`), by the onset they stand before.

    Those that begin together, on two staves or in two voices of one, share their room.
    """
    groups: dict[tuple[Fraction, int], list[Event]] = {}
    for item in items:
        if item.event.grace:
            groups.setdefault((item.event.onset, id(item.voice)), []).append(item.event)
    rooms: dict[Fraction, dict[Fraction, float]] = {}
    for (onset, _voice), group in groups.items():
        shared = rooms.setdefault(onset, {})
        for event, ahead in _ahead(group):
            shared[ahead] = max(shared.get(ahead, 0.0), grace_room(analysis, event))
    return {onset: tuple(sorted(shared.items(), reverse=True)) for onset, shared in rooms.items()}


def _bars_of(event: Event) -> int:
    return event.bars


def _columns(analysis: Analysis, bar: Bar) -> list[Column]:
    """The columns of one bar, with the room each needs."""
    needs: dict[Fraction, _Needs] = {}
    items = list(analysis.events_in(bar))
    for item in items:
        if not item.event.grace:
            onset, mine = item.event.onset, _needs(analysis, item)
            needs[onset] = _Needs(*map(max, needs.get(onset, mine), mine))
    leads = {onset: need.lead for onset, need in needs.items()}
    graces = _grace_rooms(analysis, items)
    for onset, rooms in graces.items():
        room = sum(room for _ahead, room in rooms)
        leads[onset] = max(leads.get(onset, 0.6), 0.6) + room + GRACE_GAP
    clefs: dict[Fraction, float] = {}
    for onset in _clef_changes_inside(analysis.score, bar):
        if onset in leads:  # room for the small clef before the notes it applies to
            clefs[onset] = _clef_change_room(analysis, onset)
            leads[onset] += clefs[onset]
    signs: dict[Fraction, float] = {}
    for onset, sign in analysis.score.inner_signs:
        if bar.start < onset < bar.end and onset in leads and analysis.score.bar_lines:
            signs[onset] = BARLINE_WIDTHS[sign] + 2 * SIGN_GAP  # room before and after the sign
            leads[onset] += signs[onset]
    onsets = sorted(leads) or [bar.start]
    ends = [*onsets[1:], bar.end]
    resting = max((item.event for item in analysis.events_in(bar)), key=_bars_of, default=None)
    if resting is not None and resting.bars > 1:  # room as for one bar, and what the rest adds
        # Nothing else is drawn there: what begins later in another voice is a spacer.
        onsets, ends = [bar.start], [bar.start + bar.length / resting.bars]
    more = more_room(resting) if resting is not None else 0.0
    closing = closing_clef(analysis.score, bar)
    return [
        Column(
            onset,
            leads.get(onset, 0.6),
            needs.get(onset, _BARE).tail,
            space(end - onset, analysis.shortest) + more,
            clefs.get(onset, 0.0),
            signs.get(onset, 0.0),
            closing if onset == onsets[-1] else 0.0,
            needs.get(onset, _BARE).head,
            needs.get(onset, _BARE).own,
            graces.get(onset, ()),
        )
        for onset, end in zip(onsets, ends, strict=True)
    ]


_ARPEGGIO_ROOM = 0.9
"""The room the wavy line of an arpeggio takes before a chord."""
_NEAR_ARPEGGIO_ROOM = {"": 1.9, "up": 1.9, "down": 1.9, "bracket": 1.6, "parenthesis": 1.6}
"""The room of its sign, by its shape, where the lines stand as LilyPond sets them: half a space
before it too."""

CLEF_CHANGE_ROOM = 2.2
"""The room a small clef takes when the clef changes inside a bar, with its gap."""
_CLEF_AIR = 2.0
"""The room before and after such a clef where the lines stand as LilyPond sets them."""

SIGN_GAP = 0.6
"""The room between a repeat sign inside a bar and the notes after it."""

_THIN = 0.16
_THICK = 0.5
_SEPARATION = 0.4
_DOTS = 0.4 + 0.16

BARLINE_WIDTHS = {
    Barline.NORMAL: _THIN,
    Barline.DOUBLE: _THIN + _SEPARATION + _THIN,
    Barline.FINAL: _THIN + _SEPARATION + _THICK,
    Barline.REPEAT_START: _THICK + _SEPARATION + _THIN + _DOTS,
    Barline.REPEAT_END: _DOTS + _THIN + _SEPARATION + _THICK,
    Barline.REPEAT_END_START: _DOTS + _THIN + _SEPARATION + _THICK + _SEPARATION + _THIN + _DOTS,
    Barline.REPEAT_END_START_THICK: _DOTS + _THICK + _SEPARATION + _THICK + _DOTS,
    Barline.INVISIBLE: 0.0,
}
"""The width each kind of bar line takes."""


def barline_strokes(kind: Barline) -> tuple[float, float]:
    """How far from where a bar line begins its strokes start and end, without its dots."""
    dots_before = _DOTS if kind.name.startswith("REPEAT_END") else 0.0
    dots_after = _DOTS if kind.name.startswith("REPEAT") and kind is not Barline.REPEAT_END else 0.0
    return dots_before, BARLINE_WIDTHS[kind] - dots_after


def barline_middle(kind: Barline) -> float:
    """How far the middle of a bar line's strokes, without its dots, is from where it begins."""
    return sum(barline_strokes(kind)) / 2


def clef_before(staff: Staff, position: Fraction) -> Clef:
    """The clef in force just before a position: what a bar line at that position closes."""
    earlier = bisect_left(staff.clefs, position, key=lambda change: change.position)
    return staff.clefs[earlier - 1].clef if earlier else staff.clef_at(position)


def clef_change_at(staff: Staff, position: Fraction) -> ClefChange | None:
    """The clef change written at exactly this position, if one is."""
    found = bisect_left(staff.clefs, position, key=lambda change: change.position)
    change = staff.clefs[found] if found < len(staff.clefs) else None
    return change if change is not None and change.position == position else None


def clef_printed(staff: Staff, position: Fraction) -> str:
    r"""The glyph of the clef a staff changes to at a position; empty where none is printed.

    One asked for by ``\set Staff.forceClef`` is as large as at the start of a line.
    """
    change = clef_change_at(staff, position)
    if change is None or staff.rhythm:
        return ""
    full, small, _line = CLEF_GLYPHS[change.clef]
    if change.forced:
        return full
    return small if change.clef != clef_before(staff, position) else ""


def begins_again(staff: Staff, position: Fraction) -> bool:
    r"""Whether a staff's lines begin again there (``\startStaff``): its clef comes after them."""
    return any(end == position for _start, end in staff.unlined)


def closing_clef(score: Score, bar: Bar) -> float:
    """How wide the clef is that ends a bar: the change to it stands before the bar line."""
    return max(
        (
            metrics.box(glyph).width
            for staff in score.staves
            if not begins_again(staff, bar.end) and (glyph := clef_printed(staff, bar.end))
        ),
        default=0.0,
    )


def key_before(staff: Staff, position: Fraction) -> Key:
    """The key in force just before a position."""
    earlier = bisect_left(staff.keys, position, key=lambda change: change.position)
    return staff.keys[earlier - 1].key if earlier else staff.key_at(position)


def _clef_change_room(analysis: Analysis, position: Fraction) -> float:
    """The room the clefs take that change at a position inside a bar."""
    if not analysis.manner.near:
        return CLEF_CHANGE_ROOM
    glyphs = [clef_printed(staff, position) for staff in analysis.score.staves]
    widest = max((metrics.box(glyph).width for glyph in glyphs if glyph), default=0.0)
    return widest + _CLEF_AIR if widest else 0.0


def _clef_changes_inside(score: Score, bar: Bar) -> set[Fraction]:
    """The positions inside a bar, not at its start, where some staff changes clef."""
    return {
        change.position
        for staff in score.staves
        for change in staff.clefs
        if bar.start < change.position < bar.end
    }


class _Needs(NamedTuple):
    """The room an event needs left and right of its column's centre line: see :class:`Column`."""

    head: float
    own: float
    lead: float
    tail: float


_BARE = _Needs(0.6, 0.6, 0.6, 0.6)
"""The room of a column with nothing in it."""


def _needs(analysis: Analysis, item: Placed) -> _Needs:
    """The room an event needs left and right of its column's centre line."""
    event = item.event
    dots = DOT_ROOM * event.duration.dots + (0.3 if event.duration.dots else 0.0)
    if event.kind is not EventKind.NOTE:
        half = (
            metrics.box(rest_glyph(event.duration)).width / 2
            if event.kind is EventKind.REST
            else 0.5
        )
        return _Needs(half, half, half, half + dots)
    head = metrics.box(notehead(event.duration)).width
    up = analysis.up[event.id]
    far = any(second_sides(positions(event, item.staff), up))
    accidentals = sum(1 for index in range(len(event.notes)) if (event.id, index) in analysis.shown)
    lead = head / 2 + min(accidentals, 3) * ACCIDENTAL_ROOM + (head if far and not up else 0.0)
    if "arpeggio" in event.articulations:
        near = analysis.manner.near
        lead += _NEAR_ARPEGGIO_ROOM[event.arpeggio_shape] if near else _ARPEGGIO_ROOM
    own = lead
    tail = head / 2 + (head if far and up else 0.0) + dots
    flag = flag_glyph(event.duration, up) if has_stem(event.duration) else None
    if flag is not None and up and event.id not in analysis.beamed:
        tail += metrics.box(flag).width
    if event.lyrics:  # a syllable needs its own width under the note, half on either side
        size = analysis.manner.lyrics
        wide = max(lyric_width(syllable.text, size) for syllable in event.lyrics)
        before = wide / 2 + 0.3
        if analysis.manner.near and event.id in analysis.sung_on(item.staff):
            before = head / 2  # it begins at the left of its note
        lead, tail = max(lead, before), max(tail, wide + 0.6 - before)
    return _Needs(head / 2, own, lead, tail)
