r"""The running heads, the feet and the page numbers of a score that was read from a page.

:mod:`euterpes.core.importers.partwise` writes them as credits and a field of MusicXML; here they
are read into the score, and written as the ``\paper`` settings LilyPond prints them from.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from itertools import groupby
from xml.etree import ElementTree

from euterpes.core.model import FooterLine, Score
from euterpes.core.musicxml_names import MARGIN_CREDITS, PAGE_NUMBER

_SIDES = ("left", "center", "right")
_NUMBER = r"\if \should-print-page-number \fromproperty #'page:page-number-string"
_CONDITIONS = {(True, False): r"\if \on-first-page ", (False, True): r"\unless \on-first-page "}


def with_margins(score: Score, root: ElementTree.Element) -> Score:
    """The score with what the margins of its pages print, as its file's root says it."""
    score = replace(score, head=_lines(root, "head"), footer=_lines(root, "foot"))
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


def _lines(root: ElementTree.Element, edge: str) -> tuple[FooterLine, ...]:
    found: list[FooterLine] = []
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
            size=float(words.get("font-size", 0)),
            style=" ".join(name for name, value in styles.items() if value == name),
        )
        found.append(replace(line, beside=bool(found) and _goes_beside(found[-1], line)))
    return tuple(found)


def _goes_beside(before: FooterLine, line: FooterLine) -> bool:
    """Whether a line stands level with the one before it: farther to the right, like pages."""
    pages = (before.first_only, before.later_only) == (line.first_only, line.later_only)
    return pages and _SIDES.index(before.side) < _SIDES.index(line.side)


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
    written = []
    for (first, later), alike in groupby(rows, key=lambda row: _pages(row[0])):
        for row in alike:
            slots = {line.side: _words(line) for line in row}
            written.append((_CONDITIONS.get((first, later), ""), slots))
    if number:
        free = next((slots for when, slots in written if not when and number not in slots), None)
        if free is None:
            free = {}
            written.append(("", free))
        free[number] = _NUMBER
    texts = [
        f"{when}\\fill-line {{ {' '.join(slots.get(side, '""') for side in _SIDES)} }}"
        for when, slots in written
    ]
    if not texts:
        return "\\null"
    return texts[0] if len(texts) == 1 else "\\column { " + " ".join(texts) + " }"


def _pages(line: FooterLine) -> tuple[bool, bool]:
    return line.first_only, line.later_only


def _words(line: FooterLine) -> str:
    escaped = line.text.replace("\\", "\\\\").replace('"', '\\"')
    size = f"\\fontsize #{line.size:g} " if line.size else ""
    return size + "".join(f"\\{style} " for style in line.style.split()) + f'"{escaped}"'
