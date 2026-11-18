"""Notes played live, turned into a score the way an imported MIDI file is.

A :class:`Take` holds keys pressed and released, in seconds counted from the first beat of the
first bar. :func:`take_to_score` puts them on the beat grid of the tempo they were played
against and then notates them with the MIDI importer's own machinery: chords from notes that
start together, two staves when both hands play, ties across bar lines and rests. The key
signature is guessed from the notes.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.importers.midi import GRID, MidiFile, RawNote, notate
from euterpes.core.model import Score, TimeSignature
from euterpes.core.pitch import Key

MAX_SECONDS = 20 * 60
"""The longest recording kept, in seconds: twenty minutes."""

MAX_NOTES = 50_000
"""The most notes kept in one take."""

GRIDS = (Fraction(1, 8), Fraction(1, 16), Fraction(1, 32))
"""The note values a recording can be placed on: quavers, semiquavers and demisemiquavers."""

TICKS_PER_BEAT = 960
_MAJOR_PROFILE = (6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88)
_MINOR_PROFILE = (6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17)
_MAJOR_FIFTHS = (0, -5, 2, -3, 4, -1, 6, 1, -4, 3, -2, 5)
"""The key signature of the major key on each pitch class, C first."""


@dataclass(frozen=True, slots=True)
class TakenNote:
    """A key held while recording.

    Attributes:
        pitch: The MIDI number.
        start: When it was pressed, in seconds from the first beat of the first bar.
        end: When it was released, in seconds from the same moment.
        velocity: How hard it was pressed, 1 to 127.
    """

    pitch: int
    start: float
    end: float
    velocity: int


@dataclass(frozen=True, slots=True)
class Take:
    """What was played: notes in seconds from the first beat, in the order they began.

    Attributes:
        notes: The notes played.
        truncated: Whether playing went on after a limit and the rest was dropped.
    """

    notes: tuple[TakenNote, ...]
    truncated: bool = False


def beat_seconds(tempo: float, time: TimeSignature) -> float:
    """The length of one metronome beat, a note of the time signature's lower number.

    ``tempo`` is in crotchets a minute, as a tempo mark is written.
    """
    return 60.0 / tempo * 4 / time.denominator


def guess_key(pitches: Sequence[tuple[int, float]]) -> Key:
    """The key that best fits pitches, each with a weight such as its length.

    Compares the weight of each pitch class with the Krumhansl-Kessler profiles of every major
    and minor key and takes the one that correlates best. Nothing played gives C major.
    """
    weights = [0.0] * 12
    for pitch, weight in pitches:
        weights[pitch % 12] += weight
    if not any(weights):
        return Key(0)
    best = (-2.0, Key(0))
    for tonic in range(12):
        for profile, minor in ((_MAJOR_PROFILE, False), (_MINOR_PROFILE, True)):
            rotated = [weights[(tonic + degree) % 12] for degree in range(12)]
            score = _correlation(rotated, profile)
            if score > best[0]:
                fifths = _MAJOR_FIFTHS[(tonic + 3) % 12] if minor else _MAJOR_FIFTHS[tonic]
                best = (score, Key(fifths, "minor" if minor else "major"))
    return best[1]


def _correlation(first: Sequence[float], second: Sequence[float]) -> float:
    mean_a, mean_b = sum(first) / len(first), sum(second) / len(second)
    top = sum((a - mean_a) * (b - mean_b) for a, b in zip(first, second, strict=True))
    bottom = (sum((a - mean_a) ** 2 for a in first) * sum((b - mean_b) ** 2 for b in second)) ** 0.5
    return top / bottom if bottom else 0.0


def take_to_score(
    take: Take,
    tempo: float,
    time: TimeSignature,
    grid: Fraction = GRID,
    key: Key | None = None,
    title: str = "",
) -> Score:
    """Notate a take against the tempo it was played to.

    Args:
        take: The notes played.
        tempo: Crotchets a minute of the metronome it was played with.
        time: The time signature of the bars.
        grid: The note value positions are rounded to.
        key: The key signature, or None to guess it from the notes.
        title: A title for the score, if any.

    Raises:
        ValueError: If the take has no notes.
    """
    if not take.notes:
        raise ValueError("nothing was played")
    to_ticks = tempo / 60 * TICKS_PER_BEAT
    raw = [
        RawNote(
            max(round(note.start * to_ticks), 0),
            max(round(note.end * to_ticks), round(note.start * to_ticks)),
            note.pitch,
            note.velocity,
            0,
            0,
        )
        for note in take.notes
    ]
    chosen = key or guess_key(
        [(note.pitch, max(note.end - note.start, 0.05)) for note in take.notes]
    )
    midi = MidiFile(TICKS_PER_BEAT, raw, tempo, time, chosen.fifths, chosen.mode == "minor", title)
    return notate(midi, grid)
