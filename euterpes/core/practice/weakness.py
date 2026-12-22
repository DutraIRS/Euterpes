"""Where practice goes wrong: features of each note, counts per kind, and long-term statistics.

Only counts are kept: how many notes of each kind were tried and how many went wrong, in all and
bar by bar. Nothing about when, what was played or what the piece is called. The statistics are
bounded: old counts are halved once they pass a limit, so they follow how the player is doing
now and never grow without end.

A note went wrong when it was played with a wrong pitch or not at all. Early and late notes are
timing, not pitch, and are not counted here.
"""

from __future__ import annotations

import hashlib
from bisect import bisect_right
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any

from euterpes.core.model import Clef, Event, EventKind, Score, Staff
from euterpes.core.pitch import Pitch
from euterpes.core.practice.judging import Verdict, worse

LEAP = "leap"
ACCIDENTAL = "accidental"
DOTTED = "dotted"
SYNCOPATED = "syncopated"
FAST = "fast"
LEDGER = "ledger"
CHORD = "chord"
EARLY = "early"
LATE = "late"
"""Counted as kinds, though not features of a note: of those played, how many were early or late."""
KEY_PREFIX = "key:"
"""Key signatures are kinds of their own: ``key:-3`` is three flats."""

LEAP_STEPS = 5
"""The least distance in staff steps that counts as a leap: a sixth."""
FAST_LENGTH = Fraction(1, 16)
"""Notes this short or shorter are fast passages."""
CHORD_SIZE = 3
"""Events with this many pitches or more are chords."""

MAX_NOTES = 4000
"""When the notes counted pass this, every count is halved."""
MAX_RUNS = 60
"""When the runs counted pass this, every count is halved."""
MAX_BARS = 400
"""The most bars of one piece that keep a record; those with fewest slips are dropped."""

_BOTTOM_LINE = {
    Clef.TREBLE: Pitch(2, 0, 4).diatonic,
    Clef.BASS: Pitch(4, 0, 2).diatonic,
    Clef.ALTO: Pitch(3, 0, 3).diatonic,
    Clef.TENOR: Pitch(1, 0, 3).diatonic,
    Clef.TREBLE_8VB: Pitch(2, 0, 3).diatonic,
    Clef.SOPRANO: Pitch(0, 0, 4).diatonic,
    Clef.MEZZOSOPRANO: Pitch(5, 0, 3).diatonic,
    Clef.BARITONE: Pitch(6, 0, 2).diatonic,
}
_STAFF_STEPS = 8
"""Steps from the bottom line of a staff to its top line."""

_FAILED = (Verdict.WRONG, Verdict.MISSED)


