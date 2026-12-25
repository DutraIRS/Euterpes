"""The header of a scan's first page, told by where its lines stand.

Programs and publishers set the lines over the music in rows, each field at a side of its own; the
rules that tell those of a PDF file apart (:mod:`euterpes.core.reading.titles`) tell a scan's too,
once its lines are measured on the page. What only the words tell stays with the reader of the
words (:func:`euterpes.omr_words.header_of`): a tempo from the name of a piece, both of which stand
at the left right over the music.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import replace
from itertools import pairwise
from typing import TYPE_CHECKING, Any

from euterpes.core.reading.titles import read_titles
from euterpes.omr_margins import are_alike, line_said, page_said, systems_said
from euterpes.omr_picture import grey_picture
from euterpes.omr_words import MIN_SCORE, Header, Line, is_a_meter, tempo_in

if TYPE_CHECKING:
    from euterpes.omr_geometry import PageLayout

_BY_PLACE = (
    *("title", "subtitle", "subsubtitle", "composer", "arranger", "dedication", "poet", "opus"),
    *("instrument", "meter"),
)
"""The fields of a header that a line's place tells."""
_FULL = 0.75
"""How much of the music's width the lines of a text fill."""
_FEWEST = 3
"""The fewest letters of a line of a header that has no number to tell: less is a sign misread."""
_NUMBERED = re.compile(r"\W*\d{4}\W*(?:\d{4}\W*)?|[^\W\d_]+\W*\d+.*")
"""A line of few letters that a header may have all the same: years, a catalogue number."""


def header_by_place(
    header: Header, lines: Sequence[Line], picture: Any, layout: PageLayout
) -> Header:
    """The header of a page by where its lines stand; as the words tell it where no title is found.

    Args:
        header: The header as the words tell it.
        lines: The words read on the page, those of a metronome mark left out.
        picture: The page, in grey, or its file.
        layout: The page's layout: without its resolution no line can be measured.
    """
    over = min(staff.top for staff in layout.lines[0])
    page = grey_picture(picture)
    above = _over_the_text([line for line in lines if line.bottom <= over], layout)
    measured = [
        found
        for line in above
        if line.score >= MIN_SCORE and _is_of_a_header(line.text)
        if (found := line_said(page, line, layout)) is not None
    ]
    laid = page_said(layout, measured)
    titles = read_titles(laid, systems_said(layout))
    title = titles.fields.get("title", "")
    if tempo_in(title) or not title:
        return header
    placed = {
        name: words
        for name in _BY_PLACE
        if (words := titles.fields.get(name, "")) and not tempo_in(words)
    }
    texts = [line.text for name in placed for line in titles.lines[name]]
    return _with_the_rest(header, placed, texts)


def _over_the_text(lines: Sequence[Line], layout: PageLayout) -> list[Line]:
    """The lines over a text that stands before the music: where two on end fill its width."""
    staves = [staff for line in layout.lines for staff in line]
    wide = max(staff.right for staff in staves) - min(staff.left for staff in staves)
    full = sorted(
        (line for line in lines if line.right - line.left >= _FULL * wide),
        key=lambda line: line.top,
    )
    begins = min(
        (one.top for one, next_ in pairwise(full) if next_.top - one.bottom <= one.height),
        default=math.inf,
    )
    return [line for line in lines if (line.top + line.bottom) / 2 < begins]


def _is_of_a_header(text: str) -> bool:
    """Whether a line over the music has words, or a number that a header may be."""
    letters = sum(letter.isalpha() for letter in text)
    return letters >= _FEWEST or bool(_NUMBERED.fullmatch(text.strip())) or is_a_meter(text)


def _with_the_rest(header: Header, placed: Mapping[str, str], lines: Sequence[str]) -> Header:
    """A header of the fields told by their places, and what else the words said of it.

    ``lines`` are those the fields are printed on. What the words made of the lines around some
    other title goes with that title, but for a tempo.
    """

    def is_placed(words: str) -> bool:
        return any(are_alike(words, line) for line in lines)

    rest = {
        name: words
        for name in _BY_PLACE
        if (words := getattr(header, name)) and not is_placed(words)
    }
    told = [row for row in header.instruction.split("\n") if row and not is_placed(row)]
    told[:0] = filter(None, map(tempo_in, rest.values()))
    others = {name: words for name, words in rest.items() if not tempo_in(words)}
    if not is_placed(header.title):
        others = {}
    nothing = dict.fromkeys(_BY_PLACE, "")
    return replace(header, instruction="\n".join(told), **{**nothing, **others, **placed})
