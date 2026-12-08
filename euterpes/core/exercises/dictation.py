"""A short melody, in a key, at a level, in a clef: to write down by ear, or to play at sight.

Its bars are a phrase (:mod:`.phrase`): a bar, the same again a little changed, another, and a
close on a held note, from :mod:`.rhythm`'s cells (rests only from level 2). The tune walks the
scale mostly by step, with leaps that grow with the level, inside the range a clef's staff holds
comfortably (:data:`RANGES`); a bar that comes again brings its notes back, the same or as a
sequence. It begins on the tonic, the third or the fifth, a half close rests on the dominant, and
it ends on the tonic, reached by step. Level 3 adds minor keys, a tie over a bar line, staccato,
accents and dynamics.
"""

from __future__ import annotations

import random
from collections.abc import Iterator
from dataclasses import dataclass, replace
from fractions import Fraction

from euterpes.core.exercises.phrase import kept_part, phrase_lengths
from euterpes.core.exercises.rhythm import (
    Meter,
    Value,
    level_of,
    lilypond_text,
    meters,
)
from euterpes.core.lilypond.words import tonic_of
from euterpes.core.pitch import Key, Pitch

_KEYS = {
    1: ((0, "major"), (1, "major"), (-1, "major")),
    2: ((0, "major"), (1, "major"), (-1, "major"), (2, "major"), (-2, "major")),
    3: (
        (0, "major"),
        (1, "major"),
        (-1, "major"),
        (2, "major"),
        (-2, "major"),
        (3, "major"),
        (-3, "major"),
        (0, "minor"),
        (1, "minor"),
        (-1, "minor"),
    ),
}
"""The keys of each level, as (sharps or minus flats, mode): C, G and F major first."""

_STEPS = {
    1: ((0, 1), (1, 8), (-1, 8), (2, 2), (-2, 2)),
    2: ((0, 1), (1, 7), (-1, 7), (2, 3), (-2, 3), (3, 1), (-3, 1), (4, 1), (-4, 1)),
    3: (
        (0, 1),
        (1, 6),
        (-1, 6),
        (2, 3),
        (-2, 3),
        (3, 2),
        (-3, 2),
        (4, 2),
        (-4, 2),
        (5, 1),
        (-5, 1),
        (7, 1),
        (-7, 1),
    ),
}
"""The moves from note to note of each level, in steps of the scale, with their weights."""

LOWEST = Pitch(0, 0, 4).diatonic
HIGHEST = Pitch(5, 0, 5).diatonic
"""The range of a melody in the treble clef, as heights on the staff: C4 to A5."""

RANGES: dict[str, tuple[int, int]] = {
    "treble": (LOWEST, HIGHEST),
    "bass": (Pitch(2, 0, 2).diatonic, Pitch(0, 0, 4).diatonic),  # E2 to C4
    "alto": (Pitch(1, 0, 3).diatonic, Pitch(6, 0, 4).diatonic),  # D3 to B4
}
"""The clefs a melody can be written in, as LilyPond names them, and each one's range: a ledger
line below the staff to one above it, so every note is read without counting far."""

DYNAMICS = ("pp", "p", "mp", "mf", "f", "ff")
"""The dynamic marks, from softest to loudest; a melody moves one or two steps at a time."""

DICTATION_TEMPOS = {1: 72, 2: 72, 3: 80}
"""The beats a minute each level is played at."""

SIGHT_TEMPOS = {1: 60, 2: 66, 3: 72}
"""The beats a minute sight-reading plays each level at, unless another tempo is chosen."""


@dataclass(frozen=True, slots=True)
class Melody:
    """A melody on one staff.

    Attributes:
        key: The key signature, and the key the tune is in.
        meter: The time signature.
        tempo: Beats a minute.
        bars: The notes and rests of each bar.
        clef: The clef it is written in, as LilyPond names it.
    """

    key: Key
    meter: Meter
    tempo: int
    bars: tuple[tuple[Value, ...], ...]
    clef: str = "treble"

    @property
    def first(self) -> Value:
        """The first note."""
        return next(value for bar in self.bars for value in bar if not value.rest)

    def text(self) -> str:
        """The melody as a LilyPond score."""
        return lilypond_text(self.meter, self.tempo, self.bars, self.key, self.clef)

    def answer_sheet(self, first_note: bool = True) -> str:
        """A score to write the answer in: the same clef, key, time and tempo, bars of rests.

        With ``first_note`` the first note is written, as a dictation usually gives it.
        """
        bars: list[tuple[Value, ...]] = []
        length, compound = self.meter.length, self.meter.compound
        for number, bar in enumerate(self.bars):
            if number == 0 and first_note:
                given = replace(bar[0], tie=False, articulation="", dynamic="")
                bars.append((given, *rests(given.length, length, compound)))
            else:
                bars.append(rests(Fraction(0), length, compound))
        return lilypond_text(self.meter, self.tempo, bars, self.key, self.clef)


_REST_LENGTHS = tuple(
    Fraction(text) for text in ("1", "3/4", "1/2", "3/8", "1/4", "3/16", "1/8", "1/16")
)


