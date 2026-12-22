"""What the pages print in their margins: running heads, feet and the page number.

A line at the head or the foot of a page is known by what it stands with, never by its words: it
is level with the page number, it comes again at the same place on another page, it stands over
the title at an edge of the first page, or it is part of that page's footer.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace

from euterpes.core.importers import partwise
from euterpes.core.reading.page import Page, Word
from euterpes.core.reading.phrases import Phrase, alone, phrases
from euterpes.core.reading.staves import System
from euterpes.core.reading.titles import Titles, footer_top, level, whole_lines

_Laid = tuple[Page, list[System]]
_TEXT_POINTS = 11.0
"""The size of LilyPond's text beside a staff of 20 points."""
_ENGRAVER = re.compile(r"engrav\w+ by LilyPond|created (?:by|with) MuseScore", re.IGNORECASE)
"""What a program prints of itself: it did not make the score that is written here."""
_SIDES = ("left", "center", "right")


@dataclass(frozen=True, slots=True)
class _Number:
    """A figure that may be a page's number."""

    page: int
    word: Word
    edge: str
    side: str


def read_margins(laid: Sequence[_Laid], titles: Titles) -> partwise.Margins | None:
    """What stands in the margins of these pages; None when that is nothing.

    ``titles`` are those of the first page with music: a running head stands over them there.
    """
    pages = [(page, systems) for page, systems in laid if systems]
    if not pages:
        return None
    numbers = _numbers(pages)
    lines: list[partwise.MarginLine] = []
    for edge in ("head", "foot"):
        found = [_edge_lines(place, edge) for place in pages]
        lowest = titles.top if edge == "head" and titles.top is not None else math.inf
        kept = [
            [
                line
                for line in on_page
                if _is_kept(line, number, found, numbers, lowest)
                or (not number and _is_of_first(pages[0], edge, line, titles.head))
            ]
            for number, on_page in enumerate(found)
        ]
        lines += _margin_lines(pages, edge, kept)
    if not lines and not numbers:
        return None
    if not numbers:
        return partwise.Margins(tuple(lines))
    first = numbers[0]
    return partwise.Margins(
        tuple(lines),
        int(first.word.text) - first.page,
        f"{'top' if first.edge == 'head' else 'bottom'}-{_number_side(numbers)}",
        first.page == 0,
    )


def _side(page: Page, systems: Sequence[System], left: float, right: float) -> str:
    """Whether what stands from ``left`` to ``right`` is at the left, the middle or the right."""
    edges = min(system.left for system in systems), max(system.right for system in systems)
    middle = (left + right) / 2
    if min(abs(middle - page.width / 2), abs(middle - sum(edges) / 2)) <= 5:
        return "center"
    return "left" if left - edges[0] < edges[1] - right else "right"


def _numbers(pages: Sequence[_Laid]) -> list[_Number]:
    """The page numbers: figures alone in a margin that go up by one from page to page.

    That of a single page stands flush with an edge of the music, or in the middle at its foot.
    """
    found: list[_Number] = []
    for index, (page, systems) in enumerate(pages):
        space, over = systems[0].space, systems[0].staves[0].top
        under = systems[-1].staves[-1].bottom
        edges = min(system.left for system in systems), max(system.right for system in systems)
        for word in page.words:
            box = word.box
            edge = "head" if box.bottom < over - 2.5 * space else "foot"
            if (
                not word.text.isdigit()
                or word.italic
                or (edge == "foot" and box.top < under + 4 * space)
                or not alone(page, word)
            ):
                continue
            flush = min(abs(box.left - edges[0]), abs(box.right - edges[1])) <= 1
            outermost = not any(
                other.box.bottom < box.top if edge == "head" else other.box.top > box.bottom
                for other in page.words
            )
            side = _side(page, systems, box.left, box.right)
            if len(pages) > 1 or (outermost and (flush or (edge == "foot" and side == "center"))):
                found.append(_Number(index, word, edge, side))
    if not found:
        return []
    shifts = Counter((int(each.word.text) - each.page, each.edge) for each in found)
    best, times = shifts.most_common(1)[0]
    if times < min(2, len(pages)):
        return []
    return [each for each in found if (int(each.word.text) - each.page, each.edge) == best]


def _number_side(numbers: Sequence[_Number]) -> str:
    """The side the page numbers stand at; ``outer`` when right on odd and left on even pages."""
    outer = all(each.side == ("left", "right")[int(each.word.text) % 2] for each in numbers)
    return "outer" if outer else numbers[-1].side


def _edge_lines(place: _Laid, edge: str) -> list[Phrase]:
    """The lines over the first music of a page, or under its last."""
    page, systems = place
    space = systems[0].space
    over, under = systems[0].staves[0].top, systems[-1].staves[-1].bottom
    return whole_lines(
        phrases(
            [
                word
                for word in page.words
                if (
                    word.box.bottom < over - 2.5 * space
                    if edge == "head"
                    else word.box.top > under + 4 * space
                )
            ]
        ),
        apart=2.5,
    )


def _is_kept(
    line: Phrase,
    page: int,
    found: Sequence[Sequence[Phrase]],
    numbers: Sequence[_Number],
    lowest: float,
) -> bool:
    """Whether a line is level with its page's number, or comes again on another page.

    The titles of a file with a part for each player come again too: a running head ends over
    where they begin, at ``lowest``.
    """
    if any(number.page == page and level(line, number.word) for number in numbers):
        return True
    return line.box.bottom <= lowest and any(
        other.text == line.text and abs(other.box.top - line.box.top) <= 1
        for index, lines in enumerate(found)
        if index != page
        for other in lines
    )


def _is_of_first(first: _Laid, edge: str, line: Phrase, heads: Sequence[Phrase]) -> bool:
    """Whether a line of the first page is of its running head or of its footer."""
    if edge == "head":
        return any(head.box == line.box for head in heads)
    return line.box.top >= footer_top(*first)


def _margin_lines(
    pages: Sequence[_Laid], edge: str, kept: Sequence[Sequence[Phrase]]
) -> list[partwise.MarginLine]:
    """The lines of one margin, from the top: those of every page, the first and the later ones."""
    fullest = max(range(1, len(pages)), key=lambda page: len(kept[page]), default=None)
    made: list[tuple[Phrase, partwise.MarginLine]] = []
    for which, at in (("first", 0), ("later", fullest)):
        if at is None:
            continue
        page, systems = pages[at]
        points = systems[0].space * 4 * 72 / 25.4
        for line in kept[at]:
            if line.text.isdigit() or _ENGRAVER.search(line.text):
                continue
            step = round(6 * math.log2(line.size / (_TEXT_POINTS * points / 20)))
            side = _side(page, systems, line.box.left, line.box.right)
            margin = partwise.MarginLine(edge, line.text, side, which, line.bold, line.italic, step)
            twin = next(
                (n for n, (_, each) in enumerate(made) if replace(each, pages=which) == margin),
                None,
            )
            if twin is not None:
                made[twin] = made[twin][0], replace(margin, pages="all")
            else:
                made.append((line, margin))
    if len(pages) == 1:
        made = [(phrase, replace(line, pages="all")) for phrase, line in made]
    rows: list[list[tuple[Phrase, partwise.MarginLine]]] = []
    for pair in sorted(made, key=lambda pair: pair[0].box.middle_y):
        if rows and level(rows[-1][0][0], pair[0]):
            rows[-1].append(pair)
        else:
            rows.append([pair])
    return [
        margin
        for row in rows
        for _, margin in sorted(row, key=lambda pair: _SIDES.index(pair[1].side))
    ]
