"""Where each letter of a line of words stands, and the spaces the reader of words passed over.

The reader says what a line says, and about where along it each letter is. The room between words
is seen in the picture: there each word begins and ends, and a word that has such room within it
is two, set close because their notes are.

Given are the text of a line, where the reader saw its letters, and the picture's ink.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Sequence
from statistics import median
from typing import Any

import cv2
import numpy

HYPHENS = "-‐‑–—"
"""What a hyphen between two syllables is read as."""
HALF_A_LETTER = 0.18
"""From the middle of a letter to its side, in the heights of its line."""
NOT_ONE = 0.1
"""What it costs that letters are one piece of ink, or a letter two, in the heights of a line."""
ROOM = 3.0
"""What the width of a gap counts against how far it is from where two words were seen to part."""
_STRETCH = re.compile(rf"[{re.escape(HYPHENS)}]+|[^\s{re.escape(HYPHENS)}]+")
"""A run of letters, or the hyphen between two."""
BETWEEN = 0.45
"""How wide the room between two words is at least, in the height of the line's small letters."""
LARGER = 2.0
"""How many times the room between two letters that is at least: some titles are set wide."""
_NUMBER_BESIDE = re.compile(r"(?P<first>[1-9])\s+[^\W\d_]{2}|.*[^\W\d_]{2}[.,]?\s+(?P<last>[1-9])$")
"""A figure by itself before a line's words or after them; a 0 there is the word *o*."""
_RAISED = str.maketrans({raised: f" {figure}" for figure, raised in enumerate("⁰¹²³⁴⁵⁶⁷⁸⁹")})
"""A small figure beside a word as the reader has it, raised, and what it is: a figure apart."""
_TALL = re.compile(r"[bdfhkl]|[^\W\d_a-zß-ÿ]")
"""A letter as tall as a capital."""
_SMALL = re.compile(r"[acemnorsuvwxz]")
"""A letter as tall as an *x*."""
CAPITAL = 1.4
"""How tall a capital is, in the height of an *x*."""
AS_TALL = 0.87
"""How tall a number set with the words is at least, in the height of their capitals."""
ON_THE_LINE = 0.1
"""How far from the line the words stand on its foot is at most, the same way."""
THIN = 0.15
"""How thick the line of a bracket is at most, in the height of the line's box."""
LETTER = 0.25
"""How tall what is a letter is at least, in the height of the line's box: no stop nor hyphen."""


def read_along(
    text: str, seen: Sequence[float], ink: Any
) -> tuple[str, tuple[tuple[float, float], ...]]:
    """What a line says, with the spaces the reader passed over, and where its letters stand.

    The arguments are those of :func:`letters_at`.
    """
    text = text.translate(_RAISED)
    places = letters_at(text, seen, ink)
    if len(places) < 2 or len(places) != sum(not each.isspace() for each in text):
        return text, places
    spaced = _spaced(text, seen, places, ink)
    return (text, places) if spaced == text else (spaced, letters_at(spaced, seen, ink))