def rests(start: Fraction, end: Fraction, compound: bool = False) -> tuple[Value, ...]:
    """Rests that fill a bar from ``start`` to ``end`` (in whole notes from its beginning).

    Each rest is the longest that begins on a multiple of its own length, as rests are written;
    a dotted rest fills a bar of three crotchets, or a beat of a ``compound`` bar such as 6/8.
    """
    found: list[Value] = []
    at = start
    while at < end:
        length = next(
            length
            for length in _REST_LENGTHS
            if at + length <= end and _rest_fits(at, length, end, compound)
        )
        found.append(Value(length))
        at += length
    return tuple(found)


def _rest_fits(at: Fraction, length: Fraction, end: Fraction, compound: bool) -> bool:
    """Whether a rest of ``length`` may begin at ``at`` of a bar ``end`` long."""
    beat = Fraction(3, 8)
    if length.numerator == 1:
        inside_beat = at % beat + length <= beat
        return at % length == 0 and (inside_beat or not compound)
    if compound:
        return length in (beat, 2 * beat) and at % beat == 0
    return length == Fraction(3, 4) and at == 0 and end == length


def _scale_pitch(key: Key, tonic: Pitch, degree: int) -> Pitch:
    """The pitch ``degree`` steps of the scale above the tonic (below when negative).

    In a minor key the seventh is raised, as the harmonic minor scale has it.
    """
    height = tonic.diatonic + degree
    step = height % 7
    alter = key.alteration(step)
    if key.mode == "minor" and degree % 7 == 6:
        alter += 1
    return Pitch.from_diatonic(height, alter)


def melody(
    level: int,
    bars: int = 4,
    seed: int | None = None,
    meter: Meter | None = None,
    key: Key | None = None,
    clef: str = "treble",
) -> Melody:
    """A random melody of ``bars`` bars at a level.

    Args:
        level: 1 moves mostly by step in C, G or F major; 2 adds leaps to a fifth, D and B flat
            major, rests, quavers and 6/8; 3 adds wider leaps, minor keys, ties, staccato,
            accents and dynamics.
        bars: How many bars, at least one.
        seed: The same seed makes the same melody.
        meter: The time signature; a random one of the level's when None.
        key: The key; a random one of the level's when None.
        clef: The clef it is written in (:data:`RANGES`); the treble clef when None is given.
    """
    rng = random.Random(seed)
    level = level_of(level)
    chosen_meter = meter or rng.choice([found for found in meters(level) if found.pulses != 5])
    if key is None:
        fifths, mode = rng.choice(_KEYS[level])
        key = Key(fifths, mode)
    shape, lengths = phrase_lengths(rng, chosen_meter, level, max(bars, 1), rests=level >= 2)
    tonic = tonic_of(key)
    low, high = (bound - tonic.diatonic for bound in RANGES[clef])
    degrees = _degrees(rng, level, shape, lengths, chosen_meter, (low, high))
    pitches = iter(_scale_pitch(key, tonic, degree) for degree in degrees)
    found = [[_note(length, pitches) for length in bar] for bar in lengths]
    if level >= 3:
        _tie_over_a_bar_line(rng, found)
        _articulate(rng, found)
        _dynamics(rng, found)
    bars_made = tuple(tuple(bar) for bar in found)
    return Melody(key, chosen_meter, DICTATION_TEMPOS[level], bars_made, clef)


def _note(length: Fraction, pitches: Iterator[Pitch]) -> Value:
    """A note of the next pitch, or a rest when the length is negative."""
    if length < 0:
        return Value(-length)
    return Value(length, next(pitches))


def _kept_notes(bar: list[Fraction], source: list[Fraction], meter: Meter) -> int:
    """How many notes a varied bar keeps of its source's: those of the first group of beats.

    Only as many as the two rhythms share, so a note kept is a note of the same length.
    """
    kept = 0
    for mine, theirs in zip(bar, kept_part(source, meter) or [], strict=False):
        if mine != theirs:
            break
        kept += mine > 0
    return kept


@dataclass(slots=True)
class _Tune:
    """The steps of the scale a melody's notes take, worked out bar by bar along its plan."""

    rng: random.Random
    level: int
    low: int
    high: int

    @property
    def widest(self) -> int:
        """The widest a tune leaps into a bar that comes again."""
        return max(4, max(move for move, _weight in _STEPS[self.level]))

    def walk(self, previous: int | None) -> int:
        """The next note: a start the first time, then a move of the level, inside the range."""
        if previous is None:
            starts = [d for d in (0, 2, 4, -7, -5, -3) if self.low <= d <= self.high]
            return self.rng.choice(starts)
        allowed = [
            (move, weight)
            for move, weight in _STEPS[self.level]
            if self.low <= previous + move <= self.high
        ]
        moves = [move for move, _weight in allowed]
        weights = [weight for _move, weight in allowed]
        move: int = self.rng.choices(moves, weights)[0]
        return previous + move

    def fits(self, notes: list[int], previous: int | None) -> bool:
        """Whether notes stay in the range and begin within a leap of the note before."""
        inside = all(self.low <= degree <= self.high for degree in notes)
        return inside and (previous is None or abs(notes[0] - previous) <= self.widest)

    def again(self, source: list[int], previous: int | None) -> list[int]:
        """A bar's notes once more: the same half the time, else a step or two away."""
        shifts = [0] if self.rng.random() < 0.5 else []
        shifts += self.rng.sample([1, -1, 2, -2], 4)
        for shift in shifts:
            moved = [degree + shift for degree in source]
            if self.fits(moved, previous):
                return moved
        return []

    def half_close(self, notes: list[int], previous: int | None) -> None:
        """End a bar on the dominant nearest to the note before the last."""
        dominants = [height for height in (4, -3, 11) if self.low <= height <= self.high]
        reference = notes[-2] if len(notes) > 1 else previous
        if dominants and reference is not None:
            notes[-1] = min(dominants, key=lambda height: abs(height - reference))