@dataclass(frozen=True, slots=True)
class Tally:
    """How many notes were tried, and how many of them went wrong."""

    notes: int = 0
    errors: int = 0

    @property
    def rate(self) -> float:
        """The share that went wrong, from 0 to 1."""
        return self.errors / self.notes if self.notes else 0.0

    def __add__(self, other: Tally) -> Tally:
        return Tally(self.notes + other.notes, self.errors + other.errors)

    def __sub__(self, other: Tally) -> Tally:
        return Tally(max(self.notes - other.notes, 0), max(self.errors - other.errors, 0))

    def halved(self) -> Tally:
        """Half the counts, rounded down."""
        return Tally(self.notes // 2, self.errors // 2)


@dataclass(frozen=True, slots=True)
class BarRecord:
    """What happened in one bar of one staff over the runs.

    Attributes:
        runs: In how many runs the bar was played.
        bad_runs: In how many of them something went wrong in it.
        tally: The notes of the bar, and the ones that went wrong.
    """

    runs: int = 0
    bad_runs: int = 0
    tally: Tally = Tally()

    def __add__(self, other: BarRecord) -> BarRecord:
        return BarRecord(
            self.runs + other.runs, self.bad_runs + other.bad_runs, self.tally + other.tally
        )

    def halved(self) -> BarRecord:
        """Half the counts, rounded down."""
        return BarRecord(self.runs // 2, self.bad_runs // 2, self.tally.halved())


@dataclass(frozen=True, slots=True)
class Stats:
    """Counts of what went wrong, over one or many runs.

    Attributes:
        runs: How many runs are counted.
        total: Every note of those runs.
        kinds: The counts of each kind of note (see the constants of this module).
        bars: The counts of each bar, by staff number and printed bar number. Empty in the
            statistics over all pieces, where bar numbers mean nothing.
    """

    runs: int = 0
    total: Tally = Tally()
    kinds: Mapping[str, Tally] = field(default_factory=dict)
    bars: Mapping[tuple[int, int], BarRecord] = field(default_factory=dict)

    def to_mapping(self) -> dict[str, Any]:
        """Plain values for JSON."""
        return {
            "runs": self.runs,
            "total": [self.total.notes, self.total.errors],
            "kinds": {name: [t.notes, t.errors] for name, t in self.kinds.items()},
            "bars": {
                f"{staff}:{number}": [r.runs, r.bad_runs, r.tally.notes, r.tally.errors]
                for (staff, number), r in self.bars.items()
            },
        }

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> Stats:
        """Read what :meth:`to_mapping` wrote, and bound it.

        Raises:
            ValueError: If the data is not shaped like statistics.
        """
        try:
            kinds = {str(name): _tally(pair) for name, pair in dict(data["kinds"]).items()}
            bars = {_bar_key(key): _record(row) for key, row in dict(data["bars"]).items()}
            stats = cls(_count(data["runs"]), _tally(data["total"]), kinds, bars)
        except (KeyError, TypeError, AttributeError) as error:
            raise ValueError(f"not practice statistics: {error}") from error
        return stats.bounded()

    def bounded(self) -> Stats:
        """These statistics with old counts halved if they have grown past the limits."""
        stats = self
        while stats.total.notes > MAX_NOTES or stats.runs > MAX_RUNS:
            stats = stats._halved()
        if len(stats.bars) > MAX_BARS:
            keep = sorted(stats.bars.items(), key=lambda item: -item[1].tally.errors)[:MAX_BARS]
            stats = Stats(stats.runs, stats.total, stats.kinds, dict(keep))
        return stats

    def _halved(self) -> Stats:
        return Stats(
            self.runs // 2,
            self.total.halved(),
            {name: tally.halved() for name, tally in self.kinds.items()},
            {key: record.halved() for key, record in self.bars.items() if record.runs > 1},
        )

    def merge(self, other: Stats) -> Stats:
        """The counts of both, bounded."""
        kinds = {
            name: self.kinds.get(name, Tally()) + other.kinds.get(name, Tally())
            for name in self.kinds.keys() | other.kinds.keys()
        }
        bars = {
            key: self.bars.get(key, BarRecord()) + other.bars.get(key, BarRecord())
            for key in self.bars.keys() | other.bars.keys()
        }
        return Stats(self.runs + other.runs, self.total + other.total, kinds, bars).bounded()

    def without_bars(self) -> Stats:
        """The same counts without the bars, for statistics over many pieces."""
        return Stats(self.runs, self.total, self.kinds)


def _count(value: Any) -> int:
    number = int(value)
    if number < 0:
        raise ValueError("a count cannot be negative")
    return number


def _tally(pair: Any) -> Tally:
    notes, errors = (_count(item) for item in pair)
    return Tally(notes, min(errors, notes))


def _record(row: Any) -> BarRecord:
    runs, bad, notes, errors = (_count(item) for item in row)
    return BarRecord(runs, min(bad, runs), Tally(notes, min(errors, notes)))


def _bar_key(text: str) -> tuple[int, int]:
    staff, number = text.split(":")
    return int(staff), int(number)


# Features of notes ------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class NoteFeatures:
    """What makes an event easy or hard.

    Attributes:
        staff: The number of its staff.
        bar: The printed number of its bar.
        kinds: Which kinds of note it is (the constants of this module).
    """

    staff: int
    bar: int
    kinds: frozenset[str]


def piece_key(score: Score) -> str:
    """A name for a piece made of its notes only: not its title, file name or place."""
    digest = hashlib.sha256()
    for staff in score.staves:
        digest.update(f"|staff {staff.number}".encode())
        for voice in staff.voices:
            for event in voice.events:
                pitches = ",".join(str(note.pitch.midi) for note in event.notes)
                digest.update(f"|{event.onset}:{event.length}:{pitches}".encode())
    return digest.hexdigest()[:16]


def features(score: Score) -> dict[int, NoteFeatures]:
    """The features of every note event of a score, by event id."""
    starts = [bar.start for bar in score.bars]
    found: dict[int, NoteFeatures] = {}
    for staff in score.staves:
        for voice in staff.voices:
            before: Event | None = None
            for event in voice.events:
                if event.kind is EventKind.NOTE and not event.grace:
                    number = _bar_number(score, starts, event.onset)
                    kinds = _kinds(score, staff, event, before)
                    found[event.id] = NoteFeatures(staff.number, number, kinds)
                before = event
    return found


def _bar_number(score: Score, starts: list[Fraction], position: Fraction) -> int:
    index = max(bisect_right(starts, position) - 1, 0)
    return score.bars[index].number if score.bars else 0


def _kinds(score: Score, staff: Staff, event: Event, before: Event | None) -> frozenset[str]:
    key = staff.key_at(event.onset)
    clef = staff.clef_at(event.onset)
    traits = {
        LEAP: _leaps(event, before),
        ACCIDENTAL: any(n.pitch.alter != key.alteration(n.pitch.step) for n in event.notes),
        DOTTED: bool(event.duration.dots),
        SYNCOPATED: _syncopated(score, event),
        FAST: event.length <= FAST_LENGTH,
        LEDGER: any(_on_ledger(note.pitch, clef) for note in event.notes),
        CHORD: len(event.notes) >= CHORD_SIZE,
    }
    kinds = {kind for kind, found in traits.items() if found}
    if key.fifths:
        kinds.add(f"{KEY_PREFIX}{key.fifths}")
    return frozenset(kinds)


def _leaps(event: Event, before: Event | None) -> bool:
    """Whether the top note is a leap from the top note just before it."""
    if before is None or before.kind is not EventKind.NOTE:
        return False
    top, previous = (max(n.pitch.diatonic for n in each.notes) for each in (event, before))
    return abs(top - previous) >= LEAP_STEPS


def _syncopated(score: Score, event: Event) -> bool:
    """Whether the event starts off the beat and lasts at least a beat."""
    time = score.time_at(event.onset)
    beat = Fraction(1, time.denominator)
    if time.numerator % 3 == 0 and time.numerator > 3:
        beat *= 3
    bar = score.bar_at(event.onset)
    start = bar.start if bar is not None else Fraction(0)
    return (event.onset - start) % beat != 0 and event.length >= beat


def _on_ledger(pitch: Pitch, clef: Clef) -> bool:
    height = pitch.diatonic - _BOTTOM_LINE[clef]
    return height <= -2 or height >= _STAFF_STEPS + 2


# Counting a run ---------------------------------------------------------------------------------


def analyse(score: Score, verdicts: Iterable[tuple[int, Verdict]]) -> Stats:
    """The counts of one run: ``verdicts`` are the verdicts of events, the worst of each used.

    Events the score does not have as notes, such as those of an older reading of the text, are
    ignored.
    """
    worst: dict[int, Verdict] = {}
    for event_id, verdict in verdicts:
        before = worst.get(event_id)
        worst[event_id] = verdict if before is None else worse(before, verdict)
    known = features(score)
    total = Tally()
    kinds: dict[str, Tally] = {}
    bar_tallies: dict[tuple[int, int], Tally] = {}
    for event_id, verdict in worst.items():
        note = known.get(event_id)
        if note is None:
            continue
        one = Tally(1, int(verdict in _FAILED))
        total += one
        for kind in note.kinds:
            kinds[kind] = kinds.get(kind, Tally()) + one
        if verdict not in _FAILED:  # a note that was played, and when
            for kind, off in ((EARLY, Verdict.EARLY), (LATE, Verdict.LATE)):
                kinds[kind] = kinds.get(kind, Tally()) + Tally(1, int(verdict is off))
        place = (note.staff, note.bar)
        bar_tallies[place] = bar_tallies.get(place, Tally()) + one
    bars = {
        place: BarRecord(1, int(tally.errors > 0), tally) for place, tally in bar_tallies.items()
    }
    return Stats(int(total.notes > 0), total, kinds, bars)
