r"""How far an engraved page stands from the scan it reproduces, measured, never judged by eye.

Both PDFs are drawn at one resolution, so a millimetre of one is a millimetre of the other. On
each page the staves, the systems they form and the bar lines of each system are found in the
ink, and the two pages are compared system by system: where each begins and ends, how many bar
lines it has and where each stands. The verdict is the largest difference against a tolerance;
overlays put the two inks on one picture, to look at afterwards.

    python tools/fidelity/page_fidelity.py --scan scan.pdf --pages 8-27 --pdf engraved.pdf
        [--dpi 300] [--tolerance-mm 1] [--overlays DIR] [--bars] [--json]

The scan's pages are the ones named; the engraved PDF's pages are taken in order and paired
with them. ``--bars`` also prints, for each system of the scan, the ``\euterpes-bars`` line
that puts the bar lines where the scan has them. Exit code 1 when any system misses the
tolerance, or a count does not match.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

import cv2
import numpy as np

MM_PER_INCH = 25.4
PAGE_DPI = 300.0
"""The resolution both PDFs are drawn at: as fine as a scan worth reading."""

OPENING_MM = 5.0
"""The length of the horizontal opening that keeps staff lines and little else."""

LINE_ROW_SHARE = 0.25
"""A staff-line row has long ink across at least this share of the page's width."""

SPACE_MM = (1.0, 4.5)
"""Lines this far apart, five of them evenly, are a staff."""

INK_CONTRAST = 0.5
"""How far from the paper's tone towards the darkest a pixel must be to be ink."""

BARLINE_COVERAGE = 0.9
"""A bar line has ink over at least this share of its system's height."""

BARLINE_OVERHANG = 0.6
"""A bar line reaches no further than this many spaces past the system's outer lines; a stem
through a staff reaches further."""

INF = float("inf")


@dataclass(frozen=True)
class Staff:
    """Five staff lines found on a page, in pixels.

    Attributes:
        lines: The y of each line, top to bottom.
        left: Where the lines begin.
        right: Where they end.
    """

    lines: tuple[float, ...]
    left: float
    right: float

    @property
    def top(self) -> float:
        """The y of the top line."""
        return self.lines[0]

    @property
    def bottom(self) -> float:
        """The y of the bottom line."""
        return self.lines[-1]

    @property
    def space(self) -> float:
        """The staff space: a quarter of the staff's height."""
        return (self.lines[-1] - self.lines[0]) / 4


@dataclass(frozen=True)
class System:
    """The staves one bar line crosses, and where its bar lines begin, in pixels."""

    staves: tuple[Staff, ...]
    barlines: tuple[float, ...]

    @property
    def top(self) -> float:
        """The top line of the first staff."""
        return self.staves[0].top

    @property
    def bottom(self) -> float:
        """The bottom line of the last staff."""
        return self.staves[-1].bottom

    @property
    def left(self) -> float:
        """Where the staff lines begin."""
        return min(staff.left for staff in self.staves)

    @property
    def right(self) -> float:
        """Where the staff lines end."""
        return max(staff.right for staff in self.staves)

    @property
    def space(self) -> float:
        """The staff space of its first staff."""
        return self.staves[0].space

    def edges(self) -> tuple[float, ...]:
        r"""The bar lines as ``\euterpes-bars`` wants them: in staff spaces from the left end.

        The bar line at the left end itself, where a system of several staves begins, is
        not one of them.
        """
        return tuple(
            round((x - self.left) / self.space, 2)
            for x in self.barlines
            if x - self.left > self.space / 2
        )


@dataclass(frozen=True)
class Page:
    """What was measured on one page."""

    width: int
    height: int
    dpi: float
    skew_degrees: float
    systems: tuple[System, ...]

    def mm(self, pixels: float) -> float:
        """A length of the page in millimetres."""
        return pixels * MM_PER_INCH / self.dpi

    def size_mm(self) -> tuple[float, float]:
        """The page's width and height in millimetres."""
        return round(self.mm(self.width), 1), round(self.mm(self.height), 1)


