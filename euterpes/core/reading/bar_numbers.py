"""The numbers of the bars that begin the lines of a page: whether it has any, and how they are set.

Engravers number the first bar of each line after the first, over the staff's left end, or
print no number at all; and a page numbers its lines all in one way.
"""

from __future__ import annotations

from collections.abc import Sequence
from statistics import median

from euterpes.core.importers import partwise
from euterpes.core.reading.page import Page, Word
from euterpes.core.reading.phrases import alone
from euterpes.core.reading.staves import System

HIGHEST = 4.0
"""How far over its staff a bar number stands at most, in staff spaces."""


def read_bar_numbers(laid: Sequence[tuple[Page, list[System]]]) -> partwise.BarNumbers | None:
    """How the lines of these pages are numbered; None when they do not tell.

    The first line alone has no number whatever the engraver does.
    """
    lines = [(page, system) for page, systems in laid for system in systems][1:]
    found = [
        (word, system) for page, system in lines if (word := _number_of(page, system)) is not None
    ]
    numbered = are_numbered(len(found), len(lines))
    if not numbered:
        return None if numbered is None else partwise.BarNumbers(shown=False)
    word = found[0][0]
    starts = median((word.box.left - system.left) / system.space for word, system in found)
    ends = median((word.box.right - system.left) / system.space for word, system in found)
    sides = {"left": abs(starts), "right": abs(ends), "center": abs(starts + ends) / 2}
    return partwise.BarNumbers(
        shown=True,
        size=word.size,
        bold=word.bold,
        italic=word.italic,
        side=min(sides, key=lambda side: sides[side]),
        over=median(_height(word, system) for word, system in found),
    )


def number_over(page: Page, system: System) -> int:
    """The number printed over the beginning of a line, or 0."""
    word = _number_of(page, system)
    return int(word.text) if word is not None else 0


def keep_numbers(bars: Sequence[partwise.Bar], look: partwise.BarNumbers | None) -> None:
    """Leave the bars that begin lines the numbers over them, where they are bar numbers.

    Each is higher than the one before it, in one score; the first line has none of its own.
    Where one is not, or few lines have one, some are something else, and none is kept.
    """
    last = 0
    told = look is not None and look.shown
    for bar in bars:
        if bar.staves:  # a score begins, and counts anew
            bar.number = last = 0
        if bar.number:
            told = told and bar.number > last
            last = bar.number
    if bars:
        bars[0].number = 0
    if not told:
        for bar in bars:
            bar.number = 0


def are_numbered(found: int, lines: int) -> bool | None:
    """Whether lines are numbered of which so many have a figure at their beginning, or None.

    A line that begins inside a bar has no number, so not all need have one; and a figure over
    a line in four, or over fewer, is something else, such as a fingering.
    """
    if not lines or lines / 4 < found < lines / 2:
        return None
    return found >= lines / 2


def _number_of(page: Page, system: System) -> Word | None:
    """The bar number over the beginning of a line, where it has one."""
    return next(
        (
            word
            for word in page.words
            if word.text.isdigit()
            and word.box.left <= system.left + system.space  # over the clef, where no note is
            and 0 < _height(word, system) < HIGHEST
            and alone(page, word)
        ),
        None,
    )


def _height(word: Word, system: System) -> float:
    """How far over its line's first staff a word stands, in staff spaces."""
    return (system.staves[0].top - word.box.bottom) / system.space
