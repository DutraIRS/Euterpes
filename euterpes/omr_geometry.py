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

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field, replace
from functools import lru_cache
from itertools import pairwise
from pathlib import Path
from statistics import fmean, median
from typing import Any
from xml.etree import ElementTree

from euterpes.core.duration import Duration
from euterpes.core.engraving.title_block import UNDER_HEAD
from euterpes.core.importers.placing import half_width
from euterpes.core.musicxml_names import NOTE_TYPES
from euterpes.core.picture_dpi import resolutions
from euterpes.omr_picture import grey_picture, ink_of, runs_of, version_of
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
KEYS = 3.4, 7.0
"""Where a key signature begins, from the left end of its staff, in staff spaces: past the clef."""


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
        head: How far down the page its titles begin; None for a page without any.
    """

    width: float
    height: float
    dpi: float | None
    space: float
    lines: list[list[Staff]]
    bar_lines: list[list[float]] = field(default_factory=list)
    head: float | None = None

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
        """The top margin, in pixels: :data:`MARGIN_MM`, or less where a staff or title is higher.

        LilyPond sets the titles :data:`~euterpes.core.engraving.title_block.UNDER_HEAD` under it.
        """
        highest = min(staff.top for line in self.lines for staff in line) - ROOM * self.space
        if self.head is not None:
            highest = min(highest, self.head - UNDER_HEAD * self.space)
        return min(self.mm_to_pixels(MARGIN_MM), max(highest, 0.0))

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
    """The resolution a picture file says it has, in dots per inch; None when it says none.

    Read from the file's header, with no library that decodes pictures: see
    :mod:`euterpes.core.picture_dpi`.
    """
    try:
        with open(picture, "rb") as file:
            said = resolutions(file)
    except OSError:  # a picture that cannot be opened here is still read without its size
        return None
    across = said[0] if said else None
    return across if across is not None and 0 < across < math.inf else None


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


WALK = 0.5
"""How far a staff is followed at a time, and over what width it is looked at, in staff spaces."""
SHOWN = 0.75
"""How much of that width a line is dark across, where it shows."""
THICK = 0.35
"""How thick a staff's line is at most, in staff spaces."""
LINES_SEEN = 4
"""How many of its five lines show where a staff goes on: one may be worn, or lost in a beam."""
BROKEN = 2.0
"""How far a staff's lines may break off and still go on, in staff spaces."""


@dataclass(frozen=True, slots=True)
class _Drawn:
    """A picture: where its ink is, and how light each point is."""

    ink: Any
    grey: Any


def settled(
    page: Any, lines: Sequence[Sequence[Staff]], space: float
) -> tuple[list[list[Staff]], float]:
    """The staves of a page where their lines are printed, and the staff space they show.

    The staff finder tells where a staff is to about a staff space, and now and then sees only
    a part of one. So each is followed along its five lines, both ways, to where they stop.

    Args:
        page: The picture, or its path.
        lines: The staves of each line of music, as the finder has them.
        space: The staff space, in pixels.
    """
    asked = tuple(map(tuple, lines))
    if isinstance(page, str | Path):
        staves, exact = _settled_in(str(page), version_of(page), asked, space)
    else:
        staves, exact = _settled_on(page, asked, space)
    return [list(line) for line in staves], exact


type _Staves = tuple[tuple[Staff, ...], ...]
"""The staves of each line of music of a page."""


@lru_cache(maxsize=1)
def _settled_in(
    path: str, _version: tuple[int, int], lines: _Staves, space: float
) -> tuple[_Staves, float]:
    """:func:`settled` for a file, known by its version: a page asks it again and again."""
    return _settled_on(path, lines, space)


def _settled_on(page: Any, lines: _Staves, space: float) -> tuple[_Staves, float]:
    """What :func:`settled` tells, measured on the page."""
    grey = grey_picture(page)
    drawn = _Drawn(ink_of(grey) > 0, grey)
    seen: list[float] = []
    staves = [[_settled(drawn, staff, space, seen) for staff in line] for line in lines]
    exact = median(seen) if seen else space
    return tuple(
        tuple(replace(s, bottom=s.top + 4 * exact) for s in line) for line in staves
    ), exact


def _settled(drawn: _Drawn, staff: Staff, space: float, seen: list[float]) -> Staff:
    """One staff where its lines are printed; as it was found where they do not show.

    What its lines are apart is added to ``seen``.
    """
    step = max(2, round(WALK * space))
    for x in range(round(staff.left), round(staff.right), step):
        first = _comb_at(drawn, x, step, staff.top, space, reach=0.5 * space)
        if first is not None:
            break
    else:
        return staff
    left, before = _followed(drawn, x, first, space, -step)
    right, after = _followed(drawn, x, first, space, step)
    combs = [first, *before, *after]
    seen.append(fmean(apart for _top, apart in combs))
    top = fmean(top for top, _apart in combs)
    return Staff(left, top, right, top + 4 * space)