@dataclass(frozen=True)
class SystemReport:
    r"""One system of the engraved page against the same system of the scan, in millimetres.

    The differences are engraved minus scan; None where one page lacks the system. The bar
    deltas are given only when both have as many bar lines. The edges are each page's bar
    lines in staff spaces from the system's left end, as ``\euterpes-bars`` takes them.
    """

    number: int
    top: float | None
    bottom: float | None
    left: float | None
    right: float | None
    bars_scan: int
    bars_made: int
    bar_deltas: tuple[float, ...]
    overlap: float
    edges_scan: tuple[float, ...] = ()
    edges_made: tuple[float, ...] = ()
    above_scan: float | None = None
    """How far the ink reaches above the first staff's top line on the scan, in mm."""
    above_made: float | None = None
    """The same on the engraved page: a Y-offset places the top of the ink, so this moves the
    staff."""
    space_mm: float | None = None
    """The engraved page's staff space, to say the differences in staff spaces."""

    def worst(self) -> float:
        """The largest difference; infinite when a count does not match."""
        edges = (self.top, self.bottom, self.left, self.right)
        if any(edge is None for edge in edges) or self.bars_scan != self.bars_made:
            return INF
        return max(abs(value) for value in (*edges, *self.bar_deltas) if value is not None)


@dataclass(frozen=True)
class PageReport:
    """One page of the engraved PDF against one of the scan."""

    scan_page: int
    made_page: int
    scan_mm: tuple[float, float]
    made_mm: tuple[float, float]
    systems_scan: int
    systems_made: int
    skew_scan: float
    systems: tuple[SystemReport, ...]

    def worst(self) -> float:
        """The largest difference on the page; infinite when the systems do not match up."""
        if self.systems_scan != self.systems_made:
            return INF
        return max((system.worst() for system in self.systems), default=0.0)


# Measuring one page -----------------------------------------------------------------------------


def ink_of(grey: np.ndarray) -> np.ndarray:
    """The ink of a grey page as 0 or 255, dark on the page being 255 here.

    Ink is what lies well below the paper's tone: halfway from the most common tone, the
    paper, to the darkest. A yellowed or shaded scan and a clean rendering read alike.
    """
    paper = int(np.argmax(np.bincount(grey.ravel(), minlength=256)))
    darkest = float(np.percentile(grey, 0.5))
    threshold = paper - INK_CONTRAST * (paper - darkest)
    return np.where(grey < threshold, 255, 0).astype(np.uint8)


def _long_horizontals(ink: np.ndarray, dpi: float) -> np.ndarray:
    kernel = np.ones((1, max(3, int(OPENING_MM * dpi / MM_PER_INCH))), np.uint8)
    return np.asarray(cv2.morphologyEx(ink, cv2.MORPH_OPEN, kernel))


def deskew(ink: np.ndarray, dpi: float) -> tuple[np.ndarray, float]:
    """The ink turned straight by the tilt of its staff lines, and that tilt in degrees.

    The tilt is the median slope, weighted by length, of the long thin pieces of ink a short
    horizontal opening leaves: the staff lines, each fitted by a line through the middle of
    its columns. A page with none is left as it is.
    """
    height, width = ink.shape
    px_per_mm = dpi / MM_PER_INCH
    kernel = np.ones((1, max(3, int(3 * px_per_mm))), np.uint8)
    opened = np.asarray(cv2.morphologyEx(ink, cv2.MORPH_OPEN, kernel))
    count, labels, stats, _centroids = cv2.connectedComponentsWithStats(opened, connectivity=8)
    found = []
    for label in range(1, count):
        x, y, w, h, _area = (int(value) for value in stats[label])
        if w < 10 * px_per_mm or h > w / 10:
            continue  # short, or not thin enough: not a piece of a staff line
        rows, columns = np.nonzero(labels[y : y + h, x : x + w] == label)
        per_column = np.bincount(columns, minlength=w)
        middles = np.bincount(columns, weights=rows, minlength=w)[per_column > 0]
        middles /= per_column[per_column > 0]
        slope = float(np.polyfit(np.flatnonzero(per_column > 0), middles, 1)[0])
        angle = math.degrees(math.atan(slope))
        if abs(angle) <= 5.0:
            found.append((angle, float(w)))
    if not found:
        return ink, 0.0
    found.sort()
    weights = np.cumsum([weight for _angle, weight in found])
    angle = found[int(np.searchsorted(weights, weights[-1] / 2))][0]
    if abs(angle) < 0.02:
        return ink, angle
    matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1.0)
    straight = cv2.warpAffine(ink, matrix, (width, height), flags=cv2.INTER_NEAREST)
    return np.asarray(straight, dtype=np.uint8), angle


