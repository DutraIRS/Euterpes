"""The strip over the bottom bar: the whole piece from left to right, and where playback is in it.

A click goes to a bar and a drag moves through the piece, as in a film player. The bars take room
by their written length, the ones that repeat are shaded, and the bar under the pointer is told.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence
from fractions import Fraction

from PySide6.QtCore import QEvent, QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QToolTip, QWidget

from euterpes.core.model import Bar
from euterpes.i18n import _
from euterpes.ui import theme

HEIGHT = 11
"""How high the strip is, in pixels: more than its line, so that it is easy to hit."""

LINE = 3
"""How thick the line is, and with the pointer on it."""
LINE_HELD = 5

KNOB = 5.0
"""The radius of the dot that marks where playback is while the pointer is on the strip."""

LOOP_SHADE = 80
"""How strongly the bars that repeat are shaded, of 255."""


class SeekStrip(QWidget):
    """Shows how far the music is, and asks to go to a bar."""

    sought = Signal(object)
    """A bar was clicked or dragged to: the written position where it starts, a fraction."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(HEIGHT)
        self.setMouseTracking(True)
        self.setAccessibleName(_("Go to bar"))
        # The piece runs from the left, as its music does, wherever the interface is mirrored.
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self._bars: Sequence[Bar] = ()
        self._starts: list[Fraction] = []
        self._position = Fraction(0)
        self._loop: tuple[Fraction, Fraction] | None = None
        self._asked: int | None = None  # the bar a drag last went to
        self._offer()

    def show_piece(
        self,
        bars: Sequence[Bar],
        position: Fraction,
        loop: tuple[Fraction, Fraction] | None = None,
    ) -> None:
        """Show how far a piece is: called at every tick, it draws only what changed.

        Args:
            bars: Its bars; none leaves the strip bare.
            position: Where playback is, as written.
            loop: Where the part that repeats starts and ends, if one does.
        """
        shown = (self._bars, round(self._x(self._position)), self._loop)
        if bars is not self._bars:
            self._bars = bars
            self._starts = [bar.start for bar in bars]
            self._offer()
        self._position, self._loop = position, loop
        now = (bars, round(self._x(position)), loop)
        if now[0] is not shown[0] or now[1:] != shown[1:]:
            self.update()

    def _offer(self) -> None:
        """Look like something to click only while there is somewhere to go."""
        shape = Qt.CursorShape.PointingHandCursor if self._live else Qt.CursorShape.ArrowCursor
        self.setCursor(shape)

    @property
    def _live(self) -> bool:
        return self.isEnabled() and bool(self._bars)

    def _x(self, position: Fraction) -> float:
        """Where a written position is, in pixels from the left."""
        length = self._bars[-1].end if self._bars else 0
        return self.width() * float(min(max(position / length, 0), 1)) if length else 0.0

    def _bar_at(self, x: float) -> Bar:
        """The bar drawn under a point, the nearest one beyond the ends."""
        position = Fraction(max(x, 0.0) / max(self.width(), 1)) * self._bars[-1].end
        return self._bars[max(bisect_right(self._starts, position) - 1, 0)]

    # The mouse -------------------------------------------------------------------------------

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Go to the bar clicked."""
        if self._live and event.button() == Qt.MouseButton.LeftButton:
            self._asked = None
            self._go(event.position())

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Name the bar under the pointer, and go there while the button is down."""
        if not self._live:
            return
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._go(event.position())
        number = self._bar_at(event.position().x()).number
        words = _("Bar {number}").format(number=number)
        QToolTip.showText(event.globalPosition().toPoint(), words, self)

    def _go(self, point: QPointF) -> None:
        bar = self._bar_at(point.x())
        if bar.index != self._asked:
            self._asked = bar.index
            self.sought.emit(bar.start)

    def enterEvent(self, event: QEvent) -> None:  # type: ignore[override]  # noqa: N802
        """Show the dot, now that it can be taken."""
        super().enterEvent(event)
        self.update()

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802 - Qt's name
        """Only the line, as before."""
        super().leaveEvent(event)
        self.update()

    def changeEvent(self, event: QEvent) -> None:  # noqa: N802 - Qt's name
        """Follow the strip being switched on or off."""
        super().changeEvent(event)
        if event.type() == QEvent.Type.EnabledChange:
            self._offer()
            self.update()

    # Drawing ---------------------------------------------------------------------------------

    def paintEvent(self, _event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """The line of the whole piece, what has gone by, what repeats, and the dot."""
        if not self._bars:
            return
        colours = theme.current()
        accent = QColor(colours.accent)
        held = self._live and self.underMouse()
        thick = LINE_HELD if held else LINE
        line = QRect(0, (HEIGHT - thick) // 2, self.width(), thick)
        painter = QPainter(self)
        painter.fillRect(line, QColor(colours.border_strong))
        if self._loop is not None:
            left, right = (self._x(end) for end in self._loop)
            shade = QColor(accent)
            shade.setAlpha(LOOP_SHADE)
            painter.fillRect(QRectF(left, 0, max(right - left, 2.0), HEIGHT), shade)
        now = self._x(self._position)
        painter.fillRect(QRectF(0, line.top(), now, thick), accent)
        if held:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(accent)
            across = min(max(now, KNOB), self.width() - KNOB)
            painter.drawEllipse(QPointF(across, HEIGHT / 2), KNOB, KNOB)
        painter.end()
