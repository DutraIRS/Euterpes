"""The panes of the score view: which lines of music show where, in each of its three ways.

The layout is drawn in *panes*, each moving some of its lines into place by a single offset.
Painting, the cursor and the mouse all go through the same panes.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF, QSize

from euterpes.core.engraving import Layout, System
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
        margin: Its blank rim.
        fixed: Whether it is real paper, rather than a sheet that fits the window.
    """

    width: float
    height: float
    margin: float
    fixed: bool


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
    layout: Layout, paper: Paper, zoom: float, view_width: int
) -> tuple[list[list[System]], tuple[Pane, ...], QSize]:
    """The sheets stacked down the view, each with the lines that fit on it.

    Returns:
        The lines of each sheet, a pane for each, and the room they need in pixels.
    """
    height, margin = paper.height, paper.margin
    pages = page_breaks(layout, height - 2 * margin)
    sheet_width = paper.width * zoom
    wide = int(sheet_width + 2 * SHEET_GAP) if paper.fixed else 320
    left = max((max(view_width, wide) - sheet_width) / 2, SHEET_GAP)
    layout_left = min((s.left for s in layout.systems), default=0.0)
    panes = []
    y = SHEET_GAP
    for index, systems in enumerate(pages):
        top = 0.0 if index == 0 or not systems else systems[0].top - 1.0
        bottom = systems[-1].bottom + 0.5 if systems else top + height - 2 * margin
        # A line taller than the sheet's room (a big score on a small window) stretches
        # its sheet: a line is never cut, and the view scrolls over it.
        content = (systems[-1].bottom if systems else top) - top
        sheet = QRectF(left, y, sheet_width, max(height, content + 2 * margin) * zoom)
        dx = left + (margin - layout_left) * zoom
        dy = sheet.top() + margin * zoom - top * zoom
        clip = QRectF(sheet.left(), top * zoom + dy, sheet_width, (bottom - top) * zoom)
        panes.append(Pane(tuple(systems), index == 0, dx, dy, clip, sheet, top, bottom))
        y = sheet.bottom() + SHEET_GAP
    return pages, tuple(panes), QSize(wide, int(y))


def pane_of(panes: Sequence[Pane], system_index: int) -> Pane | None:
    """The pane that draws the line of this index."""
    return next((pane for pane in panes if pane.holds(system_index)), None)


def pane_at(panes: Sequence[Pane], point: QPointF) -> Pane | None:
    """The pane under a point, or the nearest one."""
    best: tuple[float, Pane] | None = None
    for pane in panes:
        if pane.clip.contains(point):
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
