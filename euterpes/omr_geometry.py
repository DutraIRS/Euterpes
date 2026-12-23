r"""The layout of a scanned page: its sheet, its staff size, where its lines of music stand.

A page read from a scan should come out laid out as the page was. What the scan says: the
sheet's size (the picture's, at its resolution), the staff size (the distance between a
staff's lines), the margins (the staves' extents), where each line of music stands and how
far apart its staves are, and where each bar line stands. All of it is written into homr's
MusicXML as MusicXML's own layout, :func:`write_layout`: ``<defaults>`` with the scaling and
the page layout, a ``<system-layout>`` and ``<staff-layout>`` in the ``<print>`` that begins
each line, and each measure's ``width``. The importer reads those into the score, and the
LilyPond writer writes them as ``\paper``, ``set-global-staff-size``,
``line-break-system-details`` and ``\euterpes-bars``, which the engraver follows.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from statistics import median
from typing import Any
from xml.etree import ElementTree

from euterpes.omr_picture import grey_picture, ink_of, runs_of
from euterpes.omr_words import Staff

TENTHS = 40.0
"""A staff's height in MusicXML's tenths: four spaces of ten."""
MARGIN_MM = 10.0
"""The top and bottom margins given to a page read from a scan, unless its staves stand
closer to the edge: LilyPond places the lines from the top margin down, so any margin would
do."""
ROOM = 3.0
"""How far above its first staff a page's first line reaches at least, in staff spaces, when
the staff stands too close to the top for the usual margin."""


@dataclass(frozen=True, slots=True)
class PageLayout:
    """What a page's layout is measured from, in the input picture's pixels.

    Attributes:
        width: The picture's width.
        height: The picture's height.
        dpi: The picture's resolution, if known; without it the sheet and the staff size are
            unknown, and only the distances on the page are written.
        space: The distance between two lines of a staff.
        lines: The page's lines of music, top first, each its staves.
        bar_lines: For each line, where each of its bar lines stands, left to right.
    """

    width: float
    height: float
    dpi: float | None
    space: float
    lines: list[list[Staff]]
    bar_lines: list[list[float]]

    def tenths(self, pixels: float) -> float:
        """A distance in tenths of a staff space."""
        return pixels * 10 / self.space

    @property
    def left_margin(self) -> float:
        """Where the staves start at the earliest, in pixels from the left edge."""
        return min(staff.left for line in self.lines for staff in line)

    @property
    def right_margin(self) -> float:
        """How far the staves stop short of the right edge at the least, in pixels."""
        return self.width - max(staff.right for line in self.lines for staff in line)

    @property
    def top_margin(self) -> float:
        """The top margin, in pixels: :data:`MARGIN_MM`, or less where a staff stands higher."""
        highest = min(staff.top for line in self.lines for staff in line)
        return min(self.mm_to_pixels(MARGIN_MM), max(highest - ROOM * self.space, 0.0))

    @property
    def bottom_margin(self) -> float:
        """The bottom margin, in pixels: :data:`MARGIN_MM`, or less where a staff stands lower."""
        lowest = max(staff.bottom for line in self.lines for staff in line)
        return min(self.mm_to_pixels(MARGIN_MM), max(self.height - lowest - self.space, 0.0))

    def mm_to_pixels(self, mm: float) -> float:
        """A length in pixels, at the picture's resolution; at 300 dpi when it is unknown."""
        return mm * (self.dpi or 300.0) / 25.4


STAFF_MM = 2.5, 12.0
"""How tall a printed staff is, from a miniature score's to a first piano book's, with room."""


def believed(dpi: float | None, space: float) -> float | None:
    """A picture's resolution, unless the page's staves would be of no printed size by it.

    A camera writes 72 dots an inch whatever it photographs, which makes a sheet of music as
    large as a poster. ``space`` is the staff space, in pixels.
    """
    if not dpi or not STAFF_MM[0] <= 4 * space * 25.4 / dpi <= STAFF_MM[1]:
        return None
    return dpi


SHEET_MM = 210.0, 297.0
"""The sheet a picture of unknown resolution is taken as: A4, LilyPond's own."""


