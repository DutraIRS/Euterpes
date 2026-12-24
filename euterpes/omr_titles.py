"""How the titles of a scanned page are printed: how large, bold or not, slanted or not, and where.

The words of the page's head are read already; here their ink is measured. Most letters of a line
stand on it, so the height at which most of them end is its baseline; a capital, a figure or a
letter such as an *h* reaches about the same part of the size over it in every text font; and how
wide the strokes are beside the size tells bold letters from plain ones.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from difflib import SequenceMatcher
from itertools import pairwise
from statistics import median
from typing import TYPE_CHECKING, Any
from xml.etree import ElementTree

from euterpes.core.engraving.letters import rise_of
from euterpes.core.engraving.manner import WORDS
from euterpes.core.importers.partwise import Face, write_lines
from euterpes.core.reading.titles import set_along
from euterpes.omr_picture import grey_picture, ink_of
from euterpes.omr_words import Header, Line, merged

if TYPE_CHECKING:
    from euterpes.omr_geometry import PageLayout

CAPITAL, FIGURE, SMALL = 0.74, 0.71, 0.48
"""How high a capital, a figure and an x are, in times the size of their font."""
_AS_CAPITALS = frozenset("bdfhkl()[]")
"""The small letters, and the signs, as high as a capital."""
HEAVY = 0.13
"""The strokes of bold letters are at least so wide, in times the size."""
LEANS = 7
"""Letters that lean so many degrees or more are italics."""
_LEANS = range(0, 24, 2)
"""The leans looked at, in degrees."""
_A_STEP = 0.35
"""How near a whole one of LilyPond's steps a size is taken to be of it: ink is that uneven."""
_HALF_A_STEP = 0.5
_LETTERS = 4
"""The fewest letters of a line that is measured though it says no field of the header."""
_SAID = 0.8
"""How alike a line on the page and a field of the header are at least, to be the same words."""
FIELDS = (
    *("title", "subtitle", "subsubtitle", "composer", "arranger", "dedication", "poet", "opus"),
    *("instrument", "meter", "piece"),
)
"""The fields of a page's header that are looked for on it."""
OTHER = "other"
"""The type of a credit whose words are of no field, for all the page's header tells."""


@dataclass(frozen=True, slots=True)
class Printed:
    """How a line of words is printed.

    Attributes:
        size: The size of its font, in the picture's pixels.
        base: How far down the picture the line its letters stand on is.
        bold: Whether they are bold.
        italic: Whether they lean.
        top: How far down the picture the highest of its letters begin.
        lines: The words line by line, where they stand on several; empty for one.
        align: How those lines stand on one another: ``left``, ``center`` or ``right``.
        faces: The size of each of those lines, whether it is bold and whether italic, where
            they are not all as the first.
    """

    size: float
    base: float
    bold: bool
    italic: bool
    top: float
    lines: tuple[str, ...] = ()
    align: str = "left"
    faces: tuple[Face, ...] = ()


def titles_printed(
    header: Header, lines: Sequence[Line], picture: Any, layout: PageLayout
) -> dict[tuple[str, str], Printed]:
    """How each line of words over the first staff is printed, by the field it is of and its words.

    A line that says no field of the header is measured too: whose words it has is settled later,
    when the words a PDF file holds have been looked at.

    Args:
        header: What the page says above its music.
        lines: The words read on the page.
        picture: The page, in grey, or its file.
        layout: The page's layout.
    """
    page = grey_picture(picture)
    over = merged([line for line in lines if line.bottom < layout.lines[0][0].bottom])
    own: dict[tuple[str, str], list[Line]] = {}
    for name in FIELDS:
        words = getattr(header, name)
        lines_of_it = _lines_of(words, over) if words else []
        if lines_of_it:
            own[name, words] = lines_of_it
    known = [line for found in own.values() for line in found]
    for line in over:
        if line not in known and sum(letter.isalpha() for letter in line.text) >= _LETTERS:
            own[OTHER, line.text.strip()] = [line]
    said = {}
    for (name, words), (line, *more) in own.items():
        look = printed(page, line)
        if look is not None:
            size = stepped(look.size, layout.space)
            look = replace(look, size=size, top=look.base - rise_of(line.text, size))
            under = [printed(page, each) for each in more]
            said[name, words] = _on_lines(look, under, [line, *more], layout) if more else look
    return said


