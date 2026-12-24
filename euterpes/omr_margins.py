"""What a scan's pages print in their margins: running heads, feet and page numbers.

Which lines of a margin are the pages' own shows only beside the other pages, and each is read
alone. So each page says what stands over its first staff and under its last, in a field of its
MusicXML; once all are read these are taken out again, and told apart by the rules that tell those
of a PDF file apart (:mod:`euterpes.core.reading.margins`).
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Iterator, Sequence
from difflib import SequenceMatcher
from itertools import pairwise
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree

from euterpes.core.engraving.letters import rise_of, tail_of
from euterpes.core.importers import partwise
from euterpes.core.reading.margins import read_margins
from euterpes.core.reading.page import Box, Page, Word
from euterpes.core.reading.phrases import POINT_MM
from euterpes.core.reading.staves import Staff, System
from euterpes.core.reading.titles import Titles
from euterpes.omr_picture import grey_picture
from euterpes.omr_titles import printed, stepped
from euterpes.omr_words import Header, Line, after_the_head, miscellaneous

if TYPE_CHECKING:
    from euterpes.omr_geometry import PageLayout

FIELD = "euterpes-page-lines"
"""The field of a page's MusicXML that says its margins until the pages are joined."""
_ALIKE = 0.85
"""How alike two pages' lines at one height are at least, to be one line read twice."""
_LEVEL = 1.0
"""How near one another the heights of such lines are, in millimetres."""
_STAMP = re.compile(r"digiti[sz]ed by|\bimslp\b", re.IGNORECASE)
"""What whoever scanned the pages printed on them: it is not the edition's."""

_Laid = tuple[Page, list[System]]


def say_lines(
    score: ElementTree.Element,
    lines: Sequence[Line],
    header: Header | None,
    picture: Any,
    layout: PageLayout,
) -> None:
    """Say in a page's MusicXML what is printed over its music and under it.

    Args:
        score: The page's ``score-partwise``.
        lines: The words read on the page.
        header: What the page says above its music, where it is the first.
        picture: The page, in grey, or its file.
        layout: The page's layout.
    """
    if not layout.dpi:
        return
    mm = 25.4 / layout.dpi
    over = min(staff.top for staff in layout.lines[0])
    under = max(staff.bottom for staff in layout.lines[-1])
    page = grey_picture(picture)
    fields = _fields(header) if header is not None else []
    said, titles = [], []
    for line in lines:
        if (line.top < under and line.bottom > over) or _STAMP.search(line.text):
            continue
        look = printed(page, line)
        if look is None:
            continue
        size = stepped(look.size, layout.space)
        if line.bottom <= over and any(_are_alike(line.text, field) for field in fields):
            titles.append((look.base - rise_of(line.text, size)) * mm)
            continue
        words = []
        for text, left, right in _words(line):
            top, bottom = look.base - rise_of(text, size), look.base + tail_of(text, size)
            box = [round(at * mm, 2) for at in (left, top, right, bottom)]
            words.append([text, box, round(size * mm / POINT_MM, 2), look.bold, look.italic])
        said.append({"text": line.text, "sure": line.score, "base": look.base * mm, "words": words})
    page_said = {
        "sheet": [layout.width * mm, layout.height * mm, layout.space * mm],
        "staves": [
            [
                [at * mm for at in (staff.left, staff.top, staff.right, staff.bottom)]
                for staff in line
            ]
            for line in layout.lines
        ],
        "lines": said,
        "title": min(titles, default=None),
    }
    field = ElementTree.SubElement(miscellaneous(score), "miscellaneous-field", name=FIELD)
    field.text = json.dumps(page_said, ensure_ascii=False)


def write_margins(pages: Sequence[ElementTree.Element]) -> bool:
    """Take what the pages say of their margins, and write what is theirs into the first.

    Returns whether any page said it.
    """
    told = [found for page in pages if (found := _taken(page)) is not None]
    if not told:
        return False
    _read_as_one([line for each in told for line in each["lines"]])
    laid = [(_page(number, each), _systems(each)) for number, each in enumerate(told)]
    margins = read_margins(laid, Titles({}, top=told[0]["title"]))
    if margins is not None:
        width, height, space = told[0]["sheet"]
        sheet = partwise.Sheet(width, height, space, (0.0, 0.0, 0.0, 0.0))
        said = ElementTree.Element(pages[0].tag)
        fields = miscellaneous(said)
        partwise.write_margins(said, margins, sheet)
        miscellaneous(pages[0]).extend(list(fields))
        at = after_the_head(pages[0])
        pages[0][at:at] = said.findall("credit")
    return True


def _taken(page: ElementTree.Element) -> dict[str, Any] | None:
    """What a page says of its margins, taken out of it."""
    own = page.find("identification/miscellaneous")
    field = own.find(f"miscellaneous-field[@name='{FIELD}']") if own is not None else None
    if own is None or field is None:
        return None
    own.remove(field)
    said: dict[str, Any] = json.loads(field.text or "")
    return said


def _read_as_one(lines: Sequence[dict[str, Any]]) -> None:
    """Give a line that comes again at its height the reading that most pages have of it.

    Of two that as many have, it is the surer one's.
    """
    before = [dict(line) for line in lines]
    for line in lines:
        twins = [
            each
            for each in before
            if abs(each["base"] - line["base"]) <= _LEVEL and _are_alike(each["text"], line["text"])
        ]
        times = Counter(each["text"] for each in twins)
        line.update(max(twins, key=lambda each: (times[each["text"]], each["sure"])))


def _page(number: int, said: dict[str, Any]) -> Page:
    width, height, _space = said["sheet"]
    words = tuple(
        Word(text, Box(*box), size, "", bold, italic)
        for line in said["lines"]
        for text, box, size, bold, italic in line["words"]
    )
    return Page(number, width, height, words=words)


def _systems(said: dict[str, Any]) -> list[System]:
    systems = []
    for line in said["staves"]:
        staves = []
        for left, top, right, bottom in line:
            one, two, three, four, five = (top + at * (bottom - top) / 4 for at in range(5))
            staves.append(Staff((one, two, three, four, five), left, right))
        systems.append(System(tuple(staves), ()))
    return systems


def _fields(header: Header) -> list[str]:
    """The words of the header's fields, line by line."""
    said = (getattr(header, name) for name in header.__slots__)
    return [line for words in said if isinstance(words, str) for line in words.split("\n") if line]


def _are_alike(one: str, other: str) -> bool:
    """Whether two readings are of one line, perhaps a letter otherwise, but no figure."""
    if one == other:
        return True
    figures = [re.findall(r"\d+", text) for text in (one, other)]
    return figures[0] == figures[1] and SequenceMatcher(None, one, other).ratio() >= _ALIKE


def _words(line: Line) -> Iterator[tuple[str, float, float]]:
    """The words of a line, each with where it begins and ends."""
    words = line.text.split()
    letters = sum(map(len, words))
    if len(line.places) != letters:  # not said of each letter: they share the line evenly
        wide = (line.right - line.left) / max(len(line.text.strip()), 1)
        places = [
            (line.left + at * wide, line.left + (at + 1) * wide)
            for at, letter in enumerate(line.text.strip())
            if not letter.isspace()
        ]
    else:
        places = list(line.places)
    ends = [0]
    for word in words:
        ends.append(ends[-1] + len(word))
    for word, (first, after) in zip(words, pairwise(ends), strict=True):
        yield word, places[first][0], places[after - 1][1]