def as_sheet(width: float, height: float, space: float) -> tuple[float | None, float]:
    """The resolution and height of a picture that does not say its size, taken as a sheet.

    A photo is of a whole page, or of the top of one: it is as wide as the sheet, and what it
    lacks of the sheet's height is white; one too tall for that is as tall as the sheet. So
    the lines of music stand on one page, as they do in the picture. ``space`` is the staff
    space, in pixels: where it would give no printed size, the resolution stays unknown.
    """
    wide, tall = SHEET_MM
    dpi = believed(25.4 * max(width / wide, height / tall), space)
    return dpi, height if dpi is None else max(height, width * tall / wide)


def picture_dpi(picture: str | Path) -> float | None:
    """The resolution a picture file says it has, in dots per inch; None when it says none."""
    try:
        from PIL import Image

        with Image.open(picture) as opened:
            dpi = opened.info.get("dpi")
    except Exception:  # a picture the library cannot open is still read without its size
        return None
    if not dpi:
        return None
    horizontal = float(dpi[0]) if isinstance(dpi, tuple | list) else float(dpi)
    return horizontal if horizontal > 0 else None


def staff_space(page: Any, staves: Iterable[Staff]) -> float | None:
    """The distance between two lines of a staff, measured on the page itself, in its pixels.

    A staff's lines are the rows of the page that are dark across most of its width: the five
    of them inside each staff's box, widened by a space each way, are the lines of the staff,
    and a space is a quarter of the way from the first to the last. The staff finder's own
    heights overstate a staff by the wander of its lines; the median over the staves
    is returned, None when no staff shows five lines.
    """
    grey = grey_picture(page)
    ink = ink_of(grey)
    spaces = []
    for staff in staves:
        guess = staff.height / 4
        top = max(0, int(staff.top - guess))
        bottom = min(ink.shape[0], int(staff.bottom + guess) + 1)
        left, right = max(0, int(staff.left)), min(ink.shape[1], int(staff.right) + 1)
        if bottom <= top or right <= left:
            continue
        rows = (ink[top:bottom, left:right] > 0).mean(axis=1) >= LINE_ROW
        centres = [top + (first + last) / 2 for first, last in runs_of(rows)]
        if len(centres) >= 5:
            # The five nearest to the staff's own height are its lines.
            best = min(
                (centres[i : i + 5] for i in range(len(centres) - 4)),
                key=lambda five: abs(five[4] - five[0] - staff.height),
            )
            spaces.append((best[4] - best[0]) / 4)
    return median(spaces) if spaces else None


LINE_ROW = 0.5
"""How much of a staff's width a row must be dark across to be one of its lines."""


def write_layout(
    score: ElementTree.Element,
    layout: PageLayout,
    measures: list[list[tuple[int | None, tuple[float, float]]]],
    first_page: bool,
) -> None:
    """Write a page's layout into the MusicXML homr wrote for it.

    Args:
        score: homr's ``score-partwise``.
        layout: The page's layout.
        measures: For each part, each measure's line (or None where it has no note seen) and
            the leftmost and rightmost of its notes, in the picture's pixels.
        first_page: Whether this is the first page, whose head holds the ``<defaults>``.
    """
    if first_page and layout.dpi:
        _write_defaults(score, layout)
    for part, found in zip(score.findall("part"), measures, strict=True):
        last: int | None = None
        starts: dict[int, int] = {}
        own = part.findall("measure")
        for index, (measure, (line, _notes)) in enumerate(zip(own, found, strict=True)):
            if line is not None and line != last:
                starts[index] = line
                _write_system(measure, layout, line, first=last is None)
                last = line
        _write_widths(part, layout, found, starts)