def _followed(
    drawn: _Drawn, x: int, first: tuple[float, float], space: float, step: int
) -> tuple[float, list[tuple[float, float]]]:
    """Where a staff's lines stop on one side of a place on it, and its lines on the way."""
    ink = drawn.ink
    combs, top, seen, wide = [], first[0], x, abs(step)
    at = x + step
    while 0 <= at < ink.shape[1] and abs(at - seen) <= BROKEN * space:
        found = _comb_at(drawn, at, wide, top, space, reach=0.15 * space)
        if found is not None:
            combs.append(found)
            top, seen = found[0], at
        at += step
    # The last piece seen whole reaches some way further, as far as its lines are dark.
    rows = [round(top + line * space) for line in range(5)]
    end, columns = seen, range(seen, seen + 3 * step, 1 if step > 0 else -1)
    for column in columns:
        if not 0 <= column < ink.shape[1]:
            break
        dark = sum(bool(ink[max(row - 1, 0) : row + 2, column].any()) for row in rows)
        if dark < LINES_SEEN:
            break
        end = column
    return float(end), combs


def _comb_at(
    drawn: _Drawn, x: int, wide: int, guess: float, space: float, reach: float
) -> tuple[float, float] | None:
    """How high a staff's top line stands at a place across, and how far its lines are apart.

    It is looked for near a guess; None where no staff is there, or none of its lines is to be
    told from what is over it.
    """
    import numpy

    first = max(0, round(guess - reach) - 2)
    piece = (
        slice(first, round(guess + reach + 4 * space) + 4),
        slice(max(0, x - wide // 2), max(0, x - wide // 2) + wide),
    )
    window = drawn.ink[piece]
    if not window.size:
        return None
    dark = window.mean(axis=1)
    near = numpy.maximum(dark, numpy.maximum(_moved(dark, 1), _moved(dark, -1)))
    offs = numpy.arange(round(guess - reach), round(guess + reach) + 1) - first
    rows = numpy.rint(offs[:, None] + space * numpy.arange(5)).astype(int)
    rows = numpy.clip(rows, 0, len(dark) - 1)
    shown = (near[rows] >= SHOWN).sum(axis=1)
    if not len(shown) or shown.max() < LINES_SEEN:
        return None
    best = int(numpy.argmax(numpy.where(shown == shown.max(), dark[rows].sum(axis=1), -1.0)))
    shade = 255.0 - drawn.grey[piece].mean(axis=1)  # a thin line's edges are grey: they tell more
    half = max(2, round(0.3 * space))
    middles: dict[int, float] = {}
    for line, row in enumerate(rows[best]):
        around = slice(max(row - half, 0), row + half + 1)
        # A line, and not a beam or a head over it.
        if near[row] >= SHOWN and dark[around].sum() < THICK * space:
            tone = shade[around] - shade[around].min()
            if not tone.any():  # one grey all over, as past the edge of what was scanned
                continue
            weighed = float((tone * numpy.arange(len(tone))).sum() / tone.sum())
            middles[line] = first + max(row - half, 0) + weighed
    apart = space
    if 0 in middles and 4 in middles:
        apart = (middles[4] - middles[0]) / 4
    tops = [middle - line * apart for line, middle in middles.items()]
    return (median(tops), apart) if tops else None


def _moved(row: Any, by: int) -> Any:
    """A row of numbers moved along by one, a nought coming in at its end."""
    import numpy

    out = numpy.zeros_like(row)
    if by > 0:
        out[by:] = row[:-by]
    else:
        out[:by] = row[-by:]
    return out


type NotesSeen = Callable[
    [ElementTree.Element], list[tuple[ElementTree.Element, tuple[float, float]]]
]
"""What tells the notes and rests of a measure, each with where on the picture its middle is."""

VALUES = {name: log2 for log2, name in NOTE_TYPES.items()}
"""The note value of a MusicXML ``type``."""

LINE_ROW = 0.5
"""How much of a staff's width a row must be dark across to be one of its lines."""


def after_clefs(signs: Sequence[tuple[float, float]], layout: PageLayout) -> list[float]:
    """How far from the left end of each staff its key signature begins, in staff spaces.

    It is where the first sharp or flat of the staff stands: if it has a key, that is of it.

    Args:
        signs: The sharps and flats of the page: the left of each, and how far down it stands.
        layout: The page's layout.
    """
    lefts = []
    for staff in (staff for line in layout.lines for staff in line):
        space = staff.height / 4
        own = (
            (left - staff.left) / space
            for left, y in signs
            if staff.top - space <= y <= staff.bottom + space
        )
        lefts += sorted(left for left in own if KEYS[0] <= left <= KEYS[1])[:1]
    return lefts


def write_layout(
    score: ElementTree.Element,
    layout: PageLayout,
    measures: list[list[tuple[int | None, tuple[float, float]]]],
    first_page: bool,
    seen: NotesSeen | None = None,
) -> None:
    """Write a page's layout into the MusicXML homr wrote for it.

    Args:
        score: homr's ``score-partwise``.
        layout: The page's layout.
        measures: For each part, each measure's line (or None where it has no note seen) and
            the leftmost and rightmost of its notes, in the picture's pixels.
        first_page: Whether this is the first page, whose head holds the ``<defaults>``.
        seen: What tells the notes and rests of a measure, each with where on the picture its
            middle is, for their places along it to be written.
    """
    if first_page:
        _leave_stems(score)
        if layout.dpi:
            _write_defaults(score, layout)
    for part, found in zip(score.findall("part"), measures, strict=True):
        last: int | None = None
        starts: dict[int, int] = {}
        own = part.findall("measure")
        for index, (measure, (line, _notes)) in enumerate(zip(own, found, strict=True)):
            if line is not None and line != last:
                starts[index] = line
                _write_system(measure, layout, line, first=last is None)
                if last is None and not first_page:  # its lines stand under its own margin
                    own_page = ElementTree.Element("page-layout")
                    _write_margins(own_page, layout)
                    _printed(measure).insert(0, own_page)
                last = line
        _write_widths(part, layout, found, starts, seen)


def _leave_stems(score: ElementTree.Element) -> None:
    """Say that the stems are not the page's: homr writes them from the voices it dealt."""
    known = score.find("identification")
    if known is None:
        known = ElementTree.Element("identification")
        score.insert(1 if score.find("work") is not None else 0, known)
    encoding = known.find("encoding")
    if encoding is None:
        encoding = ElementTree.SubElement(known, "encoding")
    ElementTree.SubElement(encoding, "supports", element="stem", type="no")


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
    _write_margins(page, layout)
    defaults.insert(0, scaling)
    defaults.insert(1, page)


def _write_margins(page: ElementTree.Element, layout: PageLayout) -> None:
    """The margins of a page, in its ``<page-layout>``."""
    margins = ElementTree.SubElement(page, "page-margins", type="both")
    for name, pixels in (
        ("left-margin", layout.left_margin),
        ("right-margin", layout.right_margin),
        ("top-margin", layout.top_margin),
        ("bottom-margin", layout.bottom_margin),
    ):
        ElementTree.SubElement(margins, name).text = _number(layout.tenths(pixels))


def _write_system(measure: ElementTree.Element, layout: PageLayout, line: int, first: bool) -> None:
    """The place of the line beginning at a measure, in the measure's ``<print>``."""
    printed = _printed(measure)
    for child in list(printed):
        if child.tag in ("page-layout", "system-layout", "staff-layout"):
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


def _printed(measure: ElementTree.Element) -> ElementTree.Element:
    """The ``<print>`` of a measure, put there if it has none."""
    printed = measure.find("print")
    if printed is None:
        printed = ElementTree.Element("print")
        measure.insert(0, printed)
    return printed


def _write_widths(
    part: ElementTree.Element,
    layout: PageLayout,
    found: list[tuple[int | None, tuple[float, float]]],
    starts: dict[int, int],
    seen: NotesSeen | None,
) -> None:
    """Each measure's width, where the line's bar lines are as many as its measures.

    A measure's width runs from the bar line before it (the line's left end for the first)
    to the bar line ending it: the first bar line standing after its notes. Those are placed
    along it (``default-x``), each by its left.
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
            for note, (x, _y) in seen(measures[index]) if seen else ():
                value = Duration(VALUES.get(note.findtext("type") or "", 2))
                left = layout.tenths(x - previous) - 10 * half_width(_is_rest(note), value)
                note.set("default-x", _number(left))
            previous = edge


def _is_rest(note: ElementTree.Element) -> bool:
    return note.find("rest") is not None


def _number(value: float) -> str:
    """A length written with two decimals, as MusicXML files do."""
    return f"{value:.2f}"
