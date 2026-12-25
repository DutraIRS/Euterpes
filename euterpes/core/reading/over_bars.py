"""What stands over the bar lines: rehearsal marks, the segno and the coda.

They are for the place where a bar begins and not for a note. Each is set around the middle of its
bar line, or over the clef and the key at the start of a line of music.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace

from euterpes.core.importers.partwise import BarMark
from euterpes.core.reading import names
from euterpes.core.reading.outlines import Outlines
from euterpes.core.reading.page import Box, Page, Word, once_a_page
from euterpes.core.reading.phrases import alone, lines_of, within
from euterpes.core.reading.staves import System

_SIGNS = frozenset({"segno", "coda"})
_LETTER = re.compile(r"[A-Z]{1,2}\d{0,2}")
_FIGURE = re.compile(r"\d{1,3}")
_OFF = 0.6
"""How far, in staff spaces, the middle of a mark is at most from its bar line."""
_INSIDE = 0.8
"""How far, in staff spaces, a framed name begins at most after the bar line its frame begins at."""
_AROUND = 1.5
"""How far, in staff spaces, a frame is at most from what stands in it."""


@dataclass(frozen=True, slots=True)
class OverBar:
    """A mark over the start of a bar.

    Attributes:
        x: Where its bar line is, or the left edge of a line of music.
        mark: What it is.
        ink: The bounds of the sign or of the words that it is.
        words: The words that it is, for a mark that is no sign.
    """

    x: float
    mark: BarMark
    ink: Box
    words: tuple[Word, ...] = ()


def read_over_bars(
    page: Page, systems: Sequence[System], index: int, first: float, outlines: Outlines
) -> tuple[OverBar, ...]:
    """The marks over the bar lines of a system, from the left; ``first`` is its first note."""
    system = systems[index]
    top = system.staves[0].top
    found = []
    for box, mark, words in _marks(page, system.space):
        if box.middle_y >= top or outlines.owner(box) != index:
            continue
        x = _place(system, box, first, mark.frame != "none")
        if x is not None:
            found.append(OverBar(x, mark, box, words))
    return tuple(sorted(found, key=lambda each: each.x))


def _place(system: System, box: Box, first: float, framed: bool) -> float | None:
    """The bar line a mark is over, but the one that ends the line of music; None over none.

    A frame may begin at its bar line too, and not only stand around it.
    """
    for line in system.boundaries:
        middle = (line.left + line.right) / 2
        begins = framed and 0 <= box.left - middle <= _INSIDE * system.space
        if begins or abs(middle - box.middle_x) <= _OFF * system.space:
            return line.right if line.right < system.right - 2 * system.space else None
    before = box.left if framed else box.middle_x
    return system.left if system.left - system.space <= box.left and before < first else None


@once_a_page
def _marks(page: Page, space: float) -> tuple[tuple[Box, BarMark, tuple[Word, ...]], ...]:
    """The signs and words of a page that are marks where they stand over a bar line."""
    signs = [
        (glyph.box, BarMark(sign=sign), ())
        for glyph in page.glyphs
        if (sign := names.script(glyph.name)) in _SIGNS
    ]
    words = [
        (word.box, mark, (word,)) for word in page.words if (mark := _worded(page, word, space))
    ]
    single = {box for box, _, _ in words}
    named = [
        (
            line.box,
            BarMark(line.text, frame=frame, bold=line.bold, italic=line.italic),
            tuple(word for word in page.words if within(word.box, line.box)),
        )
        for line in lines_of(page)
        if line.box not in single and (frame := _frame(page, line.box, space)) != "none"
    ]
    return (*signs, *words, *named)


def _worded(page: Page, word: Word, space: float) -> BarMark | None:
    """A word as a rehearsal mark: a letter that is bold or framed, or a framed figure.

    A framed name (*Trio*, *Verse 2*) is one too, that may be several words.
    """
    figure = _FIGURE.fullmatch(word.text) is not None
    if not (figure or _LETTER.fullmatch(word.text)) or not alone(page, word):
        return None
    mark = BarMark(word.text, frame=_frame(page, word.box, space), bold=word.bold)
    if mark.frame == "none" and (figure or not word.bold):
        return None
    return replace(mark, italic=word.italic)


def _frame(page: Page, box: Box, space: float) -> str:
    """The frame drawn around a word: ``circle``, ``square`` or ``none``."""
    level = 0
    for stroke in page.strokes:
        edge, away = stroke.box, _AROUND * space
        near = (
            box.left - away <= edge.left <= box.left
            and box.right <= edge.right <= box.right + away
            and box.top - away <= edge.top
            and edge.bottom <= box.bottom + away
        )
        if not near:
            continue
        if edge.top < box.top and edge.bottom > box.bottom:
            return "circle" if stroke.shape == "curve" else "square"
        level += edge.height <= 0.3 * space
    return "square" if level == 2 else "none"