def _write_defaults(score: ElementTree.Element, layout: PageLayout) -> None:
    """The sheet, the staff size and the margins, in the head of the score."""
    assert layout.dpi is not None
    defaults = score.find("defaults")
    if defaults is None:
        defaults = ElementTree.Element("defaults")
        head = [child.tag for child in score]
        after = max(
            (head.index(tag) for tag in ("work", "identification") if tag in head), default=-1
        )
        score.insert(after + 1, defaults)
    for child in list(defaults):
        if child.tag in ("scaling", "page-layout"):
            defaults.remove(child)
    space_mm = layout.space * 25.4 / layout.dpi
    scaling = ElementTree.Element("scaling")
    ElementTree.SubElement(scaling, "millimeters").text = _number(space_mm * 4)
    ElementTree.SubElement(scaling, "tenths").text = _number(TENTHS)
    page = ElementTree.Element("page-layout")
    ElementTree.SubElement(page, "page-height").text = _number(layout.tenths(layout.height))
    ElementTree.SubElement(page, "page-width").text = _number(layout.tenths(layout.width))
    margins = ElementTree.SubElement(page, "page-margins", type="both")
    for name, pixels in (
        ("left-margin", layout.left_margin),
        ("right-margin", layout.right_margin),
        ("top-margin", layout.top_margin),
        ("bottom-margin", layout.bottom_margin),
    ):
        ElementTree.SubElement(margins, name).text = _number(layout.tenths(pixels))
    defaults.insert(0, scaling)
    defaults.insert(1, page)


def _write_system(measure: ElementTree.Element, layout: PageLayout, line: int, first: bool) -> None:
    """The place of the line beginning at a measure, in the measure's ``<print>``."""
    printed = measure.find("print")
    if printed is None:
        printed = ElementTree.Element("print")
        measure.insert(0, printed)
    for child in list(printed):
        if child.tag in ("system-layout", "staff-layout"):
            printed.remove(child)
    staves = layout.lines[line]
    top = min(staff.top for staff in staves)
    system = ElementTree.Element("system-layout")
    margins = ElementTree.SubElement(system, "system-margins")
    left = min(staff.left for staff in staves) - layout.left_margin
    right = layout.width - layout.right_margin - max(staff.right for staff in staves)
    ElementTree.SubElement(margins, "left-margin").text = _number(layout.tenths(left))
    ElementTree.SubElement(margins, "right-margin").text = _number(layout.tenths(right))
    if first:
        distance = top - layout.top_margin
        ElementTree.SubElement(system, "top-system-distance").text = _number(
            layout.tenths(distance)
        )
    else:
        # A staff is four spaces tall from its top line, as the reader of the layout counts
        # it; the finder's own bottoms would put each line lower than the one before by
        # what they overstate.
        before = max(staff.top for staff in layout.lines[line - 1]) + 4 * layout.space
        ElementTree.SubElement(system, "system-distance").text = _number(
            layout.tenths(top - before)
        )
    printed.append(system)
    for number, (above, staff) in enumerate(pairwise(staves), start=2):
        staff_layout = ElementTree.SubElement(printed, "staff-layout", number=str(number))
        gap = staff.top - (above.top + 4 * layout.space)
        ElementTree.SubElement(staff_layout, "staff-distance").text = _number(layout.tenths(gap))


def _write_widths(
    part: ElementTree.Element,
    layout: PageLayout,
    found: list[tuple[int | None, tuple[float, float]]],
    starts: dict[int, int],
) -> None:
    """Each measure's width, where the line's bar lines are as many as its measures.

    A measure's width runs from the bar line before it (the line's left end for the first)
    to the bar line ending it: the first bar line standing after its notes.
    """
    measures = part.findall("measure")
    for start, line in starts.items():
        end = next((index for index in range(start + 1, len(found)) if index in starts), len(found))
        own = [index for index in range(start, end) if found[index][0] == line]
        bars = layout.bar_lines[line] if line < len(layout.bar_lines) else []
        left = min(staff.left for staff in layout.lines[line])
        edges = []
        for index in own:
            after = [x for x in bars if x > found[index][1][1] + 0.5 * layout.space]
            if not after:
                break
            edges.append(after[0])
        if len(edges) != len(own) or any(b <= a for a, b in pairwise(edges)):
            continue
        previous = left
        for index, edge in zip(own, edges, strict=True):
            measures[index].set("width", _number(layout.tenths(edge - previous)))
            previous = edge


def _number(value: float) -> str:
    """A length written with two decimals, as MusicXML files do."""
    return f"{value:.2f}"
