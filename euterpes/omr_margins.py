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
from euterpes.core.reading.sheet import standing_on_words
from euterpes.core.reading.staves import Staff, System
from euterpes.core.reading.titles import Titles
from euterpes.omr_picture import grey_picture
from euterpes.omr_titles import OTHER, printed, stepped
from euterpes.omr_words import Header, Line, after_the_head, miscellaneous

if TYPE_CHECKING:
    from euterpes.omr_geometry import PageLayout

FIELD = "euterpes-page-lines"
"""The field of a page's MusicXML that says its margins until the pages are joined."""
_ALIKE = 0.85
"""How alike two pages' lines at one height are at least, to be one line read twice."""
_A_PART = 4
"""The fewest letters of a line that is a part of a field: *7* is the page's, beside *Op. 7*."""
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
    over = min(staff.top for staff in layout.lines[0])
    under = max(staff.bottom for staff in layout.lines[-1])
    page = grey_picture(picture)
    fields = _fields(header) if header is not None else []
    said: list[dict[str, Any]] = []
    titles: list[dict[str, Any]] = []
    title: float | None = None
    for line in lines:
        if (line.top < under and line.bottom > over) or _STAMP.search(line.text):
            continue
        found = line_said(page, line, layout)
        if found is not None:
            of_it = line.bottom <= over and any(_is_in(line.text, field) for field in fields)
            (titles if of_it else said).append(found)
            if of_it and header is not None and are_alike(line.text, header.title):
                title = found["base"]
    field = ElementTree.SubElement(miscellaneous(score), "miscellaneous-field", name=FIELD)
    page_told = {**_sheet(layout), "lines": said, "titles": titles, "title": title}
    field.text = json.dumps(page_told, ensure_ascii=False)


def line_said(page: Any, line: Line, layout: PageLayout) -> dict[str, Any] | None:
    """What a page says of a line: its words, each with where it stands, in millimetres.

    None where its letters cannot be told on the page, which is a picture in grey.
    """
    look = printed(page, line)
    if look is None or not layout.dpi:
        return None
    mm = 25.4 / layout.dpi
    size = stepped(look.size, layout.space)
    words = []
    for text, left, right in _words(line):
        top, bottom = look.base - rise_of(text, size), look.base + tail_of(text, size)
        box = [round(at * mm, 2) for at in (left, top, right, bottom)]
        words.append([text, box, round(size * mm / POINT_MM, 2), look.bold, look.italic])
    return {"text": line.text, "sure": line.score, "base": look.base * mm, "words": words}


def _sheet(layout: PageLayout) -> dict[str, Any]:
    """What a page says of its sheet and its staves, in millimetres."""
    mm = 25.4 / (layout.dpi or 25.4)
    return {
        "sheet": [layout.width * mm, layout.height * mm, layout.space * mm],
        "staves": [
            [
                [at * mm for at in (staff.left, staff.top, staff.right, staff.bottom)]
                for staff in line
            ]
            for line in layout.lines
        ],
    }


def page_said(layout: PageLayout, lines: Sequence[dict[str, Any]]) -> Page:
    """A first page with these lines of words, as the readers of PDF files know one."""
    return _page(0, {**_sheet(layout), "lines": lines})


def systems_said(layout: PageLayout) -> list[System]:
    """A page's lines of music, as the readers of PDF files know them."""
    return _systems(_sheet(layout))


def write_margins(pages: Sequence[ElementTree.Element]) -> bool:
    """Take what the pages say of their margins, and write what is theirs into the first.

    Returns whether any page said it.
    """
    told = [found for page in pages if (found := _taken(page)) is not None]
    if not told:
        return False
    _take_off_the_running_head(pages[0], told)
    _read_as_one([line for each in told for line in each["lines"]])
    laid = [(_page(number, each), _systems(each)) for number, each in enumerate(told)]
    tops = [box[1] for line in told[0]["titles"] for _text, box, *_look in line["words"]]
    margins = read_margins(laid, Titles({}, top=min(tops, default=None)))
    if margins is not None:
        width, height, space = told[0]["sheet"]
        sheet = partwise.Sheet(width, height, space, (0.0, 0.0, 0.0, 0.0))
        said = ElementTree.Element(pages[0].tag)
        fields = miscellaneous(said)
        partwise.write_margins(said, margins, sheet)
        miscellaneous(pages[0]).extend(list(fields))
        at = after_the_head(pages[0])
        pages[0][at:at] = said.findall("credit")
        top = _highest(margins, laid)
        if top is not None:
            _begin_at(pages[0], min([top, *tops]) * 10 / space)
        _end_at(pages[0], standing_on_words(sheet, margins).margins[1] * 10 / space)
    return True


