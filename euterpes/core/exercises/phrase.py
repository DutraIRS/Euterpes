"""The shape of a short phrase: which bars repeat, which answer, and where it comes to rest.

Random bars one after another sound like noise; music says something, says it again a little
changed, goes somewhere else and comes home. Each length of exercise has a plan, one letter a
bar (:data:`PLANS`):

- an upper-case letter is a bar of its own the first time, and the same bar again later;
- the lower-case letter is that bar varied: its first group of beats kept, the rest new (and
  that variation again, the next time the letter comes);
- ``H`` is a half close, a bar that ends on a note of a beat or more, half way;
- ``Z`` is the close, a bar whose last note is held (:data:`FINAL_BEATS`).

The rhythm game, sight-reading and dictation all make their bars this way, so each exercise is
a phrase that can be heard, remembered and read.
"""

from __future__ import annotations

import random
from fractions import Fraction

from euterpes.core.exercises.rhythm import Filler, Meter, writable

PLANS = {
    1: "Z",
    2: "AZ",
    3: "AaZ",
    4: "AaBZ",
    5: "AaBbZ",
    6: "AaHAaZ",
    7: "AaBHAaZ",
    8: "AaBHAaBZ",
}
"""The plan of a phrase of each number of bars, one letter a bar."""

FINAL_BEATS = {2: 2, 3: 3, 4: 2, 5: 2}
"""How many beats the last note of the close holds, by beats in the bar."""


def plan(bars: int) -> str:
    """The plan of a phrase of ``bars`` bars, kept within 1 and 8."""
    return PLANS[min(max(bars, 1), max(PLANS))]


def _closing(filler: Filler, rng: random.Random, beats: int, after_rest: bool) -> list[Fraction]:
    """A bar that ends on a note held ``beats`` beats."""
    meter = filler.meter
    held = min(beats, meter.pulses)
    while held > 1 and not writable(meter.beat * held):  # 9/8 holds two beats, not three
        held -= 1
    lengths, _rest = filler.fill(rng, 0, meter.pulses - held, after_rest)
    return [*lengths, meter.beat * held]


def kept_part(lengths: list[Fraction], meter: Meter) -> list[Fraction] | None:
    """The lengths that fill a bar's first group of beats, or None when a value crosses it."""
    edge = meter.beat * meter.groups[0]
    if edge >= meter.length:
        edge = meter.beat * max(meter.pulses // 2, 1)
    total = Fraction(0)
    for index, length in enumerate(lengths):
        total += abs(length)
        if total == edge:
            return lengths[: index + 1]
        if total > edge:
            return None
    return None


def _bar(
    filler: Filler,
    rng: random.Random,
    letter: str,
    made: dict[str, list[Fraction]],
    after_rest: bool,
) -> list[Fraction]:
    """A bar of the plan that is not a repeat: a close, a half close, a variation or a new bar."""
    meter = filler.meter
    lengths: list[Fraction] | None = None
    if letter == "Z":
        lengths = _closing(filler, rng, FINAL_BEATS.get(meter.pulses, 2), after_rest)
    elif letter == "H":
        lengths = _closing(filler, rng, 1, after_rest)
    elif letter.islower() and letter.upper() in made:
        kept = kept_part(made[letter.upper()], meter)
        if kept is not None and not (after_rest and kept[0] < 0):
            start = int(sum(abs(length) for length in kept) / meter.beat)
            rest, _end = filler.fill(rng, start, meter.pulses, kept[-1] < 0)
            lengths = [*kept, *rest]
    if lengths is None:
        lengths, _end = filler.fill(rng, 0, meter.pulses, after_rest)
    return lengths


def phrase_lengths(
    rng: random.Random, meter: Meter, level: int, bars: int, rests: bool = True
) -> tuple[str, list[list[Fraction]]]:
    """The plan and each bar's lengths, in whole notes, negative for rests.

    No bar that follows a rest begins with one, so the music never stops for long; the first bar
    begins with a note.
    """
    shape = plan(bars)
    filler = Filler(meter, level, rests=rests)
    made: dict[str, list[Fraction]] = {}
    found: list[list[Fraction]] = []
    after_rest = True
    for letter in shape:
        if letter in made:
            lengths = list(made[letter])
            if after_rest and lengths[0] < 0:
                lengths, _end = filler.fill(rng, 0, meter.pulses, after_rest)
        else:
            # A new or varied bar unlike the bars before it, where a few tries find one.
            for _try in range(6):
                lengths = _bar(filler, rng, letter, made, after_rest)
                if lengths not in found:
                    break
        if letter not in "HZ" and letter not in made:
            made[letter] = lengths
        found.append(lengths)
        after_rest = lengths[-1] < 0
    return shape, found
