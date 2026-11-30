"""The ⊕ signs on the bar lines while a Bar tool is armed (ADR 9 §6), and a bar being dragged.

A click on a ⊕ writes an empty bar there; a bar dragged sideways changes places.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QPainter, QPen

from euterpes.core.engraving import Layout
from euterpes.core.model import Bar

RADIUS = 0.8
"""The radius of a ⊕, in staff spaces."""
ABOVE = 2.0
"""How far above a staff's top line the middle of its ⊕ stands, in staff spaces."""
REACH = 0.3
"""How far outside its circle a click still finds a ⊕, in staff spaces."""


@dataclass(frozen=True, slots=True)
class Handle:
    """One ⊕: where it is, the bar a click writes a new one before, and on which staff.

    Attributes:
        system: The line of music it stands on.
        x: Its middle, in the layout's staff spaces.
        y: Its middle.
        index: The bar the new one goes before; the number of bars for the one at the end.
        staff: The only staff that gets the bar, or None for every staff.
    """

    system: int
    x: float
    y: float
    index: int
    staff: int | None


@dataclass(slots=True)
class BarDrag:
    """The mouse held down on a bar: a click if let go there, a move if dragged away.

    Attributes:
        start: Where the button went down, in the view.
        bar: The bar it went down on.
        staff: The staff it went down on.
        target: The bar the pointer is over now.
        moved: Whether it has been dragged far enough to be a drag.
    """

    start: QPointF
    bar: int
    staff: int
    target: int | None = None
    moved: bool = False


def handles(layout: Layout, bars: Sequence[Bar], per_staff: bool) -> list[Handle]:
    """The ⊕ signs of a layout: above each bar line, once, or once for each staff."""
    found = []
    for index, system_index, x in layout.barlines([bar.start for bar in bars]):
        system = layout.systems[system_index]
        if per_staff:
            numbers = system.staff_numbers or tuple(range(len(system.staff_tops)))
            found.extend(
                Handle(system_index, x, top - ABOVE, index, number)
                for top, number in zip(system.staff_tops, numbers, strict=True)
            )
        else:
            found.append(Handle(system_index, x, system.staff_tops[0] - ABOVE, index, None))
    return found


def handle_at(shown: Iterable[Handle], x: float, y: float) -> Handle | None:
    """The ⊕ under a point of the layout, or None."""
    reach = (RADIUS + REACH) ** 2
    return next((h for h in shown if (h.x - x) ** 2 + (h.y - y) ** 2 <= reach), None)


def paint(
    painter: QPainter, shown: Iterable[Handle], zoom: float, accent: QColor, paper: QColor
) -> None:
    """Draw the ⊕ signs, in the painter's layout coordinates."""
    painter.save()
    painter.setPen(QPen(accent, max(zoom * 0.18, 1.0)))
    painter.setBrush(paper)
    radius, arm = RADIUS * zoom, RADIUS * zoom * 0.55
    for handle in shown:
        middle = QPointF(handle.x * zoom, handle.y * zoom)
        painter.drawEllipse(middle, radius, radius)
        painter.drawLine(middle - QPointF(arm, 0), middle + QPointF(arm, 0))
        painter.drawLine(middle - QPointF(0, arm), middle + QPointF(0, arm))
    painter.restore()
