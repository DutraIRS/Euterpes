"""The notes the player is expected to play, taken from the written notes of a score."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass

from euterpes.core.playback import PlayedNote

CHORD_SPREAD = 0.03
"""Notes due within this many seconds of the first note of a chord belong to that chord."""


@dataclass(frozen=True, slots=True)
class Expected:
    """One note the player should play.

    Attributes:
        start: When it is due, in performance seconds at the written tempo.
        pitch: Its MIDI number.
        event_id: The written event it comes from.
        end: When it should be let go, or None when that is not known.
        ornament: The pitches the player may strike on it as often as they like until its end:
            those of its trill, mordent or tremolo. Empty for a plain note.
    """

    start: float
    pitch: int
    event_id: int
    end: float | None = None
    ornament: frozenset[int] = frozenset()


@dataclass(frozen=True, slots=True)
class Chord:
    """Expected notes that are due together: a single note, or a chord across voices and staves.

    Attributes:
        start: When the chord is due.
        notes: Its notes, at least one.
    """

    start: float
    notes: tuple[Expected, ...]

    @property
    def pitches(self) -> frozenset[int]:
        """The MIDI numbers to play."""
        return frozenset(note.pitch for note in self.notes)

    @property
    def event_ids(self) -> frozenset[int]:
        """The written events the chord comes from."""
        return frozenset(note.event_id for note in self.notes)


def expected_notes(notes: Sequence[PlayedNote], staves: Collection[int]) -> tuple[Expected, ...]:
    """The notes of the chosen staves, in the order they are due, lowest first.

    Args:
        notes: The score's :func:`~euterpes.core.playback.written_notes`: an ornament played out
            would ask for each of its quick notes.
        staves: The numbers of the staves to play.
    """
    chosen = (
        Expected(note.start, note.pitch, note.event_id, note.end, note.ornament)
        for note in notes
        if note.staff in staves
    )
    return tuple(sorted(chosen, key=lambda note: (note.start, note.pitch)))


def chords(expected: Sequence[Expected], spread: float = CHORD_SPREAD) -> tuple[Chord, ...]:
    """Expected notes grouped into what is due together, in order.

    The notes of a rolled chord are due together too, however far the roll spreads them.
    """
    groups: list[list[Expected]] = []
    for note in sorted(expected, key=lambda item: (item.start, item.pitch)):
        if groups and (note.start - groups[-1][0].start <= spread or _rolled(groups[-1], note)):
            groups[-1].append(note)
        else:
            groups.append([note])
    return tuple(Chord(group[0].start, tuple(group)) for group in groups)


def _rolled(group: Sequence[Expected], note: Expected) -> bool:
    """Whether ``note`` is one more note of a chord in ``group``, not the chord played again."""
    same = [other.pitch for other in group if other.event_id == note.event_id]
    return bool(same) and note.pitch not in same
