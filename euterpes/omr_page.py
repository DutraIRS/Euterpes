"""What is printed on a scanned page beside its music signs: its words and its staff lines.

In the terms of :mod:`euterpes.core.reading.page`, millimetres from the page's top-left corner, so
that a scan's words can be read as those of a PDF are. No music is in it, only what is printed
where: the signs and the strokes are found by others and set beside it.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Any

import numpy

from euterpes.core.reading.page import Box, Page, Word
from euterpes.omr_beams import Head
from euterpes.omr_letter_places import HYPHENS
from euterpes.omr_words import Line, Staff

StaffLine = tuple[tuple[float, float], ...]
"""One line of a staff: the points along it, left to right."""

SURE = 0.5
"""How sure the reader is, at least, of a word that is given."""
UNKNOWN_DPI = 300.0
"""The resolution of a picture that says none."""
LOW, HIGH = 0.49, 0.74
"""How tall a low letter as ``x`` is, and a tall one as ``H``, in the sizes of its font."""
LOW_LETTERS = frozenset("acemnorsuvwxz")
HIGH_LETTERS = frozenset("ABCDEFGHIKLMNOPRSTUVWXYZbdfhkl0123456789")
APART = 0.04
"""How far a hyphen is, at least, from a syllable that is not of one word with it, in the sizes of
its font."""
BOLD = 0.135
"""How wide the upright strokes of a bold face are at least, in the sizes of its font."""


@dataclass(frozen=True, slots=True)
class PrintedPage:
    """A scanned page's words and staff lines.

    Attributes:
        page: The page, its size and its words. A word's ``size`` is its font's, in points, as
            its letters' heights tell it, the same for all the words of a line; the picture does
            not tell the font's name, nor is it said whether the face is italic.
        staves: The page's lines of music, top first; of each its staves, top first; of each
            staff its five lines, top first, in millimetres.
    """

    page: Page
    staves: tuple[tuple[tuple[StaffLine, ...], ...], ...]


def printed_page(
    number: int,
    grey: Any,
    dpi: float | None,
    lines: Sequence[Line],
    staves: Sequence[Sequence[Sequence[Sequence[tuple[float, float]]]]],
) -> PrintedPage:
    """A page from what was read and traced on its picture.

    Args:
        number: Which page of its file, from 0.
        grey: The picture, in grey.
        dpi: Its resolution, when its file says it.
        lines: The lines of words read on it, in its pixels.
        staves: Its lines of music, each its staves, each its five lines, in its pixels.
    """
    ink = grey < (int(grey.min()) + int(grey.max())) / 2
    pixels = (dpi or UNKNOWN_DPI) / 25.4
    height, width = ink.shape
    words = [word for line in lines if line.score >= SURE for word in _words(line, ink, pixels)]
    traced = tuple(
        tuple(
            tuple(tuple((x / pixels, y / pixels) for x, y in line) for line in staff)
            for staff in system
        )
        for system in staves
    )
    return PrintedPage(Page(number, width / pixels, height / pixels, words=tuple(words)), traced)


def without_signs(
    lone: Sequence[Line], staves: Sequence[Staff], heads: Sequence[Head]
) -> list[Line]:
    """Those of the letters that stand alone on a page that are no signs of its music.

    A note is read as a ``P`` or a ``0``, a flat as a ``b``: a letter with a note's head in it,
    or one on a staff, is none.

    Args:
        lone: What was read in the page's boxes that are no wider than tall.
        staves: Its staves.
        heads: Its notes' heads, filled and white.
    """
    middles = [((left + right) / 2, (top + bottom) / 2) for left, top, right, bottom in heads]
    return [
        line
        for line in lone
        if not any(
            staff.top <= (line.top + line.bottom) / 2 <= staff.bottom
            and staff.left <= line.centre <= staff.right
            for staff in staves
        )
        and not any(
            line.left <= x <= line.right and line.top <= y <= line.bottom for x, y in middles
        )
    ]


def _words(line: Line, ink: Any, pixels: float) -> Iterator[Word]:
    """The words of a line read, each with its own place."""
    letters = "".join(line.text.split())
    if not letters:
        return
    places = line.places if len(line.places) == len(letters) else _shared_out(line, len(letters))
    boxes = [_ink_box(ink, left, line.top, right, line.bottom) for left, right in places]
    size = _size(letters, boxes) or 0.75 * line.height
    bold = _stroke(ink, [box for box in boxes if box is not None]) >= BOLD * size
    for own in _runs(line.text, boxes, APART * size):
        seen = [box for at in own if (box := boxes[at]) is not None]
        top, bottom = (
            (min(box.top for box in seen), max(box.bottom for box in seen))
            if seen
            else (line.top, line.bottom)
        )
        box = Box(*(each / pixels for each in (places[own[0]][0], top, places[own[-1]][1], bottom)))
        text = letters[own[0] : own[-1] + 1]
        yield Word(text, box, round(size / pixels / 25.4 * 72, 1), "", bold)


def _runs(text: str, boxes: Sequence[Box | None], apart: float) -> Iterator[range]:
    """Which letters of a line make each word.

    Two syllables and the hyphen between them are three words, as a notation program sets them,
    where room is seen beside the hyphen; two years are one. Other letters are not measured: only
    the ends of a word and of a hyphen are known to stand where the reader says.
    """
    letters = "".join(text.split())
    begun = 0
    for word in text.split():
        first, end = begun, begun + len(word)
        for at in range(begun + 1, end):
            before, after = boxes[at - 1], boxes[at]
            if (letters[at - 1] in HYPHENS) == (letters[at] in HYPHENS):
                continue
            if any(letter.isdigit() for letter in letters[max(at - 2, first) : at + 2]):
                continue
            if before is not None and after is not None and after.left - before.right > apart:
                yield range(first, at)
                first = at
        yield range(first, end)
        begun = end


def _shared_out(line: Line, count: int) -> list[tuple[float, float]]:
    """The letters of a line whose reader does not say their places, each as wide as the others."""
    gaps = [at for at, letter in enumerate(line.text) if not letter.isspace()]
    step = (line.right - line.left) / len(line.text)
    return [(line.left + at * step, line.left + (at + 1) * step) for at in gaps[:count]]


def _ink_box(ink: Any, left: float, top: float, right: float, bottom: float) -> Box | None:
    """The bounds of the ink in a rectangle, or None where there is none."""
    x, y = max(int(left), 0), max(int(top), 0)
    part = ink[y : int(numpy.ceil(bottom)), x : int(numpy.ceil(right))]
    rows, columns = numpy.flatnonzero(part.any(axis=1)), numpy.flatnonzero(part.any(axis=0))
    if not len(rows):
        return None
    return Box(
        float(x + columns[0]),
        float(y + rows[0]),
        float(x + columns[-1] + 1),
        float(y + rows[-1] + 1),
    )


def _size(letters: str, boxes: Sequence[Box | None]) -> float | None:
    """The size of a line's font, in pixels, as the heights of its letters tell it.

    Where a line has tall letters they tell it, for a low one's place may take in the side of a
    tall one beside it; and the lower of them, for a tall one's may take in a tail's.
    """
    for kind, share in (HIGH_LETTERS, HIGH), (LOW_LETTERS, LOW):
        told = sorted(
            box.height / share
            for letter, box in zip(letters, boxes, strict=True)
            if box is not None and letter in kind
        )
        if told:
            return told[len(told) // 4]
    return None


def _stroke(ink: Any, boxes: Sequence[Box]) -> float:
    """How wide the upright strokes of some letters are, in pixels: the wider runs of their ink."""
    runs: list[int] = []
    for box in boxes:
        part = ink[int(box.top) : int(box.bottom), int(box.left) : int(box.right)]
        edges = numpy.diff(numpy.pad(part.astype(numpy.int8), ((0, 0), (1, 1))), axis=1)
        begins, ends = (numpy.nonzero(edges == way)[1] for way in (1, -1))  # row by row alike
        runs += [int(each) for each in ends - begins]
    return float(numpy.percentile(runs, 70)) if runs else 0.0
