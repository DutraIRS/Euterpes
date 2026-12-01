r"""The words that bend the tempo, such as *rit.* and *accel.*, and where each stops.

LilyPond only prints them; a player slows down or speeds up. Here the change is gradual, from
the note the word stands on up to the first of: *a tempo*, a new tempo mark, another such word,
a double, final or repeat bar line, or the end of the piece. The written tempo holds again from
there.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.model import Barline, Score

STEP = Fraction(1, 8)
"""The longest stretch played at one speed while the tempo changes: a quaver."""

_BENDS = re.compile(
    r"\b(?:(?P<slower>rit(?:\.|ard\w*|en\w*)?|rall(?:\.|ent\w*)?)"
    r"|(?P<faster>accel(?:\.|er\w*)?|string(?:\.|endo)))(?!\w)",
    re.IGNORECASE,
)
_BACK = re.compile(r"\b(?:a tempo|tempo (?:i|1|primo))\b", re.IGNORECASE)

_SPEEDS = {
    "poco": (Fraction(85, 100), Fraction(115, 100)),
    "": (Fraction(70, 100), Fraction(130, 100)),
    "molto": (Fraction(55, 100), Fraction(150, 100)),
}
"""The speed a change ends at, against the written tempo: slowing, then speeding up."""


@dataclass(frozen=True, slots=True)
class Bend:
    """A gradual change of speed over a stretch of the page.

    Attributes:
        start: Where the word stands.
        end: Where the written tempo holds again.
        speed: The speed reached by the end, against the written tempo: below 1 is slower.
    """

    start: Fraction
    end: Fraction
    speed: Fraction

    def stretch(self, position: Fraction) -> Fraction:
        """How many times its written length the time at ``position`` lasts."""
        along = (position - self.start) / (self.end - self.start)
        return 1 / (1 + (self.speed - 1) * along)

    def steps(self) -> Iterator[Fraction]:
        """The places where the speed steps: its start, every quaver after it, and its end."""
        position = self.start
        while position < self.end:
            yield position
            position += STEP
        yield self.end


def bends(score: Score) -> tuple[Bend, ...]:
    """Every gradual change of tempo the words of a score ask for, in order."""
    found: dict[Fraction, Fraction] = {}
    back: set[Fraction] = set()
    for position, words in _words(score):
        if _BACK.search(words):
            back.add(position)
        elif (speed := _speed(words)) is not None:
            found[position] = speed
    stops = back | set(found) | {mark.position for mark in score.tempos if mark.per_minute}
    stops |= {
        bar.end for bar in score.bars if bar.barline not in (Barline.NORMAL, Barline.INVISIBLE)
    }
    result = []
    for start, speed in sorted(found.items()):
        end = min((stop for stop in stops if stop > start), default=score.length)
        if end > start:
            result.append(Bend(start, end, speed))
    return tuple(result)


def _words(score: Score) -> Iterator[tuple[Fraction, str]]:
    """The words written at notes and tempo marks, with their places."""
    for mark in score.tempos:
        if mark.text:
            yield mark.position, mark.text
    for event in score.events():
        for text in event.texts:
            yield event.onset, text.text


def _speed(words: str) -> Fraction | None:
    """The speed that words ask a change to end at, or None when they ask for none."""
    asked = _BENDS.search(words)
    if asked is None:
        return None
    lower = words.lower()
    degree = next((word for word in ("poco", "molto") if word in lower.split()), "")
    slower, faster = _SPEEDS[degree]
    return slower if asked.group("slower") else faster
