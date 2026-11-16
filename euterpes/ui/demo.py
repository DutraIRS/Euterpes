"""A demo melody for when the LilyPond reader is not available yet.

The window must always show something, even before ``euterpes.core.lilypond.document``
exists, so this builds one small score by hand, in the same spirit as the tests'
builders. It is temporary scaffolding and goes away once the reader always imports.
"""

from __future__ import annotations

from fractions import Fraction

from euterpes.core.bars import build_bars
from euterpes.core.duration import Duration
from euterpes.core.model import (
    DEFAULT_TIME,
    Clef,
    ClefChange,
    Event,
    EventKind,
    KeyChange,
    Note,
    Score,
    Section,
    Staff,
    TimeChange,
    Voice,
)
from euterpes.core.pitch import C_MAJOR, Pitch

DEMO_LY = """\\version "2.24.0"
\\header { title = "Euterpes demo" }
\\score {
  \\new Staff \\relative {
    \\time 4/4
    c'4 d e f | g2 e | f4 g a b | c'1 |
  }
}
"""
"""Shown in the editor when there is nothing better; parsed for real when possible."""

_LOG2 = {1: 0, 2: 1, 4: 2, 8: 3}
"""Denominator of a note value to its power of two: a crotchet is 1/4, log2 2."""


def _note(index: int, name: str, octave: int, denominator: int, position: Fraction) -> Event:
    """One note event at ``position``, a plain ``1/denominator`` note value."""
    return Event(
        id=index,
        kind=EventKind.NOTE,
        onset=position,
        length=Fraction(1, denominator),
        duration=Duration(log2=_LOG2[denominator]),
        notes=(Note(Pitch.parse(f"{name}{octave}")),),
    )


def _voice(spec: str, number: int = 0) -> Voice:
    """A voice from words of the form ``c4/4``: letter, octave, note-value denominator."""
    events: list[Event] = []
    position = Fraction(0)
    for index, word in enumerate(spec.split()):
        name_octave, _, denominator_text = word.partition("/")
        denominator = int(denominator_text)
        events.append(_note(index, name_octave[0], int(name_octave[1:]), denominator, position))
        position += Fraction(1, denominator)
    return Voice(number, tuple(events))


def demo_score() -> Score:
    """A four-bar C-major melody on one treble staff at 4/4."""
    voice = _voice("c4/4 d4/4 e4/4 f4/4 g4/2 e4/2 f4/4 g4/4 a4/4 b4/4 c5/1")
    length = voice.events[-1].end
    times = (TimeChange(Fraction(0), DEFAULT_TIME),)
    staff = Staff(
        number=0,
        voices=(voice,),
        clefs=(ClefChange(Fraction(0), Clef.TREBLE),),
        keys=(KeyChange(Fraction(0), C_MAJOR),),
    )
    return Score(
        staves=(staff,),
        times=times,
        bars=build_bars(times, length),
        play_order=(Section(Fraction(0), length),),
        header=(("title", "Euterpes demo"),),
    )
