"""The divide between the text and the score: a sash to drag, a tab to hide the text.

The sash is a dedicated six-pixel strip between the panes: solid, with a col-resize cursor and
a highlighted hover, so the affordance to resize is unmistakable and never bleeds into either
pane. Halfway down the sash carries three grey grip dots. Near its foot, a little above the
bottom bar, a tab pops out of the wall towards the score: a rounded rectangle in the accent
colour, square where it grows out of the sash, with a chevron pointing where the text will go.
A click on the tab hides or shows the text; dragging it moves the divide like the sash. With the
text hidden the tab stays, popping out of the window's side, to bring the text back.

The piano under the score on the Practice page folds the same way. A strip stands over it with
no grip, for the piano only folds: it is shown or sent down, never dragged to a size. The same
tab lies on the strip at its left end, standing up into the score, and turns the piano's way.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QTransform
from PySide6.QtWidgets import (
    QGraphicsDropShadowEffect,
    QSizePolicy,
    QSplitter,
    QToolButton,
    QWidget,
)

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

TAB_REACH = 14
"""How far the tab pops out of the sash into the score, in pixels."""

TAB_HEIGHT = 56
"""How tall the tab is: a rectangle standing upright, three times as tall as it reaches."""

TAB_RADIUS = 7
"""The radius of the tab's free corners; the corners on the wall stay square."""

DRAG_START = 4
"""How far a press on the tab must move sideways before it drags the divide."""

TAB_FOOT = 12
"""How far the tab stands from its wall's end: above the sash's foot, off a strip's left end."""


class PanelSash(QWidget):
    """A solid resize strip between two splitter panes, with a centred grip."""

    drag_finished = Signal(int)
    """The sash was dragged: the width in pixels of the pane before it."""

    def __init__(self, splitter: QSplitter, index: int = 0, parent: QWidget | None = None) -> None:
        super().__init__(parent or splitter.parentWidget() or splitter)
        self._splitter = splitter
        self._index = index
        self._hover = False
        self._available = True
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

    def set_available(self, available: bool) -> None:
        """Offer the sash, and the tab riding it, or hide both where the text cannot show."""
        self._available = available
        self._place()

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
        self.drag_to(self.mapToParent(event.position().toPoint()))

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Report the width the pane before the sash ended at."""
        self.finish_drag()

    def finish_drag(self) -> None:
        """Report the width the pane before the sash came to rest at."""
        first = self._splitter.widget(self._index)
        if first is not None and first.isVisible():
            self.drag_finished.emit(first.width())

    def drag_to(self, point: QPoint) -> None:
        """Set the first pane's width so the sash follows a point in the sash's parent."""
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
        self.setVisible(
            self._available and self._splitter.isVisible() and self._splitter.count() > 1
        )


class FoldStrip(QWidget):
    """A solid strip over a pane that only folds: no grip, for there is nothing to drag."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(SASH_WIDTH)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Fill the strip solidly, in the sash's colour."""
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(theme.current().border_strong))
        painter.end()