def _on_lines(
    first: Printed, under: Sequence[Printed | None], lines: Sequence[Line], layout: PageLayout
) -> Printed:
    """How words that stand on several lines are printed: the first line, and those ``under`` it.

    A line that cannot be measured is as the first is, and one is as large as it that is less
    than half of LilyPond's steps larger or smaller.
    """
    faces = [(first.size, first.bold, first.italic)]
    for each in under:
        if each is None:
            faces.append(faces[0])
            continue
        size = stepped(each.size, layout.space)
        near = abs(6 * math.log2(size / first.size)) < _HALF_A_STEP
        faces.append((first.size if near else size, each.bold, each.italic))
    return replace(
        first,
        lines=tuple(line.text.strip() for line in lines),
        align=set_along([(each.left, each.right) for each in lines]),
        faces=tuple(faces) if len(set(faces)) > 1 else (),
    )


def write_titles(
    score: ElementTree.Element, found: Mapping[tuple[str, str], Printed], layout: PageLayout
) -> None:
    """Say how the lines over the music are printed, each on a credit of its own.

    Args:
        score: The page's ``score-partwise``, its layout written.
        found: How they are printed, by the field each is of and its words.
        layout: The page's layout.
    """
    if not layout.dpi:
        return
    after = next((at for at, child in enumerate(score) if child.tag == "part-list"), len(score))
    for (name, words), title in found.items():
        credit = ElementTree.Element("credit", page="1")
        ElementTree.SubElement(credit, "credit-type").text = name
        said = ElementTree.SubElement(credit, "credit-words")
        said.text = "\n".join(title.lines) or words
        if title.lines:
            said.set("justify", title.align)
        said.set("font-size", f"{title.size * 72 / layout.dpi:.2f}")
        said.set("default-y", f"{layout.tenths(layout.height - title.base):.1f}")
        if title.bold:
            said.set("font-weight", "bold")
        if title.italic:
            said.set("font-style", "italic")
        if title.faces:
            write_lines(credit, title.lines, title.faces, 72 / layout.dpi)
        score.insert(after, credit)
        after += 1


def stepped(size: float, space: float) -> float:
    """A size measured, or that of LilyPond's step it is about at, beside staves so spaced."""
    steps = 6 * math.log2(size / (WORDS * space))
    if abs(steps - round(steps)) > _A_STEP:
        return size
    return float(WORDS * space * 2 ** (round(steps) / 6))


def _lines_of(words: str, lines: Sequence[Line]) -> list[Line]:
    """The line of a page that says some words, read once more and perhaps a letter otherwise.

    Or the lines under one another that say them together, from the top: a name and its years.
    """

    def alike(said: Sequence[Line]) -> float:
        text = " ".join(line.text.strip() for line in said)
        return SequenceMatcher(None, text, words).ratio() if text else 0.0

    parts, rest = [], words
    for line in sorted(lines, key=lambda line: line.top):
        text = line.text.strip()
        if len(text) >= _LETTERS and rest.startswith(text):
            parts.append(line)
            rest = rest[len(text) :].lstrip()
    alone = max(([line] for line in lines), key=alike, default=[])
    under = all(below.top >= over.bottom - over.height / 2 for over, below in pairwise(parts))
    found = parts if len(parts) > 1 and under and alike(parts) > alike(alone) else alone
    return found if alike(found) >= _SAID else []


