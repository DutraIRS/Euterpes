"""A few bars of rhythm to play: random, in a time signature, with note values fit for a level.

A bar is filled beat by beat with *cells*: a crotchet, two quavers, a dotted crotchet and a
quaver over two beats, and so on, the harder ones from a higher level. A cell never crosses the
middle of a bar of four or the 3 + 2 of a bar of five unless it fills whole halves, so the beats
stay easy to see. A rhythm never begins with a rest, and two cells that begin with a rest never
follow each other, so no bar is silent. The dictation's melodies (:mod:`.dictation`) are made
with the same cells and written with the same :func:`lilypond_text`, in other clefs.
"""

from __future__ import annotations

import random
from collections.abc import Sequence
from dataclasses import dataclass, replace
from fractions import Fraction

from euterpes.core.lilypond.words import key_text, pitch_text
from euterpes.core.pitch import Key, Pitch

LEVELS = (1, 2, 3, 4, 5, 6)
"""The levels, from the easiest."""

RHYTHM_PITCH = Pitch(6, 0, 4)
"""The pitch a rhythm is written on: B4, the middle line of the treble staff."""

TEMPOS = {1: 80, 2: 80, 3: 76, 4: 72, 5: 66, 6: 60}
"""The beats a minute each level is played at, unless another tempo is asked for."""

_SIMPLE_METERS = ((2, 4), (3, 4), (4, 4))
_METERS = {
    1: _SIMPLE_METERS,
    2: _SIMPLE_METERS,
    3: _SIMPLE_METERS,
    4: (*_SIMPLE_METERS, (6, 8)),
    5: (*_SIMPLE_METERS, (6, 8), (5, 4)),
    6: (*_SIMPLE_METERS, (6, 8), (5, 4), (9, 8), (12, 8)),
}

TIES_FROM = 6
"""The first level whose rhythms tie a note over the bar line."""

_LENGTH_TEXT = {
    Fraction(1): "1",
    Fraction(3, 4): "2.",
    Fraction(1, 2): "2",
    Fraction(3, 8): "4.",
    Fraction(1, 4): "4",
    Fraction(3, 16): "8.",
    Fraction(1, 8): "8",
    Fraction(1, 16): "16",
}
"""How LilyPond writes each length a cell can hold."""

_ARTICULATION_TEXT = {"staccato": "-.", "accent": "->", "tenuto": "--"}


@dataclass(frozen=True, slots=True)
class Meter:
    """A time signature.

    Attributes:
        beats: The upper number.
        unit: The lower number.
    """

    beats: int
    unit: int

    @property
    def length(self) -> Fraction:
        """How long a bar is, in whole notes."""
        return Fraction(self.beats, self.unit)

    @property
    def compound(self) -> bool:
        """Whether the beat is a dotted note, as in 6/8."""
        return self.unit == 8 and self.beats % 3 == 0

    @property
    def beat(self) -> Fraction:
        """How long a beat is, in whole notes: a dotted crotchet in 6/8."""
        return Fraction(3 if self.compound else 1, self.unit)

    @property
    def pulses(self) -> int:
        """How many beats a bar has: two in 6/8."""
        return self.beats // 3 if self.compound else self.beats

    @property
    def groups(self) -> tuple[int, ...]:
        """How the beats of a bar group: 2 + 2 in 4/4, 3 + 2 in 5/4, one group otherwise."""
        return {4: (2, 2), 5: (3, 2)}.get(self.pulses, (self.pulses,))

    def __str__(self) -> str:
        return f"{self.beats}/{self.unit}"


def meters(level: int) -> tuple[Meter, ...]:
    """The time signatures a level chooses from: 2/4, 3/4 and 4/4, then 6/8, then 5/4."""
    return tuple(Meter(beats, unit) for beats, unit in _METERS[level_of(level)])


def level_of(level: int) -> int:
    """A level kept within :data:`LEVELS`."""
    return min(max(level, LEVELS[0]), LEVELS[-1])


@dataclass(frozen=True, slots=True)
class Value:
    """A note or a rest.

    Attributes:
        length: How long it lasts, in whole notes.
        pitch: The note's pitch, or None for a rest.
        tie: Whether the note is tied to the next one.
        articulation: ``staccato``, ``accent`` or ``tenuto``; empty for none.
        dynamic: A dynamic mark on the note, such as ``mf``; empty for none.
    """

    length: Fraction
    pitch: Pitch | None = None
    tie: bool = False
    articulation: str = ""
    dynamic: str = ""

    @property
    def rest(self) -> bool:
        """Whether it is a rest."""
        return self.pitch is None


