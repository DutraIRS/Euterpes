"""A metronome on screen: a stick that swings from side to side, reaching an end on each beat.

It is drawn like the familiar clockwork metronome: a tapering body, a stick pivoting near the
bottom and a sliding weight, which sits higher for slower tempos, as on the real thing. The
stick can be dragged: taking hold of it starts the metronome, and while it is held the angle
of the mouse about the pivot sets the tempo, which is settled on letting go.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QResizeEvent,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from euterpes.core.metronome import Swing
from euterpes.ui import theme

SWING_DEGREES = 28.0
"""How far the stick leans at each end of its swing."""

DRAG_START = 4.0
"""How many pixels the mouse moves before a press on a swinging stick becomes a drag."""

SLOWEST, FASTEST = 30.0, 250.0
"""The tempos at the top and the bottom of the weight's travel: the metronome page's range."""

PIVOT_SHARE, STICK_SHARE = 0.8, 0.72
"""Where the page pendulum's pivot sits and how long its stick is, as shares of the height."""

ICON_PIVOT_SHARE, ICON_STICK_SHARE = 0.725, 0.55
"""The same for the compact one, taken from the drawn metronome icon (its 14.5 and 11 of 20),
so the bottom bar's small pendulum is the same instrument as the nav rail's icon, not a
second design."""


