"""The words of a scanned page: its title block and its instruction, read by a text reader.

homr reads the notes and marks of a picture, not its words, so a picture's title, composer and
the word over its first bar (``Allegretto``) would be lost. A text reader that runs here, with
models that come with the program, finds them. This module sorts what it read: which line is the
title, the subtitle, the composer, the instruction; and writes them into the MusicXML homr made,
where the importer already looks for them.

It knows nothing of the reader or of homr: it is given the lines read, as boxes in the picture's
pixels, and the top of the first staff.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from xml.etree import ElementTree

MIN_SCORE = 0.8
"""The least confidence of the reader that a line is kept."""


@dataclass(frozen=True, slots=True)
class Line:
    """One line of words found in a picture, in its pixels."""

    text: str
    left: float
    top: float
    right: float
    bottom: float
    score: float = 1.0

    @property
    def height(self) -> float:
        """How tall the line is."""
        return self.bottom - self.top

    @property
    def centre(self) -> float:
        """Where its middle is, across the page."""
        return (self.left + self.right) / 2


@dataclass(frozen=True, slots=True)
class Header:
    """What a page says above its first staff; empty where it says nothing."""

    title: str = ""
    subtitle: str = ""
    composer: str = ""
    opus: str = ""
    instruction: str = ""
    arranger: str = ""

    def __bool__(self) -> bool:
        return any(
            (self.title, self.subtitle, self.composer, self.opus, self.instruction, self.arranger)
        )


_ARRANGER = re.compile(r"^(arr\.?|arreglo|arranged|arrangement|bearb|transcri|setting)", re.I)
"""A line that names who arranged the music."""
_OPUS = re.compile(r"^(op\.?|opus|bwv|k\.?v?\.?|hwv|d\.?|sz\.?|no\.?|n\.)\s*\d", re.IGNORECASE)
"""A catalogue number: ``Op. 9 N. 2``, ``BWV 510``."""
_METRONOME = re.compile(r"\s*\(?\s*\S?\s*=\s*\d+(\s*[–-]\s*\d+)?\s*\)?\s*$")
"""What is left of a metronome mark once its note, which the reader cannot read, is gone:
``( = 140)``, ``d= 63–76``."""


def merged(lines: list[Line]) -> list[Line]:
    """The lines with those split along one row joined: a title the reader cut in two."""
    out: list[Line] = []
    for line in sorted(lines, key=lambda each: (each.top, each.left)):
        for index, before in enumerate(out):
            overlap = min(before.bottom, line.bottom) - max(before.top, line.top)
            smaller = min(before.height, line.height)
            if overlap > 0.5 * smaller and line.left - before.right < 0.8 * smaller:
                out[index] = Line(
                    f"{before.text} {line.text}",
                    min(before.left, line.left),
                    min(before.top, line.top),
                    max(before.right, line.right),
                    max(before.bottom, line.bottom),
                    min(before.score, line.score),
                )
                break
        else:
            out.append(line)
    return out


def header_of(lines: list[Line], width: float, staff_top: float) -> Header:
    """Sort the lines standing above the first staff into a title, a subtitle and the rest.

    Args:
        lines: Everything the reader found on the page.
        width: The page's width in pixels.
        staff_top: Where the first staff begins, down the page.

    The title is the tallest line near the middle, the one nearest it if two are as tall; a page
    with none there, only a tempo word over its staff, has no title. A line right of the middle
    under the title is the composer, the catalogue number beside it. A line left of the staff's
    start, nearest above it, is the instruction. One centred under the title is the subtitle. A
    line that is none of these is left out.
    """
    above = [
        line
        for line in merged([each for each in lines if each.score >= MIN_SCORE])
        if line.bottom <= staff_top + 0.2 * line.height
        and re.search(r"[^\W\d_]{2}", line.text)  # two letters in a row: not a number or a mark
    ]
    centred = [line for line in above if abs(line.centre - width / 2) < 0.25 * width]
    title = max(
        centred,
        key=lambda each: (round(each.height / (0.0027 * width)), -abs(each.centre - width / 2)),
        default=None,
    )
    if title is None:
        below = above
    else:
        below = [line for line in above if line.top > title.top and line is not title]
    composer = opus = subtitle = instruction = arranger = ""
    for line in below:
        right_aligned = line.centre > 0.6 * width
        if _OPUS.match(line.text.strip()):
            opus = opus or line.text.strip()
        elif _ARRANGER.match(line.text.strip()):
            arranger = arranger or line.text.strip()
        elif right_aligned and not composer:
            composer = line.text.strip()
        elif abs(line.centre - width / 2) < 0.12 * width and not subtitle:
            subtitle = line.text.strip()
        elif line.left < 0.4 * width and line.bottom > staff_top - 4 * line.height:
            instruction = _METRONOME.sub("", line.text).strip()
    name = title.text.strip() if title is not None else ""
    return Header(name, subtitle, composer, opus, instruction, arranger)


def write_header(header: Header, musicxml: ElementTree.Element) -> None:
    """Put the header's words into a MusicXML score, over what homr wrote.

    The title fills ``work-title`` when it is empty; the composer and the catalogue number go
    to ``identification``, the subtitle to a credit of its own; the instruction is words above
    the first note of the first part. A word the score has already is left as it is.
    """
    if header.title:
        _title(musicxml, header.title)
    if header.composer or header.opus or header.arranger:
        _identification(musicxml, header)
    if header.subtitle and musicxml.find("credit") is None:
        credit = ElementTree.Element("credit", page="1")
        ElementTree.SubElement(credit, "credit-type").text = "subtitle"
        ElementTree.SubElement(credit, "credit-words").text = header.subtitle
        index = max(
            (i + 1 for i, child in enumerate(musicxml) if child.tag in ("work", "identification")),
            default=0,
        )
        musicxml.insert(index, credit)
    if header.instruction:
        _words_before_the_first_note(musicxml, header.instruction)


def _title(musicxml: ElementTree.Element, text: str) -> None:
    work = musicxml.find("work")
    if work is None:
        work = ElementTree.Element("work")
        musicxml.insert(0, work)
    title = work.find("work-title")
    if title is None:
        title = ElementTree.SubElement(work, "work-title")
    if not (title.text or "").strip():
        title.text = text


def _identification(musicxml: ElementTree.Element, header: Header) -> None:
    identification = musicxml.find("identification")
    if identification is None:
        identification = ElementTree.Element("identification")
        musicxml.insert(1 if musicxml.find("work") is not None else 0, identification)
    for kind, name in (("composer", header.composer), ("arranger", header.arranger)):
        if name and identification.find(f"creator[@type='{kind}']") is None:
            ElementTree.SubElement(identification, "creator", type=kind).text = name
    if header.opus:
        ElementTree.SubElement(
            ElementTree.SubElement(identification, "miscellaneous"),
            "miscellaneous-field",
            name="opus",
        ).text = header.opus


def _words_before_the_first_note(musicxml: ElementTree.Element, text: str) -> None:
    part = musicxml.find("part")
    measure = part.find("measure") if part is not None else None
    if measure is None:
        return
    direction = ElementTree.Element("direction", placement="above")
    ElementTree.SubElement(ElementTree.SubElement(direction, "direction-type"), "words").text = text
    index = 0
    for position, child in enumerate(measure):
        if child.tag == "note":
            index = position
            break
        index = position + 1
    measure.insert(index, direction)