class CollapseButton(QToolButton):
    """A tab popping out of a wall: a click hides or shows the pane behind it.

    On the sash (the default) the tab stands upright and a drag moves the divide. Over the
    piano (``piano``) it lies on its strip, turned the piano's way, and a drag is only a click.
    """

    def __init__(
        self, sash: QWidget, parent: QWidget | None = None, *, piano: bool = False
    ) -> None:
        super().__init__(parent or sash.parentWidget() or sash)
        self._sash = sash
        self._piano = piano
        self._shown = True
        self._practice = False
        self._hover = False
        self._pressed_at: QPointF | None = None
        self._dragging = False
        across, along = SASH_WIDTH + TAB_REACH, TAB_HEIGHT
        self.setFixedSize(QSize(along, across) if piano else QSize(across, along))
        # The piano's tab is the upright tab turned to lie down, its wall underneath: every
        # shape is drawn upright, then turned.
        self._turn = QTransform(0, -1, 1, 0, 0, across) if piano else QTransform()
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_text_shown(True)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(10)
        shadow.setOffset(1, 1)
        shadow.setColor(QColor(0, 0, 0, 90))
        self.setGraphicsEffect(shadow)
        self._watched: list[QWidget] = []
        node: QWidget | None = sash
        while node is not None and node is not self.parentWidget():
            node.installEventFilter(self)
            self._watched.append(node)
            node = node.parentWidget()
        self._place()

    def showEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Take the right place as the line is shown."""
        self._place()
        super().showEvent(event)

    def set_subject(self, practice: bool) -> None:
        """Say whether the tab folds the practice panel (True) or the text of the score."""
        self._practice = practice
        self.set_text_shown(self._shown)

    def _words(self) -> tuple[str, str]:
        """The name a screen reader says and the tooltip, for the way the pane will go."""
        if self._piano:
            word = _("Hide the piano") if self._shown else _("Show the piano")
            return word, word
        if self._practice:
            if self._shown:
                return _("Hide the practice panel"), _(
                    "Hide the practice panel, or drag to resize it"
                )
            return _("Show the practice panel"), _("Show the practice panel")
        if self._shown:
            return _("Hide the text"), _(
                "Hide the text of the score (Ctrl+T), or drag to resize it"
            )
        return _("Show the text"), _("Show the text of the score (Ctrl+T)")

    def set_text_shown(self, shown: bool) -> None:
        """Turn the chevron and the tooltip the way the pane will go."""
        self._shown = shown
        self.setAccessibleName(self._words()[0])
        self.setToolTip(self._words()[1])
        self.update()

    # Painting ---------------------------------------------------------------------------

    def tab_path(self) -> QPainterPath:
        """The outline: square on the wall it grows out of, rounded where it stands free."""
        path = QPainterPath()
        path.addRoundedRect(
            QRectF(-TAB_RADIUS, 0.0, SASH_WIDTH + TAB_REACH + TAB_RADIUS, TAB_HEIGHT),
            TAB_RADIUS,
            TAB_RADIUS,
        )
        wall = QPainterPath()
        wall.addRect(QRectF(0.0, 0.0, SASH_WIDTH + TAB_REACH, TAB_HEIGHT))
        return self._turn.map(path.intersected(wall))

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """The tab in the accent colour, the chevron on it; the grip dots stay on the sash."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        colours = theme.current()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colours.accent_hover if self._hover else colours.accent))
        painter.drawPath(self.tab_path())
        self._chevron(painter, QColor(colours.on_accent))
        painter.end()

    def _chevron(self, painter: QPainter, ink: QColor) -> None:
        """A chevron pointing where the pane will go: to the wall to hide, away to show."""
        spread = 3.5
        across, along = (SASH_WIDTH + TAB_REACH) / 2, TAB_HEIGHT / 2
        lean = -spread * 0.8 if self._shown else spread * 0.8
        path = QPainterPath()
        path.moveTo(across - lean, along - spread * 1.4)
        path.lineTo(across + lean, along)
        path.lineTo(across - lean, along + spread * 1.4)
        pen = QPen(ink, 2.0, Qt.PenStyle.SolidLine)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(self._turn.map(path))

    def enterEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Light the tab up while the mouse is over it."""
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Settle the tab back down."""
        self._hover = False
        self.update()
        super().leaveEvent(event)

    # A click, or a drag of the divide -----------------------------------------------------

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Note where the press began: a click hides or shows, a drag resizes."""
        self._pressed_at = event.position()
        self._dragging = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Moved far enough sideways, the press drags the divide instead of clicking."""
        if self._piano:
            return super().mouseMoveEvent(event)  # the piano only folds: nothing to drag
        held = event.buttons() & Qt.MouseButton.LeftButton
        if self._pressed_at is not None and held:
            moved = abs(event.position().x() - self._pressed_at.x())
            if not self._dragging and moved > DRAG_START and self._shown:
                self._dragging = True
                self.setDown(False)  # no click when this press lets go
            if self._dragging:
                # The divide keeps its distance from the mouse: where the tab was taken hold of.
                grab = round(self._pressed_at.x() - SASH_WIDTH / 2)
                point = self.mapToParent(event.position().toPoint()) - QPoint(grab, 0)
                self._sash.drag_to(point)
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """End a drag where it is, or let the click through."""
        dragged = self._dragging
        self._pressed_at, self._dragging = None, False
        super().mouseReleaseEvent(event)
        if dragged:
            self._sash.finish_drag()

    # Riding the sash ----------------------------------------------------------------------

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt's names
        """Ride the wall: wherever it lands, the tab pops out of it near its end, on top."""
        if watched is self._sash and event.type() in (
            QEvent.Type.Resize,
            QEvent.Type.Move,
            QEvent.Type.Show,
            QEvent.Type.Hide,
            QEvent.Type.ZOrderChange,
        ):
            self._place()
        return False
    
    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt's names
        """Ride the wall: wherever it lands, the tab pops out of it near its end, on top."""
        if watched in self._watched and event.type() in (
            QEvent.Type.Resize,
            QEvent.Type.Move,
            QEvent.Type.Show,
            QEvent.Type.Hide,
            QEvent.Type.ZOrderChange,
        ):
            self._place()
        return False

    def _place(self) -> None:
        """Stand on the wall near its end: upright along the sash, lying on a strip."""
        parent = self.parentWidget()
        if parent is None or not self._sash.isVisible():
            self.setVisible(False)
            return
        top_left = self._sash.mapTo(parent, QPoint(0, 0))
        if self._piano:
            foot = self._sash.height() - self.height()
            side = max(self._sash.width() - self.width() - TAB_FOOT, 0)
            corner = QPoint(top_left.x() + side, top_left.y() + foot)
        else:
            foot = max(self._sash.height() - self.height() - TAB_FOOT, 0)
            corner = QPoint(top_left.x(), top_left.y() + foot)
        self.setGeometry(QRect(corner, self.size()))
        self.raise_()
        self.setVisible(True)
