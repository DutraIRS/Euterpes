"""The ribbon that shows and hides the text of the score.

A tab on the splitter handle between the text and the score, centred on the height of the
splitter: a chevron that points where the text will go. Clicking it slides the text away or
brings it back; when the text is gone, the ribbon stays on the edge, so the way back is
always in reach. The keyboard shortcut and dragging the handle to the edge work as before.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QPointF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPolygonF
from PySide6.QtWidgets import QSplitter, QToolButton, QWidget

from euterpes.i18n import _

WIDTH = 18
"""How wide the ribbon is, over the splitter handle."""
HEIGHT = 120
"""How tall the ribbon tab is: the handle stays draggable above and below it."""
MARGIN = 1
"""How far the ribbon keeps from the top and the bottom of the splitter."""
CHEVRON = 7
"""How wide and tall the chevron is, in pixels."""


class TextRibbon(QToolButton):
    """A tab on the vertical divide between the text and the score that hides the text."""

    def __init__(self, splitter: QSplitter, index: int = 0, parent: QWidget | None = None) -> None:
        super().__init__(parent or splitter.parentWidget() or splitter)
        self._splitter = splitter
        self._index = index
        self._shown = True
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(_("Show the text"))
        self.setAutoRaise(True)
        splitter.splitterMoved.connect(lambda _pos, _i: self._place())
        splitter.installEventFilter(self)
        if splitter.widget(index) is not None:
            splitter.widget(index).installEventFilter(self)
            splitter.widget(index + 1).installEventFilter(self)
        self.set_text_shown(True)

    def showEvent(self, event) -> None:  # noqa: N802 - Qt's names
        """Take the right place as the line is shown."""
        self._place()
        super().showEvent(event)

    def set_text_shown(self, shown: bool) -> None:
        """Point the chevron where the text goes: left when shown, right when hidden."""
        self._shown = shown
        self.setToolTip(
            _("Hide the text of the score (Ctrl+T)")
            if shown
            else _("Show the text of the score (Ctrl+T)")
        )
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Narrow and tall: the ribbon covers the whole divide."""
        return QSize(WIDTH, 40)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt's names, N803 - Qt's argument
        """Draw a plain chevron in the colour of the text, whatever the theme."""
        painter = QPainter(self)
        colour = self.palette().buttonText().color()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(colour)
        painter.setBrush(QColor(colour))
        middle = QPointF(self.rect().center())
        way = -1.0 if self._shown else 1.0
        points = QPolygonF()
        for x, y in (
            (-way * CHEVRON / 2, -CHEVRON / 2),
            (way * CHEVRON / 2, 0.0),
            (-way * CHEVRON / 2, CHEVRON / 2),
        ):
            points.append(QPointF(middle.x() + x, middle.y() + y))
        painter.drawPolygon(points)
        painter.end()

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt's names
        """Keep the ribbon on the handle as the panels move, resize, hide or show."""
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
        """Sit on the divide between the two widgets, inside the splitter's own bounds.

        A child of a splitter becomes a pane of it, so the ribbon lives with the
        splitter's parent; it is reparented here, once that parent exists. The place is
        mapped through that parent, so the ribbon lands beside the text whatever sits
        above the splitter.
        """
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
        height = min(HEIGHT, self._splitter.height() - 2 * MARGIN)
        self.setGeometry(
            max(edge - WIDTH // 2, MARGIN),
            corner.y() + max((self._splitter.height() - height) // 2, MARGIN),
            WIDTH,
            max(height, WIDTH),
        )
        self.raise_()
        self.setVisible(self._splitter.isVisible() and self._splitter.count() > 1)