class PendulumView(QWidget):
    """Draws the pendulum where a :class:`~euterpes.core.metronome.Swing` puts it."""

    dragged = Signal(float)
    """The stick was dragged to a tempo, in beats a minute, while it is held."""

    released = Signal(float)
    """The stick was let go at a tempo, in beats a minute."""

    stopped = Signal()
    """The swinging stick was clicked without being dragged: stop the metronome."""

    def __init__(
        self,
        compact: bool = False,
        parent: QWidget | None = None,
        look: Callable[[], theme.Theme] = theme.current,
    ) -> None:
        super().__init__(parent)
        self._compact = compact
        self._look = look
        """Gives the theme whose colours it is drawn in: the program's, or the score's."""
        self._swing: Swing | None = None
        self._per_minute = 90.0
        self._held: float | None = None
        """The tempo a drag is at, while the stick is held; None when it is not."""
        self._held_angle = 0.0
        """The lean the stick is drawn at while held: the mouse's angle about the pivot."""
        self._side = 1.0
        """Which end the swing starts from: 1 the right, -1 the left, where it was let go."""
        self._pressed: QPointF | None = None
        """Where a swinging stick was pressed, until the mouse moves enough to drag it."""
        self._geometry = QRectF()
        if compact:
            self.setFixedSize(26, 30)
        else:
            self.setMinimumSize(180, 150)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            self.setCursor(Qt.CursorShape.OpenHandCursor)  # the stick can be taken and dragged

    @property
    def side(self) -> float:
        """Which end the swing starts from: 1 the right, -1 the left."""
        return self._side

    @side.setter
    def side(self, value: float) -> None:
        self._side = value

    def set_swing(
        self,
        swing: Swing | None,
        per_minute: float | None = None,
        side: float | None = None,
    ) -> None:
        """Move the stick, or rest it upright with None. ``per_minute`` places the weight."""
        if per_minute is not None:
            self._per_minute = per_minute
        if side is not None:
            self._side = side
        if swing != self._swing:
            self._swing = swing
            self.update()

    def angle(self) -> float:
        """How far the stick leans now, in degrees: positive to the right."""
        if self._held is not None:
            return self._held_angle
        if self._swing is None:
            return 0.0
        return self._side * SWING_DEGREES * math.cos(math.pi * self._swing.beats)

    # Dragging the stick ------------------------------------------------------------------

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Take hold of the stick: the metronome starts, at the tempo the press points at."""
        if self._compact or event.button() is not Qt.MouseButton.LeftButton:
            return
        if self._swing is not None:  # swinging: a click stops it, a drag takes hold of it
            self._pressed = event.position()
            return
        self._take_hold(event.position())

    def _take_hold(self, position: QPointF) -> None:
        self._pressed = None
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        self._held_angle = self._angle_at(position)
        self._drag_to(position)
        if self._held is not None:
            self.dragged.emit(self._held)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """While the stick is held, the mouse's angle about the pivot is the tempo."""
        pressed = self._pressed
        if pressed is not None and (event.position() - pressed).manhattanLength() > DRAG_START:
            self._take_hold(event.position())
            return
        if self._held is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._held_angle = self._angle_at(event.position())
            self._drag_to(event.position())
            if self._held is not None:
                self.dragged.emit(self._held)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Let go: the tempo is settled and the swing starts from that side; a click stops it."""
        if event.button() is not Qt.MouseButton.LeftButton:
            return
        if self._pressed is not None:
            self._pressed = None
            self.stopped.emit()
            return
        if self._held is None:
            return
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        tempo, self._held = self._held, None
        self._side = -1.0 if self._held_angle < 0.0 else 1.0
        self._held_angle = 0.0
        self.update()
        self.released.emit(tempo)

    def _drag_to(self, position: QPointF) -> None:
        """Set the tempo from where the mouse is, as if the weight slid under it.

        The mapping is the inverse of :meth:`weight_height`: a mouse at the height the
        weight is drawn at holds that tempo, higher slows, lower speeds up. Only the
        height counts; the lean is drawn from the mouse's own angle about the pivot.
        """
        height = self._geometry.height()
        if height <= 0.0:
            return
        length = height * STICK_SHARE
        pivot_y = self._geometry.top() + height * PIVOT_SHARE
        share = min(max((pivot_y - position.y()) / length, 0.25), 0.85)
        tempo = round(SLOWEST + (0.85 - share) / 0.6 * (FASTEST - SLOWEST))
        if tempo != self._held:
            self._held = tempo
            self.update()

    def _angle_at(self, position: QPointF) -> float:
        """The mouse's angle about the pivot, in degrees, clamped to the stick's swing."""
        pivot = QPointF(
            self._geometry.left() + self._geometry.width() / 2,
            self._geometry.top() + self._geometry.height() * PIVOT_SHARE,
        )
        dx = position.x() - pivot.x()
        dy = pivot.y() - position.y()  # up is positive
        if abs(dx) < 1.0 and dy <= 0.0:
            return 0.0  # at or below the pivot: stand the stick upright
        lean = math.degrees(math.atan2(dx, dy))
        return min(max(lean, -SWING_DEGREES), SWING_DEGREES)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the body, the stick, its weight and the beat."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.draw(painter, self._geometry_for_size())
        painter.end()

    def draw(self, painter: QPainter, box: QRectF) -> None:
        """Draw the pendulum in ``box``, four fifths as wide as it is high."""
        self._geometry = box
        left, top = self._geometry.left(), self._geometry.top()
        width, height = self._geometry.width(), self._geometry.height()
        self._body(painter, self._geometry)
        pivot_share = ICON_PIVOT_SHARE if self._compact else PIVOT_SHARE
        length_share = ICON_STICK_SHARE if self._compact else STICK_SHARE
        pivot = QPointF(left + width / 2, top + height * pivot_share)
        length = height * length_share
        self._stick(painter, pivot, length)
        if not self._compact:
            self._beat_label(painter, QRectF(left, top + height * 0.82, width, height * 0.16))

    def _body(self, painter: QPainter, box: QRectF) -> None:
        current = self._look()
        if self._compact:  # the drawn icon's silhouette: shallow body, margins all round
            body = QPainterPath(
                QPointF(box.left() + box.width() * 0.37, box.top() + box.height() * 0.1)
            )
            body.lineTo(QPointF(box.left() + box.width() * 0.63, box.top() + box.height() * 0.1))
            body.lineTo(QPointF(box.left() + box.width() * 0.85, box.top() + box.height() * 0.9))
            body.lineTo(QPointF(box.left() + box.width() * 0.15, box.top() + box.height() * 0.9))
        else:
            body = QPainterPath(QPointF(box.left() + box.width() * 0.36, box.top()))
            body.lineTo(QPointF(box.left() + box.width() * 0.64, box.top()))
            body.lineTo(QPointF(box.right(), box.bottom()))
            body.lineTo(QPointF(box.left(), box.bottom()))
        body.closeSubpath()
        fill = current.q("surface_alt") if not self._compact else QColor(0, 0, 0, 0)
        # An icon's body is drawn in the text colour, to read as clearly as the icons beside it.
        outline = current.q("text") if self._compact else current.q("border_strong")
        painter.setPen(QPen(outline, max(1.0, box.width() / 90)))
        painter.setBrush(fill)
        painter.drawPath(body)
        if self._compact:
            return
        painter.setPen(QPen(current.q("text_muted"), 1))
        centre = box.left() + box.width() / 2
        for step in range(9):
            y = box.top() + box.height() * (0.14 + step * 0.06)
            painter.drawLine(QPointF(centre - 4, y), QPointF(centre + 4, y))

    def weight_height(self, per_minute: float) -> float:
        """How far up the stick the weight sits for a tempo, in pixels above the pivot."""
        length = self._geometry.height() * (ICON_STICK_SHARE if self._compact else STICK_SHARE)
        share = (per_minute - SLOWEST) / (FASTEST - SLOWEST)
        return length * (0.85 - 0.6 * min(max(share, 0.0), 1.0))

    def _stick(self, painter: QPainter, pivot: QPointF, length: float) -> None:
        current = self._look()
        radians = math.radians(self.angle())
        tip = QPointF(
            pivot.x() + length * math.sin(radians), pivot.y() - length * math.cos(radians)
        )
        thick = max(1.6, length / 55)
        painter.setPen(
            QPen(current.q("text"), thick, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        )
        painter.drawLine(pivot, tip)
        along = self.weight_height(self._per_minute)
        weight = QPointF(
            pivot.x() + along * math.sin(radians), pivot.y() - along * math.cos(radians)
        )
        accent = self._swing is not None and self._swing.accent and self._near_click()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(current.q("accent") if accent else current.q("text_secondary"))
        size = max(3.0, length / 9)
        painter.save()
        painter.translate(weight)
        painter.rotate(self.angle())
        painter.drawRoundedRect(QRectF(-size * 0.7, -size * 0.5, size * 1.4, size), 2, 2)
        painter.restore()
        painter.setBrush(current.q("text"))
        painter.drawEllipse(pivot, thick * 1.4, thick * 1.4)

    def _near_click(self) -> bool:
        """Whether the last click sounded a moment ago, for flashing it."""
        if self._swing is None:
            return False
        return self._swing.beats - math.floor(self._swing.beats) < 0.25

    def _beat_label(self, painter: QPainter, box: QRectF) -> None:
        if self._swing is None:
            return
        current = self._look()
        font = QFont()
        font.setPixelSize(max(10, int(box.height() * 0.55)))
        font.setBold(True)
        painter.setFont(font)
        fresh = self._near_click()
        colour = current.q("accent") if self._swing.accent and fresh else current.q("text")
        if not fresh:
            colour = current.q("text_secondary")
        painter.setPen(colour)
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, str(self._swing.beat))

    def _geometry_for_size(self) -> QRectF:
        """The pendulum's drawing box, available before the first paint."""
        side = min(self.width() / 0.8, self.height())
        width, height = side * 0.8, side
        return QRectF((self.width() - width) / 2, (self.height() - height) / 2, width, height)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt's name
        """Keep hit-testing geometry current even before the first paint."""
        super().resizeEvent(event)
        self._geometry = self._geometry_for_size()


def draw_icon(painter: QPainter, size: int) -> None:
    """The bottom bar's compact metronome at rest, drawn exactly as :class:`PendulumView` does.

    One design everywhere: the nav rail's icon is this painting, never a second silhouette
    that can drift from the widget (2026-11-27).
    """
    view = PendulumView(compact=True)  # never shown: only its shared drawing is used
    side = min(size / 0.8, size * 1.0)
    width, height = side * 0.8, side
    box = QRectF((size - width) / 2, (size - height) / 2, width, height)
    view._geometry = box
    pivot = QPointF(box.left() + box.width() / 2, box.top() + box.height() * ICON_PIVOT_SHARE)
    view._body(painter, box)
    view._stick(painter, pivot, box.height() * ICON_STICK_SHARE)