def _spaced(
    text: str, seen: Sequence[float], places: Sequence[tuple[float, float]], ink: Any
) -> str:
    """The text with a space at each gap within a word that is as wide as between two.

    The gap stands before the letter that as many pieces of ink are before, where each letter is
    one piece, and the reader saw it there too: at the end of a box what is cut from the next
    word follows after such a gap. Where a stop stands as far from the letter before it, the line
    is typewritten, and its gaps are no spaces.
    """
    gaps = _gaps(_of_letters(ink).any(axis=0))[1:-1]
    first, within = 0, []  # each gap within a word: its width, and the letter it stands before
    for stretch in _STRETCH.findall(text):
        own = places[first : first + len(stretch)]
        inner = [gap for gap in gaps if own[0][0] < sum(gap) / 2 < own[-1][1]]
        for pieces, gap in enumerate(inner, 1):
            letters = sum(at < sum(gap) / 2 for at in seen[first : first + len(stretch)])
            if 0 < letters < len(stretch):
                at = pieces if len(inner) + 1 == len(stretch) else letters
                if abs(at - letters) <= 1:
                    within.append((gap[1] - gap[0], first + at))
        first += len(stretch)
    if not within:
        return text
    widths = sorted(width for width, _at in within)
    usual = widths[(len(widths) - 1) // 2] if len(widths) > 1 else 0
    wide = max(BETWEEN * _small_letters(ink), LARGER * usual)
    parted = {at for width, at in within if width >= wide}
    said = "".join(text.split())
    if any(said[at] in ".,:" for at in parted):  # letters of one width, each in its own room
        return text
    counted = itertools.accumulate(not each.isspace() for each in text)
    return "".join(
        f" {each}" if not each.isspace() and before - 1 in parted else each
        for each, before in zip(text, counted, strict=True)
    )


def figure_beside(text: str, places: Sequence[tuple[float, float]], ink: Any) -> int | None:
    """Which letter of a line is a figure that is none of its words: the first, the last or none.

    A number set with words, as in *Var. 2*, is as tall as their capitals and stands on their
    line. A smaller one beside them, or one off the line, is a finger's or a tuplet's.
    """
    found = _NUMBER_BESIDE.match(text)
    letters = [each for each in text if not each.isspace()]
    if found is None or len(letters) != len(places):
        return None
    number = 0 if found["first"] else len(letters) - 1
    rows = [_rows(ink, place) for place in places]
    tall = [
        foot - top for (top, foot), each in zip(rows, letters, strict=True) if _TALL.match(each)
    ]
    small = [
        foot - top for (top, foot), each in zip(rows, letters, strict=True) if _SMALL.match(each)
    ]
    if not (tall or small):
        return None
    capital = max(tall) if tall else CAPITAL * median(small)
    line = median(
        foot
        for (_top, foot), each in zip(rows, letters, strict=True)
        if _TALL.match(each) or _SMALL.match(each)
    )
    top, foot = rows[number]
    apart = foot - top < AS_TALL * capital or abs(foot - line) > ON_THE_LINE * capital
    return number if apart else None


def _rows(ink: Any, place: tuple[float, float]) -> tuple[int, int]:
    """The first row and the one after the last with ink of a letter."""
    inked = numpy.flatnonzero(ink[:, max(int(place[0]), 0) : int(place[1]) + 1].any(axis=1))
    return (int(inked[0]), int(inked[-1]) + 1) if len(inked) else (0, 0)


def _small_letters(ink: Any) -> float:
    """How tall the small letters of a line are: the half of all that are no taller."""
    tall = cv2.connectedComponentsWithStats(ink.astype(numpy.uint8))[2][1:, 3]
    letters = tall[tall >= LETTER * len(ink)]
    return float(numpy.median(letters)) if len(letters) else float(len(ink))


def letters_at(text: str, seen: Sequence[float], ink: Any) -> tuple[tuple[float, float], ...]:
    """From where to where each letter of a line stands, the spaces left out.

    The reader of words sees each letter within a letter or two of where it is. The room
    between words, and about a hyphen, is seen in the ink: each stretch of letters begins and
    ends there, at the widest gap near where the reader has it, and each of its letters is the
    piece of ink that is nearest to where the reader saw it.

    Args:
        text: What the line says.
        seen: Where along its box the reader saw each letter, its middle.
        ink: The box's picture, true where there is ink.
    """
    height = float(ink.shape[0])
    marked = _of_letters(ink).any(axis=0)
    half = HALF_A_LETTER * height
    stretches = [len(each) for each in _STRETCH.findall(text)]
    if not seen or sum(stretches) != len(seen) or not marked.any():
        return tuple((at - half, at + half) for at in seen)
    gaps = _gaps(marked)
    firsts = list(itertools.accumulate(stretches[:-1]))
    parted = _parted(gaps, [(seen[at - 1] + seen[at]) / 2 for at in firsts], height)
    left, last = float(gaps[0][1]), float(gaps[-1][0])
    out: list[tuple[float, float]] = []
    for first, count, gap in zip([0, *firsts], stretches, [*parted, None], strict=True):
        own = seen[first : first + count]
        right, following = gap or (last, last)
        shared = _shared(own, left, max(right, left + 1), half)
        out += _inked(shared, _pieces_of(gaps, left, right), height) or shared
        left = following
    return tuple(out)


def _of_letters(ink: Any) -> Any:
    """The ink of a line without what closes the room between its letters.

    The line of a bracket is longer than a letter is wide, and what the box cuts off a row over
    or under this one lies at its edge.
    """
    high = len(ink)
    small = ink.astype(numpy.uint8)
    long = cv2.morphologyEx(small, cv2.MORPH_OPEN, numpy.ones((1, max(high, 3)), numpy.uint8))
    _count, labels, stats, _centres = cv2.connectedComponentsWithStats(long)
    thin = stats[:, 3] <= max(THIN * high, 2)
    lines = (labels > 0) & thin[numpy.asarray(labels, dtype=numpy.intp)]
    small[cv2.dilate(lines.astype(numpy.uint8), numpy.ones((3, 3), numpy.uint8)) > 0] = 0
    _count, labels, stats, _centres = cv2.connectedComponentsWithStats(small)
    top, tall = stats[:, 1], stats[:, 3]
    cut_off = ((top == 0) | (top + tall == high)) & (tall < LETTER * high)
    cut_off[0] = True
    return ~cut_off[labels]


def _pieces_of(
    gaps: Sequence[tuple[int, int]], left: float, right: float
) -> list[tuple[float, float]]:
    """The pieces of ink from ``left`` to ``right``, between the gaps in it."""
    inner = [gap for gap in gaps if left < gap[0] and gap[1] < right]
    edges = [left, *(float(edge) for gap in inner for edge in gap), right]
    return list(zip(edges[::2], edges[1::2], strict=True))


def _inked(
    seen: Sequence[tuple[float, float]], pieces: Sequence[tuple[float, float]], height: float
) -> list[tuple[float, float]]:
    """Where each letter of a stretch is among its pieces of ink; none where that is not told.

    A letter is one piece as a rule. Up to three that touch are one between them, and one letter
    may be two, as a *u* in a faint print. All go from left to right, each letter to the ink that
    is nearest, all of them at once.
    """
    best: dict[tuple[int, int], tuple[float, list[tuple[float, float]]]] = {(0, 0): (0.0, [])}
    steps = [(1, 1), (2, 1), (3, 1), (1, 2), (1, 3)]
    for letters in range(1, len(seen) + 1):
        for inked in range(1, len(pieces) + 1):
            ways = []
            for many, parts in steps:
                before = best.get((letters - many, inked - parts))
                if before is None:
                    continue
                left, right = pieces[inked - parts][0], pieces[inked - 1][1]
                wide = (right - left) / many
                own = [(left + wide * at, left + wide * (at + 1)) for at in range(many)]
                off = sum(
                    abs(sum(place) - sum(at)) / 2
                    for place, at in zip(own, seen[letters - many : letters], strict=True)
                )
                cost = before[0] + off + NOT_ONE * height * (many + parts - 2)
                ways.append((cost, [*before[1], *own]))
            if ways:
                best[letters, inked] = min(ways)
    return best.get((len(seen), len(pieces)), (0.0, []))[1]


def _gaps(marked: Any) -> list[tuple[int, int]]:
    """The stretches of a line without ink, the margins before and after it first and last."""
    edges = [0, *(at for at in range(1, len(marked)) if marked[at] != marked[at - 1]), len(marked)]
    gaps = [(a, b) for a, b in itertools.pairwise(edges) if not marked[a]]
    before = [] if gaps and gaps[0][0] == 0 else [(0, 0)]
    after = [] if gaps and gaps[-1][1] == len(marked) else [(len(marked), len(marked))]
    return before + gaps + after


def _parted(
    gaps: Sequence[tuple[int, int]], places: Sequence[float], height: float
) -> list[tuple[float, float]]:
    """The gap at which each word ends and the next begins, near where they were seen to part.

    All are found at once, in order, each a gap of its own: the wider and the nearer the better.
    Two words without any room between them part where they were seen to.
    """
    inner = gaps[1:-1]
    best: list[list[tuple[float, tuple[tuple[float, float], ...]]]] = [
        [(0.0, ())] * (len(inner) + 1)
    ]
    for place in places:
        closed = [(cost + 0.5, (*found, (place, place))) for cost, found in best[-1]]
        ways = [closed[0]]
        for at, (left, right) in enumerate(inner, 1):
            off = abs((left + right) / 2 - place) / height
            wide = min(right - left, height / 2) / height
            cost, found = best[-1][at - 1]
            here = (cost + off - ROOM * wide, (*found, (float(left), float(right))))
            ways.append(min(ways[-1], closed[at], here, key=lambda way: way[0]))
        best.append(ways)
    return list(best[-1][-1][1])


def _shared(
    seen: Sequence[float], left: float, right: float, half: float
) -> list[tuple[float, float]]:
    """A stretch of letters set from ``left`` to ``right``, spaced as the reader saw them."""
    begun, wide = seen[0] - half, seen[-1] - seen[0] + 2 * half
    scale = (right - left) / wide
    return [(left + (at - half - begun) * scale, left + (at + half - begun) * scale) for at in seen]
