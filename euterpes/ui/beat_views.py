"""Other ways to see the beat than the pendulum: a bar of marks, a bouncing ball, a filling circle.

Each draws the same :class:`~euterpes.core.metronome.Swing` the pendulum does, so all of them keep
step with the clicks. They only show the beat: starting the metronome and setting its tempo stay
with the page's buttons, the slider and the pendulum's stick.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QSizePolicy, QWidget

from euterpes.core.metronome import Swing
from euterpes.i18n import N_
from euterpes.ui import theme

VIEWS = {
    "pendulum": N_("Pendulum"),
    "bar": N_("Bar of beats"),
    "ball": N_("Swinging ball"),
    "circle": N_("Circle"),
}
"""The ways the Metronome page can show the beat, by settings value, with their names."""

FRESH = 0.25
"""How much of a beat a click stays lit after it sounds."""


class BeatView(QWidget):
    """Shows where the metronome is in its bar; painted by the subclasses."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._swing: Swing | None = None
        self._per_bar = 4
        self.setMinimumSize(180, 150)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_swing(self, swing: Swing | None, per_bar: int) -> None:
        """Show the metronome at ``swing``, or at rest with None, in bars of ``per_bar`` beats."""
        if (swing, per_bar) != (self._swing, self._per_bar):
            self._swing, self._per_bar = swing, max(per_bar, 1)
            self.update()

    @property
    def through_bar(self) -> float:
        """How far through its bar the metronome is, from 0 to just under 1."""
        if self._swing is None:
            return 0.0
        within = self._swing.beats - math.floor(self._swing.beats)
        return ((self._swing.beat - 1) % self._per_bar + within) / self._per_bar

    def fresh(self) -> bool:
        """Whether a click sounded a moment ago, to light it."""
        swing = self._swing
        return swing is not None and swing.beats - math.floor(swing.beats) < FRESH

    def beat_colour(self, number: int) -> QColor:
        """The colour of a beat of the bar, from 1: the accent for the first, lit when it sounds."""
        current = theme.current()
        sounding = self._swing is not None and self._swing.beat == number and self.fresh()
        if sounding:
            return current.q("accent") if number == 1 else current.q("text")
        return current.q("text_muted")

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the view in the middle of the widget, at the largest size that fits."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.draw(painter, QRectF(self.rect()).adjusted(12, 12, -12, -12))
        painter.end()

    def draw(self, painter: QPainter, box: QRectF) -> None:
        """Draw the view in ``box``."""
        raise NotImplementedError


class BarView(BeatView):
    """A row of marks, one for each beat of the bar, filling up as the bar goes by."""

    def draw(self, painter: QPainter, box: QRectF) -> None:
        """Draw the marks, the ones gone by filled, the sounding one lit."""
        current = theme.current()
        count = self._per_bar
        gap = box.width() / count
        height = min(box.height() * 0.6, gap * 2.5)
        top = box.center().y() - height / 2
        gone = math.floor(self.through_bar * count) if self._swing is not None else -1
        for index in range(count):
            mark = QRectF(box.left() + gap * (index + 0.3), top, gap * 0.4, height)
            painter.setPen(QPen(current.q("border_strong"), 1.5))
            painter.setBrush(
                self.beat_colour(index + 1) if index <= gone else current.q("surface_alt")
            )
            painter.drawRoundedRect(mark, 4, 4)


class BallView(BeatView):
    """A ball that swings from end to end of a box, reaching one end on each click."""

    def draw(self, painter: QPainter, box: QRectF) -> None:
        """Draw the box around the ball's path and the ball where the swing puts it."""
        current = theme.current()
        y = box.center().y()
        radius = min(box.height() * 0.12, box.width() * 0.06)
        room = radius * 0.35
        left, right = box.left() + radius + room, box.right() - radius - room
        painter.setPen(QPen(current.q("border_strong"), 2))
        painter.setBrush(current.q("surface_alt"))
        reach = radius + room
        frame = QRectF(left - reach, y - reach, right - left + 2 * reach, 2 * reach)
        painter.drawRoundedRect(frame, room, room)
        if self._swing is None:
            x = (left + right) / 2
        else:  # at an end on every whole beat, like the pendulum, easing through the middle
            x = (left + right) / 2 + (right - left) / 2 * math.cos(math.pi * self._swing.beats)
        beat = self._swing.beat if self._swing is not None else 0
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.beat_colour(beat) if self.fresh() else current.q("text_secondary"))
        painter.drawEllipse(QPointF(x, y), radius, radius)


class CircleView(BeatView):
    """A slice that grows from the top into a full circle over the bar, a tick for each beat."""

    def draw(self, painter: QPainter, box: QRectF) -> None:
        """Draw the rim with its beat ticks and the slice of the bar gone by."""
        current = theme.current()
        side = min(box.width(), box.height())
        disc = QRectF(box.center().x() - side / 2, box.center().y() - side / 2, side, side)
        painter.setPen(QPen(current.q("border_strong"), 2))
        painter.setBrush(current.q("surface_alt"))
        painter.drawEllipse(disc)
        if self._swing is not None:
            painter.setPen(Qt.PenStyle.NoPen)
            fill = QColor(current.q("accent"))
            fill.setAlphaF(0.55)
            painter.setBrush(fill)
            span = -round(self.through_bar * 360 * 16)  # clockwise, in sixteenths of a degree
            painter.drawPie(disc, 90 * 16, span)
        for index in range(self._per_bar):
            angle = math.radians(90 - index * 360 / self._per_bar)
            outer = QPointF(
                disc.center().x() + side / 2 * math.cos(angle),
                disc.center().y() - side / 2 * math.sin(angle),
            )
            inner = QPointF(
                disc.center().x() + side * 0.4 * math.cos(angle),
                disc.center().y() - side * 0.4 * math.sin(angle),
            )
            pen = QPen(
                self.beat_colour(index + 1), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap
            )
            painter.setPen(pen)
            painter.drawLine(inner, outer)