@dataclass(frozen=True, slots=True)
class _Cell:
    """What fills one or more beats.

    Attributes:
        level: The first level that uses it.
        weight: How often it is chosen, against the others that fit.
        span: How many beats it fills.
        values: Its lengths in whole notes, negative for a rest.
    """

    level: int
    weight: int
    span: int
    values: tuple[Fraction, ...]

    @property
    def opens_with_rest(self) -> bool:
        return self.values[0] < 0

    @property
    def closes_with_rest(self) -> bool:
        return self.values[-1] < 0


def _cell(level: int, weight: int, span: int, *lengths: str) -> _Cell:
    return _Cell(level, weight, span, tuple(Fraction(length) for length in lengths))


_SIMPLE = (
    _cell(1, 6, 1, "1/4"),
    _cell(1, 3, 2, "1/2"),
    _cell(2, 1, 1, "-1/4"),
    _cell(2, 1, 4, "1"),
    _cell(2, 1, 3, "3/4"),
    _cell(3, 5, 1, "1/8", "1/8"),
    _cell(4, 2, 2, "3/8", "1/8"),
    _cell(4, 1, 1, "-1/8", "1/8"),
    _cell(5, 2, 1, "1/16", "1/16", "1/16", "1/16"),
    _cell(5, 2, 1, "1/8", "1/16", "1/16"),
    _cell(5, 2, 1, "1/16", "1/16", "1/8"),
    _cell(5, 2, 1, "3/16", "1/16"),
    _cell(5, 1, 2, "1/8", "1/4", "1/8"),
    _cell(6, 2, 1, "1/16", "1/8", "1/16"),
    _cell(6, 1, 1, "1/16", "3/16"),
    _cell(6, 1, 1, "-1/16", "1/16", "1/8"),
)
"""The cells of a bar whose beat is a crotchet."""

_COMPOUND = (
    _cell(1, 5, 1, "1/4", "1/8"),
    _cell(1, 4, 1, "1/8", "1/8", "1/8"),
    _cell(1, 3, 1, "3/8"),
    _cell(1, 1, 2, "3/4"),
    _cell(1, 1, 1, "-3/8"),
    _cell(5, 2, 1, "1/8", "1/4"),
    _cell(5, 2, 1, "1/16", "1/16", "1/8", "1/8"),
    _cell(5, 2, 1, "3/16", "1/16", "1/8"),
    _cell(5, 1, 1, "1/8", "-1/8", "1/8"),
    _cell(6, 1, 1, "1/16", "1/16", "1/16", "1/16", "1/8"),
    _cell(6, 1, 1, "1/8", "1/16", "1/16", "1/8"),
)
"""The cells of a bar whose beat is a dotted crotchet. The plainest are open to every level:
6/8 itself comes at level 4 (:func:`meters`), but a level asked for it still fills its bars."""


def _fits(cell: _Cell, start: int, stop: int, meter: Meter) -> bool:
    """Whether a cell may begin at beat ``start`` of a bar and end by beat ``stop``.

    It must stay inside one group of beats, or begin at a group and fill whole groups.
    """
    end = start + cell.span
    if end > stop:
        return False
    edges = [0]
    for size in meter.groups:
        edges.append(edges[-1] + size)
    group = max(edge for edge in edges if edge <= start)
    following = min(edge for edge in edges if edge > start)
    return end <= following or (start == group and end in edges)


@dataclass(frozen=True, slots=True)
class Filler:
    """Fills beats with cells of a level.

    Attributes:
        meter: The time signature.
        level: Which cells may be used.
        rests: Whether cells with rests may be used.
    """

    meter: Meter
    level: int
    rests: bool = True

    def fill(
        self, rng: random.Random, start: int, stop: int, after_rest: bool
    ) -> tuple[list[Fraction], bool]:
        """Lengths for the beats from ``start`` to ``stop`` of a bar, negative for rests.

        ``after_rest`` says the music before ends in a rest (or has not begun), so the first
        cell begins with a note. Returns the lengths and whether they end in a rest.
        """
        cells = _COMPOUND if self.meter.compound else _SIMPLE
        level = level_of(self.level)
        found: list[Fraction] = []
        beat = start
        while beat < stop:
            choices = [
                cell
                for cell in cells
                if cell.level <= level
                and _fits(cell, beat, stop, self.meter)
                and (self.rests or not any(value < 0 for value in cell.values))
                and not (after_rest and cell.opens_with_rest)
            ]
            chosen = rng.choices(choices, weights=[cell.weight for cell in choices])[0]
            scale = self.meter.beat / (Fraction(3, 8) if self.meter.compound else Fraction(1, 4))
            found += [value * scale for value in chosen.values]
            after_rest = chosen.closes_with_rest
            beat += chosen.span
        return found, after_rest


