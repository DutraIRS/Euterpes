"""The sheet some pages were set on: its size, its staff size and its margins, by what is drawn."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace

from euterpes.core.engraving.letters import tail_of
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.primitives import magnified
from euterpes.core.importers.partwise import Margins, Sheet
from euterpes.core.reading.page import Page
from euterpes.core.reading.phrases import Phrase, phrases
from euterpes.core.reading.staves import System
from euterpes.core.reading.titles import whole_lines

_MARGIN = 15.0
"""The widest margin at the top and the foot of a page that what is drawn there can show."""
_LEAST = 5.0
_CENTRED = 0.5
"""How near the middle between the margins a centred line's own is."""
_SAME_END = 0.5
"""How near each other the ends of two lines of music are that fill the width."""


def sheet_of(laid: Sequence[tuple[Page, list[System]]]) -> Sheet | None:
    """The sheet of the pages that have music; None when none has."""
    if not laid:
        return None
    first, systems = laid[0]
    boxes = [g.box for page, _ in laid for g in page.glyphs]
    boxes += [w.box for page, _ in laid for w in page.words]
    boxes += [stroke.box for page, _ in laid for stroke in page.strokes]
    top = min(min((box.top for box in boxes), default=_MARGIN), _MARGIN)
    foot = first.height - max((box.bottom for box in boxes), default=first.height - _MARGIN)
    left, right = _edges(laid)
    margins = (top, min(_MARGIN, max(_LEAST, foot)), left, first.width - right)
    return Sheet(first.width, first.height, systems[0].space, margins)


def standing_on_words(sheet: Sheet, margins: Margins) -> Sheet:
    """The sheet whose bottom margin ends where the letters of its lowest footer do.

    A frame around a footer is drawn under them, which a footer without one does not keep clear.
    """
    feet = [
        line.base + tail_of(line.text, WORDS * magnified(line.size) * sheet.space)
        for line in margins.lines
        if line.edge == "foot" and line.base is not None
    ]
    if not feet or margins.place.startswith("bottom"):
        return sheet
    top, _, left, right = sheet.margins
    return replace(sheet, margins=(top, sheet.height - max(feet), left, right))


def _edges(laid: Sequence[tuple[Page, list[System]]]) -> tuple[float, float]:
    """Where the margins at the left and the right end.

    The staves reach them, unless every line of music is indented or ends early. The lines of
    text that stand centred on the page then have their middle elsewhere than the staves: where
    it is that of the outermost words of the page, those reach the margins. One line of music
    alone may stand in from the left, and lines that end where their music does tell no right
    margin: that side is then as the other is.
    """
    every = [system for _, found in laid for system in found]
    lines = [line for page, systems in laid for line in _outside(page, systems)]
    left, right = min(each.left for each in every), max(each.right for each in every)
    outer = min([left, *(line.box.left for line in lines)])
    end = max([right, *(line.box.right for line in lines)])

    def centred(middle: float) -> bool:
        return any(abs(line.box.middle_x - middle) <= _CENTRED for line in lines)

    if centred((left + right) / 2):
        return left, right
    if centred((outer + end) / 2):
        return outer, end
    width = laid[0][0].width
    if len(every) == 1:
        left = min(left, width - end)
    if sum(abs(right - system.right) <= _SAME_END for system in every) < 2:
        right = max(end, width - left)
    return left, right


def _outside(page: Page, systems: Sequence[System]) -> list[Phrase]:
    """The lines of words over the first music of a page and under its last."""
    space = systems[0].space
    over, under = systems[0].staves[0].top, systems[-1].staves[-1].bottom
    words = [
        word
        for word in page.words
        if word.box.bottom < over - 2.5 * space or word.box.top > under + 4 * space
    ]
    return whole_lines(phrases(words), apart=2.5)
