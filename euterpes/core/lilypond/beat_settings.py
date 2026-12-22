r"""Reading what a score sets of its beats: ``\set Timing.beatStructure = 1,3,1,3`` and the like."""

from __future__ import annotations

import math
import re
from fractions import Fraction

from euterpes.core.model import BeatSettings, TimeSignature

_SETTING = re.compile(
    r"(?:(Timing|Score|StaffGroup|PianoStaff|GrandStaff|Staff|Voice)\.)?"
    r"(beatStructure|beatBase|baseMoment|beamExceptions)=(.*)",
    re.DOTALL,
)
r"""A setting's context, name and value, as its tokens read joined together."""

_MOMENT = re.compile(r"#(?:\(ly:make-moment\s+(\d+)(?:\s+|/)(\d+)\)|(\d+)/(\d+))")
_COUNTS = re.compile(r"#?'?\(?\s*(\d+(?:[\s,]+\d+)*)\s*\)?")
_EXCEPTION = re.compile(r"\(\(?(\d+)\s*[./]\s*(\d+)\)?\s*\.\s*\(([\d\s]+)\)\)")
r"""``((1 . 8) . (2 2 2))``, later written ``(1/8 . (2 2 2))``: a length, and notes per beam."""

_PART = re.compile(r"\((?:\(([\d\s]+)\)|(\d+))\s+\.\s+([1-9]\d*)\)")
r"""``((3 2) . 8)`` or ``(3 . 8)``: a part of a metre, its numbers over one other."""

_OLD_PART = re.compile(r"\(((?:\d+\s+)+)([1-9]\d*)\)")
r"""``(3 2 8)``: the same as ``\compoundMeter`` has it."""

_BEAMED = re.compile(r"([1-9]\d*)\s*\[([^\]]*)\]")
r"""``8[ 8 8]``: a beam of a ``\beamExceptions`` command, its first note's value and the rest."""


def beats_of(written: str) -> tuple[str, BeatSettings] | None:
    """The context a setting names and what it sets of the beats; None when it is another's."""
    setting = _SETTING.fullmatch(written)
    if setting is None:
        return None
    context, name, value = setting.groups()
    settings = _READ[name](value)
    return None if settings is None else (context or "Voice", settings)


def structure_of(value: str) -> BeatSettings | None:
    """The beats that ``1,3,1,3`` or ``#'(1 3 1 3)`` lists."""
    counts = _COUNTS.fullmatch(value)
    return counts and BeatSettings(structure=_numbers(counts[1]))


def metre_of_parts(
    value: str, old: bool = False
) -> tuple[TimeSignature, BeatSettings | None] | None:
    r"""The metre that ``#'((3 2) . 8)`` or ``#'((3 . 8) (2 . 4))`` adds up to, with its beats.

    ``old`` is for the way ``\compoundMeter`` writes it. None when it is no such metre.
    """
    if old:
        parts = [(_numbers(above), int(under)) for above, under in _OLD_PART.findall(value)]
    else:
        parts = [(_numbers(a or b), int(under)) for a, b, under in _PART.findall(value)]
    under = math.lcm(*(each for _, each in parts))
    above = sum(sum(numbers) * under // each for numbers, each in parts)
    if not above:
        return None
    beats = BeatSettings(structure=parts[0][0]) if len(parts) == 1 else None
    return TimeSignature(above, under), beats


def exceptions_of(value: str) -> BeatSettings | None:
    """The beams a ``beamExceptions`` list asks for, the shortest notes' first."""
    if value.startswith("\\beamExceptions"):
        return exceptions_beamed(value)
    found = [
        (Fraction(int(over), int(under)), _numbers(counts))
        for over, under, counts in _EXCEPTION.findall(value)
    ]
    if not found and value != "#'()":
        return None
    return BeatSettings(exceptions=tuple(sorted(found)))


def exceptions_beamed(value: str) -> BeatSettings | None:
    r"""The beams ``\beamExceptions { 8[ 8 8] 8[ 8 8] }`` writes out as notes."""
    if "\\" in value.removeprefix("\\beamExceptions"):
        return None  # tuplets and repeats
    groups: dict[Fraction, tuple[int, ...]] = {}
    for first, others in _BEAMED.findall(value):
        length = Fraction(1, int(first))
        groups[length] = (*groups.get(length, ()), 1 + len(_numbers(others)))
    return BeatSettings(exceptions=tuple(sorted(groups.items()))) if groups else None


def base_of(value: str) -> BeatSettings | None:
    """The length beats are counted in: ``#1/16`` or ``#(ly:make-moment 1 16)``."""
    moment = _MOMENT.fullmatch(value)
    if moment is None:
        return None
    over, under = (int(number) for number in moment.groups() if number)
    return BeatSettings(beat=Fraction(over, under)) if over and under else None


def _numbers(written: str) -> tuple[int, ...]:
    return tuple(int(number) for number in re.findall(r"\d+", written))


_READ = {
    "beatStructure": structure_of,
    "beatBase": base_of,
    "baseMoment": base_of,
    "beamExceptions": exceptions_of,
}