def find_staves(ink: np.ndarray, dpi: float) -> list[Staff]:
    """The staves of a straight page: five long lines a staff space apart, top to bottom.

    The staff space is the period of the rows that hold long ink; each staff is the best comb
    of five such rows at that period, so a beam lying along a line, or a line partly hidden,
    upsets nothing.
    """
    opened = _long_horizontals(ink, dpi)
    profile = (opened > 0).mean(axis=1)
    space = staff_space(profile, dpi)
    if space is None:
        return []
    staves: list[Staff] = []
    for _score, top, step in sorted(_combs(profile, space), reverse=True):
        middle = top + 2 * step
        if all(abs(middle - (staff.top + 2 * staff.space)) > 4 * step for staff in staves):
            lines = [_refined(profile, top + k * step) for k in range(5)]
            left, right = _extent(opened, lines, step)
            staves.append(Staff(tuple(lines), left, right))
    return sorted(staves, key=lambda staff: staff.top)


def staff_space(profile: np.ndarray, dpi: float) -> float | None:
    """The period of the rows with long ink, in pixels: the staff space; None without staves."""
    low, high = (int(mm * dpi / MM_PER_INCH) for mm in SPACE_MM)
    centred = profile - profile.mean()
    if not centred.any() or high + 1 >= centred.size:
        return None
    correlation = np.correlate(centred, centred, mode="full")[centred.size - 1 :]
    lag = int(np.argmax(correlation[low : high + 1])) + low
    if correlation[lag] <= 0:
        return None
    before, at, after = correlation[lag - 1], correlation[lag], correlation[lag + 1]
    curve = before - 2 * at + after
    return float(lag + (0.5 * (before - after) / curve if curve else 0.0))


def _combs(profile: np.ndarray, space: float) -> list[tuple[float, int, float]]:
    """Every five rows a staff space apart that all hold long ink, scored by how much.

    A row counts with its neighbours within two rows, for thick or slightly tilted lines.
    """
    padded = np.pad(profile, 2)
    slack = np.max([padded[k : k + profile.size] for k in range(5)], axis=0)
    found = []
    for top in np.flatnonzero(slack > LINE_ROW_SHARE):
        for step in np.arange(space * 0.92, space * 1.08, 0.1):
            rows = np.rint(top + step * np.arange(5)).astype(int)
            if rows[-1] >= profile.size or slack[rows].min() <= LINE_ROW_SHARE:
                continue
            values = profile[rows]
            found.append((float(values.sum() + 4 * values.min()), int(top), float(step)))
    return found


def _refined(profile: np.ndarray, y: float) -> float:
    """A line's y to a fraction of a row: the middle of the long ink within two rows."""
    centre = round(y)
    rows = np.arange(max(0, centre - 2), min(profile.size, centre + 3))
    weights = profile[rows] ** 2
    return float(np.average(rows, weights=weights)) if weights.sum() > 0 else float(y)


def _extent(opened: np.ndarray, lines: list[float], space: float) -> tuple[float, float]:
    """Where a staff's lines begin and end: their longest run, small breaks bridged."""
    band = opened[round(lines[0]) : round(lines[-1]) + 1].max(axis=0)
    columns = np.flatnonzero(band)
    runs = np.split(columns, np.flatnonzero(np.diff(columns) > 2 * space) + 1)
    run = max(runs, key=len)
    return float(run[0]), float(run[-1])


