r"""Repeats: music written once and played several times, with alternative endings.

LilyPond writes a repeat as ``\repeat volta`` with ``\alternative``; MusicXML, and a score
read from it, has only the signs: repeat bar lines and volta brackets. :func:`from_signs`
finds the repeats again in the signs, so that both play the same and write the same.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.model import Bar, Barline, Section, Volta

_CLOSING = frozenset({Barline.REPEAT_END, Barline.REPEAT_END_START, Barline.REPEAT_END_START_THICK})
OPENING_SIGNS = frozenset(
    {Barline.REPEAT_START, Barline.REPEAT_END_START, Barline.REPEAT_END_START_THICK}
)
"""The bar lines that begin a repeat."""
REPEAT_SIGNS = _CLOSING | OPENING_SIGNS
"""The bar lines that begin or end a repeat."""


@dataclass(frozen=True, slots=True)
class Repeat:
    """A repeat written once and played several times."""

    start: Fraction
    body_end: Fraction
    endings: tuple[tuple[Fraction, Fraction], ...]
    count: int
    taken: tuple[int, ...] = ()
    """The ending each pass takes, where that is said; empty to count them as usual."""

    @property
    def end(self) -> Fraction:
        """Where the written repeat stops: after its last ending."""
        return self.endings[-1][1] if self.endings else self.body_end

    @property
    def passes(self) -> int:
        """How many times the body is played: at least once per ending."""
        return max(self.count, len(self.endings))

    def ending_of(self, number: int) -> int:
        """Which ending the pass with this number (from 0) takes.

        With more passes than endings, the first ending is taken by the extra passes, unless
        :attr:`taken` says.
        """
        if self.taken:
            return self.taken[number]
        spare = self.passes - len(self.endings)
        return min(max(number - spare, 0), len(self.endings) - 1)

    def once(self) -> list[Section]:
        """The sections played when the repeat is not taken, after a da capo: the last ending."""
        last = [Section(*self.endings[-1])] if self.endings else []
        return [Section(self.start, self.body_end), *last]

    def sections(self) -> list[Section]:
        """The sections this repeat plays, in order."""
        played: list[Section] = []
        for number in range(self.passes):
            played.append(Section(self.start, self.body_end))
            if self.endings:
                played.append(Section(*self.endings[self.ending_of(number)]))
        return played

    def voltas(self) -> list[Volta]:
        """The brackets over the endings, labelled with the passes that take them."""
        found = []
        for index, (start, end) in enumerate(self.endings):
            numbers = [n + 1 for n in range(self.passes) if self.ending_of(n) == index]
            found.append(Volta(start, end, volta_label(numbers)))
        return found

    def barlines(self) -> dict[Fraction, Barline]:
        """The repeat signs: a start sign before the body and an end sign before each jump."""
        signs: dict[Fraction, Barline] = {}
        if self.start > 0:
            signs[self.start] = Barline.REPEAT_START
        jumps = [end for _, end in self.endings[:-1]] if self.endings else [self.body_end]
        for position in jumps:
            signs[position] = Barline.REPEAT_END
        return signs


def repeat_signs(repeats: Sequence[Repeat]) -> dict[Fraction, Barline]:
    r"""The signs LilyPond prints for these repeats, by position.

    Where one ends and the next begins they share one sign, ``:..:``: two thick lines between
    the dots (its ``doubleRepeatBarType``).
    """
    signs: dict[Fraction, Barline] = {}
    for repeat in repeats:
        for position, sign in repeat.barlines().items():
            both = signs.get(position, sign) is not sign
            signs[position] = Barline.REPEAT_END_START_THICK if both else sign
    return signs


def joined(sections: Sequence[Section]) -> tuple[Section, ...]:
    """The sections with each one that continues the one before merged into it."""
    merged: list[Section] = []
    for section in sections:
        if section.end <= section.start:
            continue
        if merged and merged[-1].end == section.start:
            merged[-1] = Section(merged[-1].start, section.end)
        else:
            merged.append(section)
    return tuple(merged)


def play_order(repeats: Sequence[Repeat], length: Fraction) -> tuple[Section, ...]:
    """The sections played, each repeat taken as written, up to ``length``."""
    sections: list[Section] = []
    cursor = Fraction(0)
    for repeat in repeats:
        if repeat.start > cursor:
            sections.append(Section(cursor, repeat.start))
        sections.extend(repeat.sections())
        cursor = repeat.end
    if cursor < length:
        sections.append(Section(cursor, length))
    return joined(sections)


def volta_label(numbers: Sequence[int]) -> str:
    """The label of a volta taken on these passes: ``1.``, ``1.–2.`` or ``1., 3.``."""
    if not numbers:
        return ""
    if len(numbers) > 1 and list(numbers) == list(range(numbers[0], numbers[-1] + 1)):
        return f"{numbers[0]}.–{numbers[-1]}."
    return ", ".join(f"{number}." for number in numbers)


def volta_numbers(label: str) -> list[int]:
    """The passes a volta's label names: ``1.`` is [1], ``1, 2`` and ``1.–2.`` are [1, 2]."""
    numbers = [int(found) for found in re.findall(r"\d+", label)]
    if len(numbers) == 2 and re.search(r"\d\.?\s*[–-]\s*\d", label):
        return list(range(numbers[0], numbers[1] + 1))
    return numbers


def from_signs(
    bars: Sequence[Bar],
    voltas: Sequence[Volta],
    inner: Sequence[tuple[Fraction, Barline]] = (),
    passes: Sequence[tuple[Fraction, int]] = (),
) -> list[Repeat]:
    """The repeats that repeat signs and volta brackets show, in order.

    The signs are those at the ends of ``bars`` and the ``inner`` ones, which no bar line
    shows.

    A repeat runs from the last start sign (or the end of the repeat before it) to an end sign.
    A volta closing at that end sign is its first ending; the voltas that follow on from it are
    the others. The passes are the most a label names, and at least two. A repeat without
    endings is played as often as ``passes`` says for where it ends, and otherwise twice.

    An end sign where a first ending begins ends nothing: what is repeated comes before the
    ending, whose own sign is at its end. Nor is a bracket with nothing before it an ending.
    """
    written = [(bar.end, bar.barline) for bar in bars] + list(inner)
    counted = dict(passes)
    signs = sorted((item for item in written if item[1] in REPEAT_SIGNS), key=lambda item: item[0])
    ordered = sorted(voltas, key=lambda volta: volta.start)
    closed = {position for position, sign in signs if sign in _CLOSING}
    first = {volta.start for volta in voltas if volta.end in closed} - {v.end for v in voltas}
    found: list[Repeat] = []
    start = Fraction(0)
    for position, sign in signs:
        inside = found and position <= found[-1].end
        if sign in _CLOSING and not inside and position > start and position not in first:
            found.append(_repeat(start, position, ordered, counted.get(position, 2)))
            start = found[-1].end
        if sign in OPENING_SIGNS:  # one inside an ending waits for the ending to be over
            start = max(position, found[-1].end) if found else position
    return found


def _repeat(start: Fraction, close: Fraction, voltas: Sequence[Volta], times: int) -> Repeat:
    first = next((v for v in voltas if v.end == close and v.start > start), None)
    if first is None:
        return Repeat(start, close, (), times)
    chain = [first]
    for volta in voltas:
        if volta.start == chain[-1].end:
            chain.append(volta)
    passes = max((n for volta in chain for n in volta_numbers(volta.label)), default=2)
    return Repeat(start, first.start, tuple((v.start, v.end) for v in chain), max(passes, 2))
