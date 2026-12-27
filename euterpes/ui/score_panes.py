"""The panes of the score view: which lines of music show where, in each of its three ways.

The layout is drawn in *panes*, each moving some of its lines into place by a single offset.
Painting, the cursor and the mouse all go through the same panes.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from PySide6.QtCore import QPointF, QRectF, QSize

from euterpes.core.engraving import Layout, System
from euterpes.core.engraving.pages import page_top
from euterpes.core.page_scale import Margins
from euterpes.ui.score_painter import page_breaks

SHEET_GAP = 18.0
"""The desk showing around and between the sheets of page mode, in pixels."""

FOLLOW_TOP = 12.0
"""Follow mode: the least room above the line, in pixels, when the view cannot centre it."""

_EVERYWHERE = QRectF(-1e7, -1e7, 2e7, 2e7)


@dataclass(frozen=True, slots=True)
class Pane:
    """Some lines of the layout, moved into place in the view.

    Attributes:
        systems: The lines of music it shows.
        header: Whether the title and composer are drawn in it.
        dx: What is added to the x of a layout pixel to place it in the view.
        dy: What is added to the y of a layout pixel.
        clip: Where it may paint, in pixels of the view: exactly its own lines.
        sheet: The paper drawn behind it, in pixels of the view, or None.
        top: The highest layout y it shows, in staff spaces.
        bottom: The lowest layout y it shows, in staff spaces.
    """

    systems: tuple[System, ...]
    header: bool
    dx: float
    dy: float
    clip: QRectF
    sheet: QRectF | None
    top: float
    bottom: float

    def to_layout(self, point: QPointF, zoom: float) -> tuple[float, float]:
        """The layout point, in staff spaces, under a point of the view."""
        return (point.x() - self.dx) / zoom, (point.y() - self.dy) / zoom

    def holds(self, system_index: int) -> bool:
        """Whether the line of this index is drawn in this pane."""
        return any(system.index == system_index for system in self.systems)


@dataclass(frozen=True, slots=True)
class Paper:
    """The sheet of page mode, in staff spaces.

    Attributes:
        width: How wide a sheet is.
        height: How high.
        margins: Its blank rims.
        fixed: Whether it is real paper, rather than a sheet that fits the window.
        first_number: The number printed on the first sheet, which says which sheets of a
            two-sided book are left-hand ones.
    """

    width: float
    height: float
    margins: Margins
    fixed: bool
    first_number: int = 1


def scroll_pane(layout: Layout) -> Pane:
    """The one pane of scroll mode: every line, top to bottom."""
    return Pane(layout.systems, True, 0.0, 0.0, _EVERYWHERE, None, -1e6, 1e6)


def follow_pane(layout: Layout, shift: float, zoom: float, height: int) -> Pane:
    """The one pane of follow mode: the endless line, slid ``shift`` staff spaces to the left.

    The line rides the middle of a view ``height`` pixels high, as the track of a rhythm game
    does.
    """
    system = layout.systems[0] if layout.systems else None
    top, bottom = (system.top, system.bottom) if system is not None else (0.0, 0.0)
    dy = max(height / 2 - (top + bottom) / 2 * zoom, FOLLOW_TOP - top * zoom)
    return Pane(layout.systems, False, -shift * zoom, dy, _EVERYWHERE, None, top, bottom)


def sheet_panes(
    layout: Layout,
    paper: Paper,
    zoom: float,
    view_width: int,
    together: int = 1,
) -> tuple[list[list[System]], tuple[Pane, ...], QSize]:
    """The sheets of page mode placed in the view, each with the lines that fit on it.

    The sheets come in sets of ``together`` side by side (two make a book's spread); the sets
    stack down the view.

    Returns:
        The lines of each sheet, a pane for each, and the room they need in pixels.
    """
    height, margins = paper.height, paper.margins
    room = height - margins.top - margins.bottom
    pages = page_breaks(layout, room, below=margins.bottom)
    sheet_width = paper.width * zoom
    set_width = together * sheet_width + (together - 1) * SHEET_GAP
    wide = int(set_width + 2 * SHEET_GAP) if paper.fixed else 320
    left = max((max(view_width, wide) - set_width) / 2, SHEET_GAP)
    # The sheet's margin goes where the instrument names start, not at the staves, so the names
    # stand inside it and the lines end at the other one.
    layout_left = _own_margin(layout)
    panes = []
    x = left
    y = row_bottom = SHEET_GAP
    for index, systems in enumerate(pages):
        column = index % together
        if column == 0 and index:  # a new set, below the last
            x, y = left, row_bottom + SHEET_GAP
        top = page_top(systems, index)
        bottom = systems[-1].bottom + 0.5 if systems else top + room
        # A line taller than the sheet's room (a big score on a small window) stretches
        # its sheet: a line is never cut, and the view scrolls over it.
        content = (systems[-1].bottom if systems else top) - top
        sheet = QRectF(x, y, sheet_width, max(height, content + height - room) * zoom)
        dx = x + (margins.sides(paper.first_number + index)[0] - layout_left) * zoom
        dy = sheet.top() + margins.top * zoom - top * zoom
        clip = QRectF(sheet.left(), top * zoom + dy, sheet_width, (bottom - top) * zoom)
        panes.append(Pane(tuple(systems), index == 0, dx, dy, clip, sheet, top, bottom))
        row_bottom = max(row_bottom, sheet.bottom()) if column else sheet.bottom()
        x = sheet.right() + SHEET_GAP
    if together > 1:  # the sheets of a spread are as tall as the taller
        for start in range(0, len(panes), together):
            group = panes[start : start + together]
            tallest = max(p.sheet.height() for p in group if p.sheet is not None)
            for offset, pane in enumerate(group):
                if pane.sheet is not None and pane.sheet.height() < tallest:
                    sheet = QRectF(pane.sheet)
                    sheet.setHeight(tallest)
                    panes[start + offset] = replace(pane, sheet=sheet)
    return pages, tuple(panes), QSize(wide, int(row_bottom + SHEET_GAP))


def _own_margin(layout: Layout) -> float:
    """The layout's own left margin, where the instrument names start, in staff spaces."""
    return (layout.width - layout.options_width) / 2


def music_left(layout: Layout, panes: Sequence[Pane], pane: Pane, zoom: float) -> float:
    """Where the lines start in the view, in pixels: on this pane's sheet or the first beside it."""
    beside = [
        other
        for other in panes
        if other.sheet is not None
        and pane.sheet is not None
        and other.sheet.top() == pane.sheet.top()
    ]
    return min(other.dx for other in beside or [pane]) + _own_margin(layout) * zoom


def pane_of(panes: Sequence[Pane], system_index: int) -> Pane | None:
    """The pane that draws the line of this index."""
    return next((pane for pane in panes if pane.holds(system_index)), None)


def pane_at(panes: Sequence[Pane], point: QPointF) -> Pane | None:
    """The pane of the music or the sheet under a point, or else the nearest one."""
    best: tuple[float, Pane] | None = None
    for pane in panes:
        if pane.clip.contains(point) or (pane.sheet is not None and pane.sheet.contains(point)):
            return pane
        distance = max(pane.clip.top() - point.y(), point.y() - pane.clip.bottom(), 0.0)
        if best is None or distance < best[0]:
            best = (distance, pane)
    return best[1] if best else None


def sheet_holding(panes: Sequence[Pane], rect: QRectF) -> QRectF | None:
    """The sheet the middle of a part of the view is on, if it is on one."""
    for pane in panes:
        if pane.sheet is not None and pane.sheet.contains(rect.center()):
            return pane.sheet
    return None
