r"""The running heads, the feet and the page numbers of a score that was read from a page.

:mod:`euterpes.core.importers.partwise` writes them as credits and a field of MusicXML; here they
are read into the score, and written as the ``\paper`` settings LilyPond prints them from.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import replace
from itertools import groupby
from xml.etree import ElementTree

from euterpes.core.engraving.letters import tail_of
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.margin_lines import ROW, pages_of, set_lines
from euterpes.core.engraving.primitives import magnified
from euterpes.core.importers.title_looks import number_in
from euterpes.core.model import FooterLine, Score
from euterpes.core.musicxml_names import MARGIN_CREDITS, PAGE_NUMBER

_SIDES = ("left", "center", "right")
_NUMBER = r"\if \should-print-page-number \fromproperty #'page:page-number-string"
_CONDITIONS = {
    "first": r"\if \on-first-page ",
    "later": r"\unless \on-first-page ",
    "last": r"\if \on-last-page ",
}
_PAGE_MARGINS = "defaults/page-layout/page-margins"
_ROW = 5.0
"""How far from one height the words of one line may stand, in tenths of a staff space."""
_LEVEL = 0.15
"""How near where LilyPond sets it a line is taken to stand there, in staff spaces."""


def with_margins(score: Score, root: ElementTree.Element) -> Score:
    """The score with what the margins of its pages print, as its file's root says it."""
    margin = number_in(root.findtext(f"{_PAGE_MARGINS}/bottom-margin"))
    foot = _lines(root, "foot", margin)
    score = replace(score, head=_lines(root, "head"), footer=foot)
    for entry in root.iterfind("identification/miscellaneous/miscellaneous-field"):
        said = (entry.text or "").split()
        if entry.get("name") == PAGE_NUMBER and len(said) == 3 and said[0].isdigit():
            score = replace(
                score,
                first_page=int(said[0]),
                page_number_place=said[1],
                first_page_numbered=said[2] == "yes",
            )
    return score


def _lines(
    root: ElementTree.Element, edge: str, margin: float | None = None
) -> tuple[FooterLine, ...]:
    """The lines of a margin, each as far under the one before it on its page as printed.

    ``margin`` is how far over the foot of the page a footer stands, in tenths of a staff space:
    that of a page whose own stands higher keeps that room around itself.
    """
    found: list[FooterLine] = []
    heights: list[float | None] = []
    left = number_in(root.findtext(f"{_PAGE_MARGINS}/left-margin")) or 0.0
    for credit in root.iterfind("credit"):
        kind = credit.findtext("credit-type") or ""
        words = credit.find("credit-words")
        if not kind.startswith(f"{MARGIN_CREDITS}{edge}-") or words is None or not words.text:
            continue
        side = words.get("justify", "left")
        styles = {"bold": words.get("font-weight"), "italic": words.get("font-style")}
        line = FooterLine(
            words.text,
            side if side in _SIDES else "left",
            first_only=kind.endswith("-first"),
            later_only=kind.endswith("-later"),
            last_only=kind.endswith("-last"),
            size=float(words.get("font-size", 0)),
            indent=_indent(number_in(words.get("default-x")), left),
            style=" ".join(name for name, value in styles.items() if value == name),
        )
        height = number_in(words.get("default-y"))
        level = bool(found) and _is_level(heights[-1], height)
        found.append(replace(line, beside=level and _goes_beside(found[-1], line)))
        heights.append(height)
    found = list(_as_far_apart(found, heights))
    if margin is None:
        return tuple(found)
    pairs = list(zip(found, heights, strict=True))
    room = {
        pages: _room_under([pair for pair in pairs if pages_of(pair[0]) == pages], margin)
        for pages in {pages_of(line) for line in found}
    }
    return tuple(replace(line, pad=room[pages_of(line)]) for line in found)


def _indent(start: float | None, left: float) -> float:
    """How far from the left margin a line begins, in staff spaces; both are in tenths of one."""
    apart = round((start - left) / 10, 1) if start is not None else 0.0
    return apart if apart > _LEVEL else 0.0


def _is_level(over: float | None, height: float | None) -> bool:
    """Whether two lines stand at one height, in tenths of a staff space, as far as is known."""
    return over is None or height is None or abs(over - height) <= _ROW


def _room_under(lines: Sequence[tuple[FooterLine, float | None]], margin: float) -> float:
    """How much higher than the bottom margin the letters of some lines end, in staff spaces."""
    ends = [
        height / 10 - tail_of(line.text, WORDS * magnified(line.size))
        for line, height in lines
        if height is not None
    ]
    room = round(min(ends) - margin / 10, 1) if ends else 0.0
    return room if room > _LEVEL else 0.0


