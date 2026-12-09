"""Notes played live, turned into a score the way an imported MIDI file is.

A :class:`Take` holds keys pressed and released, in seconds counted from the first beat of the
first bar. :func:`take_to_score` puts them on the beat grid of the tempo they were played
against and then notates them with the MIDI importer's own machinery: chords from notes that
start together, two staves when both hands play, ties across bar lines and rests. The key
signature is guessed from the notes.
"""

from __future__ import annotations

import math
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

_MAJOR_DEGREES = frozenset({0, 2, 4, 5, 7, 9, 11})
_MINOR_DEGREES = frozenset({0, 2, 3, 5, 7, 8, 9, 10, 11})  # with the raised sixth and seventh
_LEADING_NOTE = 11

# What guess_key adds to or takes from a correlation (which lies between -1 and 1).
_OUTSIDE = 0.8  # for all the notes being outside the key
_UNUSED = 0.08  # for each sharp or flat of the signature never played
_SIMPLER = 0.002
_DOUBTFUL_MINOR = 0.2
_ENDS_ON = 0.12
_BEGINS_ON = 0.03

_TOGETHER = 0.1
"""Notes beginning this close, in seconds, are one chord, whose lowest note names it."""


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


def guess_key(
    pitches: Sequence[tuple[int, float]], first: int | None = None, last: int | None = None
) -> Key:
    """The key that best fits pitches, each with a weight such as its length.

    Compares the weight of each pitch class with the Krumhansl-Kessler profiles of every major
    and minor key. A short tune says too little for that alone, so each key is also judged by:

    - the notes outside it, which count against it;
    - the sharps or flats of its signature that no note uses;
    - for a minor key, whether it is ended on or its leading note is played;
    - whether it is the key of the ``last`` note, and a little of the ``first``.

    Nothing played gives C major.
    """
    weights = [0.0] * 12
    for pitch, weight in pitches:
        weights[pitch % 12] += weight
    total = sum(weights)
    if not total:
        return Key(0)
    best = (-math.inf, Key(0))
    for tonic in range(12):
        for profile, minor in ((_MAJOR_PROFILE, False), (_MINOR_PROFILE, True)):
            rotated = [weights[(tonic + degree) % 12] for degree in range(12)]
            fifths = _MAJOR_FIFTHS[(tonic + 3) % 12] if minor else _MAJOR_FIFTHS[tonic]
            inside = _MINOR_DEGREES if minor else _MAJOR_DEGREES
            outside = sum(w for degree, w in enumerate(rotated) if degree not in inside)
            score = _correlation(rotated, profile)
            score -= _OUTSIDE * outside / total
            score -= _UNUSED * sum(not weights[altered] for altered in _altered(fifths))
            score -= _SIMPLER * abs(fifths)  # between two that fit as well
            ends_here = last is not None and last % 12 == tonic
            if minor and not ends_here and not rotated[_LEADING_NOTE]:
                score -= _DOUBTFUL_MINOR
            if ends_here:
                score += _ENDS_ON
            if first is not None and first % 12 == tonic:
                score += _BEGINS_ON
            if score > best[0]:
                best = (score, Key(fifths, "minor" if minor else "major"))
    return best[1]


def _altered(fifths: int) -> list[int]:
    """The pitch classes a key signature raises or lowers to."""
    if fifths >= 0:
        return [(6 + 7 * index) % 12 for index in range(fifths)]  # F sharp first
    return [(10 + 5 * index) % 12 for index in range(-fifths)]  # B flat first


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
    opening = min(note.start for note in take.notes)
    closing = max(note.start for note in take.notes)
    chosen = key or guess_key(
        [(note.pitch, max(note.end - note.start, 0.05)) for note in take.notes],
        first=min(note.pitch for note in take.notes if note.start - opening <= _TOGETHER),
        last=min(note.pitch for note in take.notes if closing - note.start <= _TOGETHER),
    )
    midi = MidiFile(TICKS_PER_BEAT, raw, tempo, time, chosen.fifths, chosen.mode == "minor", title)
    return notate(midi, grid)