def _highest(margins: partwise.Margins, laid: Sequence[_Laid]) -> float | None:
    """How far under the top of their pages the running heads and numbers begin; None for none.

    Music that begins higher, on a page with nothing over it, counts too.
    """
    heads = {line.text for line in margins.lines if line.edge == "head"}
    first = margins.first if margins.place.startswith("top") else None
    tops = []
    for number, (page, _music) in enumerate(laid):
        said = {str(first + number)} if first is not None else set()
        said |= {word for line in heads for word in line.split()}
        tops += [word.box.top for word in page.words if word.text in said]
    return min([*tops, *(systems[0].staves[0].top for _page, systems in laid)]) if tops else None


def _begin_at(first: ElementTree.Element, top: float) -> None:
    """Set the pages' top margin, in tenths of a staff space: what heads them begins under it.

    Their music stays where it is, the first page's too.
    """
    margin = first.find("defaults/page-layout/page-margins/top-margin")
    system = first.find("part/measure/print/system-layout/top-system-distance")
    if margin is None or system is None:
        return
    moved = float(margin.text or 0) - top
    margin.text = f"{top:.2f}"
    system.text = f"{float(system.text or 0) + moved:.2f}"


def _end_at(first: ElementTree.Element, foot: float) -> None:
    """Set the pages' bottom margin, in tenths of a staff space, to where their footers end.

    Nothing is where they have none.
    """
    margin = first.find("defaults/page-layout/page-margins/bottom-margin")
    if margin is not None and foot > 0:
        margin.text = f"{foot:.2f}"


def _take_off_the_running_head(first: ElementTree.Element, told: Sequence[dict[str, Any]]) -> None:
    """Take out of a first page's header the line over its title that later pages print too.

    Alone on its page it is no other than a dedication.
    """
    later = [line for page in told[1:] for line in page["lines"]]
    title = told[0]["title"]
    for line in list(told[0]["titles"]):
        if (
            title is None
            or line["base"] >= title
            or not any(
                abs(line["base"] - other["base"]) <= _LEVEL
                and are_alike(line["text"], other["text"])
                for other in later
            )
        ):
            continue
        told[0]["titles"].remove(line)
        told[0]["lines"].append(line)
        for credit in first.findall("credit"):
            words = credit.find("credit-words")
            if words is None or credit.findtext("credit-type") not in ("dedication", OTHER):
                continue
            left = " ".join((words.text or "").replace(line["text"], "").split())
            if not left:
                first.remove(credit)
            elif left != words.text:
                words.text = left
                _set_as_its_line(words, told[0])


def _set_as_its_line(words: ElementTree.Element, page: dict[str, Any]) -> None:
    """Say how a credit's words are printed, by the line of the page that says them.

    They stood under other words, by which the credit was set.
    """
    line = next(
        (each for each in page["titles"] if are_alike(each["text"], words.text or "")), None
    )
    if line is None or "default-y" not in words.attrib:
        return
    _width, height, space = page["sheet"]
    _text, _box, size, bold, italic = line["words"][0]
    words.attrib.clear()
    words.set("font-size", f"{size:.2f}")
    words.set("default-y", f"{(height - line['base']) * 10 / space:.1f}")
    if bold:
        words.set("font-weight", "bold")
    if italic:
        words.set("font-style", "italic")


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
            if abs(each["base"] - line["base"]) <= _LEVEL and are_alike(each["text"], line["text"])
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


def _is_in(line: str, field: str) -> bool:
    """Whether a line has the words of a header's field, or some of them: a name, its years."""
    return are_alike(line, field) or (len(line) >= _A_PART and line in field)


def are_alike(one: str, other: str) -> bool:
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
