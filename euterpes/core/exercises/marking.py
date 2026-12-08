"""Marking a dictation: the answer written down against the melody, six ways, each on its own.

Each way gives a share from 0 to 1, worth its share of :data:`POINTS_OF`, and the points add up
to 100:

- **Intervals** (20): the steps from each note to the next, in semitones, wherever the tune starts.
  A melody written a tone too high has every interval right.
- **Pitch** (20): the notes themselves, in the right octave.
- **Rhythm** (20): where each note begins and how long it sounds, a tie joining its notes.
- **Articulation** (15): staccato, accents and the other marks on the notes.
- **Dynamics** (10): the dynamic on each note: the same word at the same moment.
- **Rests and ties** (15): the rests where they are written, and the notes tied.

The pitches, the intervals and the marks are compared in order, whatever the rhythm: note by
note when the answer has as many notes as the melody, and otherwise along the longest run the
two have in common, so a missing or extra note costs only itself. The rhythm is compared in
time, whatever the pitches. Only the first staff of each score is read, its top note in a chord.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import pairwise

from euterpes.core.model import EventKind, Score

DIMENSIONS = ("intervals", "pitch", "rhythm", "articulation", "dynamics", "rests")
"""The ways an answer is marked, in the order they are shown."""

POINTS_OF: dict[str, int] = {
    "intervals": 20,
    "pitch": 20,
    "rhythm": 20,
    "articulation": 15,
    "dynamics": 10,
    "rests": 15,
}
"""What each way is worth; together they make 100."""


@dataclass(frozen=True, slots=True)
class Sounded:
    """A note as it is heard: tied notes are one.

    Attributes:
        onset: Where it begins, in whole notes from the start.
        length: How long it sounds, in whole notes.
        pitch: Its MIDI number.
        articulations: The marks on it, such as ``staccato``.
        dynamic: The dynamic on it, such as ``mf``; empty for none.
        event_ids: The written events it is made of, the one it begins with first.
    """

    onset: Fraction
    length: Fraction
    pitch: int
    articulations: frozenset[str]
    event_ids: tuple[int, ...]
    dynamic: str = ""


@dataclass(frozen=True, slots=True)
class Line:
    """What is marked of a staff.

    Attributes:
        notes: The notes as heard, in order.
        rests: Each rest's onset and length.
        ties: The onsets of the notes tied to the next one.
    """

    notes: tuple[Sounded, ...]
    rests: tuple[tuple[Fraction, Fraction], ...]
    ties: tuple[Fraction, ...]


def line(score: Score, staff: int = 0) -> Line:
    """The notes, rests and ties of one staff of a score; empty if it has no such staff."""
    if staff >= len(score.staves):
        return Line((), (), ())
    events = sorted(
        (
            event
            for voice in score.staves[staff].voices
            for event in voice.events
            if not event.grace and event.kind is not EventKind.SKIP
        ),
        key=lambda event: event.onset,
    )
    notes: list[Sounded] = []
    rests: list[tuple[Fraction, Fraction]] = []
    ties: list[Fraction] = []
    tied = False
    for event in events:
        if event.kind is not EventKind.NOTE:
            rests.append((event.onset, event.length))
            tied = False
            continue
        pitch = max(note.pitch.midi for note in event.notes)
        before = notes[-1] if notes else None
        if tied and before is not None and before.pitch == pitch:
            notes[-1] = Sounded(
                before.onset,
                before.length + event.length,
                pitch,
                before.articulations,
                (*before.event_ids, event.id),
                before.dynamic,
            )
        else:
            notes.append(
                Sounded(
                    event.onset,
                    event.length,
                    pitch,
                    frozenset(event.articulations),
                    (event.id,),
                    event.dynamic,
                )
            )
        tied = any(note.tie for note in event.notes)
        if tied:
            ties.append(event.onset)
    return Line(tuple(notes), tuple(rests), tuple(ties))


@dataclass(frozen=True, slots=True)
class Marking:
    """How an answer went, each way from 0 to 1.

    Attributes:
        intervals: The steps between the notes.
        pitch: The notes' own pitches.
        rhythm: Where the notes begin and how long they last.
        articulation: The marks on the notes.
        dynamics: The dynamics on the notes.
        rests: The rests and the ties.
        right: The melody's notes the answer has at the right pitch and moment, by event id.
    """

    intervals: float = 0.0
    pitch: float = 0.0
    rhythm: float = 0.0
    articulation: float = 0.0
    dynamics: float = 0.0
    rests: float = 0.0
    right: frozenset[int] = frozenset()

    def share(self, dimension: str) -> float:
        """The share of one of the :data:`DIMENSIONS`."""
        return float(getattr(self, dimension))

    def points(self, dimension: str) -> int:
        """The points of one of the :data:`DIMENSIONS`, out of :data:`POINTS_OF`."""
        return round(self.share(dimension) * POINTS_OF[dimension])

    @property
    def total(self) -> int:
        """The points of every way together, out of :attr:`maximum`."""
        return sum(self.points(dimension) for dimension in DIMENSIONS)

    @property
    def maximum(self) -> int:
        """The most points an answer can have."""
        return sum(POINTS_OF.values())


def mark(melody: Score, answer: Score, first_given: bool = False) -> Marking:
    """Mark the first staff of ``answer`` against the first staff of ``melody``.

    With ``first_given`` the answer staff was handed out with the melody's first note on it:
    that note, whatever stands in its place, and the step from it are left out of the marks,
    so only what was written earns points. It still counts among the notes :attr:`Marking.right`.
    An answer without a note of its own has nothing right.
    """
    wanted, given = line(melody), line(answer)
    heard = {(note.onset, note.pitch) for note in given.notes}
    right = frozenset(
        event_id
        for note in wanted.notes
        if (note.onset, note.pitch) in heard
        for event_id in note.event_ids
    )
    if first_given and wanted.notes:
        start = wanted.notes[0].onset
        wanted = replace(wanted, notes=wanted.notes[1:])
        given = replace(given, notes=tuple(note for note in given.notes if note.onset != start))
    if not given.notes and (wanted.notes or not first_given):  # a lone given note: all done
        return Marking(right=right)
    return Marking(
        intervals=_intervals(wanted.notes, given.notes),
        pitch=_alike([note.pitch for note in wanted.notes], [note.pitch for note in given.notes]),
        rhythm=_rhythm(wanted.notes, given.notes),
        articulation=_marks(wanted.notes, given.notes, _articulations),
        dynamics=_marks(wanted.notes, given.notes, _dynamics),
        rests=_rests_and_ties(wanted, given),
        right=right,
    )


def _share(matched: int, wanted: int, given: int) -> float:
    """What share of the larger count matched; all of it when neither has any."""
    larger = max(wanted, given)
    return matched / larger if larger else 1.0


def _common(first: Sequence[int], second: Sequence[int]) -> int:
    """The length of the longest run of values both have in order, not necessarily together."""
    previous = [0] * (len(second) + 1)
    for value in first:
        current = [0]
        for index, other in enumerate(second):
            current.append(
                previous[index] + 1 if value == other else max(previous[index + 1], current[index])
            )
        previous = current
    return previous[-1]


def _alike(wanted: Sequence[int], given: Sequence[int]) -> float:
    """How alike two runs of values are: one by one when as long, else by their common run."""
    if len(wanted) == len(given):
        matched = sum(first == second for first, second in zip(wanted, given, strict=True))
    else:
        matched = _common(wanted, given)
    return _share(matched, len(wanted), len(given))


def _intervals(wanted: Sequence[Sounded], given: Sequence[Sounded]) -> float:
    """The steps from note to note, compared in order: a transposed answer has them all."""
    steps = [after.pitch - before.pitch for before, after in pairwise(wanted)]
    found = [after.pitch - before.pitch for before, after in pairwise(given)]
    return _alike(steps, found)


def _rhythm(wanted: Sequence[Sounded], given: Sequence[Sounded]) -> float:
    """Half for each note begun at the right moment, half for its right length there."""
    lengths = {note.onset: note.length for note in given}
    begun = [note for note in wanted if note.onset in lengths]
    held = [note for note in begun if lengths[note.onset] == note.length]
    return _share(len(begun) + len(held), 2 * len(wanted), 2 * len(given))


def _articulations(note: Sounded) -> frozenset[str]:
    return note.articulations


def _dynamics(note: Sounded) -> frozenset[str]:
    return frozenset({note.dynamic} - {""})


def _marks(
    wanted: Sequence[Sounded], given: Sequence[Sounded], pick: Callable[[Sounded], frozenset[str]]
) -> float:
    """The marks on the notes: note by note when there are as many, else at the same moment."""
    if len(wanted) == len(given):
        pairs = list(zip(wanted, given, strict=True))
    else:
        at = {note.onset: note for note in given}
        pairs = [(note, at[note.onset]) for note in wanted if note.onset in at]
    matched = sum(len(pick(first) & pick(second)) for first, second in pairs)
    expected = sum(len(pick(note)) for note in wanted)
    found = sum(len(pick(note)) for note in given)
    if not expected and not found:
        return _coverage(wanted, given)
    return _share(matched, expected, found)


def _coverage(wanted: Sequence[Sounded], given: Sequence[Sounded]) -> float:
    """Where there is nothing of a kind to mark, the share of the notes begun at their moment.

    A melody without a staccato gives no points for leaving staccatos out of an empty answer:
    they follow the notes the answer has where the melody has them.
    """
    onsets = {note.onset for note in given}
    return _share(sum(note.onset in onsets for note in wanted), len(wanted), len(given))


def _rests_and_ties(wanted: Line, given: Line) -> float:
    """The rests, each where and as long as it is written, and the ties, where they begin."""
    expected = {("rest", *rest) for rest in wanted.rests} | {("tie", at) for at in wanted.ties}
    found = {("rest", *rest) for rest in given.rests} | {("tie", at) for at in given.ties}
    if not expected and not found:
        return _coverage(wanted.notes, given.notes)
    return _share(len(expected & found), len(expected), len(found))