def group_systems(ink: np.ndarray, staves: list[Staff]) -> list[list[Staff]]:
    """The staves grouped into systems: neighbours one vertical line crosses together."""
    groups: list[list[Staff]] = []
    for staff in staves:
        if groups and _joined(ink, groups[-1][-1], staff):
            groups[-1].append(staff)
        else:
            groups.append([staff])
    return groups


def _joined(ink: np.ndarray, upper: Staff, lower: Staff) -> bool:
    top, bottom = round(upper.top), round(lower.bottom)
    left = max(0, int(min(upper.left, lower.left) - 2 * upper.space))
    right = int(max(upper.right, lower.right)) + 1
    band = cv2.dilate(ink[top : bottom + 1, left:right], np.ones((1, 3), np.uint8))
    coverage = (np.asarray(band) > 0).mean(axis=0)
    return bool((coverage >= BARLINE_COVERAGE).any())


def find_barlines(ink: np.ndarray, staves: list[Staff]) -> list[float]:
    """Where each bar line of a system begins: ink from its top line to its bottom line.

    Strokes closer than a staff space (a thin and a thick line) are one bar line; a stroke
    reaching well past the outer lines is a stem, not a bar line.
    """
    top, bottom = round(staves[0].top), round(staves[-1].bottom)
    space = staves[0].space
    dilated = np.asarray(cv2.dilate(ink, np.ones((1, 3), np.uint8)))
    coverage = (dilated[top + 2 : bottom - 1] > 0).mean(axis=0)
    left = min(staff.left for staff in staves) - space
    right = max(staff.right for staff in staves) + space
    hits = np.flatnonzero(coverage >= BARLINE_COVERAGE)
    hits = hits[(hits >= left) & (hits <= right)]
    if hits.size == 0:
        return []
    strokes = [
        (int(group[0]), int(group[-1]))
        for group in np.split(hits, np.flatnonzero(np.diff(hits) > 1) + 1)
    ]
    strokes = [stroke for stroke in strokes if _within(dilated, stroke, top, bottom, space)]
    found: list[float] = []
    last_end = -INF
    for start, end in strokes:
        if start - last_end > space:
            found.append(float(start + 1))  # the dilation widened the stroke by one pixel
        last_end = end
    return found


