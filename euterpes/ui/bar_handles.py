"""The ⊕ signs on the bar lines while a Bar tool is armed (ADR 9 §6), and a bar being dragged.

A click on a ⊕ writes an empty bar there; a bar dragged sideways changes places.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from PySide6.QtCore import QPointF
from PySide6.QtGui import QColor, QPainter, QPen

from euterpes.core.editing.bar_tools import RADIUS, Handle, handle_at, handles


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


__all__ = ["BarDrag", "Handle", "handle_at", "handles", "paint"]
