"""The divide between the text and the score: a sash to drag, a button to hide the text.

The sash is a dedicated six-pixel strip between the panes: solid, with three grip dots
centred in it, a col-resize cursor and a highlighted hover, so the affordance to resize is
unmistakable and never bleeds into either pane. The collapse button is a self-contained
rounded pill that rides the sash near the top: solid background, visible border and a soft
shadow, with a chevron pointing where the text will go, legible against both panels.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QSplitter, QToolButton, QWidget

from euterpes.i18n import _
from euterpes.ui import theme

SASH_WIDTH = 6
"""How wide the resize sash is, in pixels: a target the mouse can honestly hit."""

GRIP_DOT = 3
"""The diameter of each grip dot."""

GRIP_GAP = 5
"""The distance between the centres of two grip dots."""

GRIP_DOTS = 3
"""How many dots the grip shows."""

PILL_SIZE = 22
"""The edge of the square that holds the collapse pill."""

PILL_INSET = 8
"""How far below the splitter's top the pill sits."""

PILL_RADIUS = 11
"""The corner radius of the pill: half its edge, so it is a circle."""


class PanelSash(QWidget):
    """A solid resize strip between two splitter panes, with a centred grip."""

    drag_finished = Signal(int)
    """The sash was dragged: the width in pixels of the pane before it."""

    def __init__(self, splitter: QSplitter, index: int = 0, parent: QWidget | None = None) -> None:
        super().__init__(parent or splitter.parentWidget() or splitter)
        self._splitter = splitter
        self._index = index
        self._hover = False
        self.setFixedWidth(SASH_WIDTH)
        self.setCursor(Qt.CursorShape.SplitHCursor)
        self.setAccessibleName(_("Resize the text panel"))
        self.setToolTip(_("Drag to resize the text panel"))
        splitter.splitterMoved.connect(lambda _pos, _index: self._place())
        splitter.installEventFilter(self)
        for neighbour in (splitter.widget(index), splitter.widget(index + 1)):
            if neighbour is not None:
                neighbour.installEventFilter(self)
        self._place()

    def showEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Take the right place as the line is shown."""
        self._place()
        super().showEvent(event)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """The sash is a strip the splitter's height."""
        return QSize(SASH_WIDTH, self._splitter.height())

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Fill the sash solidly and centre the grip dots in it."""
        painter = QPainter(self)
        colours = theme.current()
        fill = colours.accent if self._hover else colours.border_strong
        painter.fillRect(self.rect(), QColor(fill))
        centre_x = self.width() / 2
        height = self.height()
        top = (height - (GRIP_DOTS - 1) * GRIP_GAP) / 2
        painter.setPen(Qt.PenStyle.NoPen)
        dots = QColor(colours.on_accent) if self._hover else QColor(colours.text_secondary)
        painter.setBrush(dots)
        for dot in range(GRIP_DOTS):
            y = top + dot * GRIP_GAP
            painter.drawEllipse(QPointF(centre_x, y), GRIP_DOT / 2, GRIP_DOT / 2)
        painter.end()

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Light the whole sash up while the mouse is over it."""
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Settle the sash back down."""
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Stretch the pane before the sash to where the mouse is."""
        if not event.buttons() & Qt.MouseButton.LeftButton:
            return
        self._drag_to(event.position().toPoint())

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Report the width the pane before the sash ended at."""
        first = self._splitter.widget(self._index)
        if first is not None and first.isVisible():
            self.drag_finished.emit(first.width())

    def _drag_to(self, point: QPoint) -> None:
        """Set the first pane's width so the sash follows the mouse."""
        first = self._splitter.widget(self._index)
        if first is None or not first.isVisible():
            return
        local = self._splitter.mapFromParent(point)
        sizes = self._splitter.sizes()
        width = min(max(local.x() - first.x(), 0), sum(sizes[:2]))
        rest = max(sum(sizes[:2]) - width, 0)
        self._splitter.setSizes([width, rest, *sizes[2:]])
        self._place()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt's names
        """Keep the sash on the divide as the panels move, resize, hide or show."""
        if event.type() in (
            QEvent.Type.Resize,
            QEvent.Type.Move,
            QEvent.Type.Show,
            QEvent.Type.Hide,
            QEvent.Type.LayoutRequest,
        ):
            self._place()
        return False

    def _place(self) -> None:
        """Stand on the divide between the two panes, inside the splitter's parent."""
        if self.parent() is self._splitter and self._splitter.parentWidget() is not None:
            self.setParent(self._splitter.parentWidget())
        parent = self.parentWidget()
        if parent is None:
            return
        first = self._splitter.widget(self._index)
        corner = self._splitter.mapTo(parent, QPoint(0, 0))
        edge = corner.x()
        if first is not None and not first.isHidden():
            edge += first.width()
        height = self._splitter.height()
        self.setGeometry(max(edge - SASH_WIDTH // 2, 0), corner.y(), SASH_WIDTH, max(height, 1))
        self.raise_()
        self.setVisible(self._splitter.isVisible() and self._splitter.count() > 1)


class CollapseButton(QToolButton):
    """A round pill on the sash that hides or shows the text, with a chevron it points with."""

    def __init__(self, sash: PanelSash, parent: QWidget | None = None) -> None:
        super().__init__(parent or sash.parentWidget() or sash)
        self._sash = sash
        self._shown = True
        self.setFixedSize(QSize(PILL_SIZE, PILL_SIZE))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(_("Show the text"))
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(10)
        shadow.setOffset(0, 1)
        shadow.setColor(QColor(0, 0, 0, 90))
        self.setGraphicsEffect(shadow)
        sash.installEventFilter(self)
        self._place()

    def showEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Take the right place as the line is shown."""
        self._place()
        super().showEvent(event)

    def set_text_shown(self, shown: bool) -> None:
        """Turn the chevron and the tooltip the way the text will go."""
        self._shown = shown
        self.setAccessibleName(_("Show the text") if not shown else _("Hide the text"))
        self.setToolTip(
            _("Show the text of the score (Ctrl+T)")
            if not shown
            else _("Hide the text of the score (Ctrl+T)")
        )
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt's names, N803 - Qt's argument
        """A solid circle with a border, and a chevron in the colour that reads on it."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        colours = theme.current()
        rim = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        painter.setPen(QPen(QColor(colours.border_strong), 1.0))
        painter.setBrush(QColor(colours.accent))
        painter.drawRoundedRect(rim, PILL_RADIUS, PILL_RADIUS)
        path = QPainterPath()
        stroke = self.width() * 0.16
        mid_x = self.width() / 2
        mid_y = self.height() / 2
        spread = self.width() * 0.18
        lean = -spread if self._shown else spread
        path.moveTo(mid_x - lean, mid_y - spread)
        path.lineTo(mid_x + lean, mid_y)
        path.lineTo(mid_x - lean, mid_y + spread)
        pen = QPen(QColor(colours.on_accent), stroke, Qt.PenStyle.SolidLine)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
        painter.end()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt's names
        """Ride the sash: wherever it lands, the pill sits near its top."""
        if watched is self._sash and event.type() in (
            QEvent.Type.Resize,
            QEvent.Type.Move,
            QEvent.Type.Show,
            QEvent.Type.Hide,
        ):
            self._place()
        return False

    def _place(self) -> None:
        """Centre the pill on the sash, a little below the splitter's top edge."""
        parent = self.parentWidget()
        if parent is None or not self._sash.isVisible():
            self.setVisible(False)
            return
        top_left = self._sash.mapTo(parent, QPoint(0, 0))
        x = top_left.x() + (self._sash.width() - self.width()) // 2
        self.setGeometry(x, top_left.y() + PILL_INSET, self.width(), self.height())
        self.raise_()
        self.setVisible(True)