def _within(
    dilated: np.ndarray, stroke: tuple[int, int], top: int, bottom: int, space: float
) -> bool:
    """Whether a vertical stroke ends near the system's outer lines, as a bar line does."""
    column = dilated[:, (stroke[0] + stroke[1]) // 2] > 0
    middle = (top + bottom) // 2
    above = middle
    while above > 0 and column[above - 1]:
        above -= 1
    below = middle
    while below + 1 < column.size and column[below + 1]:
        below += 1
    return above >= top - BARLINE_OVERHANG * space and below <= bottom + BARLINE_OVERHANG * space


def measure(grey: np.ndarray, dpi: float) -> tuple[Page, np.ndarray]:
    """A page's staves, systems and bar lines, and its straightened ink."""
    ink, skew = deskew(ink_of(grey), dpi)
    staves = find_staves(ink, dpi)
    systems = tuple(
        System(tuple(group), tuple(find_barlines(ink, group)))
        for group in group_systems(ink, staves)
    )
    height, width = ink.shape
    return Page(width, height, dpi, skew, systems), ink


# Comparing two pages ----------------------------------------------------------------------------


def compare(
    scan: Page, scan_ink: np.ndarray, made: Page, made_ink: np.ndarray, numbers: tuple[int, int]
) -> PageReport:
    """The engraved page against the scan, system by system, in millimetres."""
    reports = []
    for number in range(max(len(scan.systems), len(made.systems))):
        one = scan.systems[number] if number < len(scan.systems) else None
        two = made.systems[number] if number < len(made.systems) else None
        report = _system_report(number + 1, one, two, scan, made, scan_ink, made_ink)
        if one is not None and two is not None:
            report = replace(
                report,
                above_scan=round(scan.mm(ink_above(scan_ink, scan, number)), 3),
                above_made=round(made.mm(ink_above(made_ink, made, number)), 3),
                space_mm=round(made.mm(two.space), 4),
            )
        reports.append(report)
    return PageReport(
        numbers[0],
        numbers[1],
        scan.size_mm(),
        made.size_mm(),
        len(scan.systems),
        len(made.systems),
        round(scan.skew_degrees, 3),
        tuple(reports),
    )


def _system_report(
    number: int,
    one: System | None,
    two: System | None,
    scan: Page,
    made: Page,
    scan_ink: np.ndarray,
    made_ink: np.ndarray,
) -> SystemReport:
    edges_scan = () if one is None else one.edges()
    edges_made = () if two is None else two.edges()
    if one is None or two is None:
        bars_scan = 0 if one is None else len(one.barlines)
        bars_made = 0 if two is None else len(two.barlines)
        return SystemReport(
            number, None, None, None, None, bars_scan, bars_made, (), 0.0, edges_scan, edges_made
        )

    def delta(edge_one: float, edge_two: float) -> float:
        return round(made.mm(edge_two) - scan.mm(edge_one), 3)

    deltas = ()
    if len(one.barlines) == len(two.barlines):
        deltas = tuple(delta(a, b) for a, b in zip(one.barlines, two.barlines, strict=True))
    return SystemReport(
        number,
        delta(one.top, two.top),
        delta(one.bottom, two.bottom),
        delta(one.left, two.left),
        delta(one.right, two.right),
        len(one.barlines),
        len(two.barlines),
        deltas,
        round(overlap(scan_ink, made_ink, one, two), 3),
        edges_scan,
        edges_made,
    )


ABOVE_REACH = 8.0
"""How far above a system's top line its ink is looked for, in staff spaces: enough for a
tempo mark over fingerings, short of the words above the music."""


def ink_above(ink: np.ndarray, page: Page, number: int) -> float:
    """How far the ink of a system reaches above its first staff's top line, in pixels.

    Looked for between the system's left and right ends, up to ``ABOVE_REACH`` staff spaces
    over the top line and never past the bottom line of the system before. Ink joined to a
    system's staff lines is that system's; a piece of ink apart from both (a fingering, a
    tempo mark) goes with the system whose joined ink is nearer.
    """
    system = page.systems[number]
    top = int(system.top)
    before = int(page.systems[number - 1].bottom) if number else None
    start = max(0, int(top - ABOVE_REACH * system.space))
    if before is not None:
        start = max(start, before - 1)  # the bottom line of the system before, for its ink
    left, right = int(system.left), int(system.right) + 1
    window = ink[start : top + 3, left:right].astype(np.uint8)
    count, labels, _stats, _centroids = cv2.connectedComponentsWithStats(window, connectivity=8)
    own = np.zeros(count, bool)
    own[np.unique(labels[top - start : top - start + 3])] = True
    own[0] = False
    others = np.zeros(count, bool)
    if before is not None:
        others[np.unique(labels[: before + 2 - start])] = True
        others[0] = False
        others &= ~own
    loose = np.ones(count, bool)
    loose[0] = False
    loose &= ~own & ~others
    if loose.any() and before is not None:
        to_own = cv2.distanceTransform((~own[labels]).astype(np.uint8), cv2.DIST_L2, 3)
        to_others = cv2.distanceTransform((~others[labels]).astype(np.uint8), cv2.DIST_L2, 3)
        for label in np.flatnonzero(loose):
            pixels = labels == label
            own[label] = to_own[pixels].min() <= to_others[pixels].min()
    else:
        own |= loose
    rows = np.flatnonzero(own[labels][: top - start].any(axis=1))
    return float(top - start - rows[0]) if rows.size else 0.0


def overlap(scan_ink: np.ndarray, made_ink: np.ndarray, one: System, two: System) -> float:
    """How much of the two inks coincide inside the box both systems take: their share in common.

    A coarse catch-all for everything the edges and bar lines do not measure: notes, words.
    """
    margin = one.space
    top = max(0, int(min(one.top, two.top) - margin))
    bottom = int(max(one.bottom, two.bottom) + margin) + 1
    left = max(0, int(min(one.left, two.left) - margin))
    right = int(max(one.right, two.right) + margin) + 1
    height = min(scan_ink.shape[0], made_ink.shape[0], bottom)
    width = min(scan_ink.shape[1], made_ink.shape[1], right)
    a = scan_ink[top:height, left:width] > 0
    b = made_ink[top:height, left:width] > 0
    union = int(np.count_nonzero(a | b))
    return float(np.count_nonzero(a & b)) / union if union else 1.0


def overlay(scan_grey: np.ndarray, made_ink: np.ndarray, scan: Page) -> np.ndarray:
    """The scan in grey with the engraved ink in red over it, and the scan's systems boxed."""
    picture = cv2.cvtColor(scan_grey, cv2.COLOR_GRAY2BGR)
    height = min(picture.shape[0], made_ink.shape[0])
    width = min(picture.shape[1], made_ink.shape[1])
    red = made_ink[:height, :width] > 0
    picture[:height, :width][red] = (0, 0, 255)
    for system in scan.systems:
        corner_one = (int(system.left), int(system.top))
        corner_two = (int(system.right), int(system.bottom))
        cv2.rectangle(picture, corner_one, corner_two, (0, 160, 0), 1)
    return np.asarray(picture)


# The command line -------------------------------------------------------------------------------


def pages_arg(text: str) -> list[int]:
    """Page numbers from ``3-5,8``: counted from 1, in the order given."""
    found: list[int] = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            first, last = (int(value) for value in part.split("-", 1))
            if last < first or first < 1:
                raise ValueError(f"not a page range: {part}")
            found.extend(range(first, last + 1))
        else:
            if int(part) < 1:
                raise ValueError(f"not a page: {part}")
            found.append(int(part))
    if not found:
        raise ValueError("no pages given")
    return found


def render(pdf: Path, numbers: list[int], dpi: float) -> list[np.ndarray]:
    """The named pages of a PDF, counted from 1, as grey pictures at ``dpi``."""
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument(str(pdf))
    try:
        pages = []
        for number in numbers:
            if number > len(document):
                raise ValueError(f"{pdf} has {len(document)} pages, no page {number}")
            bitmap = document[number - 1].render(scale=dpi / 72.0, grayscale=True)
            rows = np.asarray(bitmap.to_numpy()).reshape(bitmap.height, -1)[:, : bitmap.width]
            pages.append(np.ascontiguousarray(rows))
        return pages
    finally:
        document.close()


def page_count(pdf: Path) -> int:
    """How many pages a PDF has."""
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument(str(pdf))
    try:
        return len(document)
    finally:
        document.close()


def _describe(report: PageReport, tolerance: float, bars: bool, places: bool = False) -> list[str]:
    sizes = ""
    if report.scan_mm != report.made_mm:
        scan_mm = f"{report.scan_mm[0]}x{report.scan_mm[1]}"
        made_mm = f"{report.made_mm[0]}x{report.made_mm[1]}"
        sizes = f"; sheets {scan_mm} vs {made_mm} mm"
    skew = f"; scan skew {report.skew_scan:+.2f} deg" if abs(report.skew_scan) >= 0.02 else ""
    lines = [
        f"scan page {report.scan_page} vs page {report.made_page}: "
        f"{report.systems_scan} systems vs {report.systems_made}{sizes}{skew}"
    ]
    for system in report.systems:
        if system.top is None:
            lines.append(f"  system {system.number}: missing on one page")
        else:
            counts = f"bars {system.bars_scan} vs {system.bars_made}"
            if system.bar_deltas:
                counts += f", max |dx| {max(abs(d) for d in system.bar_deltas):.2f} mm"
            above = ""
            if system.above_scan is not None and system.above_made is not None:
                above = f"; ink above {system.above_scan:.1f} vs {system.above_made:.1f} mm"
            lines.append(
                f"  system {system.number}: top {system.top:+.2f} bottom {system.bottom:+.2f} "
                f"left {system.left:+.2f} right {system.right:+.2f} mm; {counts}; "
                f"overlap {system.overlap:.2f}{above}"
            )
        if bars and system.edges_scan:
            edges = " ".join(f"{edge:g}" for edge in system.edges_scan)
            lines.append(f'    \\euterpes-bars "{edges}"')
        if places and system.top is not None and system.bottom is not None and system.space_mm:
            # What the file's numbers for this line must change by, to stand as the scan's.
            offset = -system.top / system.space_mm
            distance = -(system.bottom - system.top) / system.space_mm
            lines.append(
                f"    Y-offset {offset:+.2f} spaces, first to last staff {distance:+.2f} spaces"
            )
    worst = report.worst()
    lines.append(f"  worst {worst:.2f} mm: {'PASS' if worst <= tolerance else 'FAIL'}")
    return lines


def main(argv: list[str] | None = None) -> int:
    """Compare the pages and print the report; 1 when the engraving misses the tolerance."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--scan", type=Path, required=True, help="the scanned edition")
    parser.add_argument("--pages", required=True, help="its pages to compare: 8-27 or 8,10")
    parser.add_argument("--pdf", type=Path, required=True, help="the engraved PDF, in order")
    parser.add_argument(
        "--pdf-pages", help="its pages, one for each scan page: 1-20 or 1,3-21; else the first"
    )
    parser.add_argument("--dpi", type=float, default=PAGE_DPI)
    parser.add_argument("--tolerance-mm", type=float, default=1.0)
    parser.add_argument("--overlays", type=Path, help="write one overlay PNG per page here")
    parser.add_argument("--bars", action="store_true", help="print the scan's bar lines")
    parser.add_argument(
        "--places",
        action="store_true",
        help="print how far each line's Y-offset and staff distance are from the scan's",
    )
    parser.add_argument("--json", action="store_true", help="answer in JSON")
    args = parser.parse_args(argv)
    scan_numbers = pages_arg(args.pages)
    if args.pdf_pages:
        made_numbers = [n for n in pages_arg(args.pdf_pages) if n <= page_count(args.pdf)]
        made_numbers = made_numbers[: len(scan_numbers)]
    else:
        made_numbers = list(range(1, min(len(scan_numbers), page_count(args.pdf)) + 1))
    scans = render(args.scan, scan_numbers[: len(made_numbers)], args.dpi)
    mades = render(args.pdf, made_numbers, args.dpi)
    reports = []
    for scan_grey, made_grey, numbers in zip(
        scans, mades, zip(scan_numbers, made_numbers, strict=False), strict=True
    ):
        scan, scan_ink = measure(scan_grey, args.dpi)
        made, made_ink = measure(made_grey, args.dpi)
        reports.append(compare(scan, scan_ink, made, made_ink, numbers))
        if args.overlays:
            args.overlays.mkdir(parents=True, exist_ok=True)
            picture = overlay(scan_grey, made_ink, scan)
            cv2.imwrite(str(args.overlays / f"page{numbers[0]}.png"), picture)
    worst = max((report.worst() for report in reports), default=0.0)
    passes = worst <= args.tolerance_mm and len(scan_numbers) == len(made_numbers)
    if args.json:
        answer: dict[str, Any] = {
            "pages": [asdict(report) for report in reports],
            "worst_mm": None if worst == INF else worst,
            "tolerance_mm": args.tolerance_mm,
            "passes": passes,
        }
        print(json.dumps(answer, indent=2))
    else:
        for report in reports:
            print("\n".join(_describe(report, args.tolerance_mm, args.bars, args.places)))
        if len(scan_numbers) != len(made_numbers):
            print(f"{len(scan_numbers)} scan pages named, {len(made_numbers)} compared")
        print(f"worst {worst:.2f} mm over {len(reports)} pages: {'PASS' if passes else 'FAIL'}")
    return 0 if passes else 1


if __name__ == "__main__":
    sys.exit(main())