def _as_far_apart(
    lines: Sequence[FooterLine], heights: Sequence[float | None]
) -> Iterator[FooterLine]:
    """The lines with how far under the one before it each stands, where LilyPond differs.

    ``heights`` are how far over the foot of the page they stand, in tenths of a staff space.
    """
    row: list[FooterLine] = []
    over: float | None = None
    for line, height in zip(lines, heights, strict=True):
        if line.beside:
            row.append(line)
        else:
            if (
                row
                and over is not None
                and height is not None
                and pages_of(row[0]) == pages_of(line)
            ):
                printed = round((over - height) / 10, 1)
                if abs(set_lines([*row, line]).texts[-1].y - printed) > _LEVEL:
                    line = replace(line, gap=printed)
            row, over = [line], height
        yield line


def _goes_beside(before: FooterLine, line: FooterLine) -> bool:
    """Whether a line stands level with the one before it: farther to the right, like pages."""
    if before.side == line.side == "left":
        farther = before.indent < line.indent
    else:
        farther = _SIDES.index(before.side) < _SIDES.index(line.side)
    return farther and pages_of(before) == pages_of(line)


def paper_settings(score: Score) -> list[str]:
    r"""The settings of a ``\paper`` block that print the score's heads, feet and page number."""
    place = score.page_number_place or ""
    settings = []
    if score.first_page is not None:
        settings.append(f"first-page-number = {score.first_page}")
    if score.first_page_numbered is not None:
        shown = "##t" if score.first_page_numbered else "##f"
        settings.append(f"print-first-page-number = {shown}")
    if not (score.head or score.footer or place):
        return settings
    for name, lines, edge in (("Header", score.head, "top"), ("Footer", score.footer, "bottom")):
        number = place.partition("-")[2] if place.startswith(edge) else ""
        outer = number == "outer"  # as a book is bound
        odd = _markup(lines, "right" if outer else number)
        even = f"\\markup {_markup(lines, 'left')}" if outer else f"\\odd{name}Markup"
        settings += [f"odd{name}Markup = \\markup {odd}", f"even{name}Markup = {even}"]
    return settings


def _markup(lines: Sequence[FooterLine], number: str) -> str:
    """A margin's rows as a markup, the page number on the side ``number`` of the last."""
    rows: list[list[FooterLine]] = []
    for line in lines:
        if line.beside and rows:
            rows[-1].append(line)
        else:
            rows.append([line])
    written = [((pages_of(row[0]), row[0].pad), row[0].gap, _slots(row)) for row in rows]
    if number:
        free = next(
            (slots for (when, _), _, slots in written if when == "all" and number not in slots),
            None,
        )
        if free is None:
            free = {}
            written.append((("all", 0.0), 0.0, free))
        free[number] = _NUMBER
    groups = [
        _CONDITIONS.get(when, "")
        + (f"\\pad-markup #{pad:g} " if pad else "")
        + _column([(gap, _filled(slots)) for _, gap, slots in alike])
        for (when, pad), alike in groupby(written, key=lambda row: row[0])
    ]
    if not groups:
        return "\\null"
    return groups[0] if len(groups) == 1 else "\\column { " + " ".join(groups) + " }"


def _slots(row: Sequence[FooterLine]) -> dict[str, str]:
    r"""The markup of what stands at each side of a row.

    Of several words that begin at places of their own each is set over the ones before it, all
    from the left edge (``\combine``), so none is moved by how wide the letters of another are.
    """
    slots: dict[str, str] = {}
    for line in row:
        before = slots.get(line.side)
        slots[line.side] = f"\\combine {before} {_words(line)}" if before else _words(line)
    return slots


def _filled(slots: Mapping[str, str]) -> str:
    """A row across the page: what stands at its left, in its middle and at its right."""
    return f"\\fill-line {{ {' '.join(slots.get(side, '""') for side in _SIDES)} }}"


def _column(rows: Sequence[tuple[float, str]], within: float = ROW) -> str:
    """Rows one under another, each as far under the one before it as it asks.

    A column sets all its lines equally far apart; where one is to stand otherwise, it begins a
    column of its own, whose first line stands where the outer one puts it. ``within`` is how
    far apart the lines stand unless the column says.
    """
    (_, first), *rest = rows
    if not rest:
        return first
    gap = rest[0][0]
    alike = next((at for at, (each, _) in enumerate(rest) if each != gap), len(rest))
    inner = [text for _, text in rest[:alike]]
    if alike < len(rest):
        inner[-1] = _column([(0.0, inner[-1]), *rest[alike:]], gap or ROW)
    skip = f"\\override #'(baseline-skip . {gap or ROW:g}) " if (gap or ROW) != within else ""
    return f"{skip}\\column {{ {' '.join([first, *inner])} }}"


def _words(line: FooterLine) -> str:
    escaped = line.text.replace("\\", "\\\\").replace('"', '\\"')
    size = f"\\fontsize #{line.size:g} " if line.size else ""
    words = size + "".join(f"\\{style} " for style in line.style.split()) + f'"{escaped}"'
    return f"\\line {{ \\hspace #{line.indent:g} {words} }}" if line.indent else words
