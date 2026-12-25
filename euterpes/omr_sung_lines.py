"""The hyphens between the syllables of a scanned page, and the lines after those that are held.

A hyphen stands alone in the room between two syllables, often far from both, and at the end of a
line of music it has none after it. The finder of words sees letters, and passes it by; so it does
the line drawn after a syllable held over several notes. Here both are told by their ink on the
line of the words: a short level stroke halfway up the small letters is a hyphen, and a long thin
one at their feet is a held syllable's. Nothing else stands over or under either between the line
the words stand on and the top of their small letters.

This module is given the lines of words read, the staves and the picture's ink.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from statistics import median
from typing import Any

import cv2
import numpy

from euterpes.omr_letter_places import CAPITAL, HYPHENS
from euterpes.omr_line_picture import strokes_through
from euterpes.omr_picture import runs_of
from euterpes.omr_words import Line, Staff

SURE = 0.6
"""The least confidence of the reader that a line is words."""
HALFWAY = (0.25, 0.8)
"""How far over the letters' feet the middle of a hyphen is, in the height of an *x*."""
SHORT = (0.25, 2.0)
"""How long a hyphen is, the same way."""
THICK = 0.45
"""How tall the ink of either stroke is at most, the same way."""
FLAT = 2.0
"""How many times as long as thick either is at least."""
LONG = 0.7
"""How long the line of a held syllable is at least, the same way."""
AT_THE_FEET = 0.3
"""How far from the letters' feet it is at most, the same way."""
CLOSE = 1.0
"""How far after its syllable it begins at most, the same way."""
BEYOND = 1.5
"""How far after the end of the staff a hyphen still stands, in staff spaces."""
_SMALL = frozenset("aceimnorsuvwxz")
"""The letters whose body, without a dot or an accent, is as tall as an *x*."""
_HANGING = frozenset("gpqy")
"""Those that go as far under the line as a capital goes over an *x*."""
_UNDER = _HANGING | frozenset("jQ")
"""Those that do not stand on the line."""


@dataclass(frozen=True, slots=True)
class _Feet:
    """The line that words stand on, and how tall an *x* is among them, in pixels."""

    base: float
    small: float


@dataclass(frozen=True, slots=True)
class _Stroke:
    """A level stroke by itself, in pixels: halfway up the small letters or at their feet."""

    left: int
    top: int
    wide: int
    tall: int
    halfway: bool


def with_lines_between(
    lines: Sequence[Line], systems: Iterable[Sequence[Staff]], ink: Any, space: float
) -> list[Line]:
    """The lines read, each with where the hyphens and the held syllables' lines after it stand.

    A line has those among its own letters, and those from its last to the first of the next line
    level with it, or to its staff's end. Two lines read of one row may hold the same letters
    where they meet: what follows those is the later one's.

    Args:
        lines: The lines of words read on a page.
        systems: The page's lines of music, each its staves.
        ink: The page's ink, true where there is any.
        space: The distance between two lines of a staff.
    """
    staves = [staff for system in systems for staff in system]
    found = [(line, _feet(line, ink) if staves and _has_words(line) else None) for line in lines]
    found = [(_without_held(line, feet, ink) if feet else line, feet) for line, feet in found]
    worded = [line for line, feet in found if feet]
    out = []
    for line, feet in found:
        if feet is None:
            out.append(line)
            continue
        middle = (line.top + line.bottom) / 2
        staff = min(staves, key=lambda each: abs((each.top + each.bottom) / 2 - middle))
        last = line.places[-1][1]
        level = [
            max(other.places[0][0], last)
            for other in worded
            if other.places[-1][1] > last + feet.small / 2 and _is_level(line, other)
        ]
        end = min([*level, max(staff.right + BEYOND * space, last)])
        strokes = _strokes_after(line, feet, end, ink)
        out.append(_with_strokes(line, strokes, feet.small))
    return out


def _has_words(line: Line) -> bool:
    letters = sum(not letter.isspace() for letter in line.text)
    return line.score >= SURE and letters == len(line.places) and any(map(str.isalpha, line.text))


def _is_level(line: Line, other: Line) -> bool:
    apart = abs((line.top + line.bottom) - (other.top + other.bottom)) / 2
    return other is not line and apart <= 0.5 * min(line.height, other.height)


