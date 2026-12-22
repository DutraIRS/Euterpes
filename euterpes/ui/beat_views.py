"""Other ways to see the beat than the pendulum: a bar of marks, a bouncing ball, a filling circle.

Each draws the same :class:`~euterpes.core.metronome.Swing` the pendulum does, so all of them keep
step with the clicks. They only show the beat: starting the metronome and setting its tempo stay
with the page's buttons, the slider and the pendulum's stick.
"""

from __future__ import annotations

import math
from collections.abc import Callable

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

    def __init__(
        self, parent: QWidget | None = None, look: Callable[[], theme.Theme] = theme.current
    ) -> None:
        super().__init__(parent)
        self._look = look
        """Gives the theme whose colours it is drawn in: the program's, or the score's."""
        self._swing: Swing | None = None
        self._per_bar = 4
        self.setMinimumSize(180, 150)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_swing(self, swing: Swing | None, per_bar: int) -> None:
        """Show the metronome at ``swing``, or at rest with None in bars of ``per_bar`` beats."""
        if swing is not None:
            per_bar = swing.per_bar  # a score's own bars while it plays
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
        current = self._look()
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
        current = self._look()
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


WALL_FLASH = 0.22
"""How much of a beat a wall stays lit after the ball touches it."""


def wall_flash(beats: float) -> tuple[int, float]:
    """Which wall the ball last touched and how brightly it still shows, from 0 to 1.

    The ball is at one wall on every whole beat, the left one on even beats and the right one on
    odd ones, and the flash fades over :data:`WALL_FLASH` of a beat after it.

    Args:
        beats: Clicks gone by since the first, with a fraction, as in ``Swing.beats``.

    Returns:
        The wall (0 left, 1 right) and the flash's strength.
    """
    whole = math.floor(beats)
    since = beats - whole
    return whole % 2, max(0.0, 1.0 - since / WALL_FLASH)


class BallView(BeatView):
    """A ball that swings from wall to wall of a box, touching one wall on each click.

    The wall it touches lights up and fades.
    """

    def ball_x(self, box: QRectF) -> float:
        """Where the ball sits horizontally in ``box``, touching one wall on each click."""
        radius = min(box.height() * 0.12, box.width() * 0.06)
        wall = 2.0
        left, right = box.left() + radius + wall / 2, box.right() - radius - wall / 2
        if self._swing is None:
            return (left + right) / 2
        return (left + right) / 2 - (right - left) / 2 * math.cos(math.pi * self._swing.beats)

    def draw(self, painter: QPainter, box: QRectF) -> None:
        """Draw the box, the wall just hit lit, and the ball where the swing puts it."""
        current = self._look()
        y = box.center().y()
        radius = min(box.height() * 0.12, box.width() * 0.06)
        wall = 2.0  # the frame's line: the ball stops against its inner edge
        painter.setPen(QPen(current.q("border_strong"), wall))
        painter.setBrush(current.q("surface_alt"))
        frame = QRectF(box.left(), y - radius - wall / 2, box.width(), 2 * radius + wall)
        painter.drawRoundedRect(frame, 3, 3)
        x = self.ball_x(box)
        if self._swing is not None:
            side, strength = wall_flash(self._swing.beats)
            if strength > 0.0:
                lit = QColor(current.q("accent") if self._swing.beat == 1 else current.q("text"))
                lit.setAlphaF(strength)
                painter.setPen(QPen(lit, wall * 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                edge = frame.left() if side == 0 else frame.right()
                painter.drawLine(QPointF(edge, frame.top() + 2), QPointF(edge, frame.bottom() - 2))
        beat = self._swing.beat if self._swing is not None else 0
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.beat_colour(beat) if self.fresh() else current.q("text_secondary"))
        painter.drawEllipse(QPointF(x, y), radius, radius)


class CircleView(BeatView):
    """A slice that grows from the top into a full circle over the bar, a tick for each beat."""

    def draw(self, painter: QPainter, box: QRectF) -> None:
        """Draw the rim with its beat ticks and the slice of the bar gone by."""
        current = self._look()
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