def printed(page: Any, line: Line) -> Printed | None:
    """How a line of words is set on a grey page; None where its letters cannot be told."""
    import cv2
    import numpy

    margin = max(int(0.15 * line.height), 2)
    top, left = max(int(line.top) - margin, 0), max(int(line.left) - margin, 0)
    crop = page[top : int(line.bottom) + margin, left : int(line.right) + margin]
    if min(crop.shape[:2], default=0) < 6:
        return None
    ink = ink_of(crop)
    _count, labels, found, _middles = cv2.connectedComponentsWithStats(ink, connectivity=8)
    high = crop.shape[0]
    # What goes on over the words or under them is a stem's end, a staff line, a hairpin.
    cut = [
        at for at, (_x, y, _w, tall, _area) in enumerate(found) if at and not 0 < y < high - tall
    ]
    if cut:
        ink = numpy.where(numpy.isin(labels, cut), 0, ink).astype(ink.dtype)
    letters = [
        (int(y), int(y + height))
        for at, (_x, y, _width, height, _area) in enumerate(found)
        if at and at not in cut and height >= 0.25 * line.height
    ]
    if not letters:
        return None
    slack = max(0.04 * line.height, 1.0)
    feet = [foot for _head, foot in letters]
    usual = max(feet, key=lambda at: sum(abs(at - foot) <= slack for foot in feet))
    base = median(foot for foot in feet if abs(foot - usual) <= slack)
    # A letter whose tail hangs under the line rises over it as others do: a Q as a capital.
    size = _size([base - head for head, foot in letters if foot >= usual - slack], line.text)
    heavy = stroke_of(ink) >= HEAVY * size
    lettered = sum(letter.isalpha() for letter in line.text) >= 3  # most of a 7 is slanted
    leans = lettered and lean_of([ink]) >= LEANS
    return Printed(size, top + base, heavy, leans, top + base - rise_of(line.text, size))


def _size(heights: Sequence[float], text: str) -> float:
    """The size of letters so high, the highest of them held against the highest in the words.

    A letter may be passed over and two may touch: they are told by their share of the line.
    """
    said = sorted(filter(None, map(_rise, text)), reverse=True)
    heights = sorted(heights, reverse=True)
    if not said:
        return heights[len(heights) // 2] / CAPITAL
    pairs = [
        (height, said[(2 * index + 1) * len(said) // (2 * len(heights))])
        for index, height in enumerate(heights)
    ]
    tall = [height / rise for height, rise in pairs if rise > SMALL]
    return median(tall or [height / rise for height, rise in pairs])


def _rise(letter: str) -> float:
    """How far a letter or figure rises over its line, in times its size; 0 for another sign."""
    if letter.isdecimal():
        return FIGURE
    if letter.isupper() or letter in _AS_CAPITALS:
        return CAPITAL
    return SMALL if letter.isalpha() and letter not in "ºª" else 0.0


def lean_of(inks: Sequence[Any]) -> int:
    """How many degrees the letters of some words lean: stood up from it, their strokes stand."""
    import numpy

    places = [numpy.nonzero(ink) for ink in inks]

    def upright(degrees: int) -> float:
        total = 0.0
        for rows, columns in places:
            stood = columns + numpy.rint(rows * numpy.tan(numpy.radians(degrees))).astype(int)
            total += float((numpy.diff(numpy.bincount(stood).astype(float)) ** 2).sum())
        return total

    return max(_LEANS, key=upright)


def stroke_of(ink: Any) -> float:
    """How wide the strokes of the letters are, in pixels.

    A stroke is as wide at a point as the ink through it, across or down, whichever is less.
    """
    import numpy

    flags = ink > 0
    return float(numpy.median(numpy.minimum(_runs(flags), _runs(flags.T).T)[flags]))


def _runs(flags: Any) -> Any:
    """At each true flag, how long the run of them along its row is."""
    import numpy

    padded = numpy.pad(flags, ((0, 0), (1, 1))).astype(numpy.int8).ravel()
    turns = numpy.diff(padded, append=0)
    begins, ends = numpy.nonzero(turns == 1)[0] + 1, numpy.nonzero(turns == -1)[0] + 1
    lengths = numpy.zeros(padded.size, int)
    lengths[padded > 0] = numpy.repeat(ends - begins, ends - begins)
    return lengths.reshape(flags.shape[0], flags.shape[1] + 2)[:, 1:-1]