def _degrees(
    rng: random.Random,
    level: int,
    shape: str,
    lengths: list[list[Fraction]],
    meter: Meter,
    span: tuple[int, int],
) -> list[int]:
    """Steps of the scale above the tonic for every note, kept within ``span``.

    The tune follows the phrase's plan (:mod:`.phrase`): a bar that comes again comes with its
    notes, the same or a step higher or lower as a sequence; a varied bar keeps the notes of its
    first group of beats; a half close ends on the dominant. The close comes home to the tonic
    by step: the last free note chooses the tonic nearest to it, and the note before the tonic
    is the step between them, above it or below it.
    """
    low, high = span
    tune = _Tune(rng, level, low, high)
    degrees: list[int] = []
    made: dict[str, tuple[list[int], list[Fraction]]] = {}
    for letter, bar in zip(shape, lengths, strict=True):
        count = sum(1 for length in bar if length > 0)
        previous = degrees[-1] if degrees else None
        notes: list[int] = []
        if letter in made and len(made[letter][0]) == count:
            notes = tune.again(made[letter][0], previous)
        elif letter.islower() and letter.upper() in made:
            source, rhythm = made[letter.upper()]
            kept = source[: _kept_notes(bar, rhythm, meter)]
            if kept and tune.fits(kept, previous):
                notes = list(kept)
        while len(notes) < count:
            notes.append(tune.walk(notes[-1] if notes else previous))
        if letter == "H" and notes:
            tune.half_close(notes, previous)
        if letter not in "HZ" and letter not in made:
            made[letter] = (notes, bar)
        degrees += notes
    count = len(degrees)
    if not count:
        return [0]
    free = degrees[-3] if count >= 3 else degrees[0]  # one note alone is the tonic in range too
    homes = [height for height in (0, 7, -7) if low <= height <= high]
    home = min(homes, key=lambda height: abs(height - free))
    degrees[-1] = home
    if count >= 3:
        before = home + (1 if free > home else -1)
        degrees[-2] = before if low <= before <= high else 2 * home - before
    return degrees


def _dynamics(rng: random.Random, bars: list[list[Value]]) -> None:
    """Put a dynamic on the first note and change it a third of the way and two thirds of the way.

    The places are fixed by the melody's length, so the marks never crowd together; which
    dynamics they are is drawn. A rest, a note tied from the one before and the last note are
    left alone, as the melody's articulation leaves them.
    """
    places, tied = [], False
    for number, bar in enumerate(bars):
        for index, value in enumerate(bar):
            final = number == len(bars) - 1 and index == len(bar) - 1
            if not value.rest and not tied and not final:
                places.append((number, index))
            tied = value.tie
    if not places:  # a single note held to the end: the last note, left plain
        return
    third = len(places) // 3
    chosen = list(dict.fromkeys([places[0], places[third], places[2 * third]]))
    loudness = rng.randrange(len(DYNAMICS))
    for number, index in chosen:
        bars[number][index] = replace(bars[number][index], dynamic=DYNAMICS[loudness])
        step = rng.choice((-2, -1, 1, 2))
        moved = loudness + step
        loudness = moved if 0 <= moved < len(DYNAMICS) else loudness - step


def _tie_over_a_bar_line(rng: random.Random, bars: list[list[Value]]) -> None:
    """Tie the last note of one bar to the same pitch at the start of the next, now and then.

    The last bar, which brings the tune home, is left as it is, and so is the step before the
    tonic, which a tie would change to the pitch before it.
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


def _articulate(rng: random.Random, bars: list[list[Value]]) -> None:
    """Put staccato on some short notes and an accent on a few others, never on a tie.

    The last note, held to the end, is left plain.
    """
    tied_from = False
    for number, bar in enumerate(bars):
        for index, value in enumerate(bar):
            final = number == len(bars) - 1 and index == len(bar) - 1
            skip = value.rest or value.tie or tied_from or final
            tied_from = value.tie
            if skip:
                continue
            chance = rng.random()
            if value.length <= Fraction(1, 4) and chance < 0.15:
                bar[index] = replace(value, articulation="staccato")
            elif chance > 0.93:
                bar[index] = replace(value, articulation="accent")
