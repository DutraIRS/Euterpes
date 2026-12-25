"""What the pages print in their margins: running heads, feet and the page number.

A line at the head or the foot of a page is known by what it stands with, never by its words: it
is level with the page number, it comes again at the same place on another page, it stands over
the title at an edge of the first page, or it is part of that page's footer.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace

from euterpes.core.engraving.letters import tail_of
from euterpes.core.engraving.manner import WORDS
from euterpes.core.importers import partwise
from euterpes.core.importers.title_looks import steps_of
from euterpes.core.model import TextRun
from euterpes.core.reading.page import Page, Word
from euterpes.core.reading.phrases import POINT_MM, Phrase, alone, is_bar, phrases
from euterpes.core.reading.pieces import pieces_of
from euterpes.core.reading.staves import System, music_edges
from euterpes.core.reading.titles import Titles, footer_top, level, whole_lines

_Laid = tuple[Page, list[System]]
_ENGRAVER = re.compile(r"engrav\w+ by LilyPond|created (?:by|with) MuseScore", re.IGNORECASE)
"""What a program prints of itself: it did not make the score that is written here."""
_SIDES = ("left", "center", "right")
_LEVEL = 1.0
"""How near one another the lines are that words on one line stand on, in millimetres."""


@dataclass(frozen=True, slots=True)
class _Number:
    """A figure that may be a page's number."""

    page: int
    word: Word
    edge: str
    side: str
    stands: bool
    """Whether it stands where one that no other bears out must stand."""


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
                or (edge == "foot" and page is pages[-1][0] and _is_of_footer(pages[-1], line))
            ]
            for number, (on_page, (page, _)) in enumerate(zip(found, pages, strict=True))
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
    edges = music_edges(systems)
    middle = (left + right) / 2
    if min(abs(middle - page.width / 2), abs(middle - sum(edges) / 2)) <= 5:
        return "center"
    return "left" if left - edges[0] < edges[1] - right else "right"


def _numbers(pages: Sequence[_Laid]) -> list[_Number]:
    """The page numbers: figures alone in a margin that go up by one from page to page.

    That of a single page stands flush with an edge of the music, or in the middle at its foot.
    So does the only one of two pages, the second's 2 where the first page has none.
    """
    found: list[_Number] = []
    for index, (page, systems) in enumerate(pages):
        space, over = systems[0].space, systems[0].staves[0].top
        under = systems[-1].staves[-1].bottom
        edges = music_edges(systems)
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
            stands = outermost and (flush or (edge == "foot" and side == "center"))
            if len(pages) > 1 or stands:
                found.append(_Number(index, word, edge, side, stands))
    if not found:
        return []
    shifts = Counter((int(each.word.text) - each.page, each.edge) for each in found)
    best, times = shifts.most_common(1)[0]
    kept = [each for each in found if (int(each.word.text) - each.page, each.edge) == best]
    second = len(pages) == 2 and best[0] == 1 and kept[0].page == 1 and kept[0].stands
    return kept if times >= min(2, len(pages)) or second else []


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
    return _is_of_footer(first, line)


def _is_of_footer(place: _Laid, line: Phrase) -> bool:
    return line.box.middle_y >= footer_top(*place)


def _margin_lines(
    pages: Sequence[_Laid], edge: str, kept: Sequence[Sequence[Phrase]]
) -> list[partwise.MarginLine]:
    """The lines of one margin, from the top, each with the pages that print it.

    At the foot, what stands on the last page and on none before it is of that page only.
    """
    looked = _told_by([len(lines) for lines in kept], edge)
    made: list[partwise.MarginLine] = []
    for which, at in looked:
        before = len(made)  # a line is told again by another page, not by its own
        for line, margin in _all_set(pages[at], edge, kept[at], which):
            if line.text.isdigit() or _ENGRAVER.search(line.text):
                continue
            twin = next((n for n, each in enumerate(made[:before]) if _alike(each, margin)), None)
            if twin is None or (made[twin].pages == "first" and which != looked[1][0]):
                made.append(margin)
            elif made[twin].pages == "first":
                made[twin] = replace(margin, pages="all")
    rows: list[list[partwise.MarginLine]] = []
    for margin in sorted(made, key=lambda each: (each.pages == "last", each.base or 0.0)):
        if rows and _is_level(rows[-1][0], margin):
            rows[-1].append(margin)
        else:
            rows.append([margin])
    return [
        each
        for row in rows
        for each in sorted(row, key=lambda one: (_SIDES.index(one.side), one.left or 0.0))
    ]