@dataclass(frozen=True, slots=True)
class Rhythm:
    """Bars of rhythm on one pitch.

    Attributes:
        meter: The time signature.
        tempo: Beats a minute.
        bars: The notes and rests of each bar.
    """

    meter: Meter
    tempo: int
    bars: tuple[tuple[Value, ...], ...]

    @property
    def notes(self) -> int:
        """How many notes there are to play."""
        return sum(not value.rest for bar in self.bars for value in bar)

    def text(self) -> str:
        """The rhythm as a LilyPond score."""
        return lilypond_text(self.meter, self.tempo, self.bars)


def rhythm(
    level: int,
    bars: int = 4,
    seed: int | None = None,
    meter: Meter | None = None,
    tempo: int | None = None,
) -> Rhythm:
    """A random rhythm of ``bars`` bars at a level, shaped as a phrase (:mod:`.phrase`).

    Args:
        level: 1 has crotchets and minims; 2 adds crotchet rests, dotted minims and
            semibreves; 3 adds quavers; 4 dotted crotchets, quaver rests and 6/8; 5
            semiquavers, syncopation and 5/4; 6 ties over the bar line, 9/8 and 12/8.
        bars: How many bars, at least one.
        seed: The same seed makes the same rhythm.
        meter: The time signature; a random one of the level's when None.
        tempo: Beats a minute; the level's own when None.
    """
    from euterpes.core.exercises.phrase import phrase_lengths  # it builds on this module

    rng = random.Random(seed)
    level = level_of(level)
    chosen = meter or rng.choice(meters(level))
    _plan, lengths = phrase_lengths(rng, chosen, level, bars)
    found = [[_value(length, RHYTHM_PITCH) for length in bar] for bar in lengths]
    if level >= TIES_FROM:
        tie_over_a_bar_line(rng, found)
    return Rhythm(chosen, tempo or TEMPOS[level], tuple(tuple(bar) for bar in found))


def tie_over_a_bar_line(rng: random.Random, bars: list[list[Value]]) -> None:
    """Tie the last note of one bar to the first of the next, of the same pitch, now and then.

    The last bar, which closes the phrase, is left as it is, and so is the step before its last
    note, which a tie would change to the pitch before it.
    """
    notes = [(n, i) for n, bar in enumerate(bars) for i, value in enumerate(bar) if not value.rest]
    homeward = set(notes[-2:])
    for number in range(len(bars) - 2):
        last, first = bars[number][-1], bars[number + 1][0]
        if last.rest or first.rest or (number + 1, 0) in homeward or rng.random() > 0.4:
            continue
        bars[number][-1] = replace(last, tie=True)
        bars[number + 1][0] = replace(first, pitch=last.pitch)
        return


def writable(length: Fraction) -> bool:
    """Whether a length is written as one note, dotted or not."""
    return length in _LENGTH_TEXT


def _value(length: Fraction, pitch: Pitch) -> Value:
    """A note of ``pitch``, or a rest when the length is negative."""
    return Value(-length) if length < 0 else Value(length, pitch)


def length_text(length: Fraction) -> str:
    """How LilyPond writes a length: ``4.`` for a dotted crotchet."""
    return _LENGTH_TEXT[length]


def value_text(value: Value) -> str:
    r"""How LilyPond writes a note or a rest, in absolute pitches: ``fis''8\mf-.~``."""
    if value.pitch is None:
        return "r" + length_text(value.length)
    name = pitch_text(value.pitch, value.pitch.octave - 3)
    marks = _ARTICULATION_TEXT.get(value.articulation, "")
    dynamic = "\\" + value.dynamic if value.dynamic else ""
    return name + length_text(value.length) + dynamic + marks + ("~" if value.tie else "")


def lilypond_text(
    meter: Meter,
    tempo: int,
    bars: Sequence[Sequence[Value]],
    key: Key | None = None,
    clef: str = "treble",
) -> str:
    """A score of one staff in LilyPond, in ``clef`` as LilyPond names it, with a final bar line."""
    unit = "4." if meter.compound else str(meter.unit)
    lines = ['\\version "2.26.0"', "", "{", f"  \\clef {clef}"]
    if key is not None:
        lines.append(f"  {key_text(key)}")
    lines += [f"  \\time {meter}", f"  \\tempo {unit} = {tempo}"]
    lines += ["  " + " ".join(value_text(value) for value in bar) + " |" for bar in bars]
    lines += ['  \\bar "|."', "}", ""]
    return "\n".join(lines)
