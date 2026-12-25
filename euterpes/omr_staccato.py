"""The staccato dots of a scanned page, found on the page itself.

homr reads the dots over and under the notes with the notes, and misses many: one between a
note and its slur, one past the end of a stem, one over a chord. A dot is easy to find, a round
blot with nothing beside it, and where it stands says what it is: straight over or under the
outer note of a chord, in the next space or the one after, or as near the end of its stem. A dot
that lengthens a note stands beside it, and those of a repeat stand one over the other, as do the
two ends of a 3 whose hairlines are worn off. The dot of a fermata stands in its arch, that of an
i in its word, those of a dotted line in a row closer than notes ever are.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Sequence
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_beams import run_through
from euterpes.omr_picture import ink_of, opened
from euterpes.omr_words import MIN_SCORE, Line, in_words

# Lengths are in staff spaces: the distance between two lines of a staff.
SIZE = (0.2, 0.55)
"""How wide and how tall a dot is."""
ROUND = 0.6
"""How much of its box a dot fills at least; a disc fills 0.79."""
LOPSIDED = 1.5
"""How many times wider than tall, or taller than wide, a dot printed badly may be."""
AWAY = (0.75, 2.1)
"""How far over or under the middle of its note's head a dot stands."""
PAST = (0.35, 1.4)
"""How far past the end of its note's stem a dot stands."""
STEM = 2.0
"""How long a stem is at least."""
ASIDE = 0.35
"""How far to a side of its note's middle a dot stands at most."""
ASIDE_STEM = 0.8
"""As :data:`ASIDE`, for a dot past the stem: it may stand over the stem or over the head."""
BY_IT = 0.35
"""How far to the side of a dot another stands at most that is right over or under it."""
PAIR = 1.3
"""How far over or under it: a repeat's two dots are a space apart, a 3's ends less."""
BY_A_DIGIT = 0.6
"""How far from a digit's box a piece of it stands at most."""
PIECE = (0.35, 2.0)
"""How tall the rest of a worn digit is, and how wide at most."""
PIECE_BY = 0.4
"""How far beside its other end it stands."""
LETTER = ((0.15, 0.65), (0.6, 1.4))
"""How wide and how tall the rest of an i or a j is."""
UNDER_IT = 0.45
"""How far under its dot it begins at most."""
BY_A_LETTER = 0.4
"""How far from what else was read of its word it stands at most."""
AFTER = (0.8, 1.8)
"""How far after the middle of a head the dot that lengthens its note stands."""
LEVEL = 0.6
"""How much higher or lower than the head it stands at most."""
ROW = 0.9
"""How far from one dot of a dotted line the next is at most; two notes never stand as close."""
ROW_LEVEL = 0.3
"""How much higher the one may be than the other: the line of an octave sign often slopes."""
ROW_DOT = 0.12
"""How wide and how tall a dot of such a line is at least."""
ARCH = (1.8, 3.5)
"""How wide the arch of a fermata is."""
IN_ARCH = 0.25
"""How far to a side of the arch's middle its dot stands at most."""
LINE = 1.5
"""How long a level run of ink is at least to be a staff line's."""
ON_BY = 1.0
"""How far to each side of a blot the staff line it is a spot of goes on at most."""
MOST = 90
"""How many in a hundred of the staff lines' pieces are no thicker than a bit of one, or darker."""
THICK = 1.2
"""How many times as thick as that a bit of a line may be."""

_LETTERS = re.compile(r"[A-Za-zÀ-ɏ]{2}")
Place = tuple[float, float]


def staccato_chords(
    grey: Any,
    chords: Sequence[Sequence[Place]],
    digits: Sequence[Line],
    space: float,
    words: Sequence[Line] = (),
) -> dict[int, tuple[float, float]]:
    """The chords with a staccato dot, by their numbers, and where the dot of each is.

    Args:
        grey: The page's picture, in grey.
        chords: Where the head of each note of each chord is, its middle, in the same pixels; a
            note alone is a chord of one.
        digits: The digits read on the page, over and under its notes.
        space: The staff space.
        words: Every line of words read on the page, the verses too.
    """
    sure = [line for line in words if line.score >= MIN_SCORE]
    words = [line for line in sure if _LETTERS.search(line.text)]
    letters = [line for line in sure if any(map(str.isalpha, line.text))]
    ink = ink_of(grey)
    dots, coarse = _dots(grey, ink, space, letters)
    found: dict[int, tuple[float, float]] = {}
    for dot in dots:
        if _paired(dot, dots, space) or _of_a_digit(dot, digits, space) or in_words(dot, words):
            continue
        if any(_lengthens(dot, head, space) for chord in chords for head in chord):
            continue
        near = [
            (how, index)
            for index, chord in enumerate(chords)
            if chord and (how := _stands_at(dot, chord, None if dot in coarse else ink, space))
        ]
        if near:
            found.setdefault(min(near)[1], (dot[0], dot[1]))
    return dict(sorted(found.items()))