def _told_by(counts: Sequence[int], edge: str) -> list[tuple[str, int]]:
    """The pages looked at for a margin's lines, each with the pages it speaks for.

    ``counts`` are how many lines each page has there: the later pages are told by the fullest.
    """
    last = len(counts) - 1
    if not last:
        return [("all", 0)]
    ends = edge == "foot"
    between = range(1, last if ends else last + 1)
    later = [("later", max(between, key=lambda page: counts[page]))] if between else []
    return [("first", 0), *later, *([("last", last)] if ends else [])]


def _is_level(one: partwise.MarginLine, other: partwise.MarginLine) -> bool:
    """Whether two lines of the same pages stand on one line: lines are farther apart."""
    return one.pages == other.pages and abs((one.base or 0.0) - (other.base or 0.0)) <= _LEVEL


def _all_set(
    place: _Laid, edge: str, lines: Sequence[Phrase], which: str
) -> Iterator[tuple[Phrase, partwise.MarginLine]]:
    """Each line of a margin as it is set.

    What is in the middle of the page beside a line that begins at a place of its own does so too:
    it is there by the way. A bar stands on the line of the words nearest to it.
    """
    found = [_as_set(place, edge, line, which) for line in lines]
    for line, own in zip(lines, found, strict=True):
        beside = [each for other, each in zip(lines, found, strict=True) if level(other, line)]
        if own.side == "center" and any(each.left is not None for each in beside):
            own = replace(own, side="left", left=line.box.left)
        if is_bar(line.text):
            words = [
                (abs(other.box.middle_x - line.box.middle_x), each.base)
                for other, each in zip(lines, found, strict=True)
                if level(other, line) and not is_bar(other.text)
            ]
            own = replace(own, base=min(words)[1]) if words else own
        yield line, own


def _as_set(place: _Laid, edge: str, line: Phrase, which: str) -> partwise.MarginLine:
    """A line of a margin with its side, its look and where it stands on its page.

    One that is neither flush with the music nor in its middle begins at a place of its own.
    """
    page, systems = place
    size = line.size * POINT_MM
    side, (left, right) = _side(page, systems, line.box.left, line.box.right), music_edges(systems)
    middle = line.box.middle_x - (left + right) / 2
    apart = {"left": line.box.left - left, "right": right - line.box.right}.get(side, middle)
    flush = abs(apart) <= _LEVEL
    return partwise.MarginLine(
        edge,
        line.text,
        side if flush else "left",
        which,
        line.bold,
        line.italic,
        steps_of(size / (WORDS * systems[0].space)),
        line.box.bottom - tail_of(line.text, size),
        None if flush else line.box.left,
        _runs(page, line, systems[0].space),
    )


def _runs(page: Page, line: Phrase, space: float) -> tuple[TextRun, ...]:
    """The pieces of a line where it is not set all alike, given how high a staff space is.

    Empty as well when the words of the page are not just those of the line.
    """
    box = line.box.grown(0.1)
    words = sorted(
        (word for word in page.words if box.holds(word.box.middle_x, word.box.middle_y)),
        key=lambda word: word.box.left,
    )
    if "".join(word.text for word in words) != line.text.replace(" ", ""):
        return ()
    runs = pieces_of(words, space)
    return runs if len(runs) > 1 or runs[0].word_space else ()


def _alike(one: partwise.MarginLine, other: partwise.MarginLine) -> bool:
    """Whether two pages print the same line, wherever it stands on them."""
    bare, twin = (replace(each, pages="", base=None, left=None) for each in (one, other))
    return bare == twin