def _rows(line: Line, place: tuple[float, float], ink: Any) -> tuple[int, int] | None:
    """The first row of a letter's ink and the one after its last, but for what is apart from it.

    A dot or an accent over it is apart, and so is a hairpin that comes into the line's box.
    """
    top, bottom = max(round(line.top), 0), round(line.bottom) + 1
    own = ink[top:bottom, max(round(place[0]), 0) : round(place[1]) + 1].any(axis=1)
    if not own.any():
        return None
    first, last = max(runs_of(own), key=lambda run: run[1] - run[0])
    return top + first, top + last + 1


def _feet(line: Line, ink: Any) -> _Feet | None:
    """Where the letters of a line stand and how tall its small ones are; None without ink."""
    feet, small, tall = [], [], []
    letters = (letter for letter in line.text if not letter.isspace())
    for letter, place in zip(letters, line.places, strict=True):
        rows = _rows(line, place, ink)
        if rows is None or not letter.isalpha():
            continue
        plain = unicodedata.normalize("NFD", letter)[0]
        if plain not in _UNDER:
            feet.append(rows[1])
        if plain in _SMALL:
            small.append(rows[1] - rows[0])
        elif plain in _HANGING or plain.isupper() or plain in "bdfhkl":
            tall.append((rows[1] - rows[0]) / CAPITAL)
    if not feet or not (small or tall):
        return None
    return _Feet(median(feet), median(small or tall))


def _without_held(line: Line, feet: _Feet, ink: Any) -> Line:
    """A line without the hyphens the reader took a held syllable's line for: those at the feet."""
    letters = [at for at, letter in enumerate(line.text) if not letter.isspace()]
    wrong = {
        number
        for number, at in enumerate(letters)
        if line.text[at] in HYPHENS
        and (rows := _rows(line, line.places[number], ink)) is not None
        and feet.base - sum(rows) / 2 < HALFWAY[0] * feet.small
    }
    if not wrong:
        return line
    gone = {letters[number] for number in wrong}
    return replace(
        line,
        text="".join(letter for at, letter in enumerate(line.text) if at not in gone),
        places=tuple(place for at, place in enumerate(line.places) if at not in wrong),
    )


def _strokes_after(line: Line, feet: _Feet, end: float, ink: Any) -> list[_Stroke]:
    """The hyphens and the long lines at the letters' feet, from a line's first letter on."""
    small = feet.small
    first, top = max(round(line.places[0][0]), 0), max(round(feet.base - 2 * small), 0)
    seen = ink[top : round(feet.base + small), first : round(end)]
    if min(seen.shape) < 3:
        return []
    seen = seen & ~strokes_through(seen, line.height)
    base = feet.base - top
    count, _labels, stats, _middles = cv2.connectedComponentsWithStats(seen.astype(numpy.uint8))
    found = []
    for left, up, wide, tall, _ink in stats[1:count].tolist():
        if tall > max(THICK * small, 2) or wide < FLAT * tall:
            continue
        over = base - (up + tall / 2)
        halfway = HALFWAY[0] * small <= over <= HALFWAY[1] * small
        fits = (
            SHORT[0] * small <= wide <= SHORT[1] * small
            if halfway
            else abs(over) <= AT_THE_FEET * small and wide >= LONG * small
        )
        if fits and _alone(seen, (left, up, wide, tall), base, small):
            found.append(_Stroke(first + left, top + up, wide, tall, halfway))
    return found


def _with_strokes(line: Line, strokes: Iterable[_Stroke], small: float) -> Line:
    """A line with where its hyphens are, and the lines that follow close on a syllable begin."""
    hyphens, held = [], set(line.held)
    for stroke in strokes:
        before = [right for _left, right in line.places if right <= stroke.left + small / 2]
        if stroke.halfway:
            hyphens.append(stroke.left + stroke.wide / 2)
        elif before and stroke.left - before[-1] <= CLOSE * small:
            held.add(max(float(stroke.left), before[-1]))
    return replace(line, hyphens=tuple(hyphens), held=tuple(sorted(held)))


def _alone(ink: Any, stroke: tuple[int, int, int, int], base: float, small: float) -> bool:
    """Whether no ink stands over or under a stroke, from the letters' feet to an *x*'s top."""
    left, up, wide, tall = stroke
    rows = ink[max(round(base - small), 0) : max(round(base), up + tall), left : left + wide]
    own = ink[up : up + tall, left : left + wide]
    return int(rows.sum()) <= int(own.sum())