def without_slur_ends_as_dots(
    chords: Sequence[Sequence[ElementTree.Element]], dotted: Collection[int]
) -> None:
    """Take the staccatos out of a score that homr made of the ends of slurs.

    One that stands alone where a slur begins or ends, and that the page does not show.

    Args:
        chords: The score's chords, in order, each its notes; a rest is one of none.
        dotted: Which of them have a dot on the page, by their numbers.
    """
    marks = [[a for note in own for a in note.findall("notations/articulations")] for own in chords]
    has = [any(each.find("staccato") is not None for each in own) for own in marks]
    for index, chord in enumerate(chords):
        beside = has[max(index - 1, 0) : index] + has[index + 1 : index + 2]
        at_a_slur = any(note.find("notations/slur") is not None for note in chord)
        if has[index] and not any(beside) and at_a_slur and index not in dotted:
            for own in marks[index]:
                for dot in own.findall("staccato"):
                    own.remove(dot)


def _dots(
    grey: Any, ink: Any, space: float, letters: Sequence[Line]
) -> tuple[list[Place], set[Place]]:
    """The middles of the page's round blots with nothing beside them.

    With them, those no larger than the page's lines are thick, which on a coarse scan a bit of a
    broken line may be as well. A bit of a staff line is no darker than the lines, and left out.
    """
    import cv2
    import numpy

    level = opened(ink, numpy.ones((1, round(LINE * space)), "uint8"))
    tall = numpy.ones((max(3, round(0.35 * space)), 1), "uint8")
    across = opened(ink, tall)
    lines = (level > 0) & (across == 0)
    own = numpy.where(lines, 0, ink).astype("uint8")
    thick, pale = _of_lines(grey, lines)
    count, _labels, stats, middles = cv2.connectedComponentsWithStats(own, connectivity=8)
    dots, coarse = [], set()
    for index in range(1, count):
        left, top, wide, high, area = map(int, stats[index])
        if not all(SIZE[0] * space <= size <= SIZE[1] * space for size in (wide, high)):
            continue
        if area < ROUND * wide * high or max(wide, high) > LOPSIDED * min(wide, high):
            continue
        if high <= thick and grey[top : top + high, left : left + wide].min() >= pale:
            continue
        level_with_it = lines[top + high // 4 : top + high - high // 4].any(axis=0)
        if _on_a_line(level_with_it, left, left + wide, space):
            continue
        if _by_a_piece(index, stats, space) or _in_an_arch(index, stats, space):
            continue
        if _in_a_row(index, stats, space) or _of_an_i(index, stats, letters, space):
            continue
        dot = (float(middles[index][0]), float(middles[index][1]))
        dots.append(dot)
        if wide <= thick:
            coarse.add(dot)
    return dots, coarse


def _on_a_line(line: Any, left: int, right: int, space: float) -> bool:
    """Whether a staff line goes on from a blot, or on both sides of it: a thick spot of the line.

    On a staff a dot is printed in a space.
    """
    if line[max(0, left - 1)] or line[min(right, len(line) - 1)]:
        return True
    by = round(ON_BY * space)
    return bool(line[max(0, left - by) : left].any() and line[right : right + by].any())


def _by_a_piece(index: int, stats: Any, space: float) -> bool:
    """Whether a small piece of ink stands right beside a blot, level with it: the rest of a digit.

    A slur that ends at a dot is far longer, and a note with its stem far taller.
    """
    import numpy

    left, top, wide, high = stats[index, :4]
    lefts, tops, wides, highs = stats[1:, :4].T
    beside = (lefts > left) & (lefts <= left + wide + PIECE_BY * space)
    beside |= (lefts < left) & (lefts + wides >= left - PIECE_BY * space)
    level = numpy.minimum(tops + highs, top + high) - numpy.maximum(tops, top) >= high / 2
    small = (highs >= PIECE[0] * space) & (highs <= PIECE[1] * space) & (wides <= PIECE[1] * space)
    return bool((beside & level & small).any())


def _in_a_row(index: int, stats: Any, space: float) -> bool:
    """Whether another dot stands right beside a blot, level with it: both are of a dotted line."""
    left, top, wide, high = stats[index, :4]
    lefts, tops, wides, highs = stats[1:, :4].T
    aside = abs(lefts + wides / 2 - left - wide / 2)
    level = abs(tops + highs / 2 - top - high / 2) <= ROW_LEVEL * space
    small = (wides <= SIZE[1] * space) & (highs <= SIZE[1] * space)
    small &= (wides >= ROW_DOT * space) & (highs >= ROW_DOT * space)
    return bool(((aside > 0) & (aside <= ROW * space) & level & small).any())


def _of_an_i(index: int, stats: Any, letters: Sequence[Line], space: float) -> bool:
    """Whether the rest of an i stands right under a blot, by or in a line with letters.

    A syllable is short, and its box may leave out the dot, or be of its other letters alone.
    """
    left, top, wide, high = stats[index, :4]
    lefts, tops, wides, highs = stats[1:, :4].T
    under = abs(lefts + wides / 2 - left - wide / 2) <= LETTER[0][1] / 2 * space
    under &= (tops >= top + high) & (tops <= top + high + UNDER_IT * space)
    under &= (wides >= LETTER[0][0] * space) & (wides <= LETTER[0][1] * space)
    under &= (highs >= LETTER[1][0] * space) & (highs <= LETTER[1][1] * space)
    by = BY_A_LETTER * space
    return any(
        line.left - by <= x + width
        and x <= line.right + by
        and line.top <= y + height / 2 <= line.bottom
        for x, y, width, height in stats[1:, :4][under]
        for line in letters
    )


def _lengthens(dot: Place, head: Place, space: float) -> bool:
    """Whether a dot lengthens a note: it may stand over the note of a lower voice as well."""
    after, over = (dot[0] - head[0]) / space, abs(dot[1] - head[1]) / space
    return AFTER[0] <= after <= AFTER[1] and over <= LEVEL


def _in_an_arch(index: int, stats: Any, space: float) -> bool:
    """Whether a blot stands in the middle of an arch as wide as a fermata's, over it or under it.

    A slur as short has its notes and their dots at its ends.
    """
    left, top, wide, high = stats[index, :4]
    x, y = left + wide / 2, top + high / 2
    lefts, tops, wides, highs = stats[1:, :4].T
    arches = (wides >= ARCH[0] * space) & (wides <= ARCH[1] * space)
    over = (tops <= y) & (y <= tops + highs) & (abs(lefts + wides / 2 - x) <= IN_ARCH * space)
    return bool((arches & over).any())


def _of_lines(grey: Any, lines: Any) -> tuple[float, float]:
    """How thick a bit of the page's staff lines may be, in pixels, and how dark, its grey."""
    import numpy

    edges = numpy.diff(numpy.pad(lines, ((1, 1), (0, 0))).T.astype("int8"), axis=1)
    begin, end = numpy.nonzero(edges == 1)[1], numpy.nonzero(edges == -1)[1]
    if not len(begin):
        return 0.0, 0.0
    thick = float(numpy.percentile(end - begin, MOST))
    return THICK * thick, float(numpy.percentile(grey[lines], 100 - MOST))


def _paired(dot: Place, dots: Sequence[Place], space: float) -> bool:
    """Whether another dot stands right over or under a dot: a repeat's two, or a worn 3's ends."""
    return any(
        abs(other[0] - dot[0]) < BY_IT * space and abs(other[1] - dot[1]) < PAIR * space
        for other in dots
        if other is not dot
    )


def _of_a_digit(dot: Place, digits: Sequence[Line], space: float) -> bool:
    """Whether a dot is a piece of a digit read right beside it: the pale half of a 3."""
    x, y = dot
    return any(
        digit.left - BY_A_DIGIT * space < x < digit.right + BY_A_DIGIT * space
        and digit.top <= y <= digit.bottom
        for digit in digits
    )


def _stands_at(
    dot: Place, chord: Sequence[Place], ink: Any, space: float
) -> tuple[bool, float] | None:
    """How far a dot is from a chord it may belong to, over it or under it; None if it may not.

    With it, and before it, whether it is a stem's end the dot is over, not a head: a dot right
    at a head is that head's own, however near it another note's stem ends.
    Without ``ink`` the ends of stems are not looked for: the dot may be a bit of a stem.
    """
    for x, y, way in ((*min(chord, key=_down), -1), (*max(chord, key=_down), 1)):
        aside, off = abs(dot[0] - x) / space, way * (dot[1] - y) / space
        if aside <= ASIDE and AWAY[0] <= off <= AWAY[1]:
            return False, off
        if ink is not None and aside <= ASIDE_STEM and off > STEM:
            end = end_of_stem(x, y, way, ink, space)
            if end is not None and PAST[0] <= way * (dot[1] - end) / space <= PAST[1]:
                return True, way * (dot[1] - end) / space
    return None


def _down(place: Place) -> float:
    return place[1]


def end_of_stem(x: float, y: float, way: int, ink: Any, space: float) -> float | None:
    """Where down the page a head's stem ends, going up (-1) or down (1); None without one."""
    ends = []
    row = round(y + way * 0.9 * space)
    if not 0 <= row < ink.shape[0]:
        return None
    for column in range(round(x - 0.8 * space), round(x + 0.8 * space) + 1):
        if 0 <= column < ink.shape[1]:
            run = run_through(ink[:, column], row, row)
            if run is not None:
                ends.append(run[0] if way < 0 else run[1] - 1)
    if not ends:
        return None
    end = min(ends) if way < 0 else max(ends)
    return end if way * (end - y) >= STEM * space else None
