"""Hand-built scores, for tests that must not depend on the LilyPond reader.

``melody`` reads a compact notation, one event per word:

- ``C4:1/4``        a note and its length as a fraction of a whole note
- ``C4+E4+G4:1/2``  a chord
- ``r:1/4``         a rest
- ``s:1/4``         a skip
- ``C4:1/4~``       a note tied to the next one
- ``C4:1/12``       a triplet quaver: a length with no plain note value becomes a triplet

Example::

    score(staff(melody("C4:1/4 D4:1/4 E4:1/2")), time=(4, 4), tempo=120)
"""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
from pathlib import Path

from euterpes.core.bars import build_bars
from euterpes.core.duration import Duration
from euterpes.core.model import (
    Clef,
    ClefChange,
    Event,
    EventKind,
    KeyChange,
    Note,
    Score,
    Section,
    Staff,
    StaffGroup,
    TempoMark,
    TimeChange,
    TimeSignature,
    Tuplet,
    Voice,
)
from euterpes.core.pitch import C_MAJOR, Key, Pitch

_TRIPLET = Fraction(2, 3)


def melody(spec: str, *, voice: int = 0, start: Fraction | int = 0) -> Voice:
    """A voice from the compact notation of this module, starting at ``start``."""
    events: list[Event] = []
    position = Fraction(start)
    for index, word in enumerate(spec.split()):
        event = _event(word, index, position)
        events.append(event)
        position = event.end
    return Voice(voice, tuple(events))


def staff(
    *voices: Voice,
    number: int = 0,
    clef: Clef = Clef.TREBLE,
    key: Key = C_MAJOR,
    name: str = "",
) -> Staff:
    """A staff holding ``voices``, with one clef and one key for the whole piece."""
    return Staff(
        number=number,
        name=name,
        voices=voices,
        clefs=(ClefChange(Fraction(0), clef),),
        keys=(KeyChange(Fraction(0), key),),
    )


def score(
    *staves: Staff,
    time: tuple[int, int] = (4, 4),
    tempo: float | None = None,
    partial: Fraction | None = None,
    play_order: tuple[Section, ...] | None = None,
    groups: tuple[StaffGroup, ...] = (),
    header: tuple[tuple[str, str], ...] = (),
) -> Score:
    """A score from staves. Event ids are renumbered so that they are unique in the score.

    Args:
        staves: The staves, top to bottom. Their ``number`` is set from their place here.
        time: The time signature of the whole piece.
        tempo: Crotchets per minute, or None for the default tempo.
        partial: The length of a pickup bar, if any.
        play_order: The sections in play order, or None for one pass through the piece.
        groups: Braces and brackets.
        header: Header fields.
    """
    numbered = _renumber(staves)
    length = max((event.end for st in numbered for v in st.voices for event in v.events), default=0)
    times = (TimeChange(Fraction(0), TimeSignature(*time)),)
    tempos = () if tempo is None else (TempoMark(Fraction(0), Fraction(1, 4), float(tempo)),)
    return Score(
        staves=numbered,
        groups=groups,
        times=times,
        tempos=tempos,
        bars=build_bars(times, Fraction(length), partial),
        play_order=play_order or (Section(Fraction(0), Fraction(length)),),
        header=header,
    )


def simple_score(spec: str, **options) -> Score:
    """A score with one staff and one voice, from the compact notation."""
    return score(staff(melody(spec)), **options)


def _event(word: str, index: int, position: Fraction) -> Event:
    tie = word.endswith("~")
    names, _, length_text = word.rstrip("~").partition(":")
    length = Fraction(length_text)
    duration, tuplet = Duration.from_length(length), None
    if duration is None:
        duration = Duration.from_length(length / _TRIPLET)
        if duration is None or duration.dots:
            raise ValueError(f"no note value lasts {length}: {word!r}")
        tuplet = Tuplet(id=index // 3, numerator=3, denominator=2)
    kind = {"r": EventKind.REST, "s": EventKind.SKIP}.get(names, EventKind.NOTE)
    notes = ()
    if kind is EventKind.NOTE:
        notes = tuple(Note(Pitch.parse(name), tie=tie) for name in names.split("+"))
    return Event(index, kind, position, length, duration, notes, (tuplet,) if tuplet else ())


def _renumber(staves: tuple[Staff, ...]) -> tuple[Staff, ...]:
    next_id = 0
    result = []
    for number, st in enumerate(staves):
        voices = []
        for voice in st.voices:
            events = []
            for event in voice.events:
                events.append(replace(event, id=next_id))
                next_id += 1
            voices.append(replace(voice, events=tuple(events)))
        result.append(replace(st, number=number, voices=tuple(voices)))
    return tuple(result)


MINUET = Path(__file__).parent / "fixtures" / "scores" / "minuet.ly"
"""Petzold's Minuet in G for two staves: the piano score many tests work on."""


def minuet() -> str:
    """The text of the two-staff Minuet in G."""
    return MINUET.read_text(encoding="utf-8")
