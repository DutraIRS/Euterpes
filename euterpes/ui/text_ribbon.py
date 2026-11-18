"""The ribbon that shows and hides the text of the score.

A narrow tab over the splitter handle between the text and the score. At the top it has a
small tongue — a rounded rectangle that sticks out — which clicks the text away or brings
it back. At the vertical middle of the handle are three stacked dots, the grab affordance
that says the divide can be dragged. When the text is gone, the ribbon stays on the edge,
so the way back is always in reach. The keyboard shortcut and dragging the handle to the
edge work as before.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QPainter, QPalette, QPen
from PySide6.QtWidgets import QSplitter, QToolButton, QWidget

from euterpes.i18n import _

WIDTH = 14
"""How wide the ribbon is, over the splitter handle."""
MARGIN = 1
"""How far the ribbon keeps from the top and the bottom of the splitter."""
TONGUE_H = 28
"""How tall the tongue at the top is: the clickable tab that hides the text."""
TONGUE_W = 20
"""How wide the tongue is: it sticks out from the handle."""
RADIUS = 6
"""The corner radius of the tongue."""
DOT = 3
"""The diameter of each of the three dots."""
DOT_GAP = 6
"""The distance between the centres of two dots."""
DOTS_BLOCK = 3 * DOT + 2 * (DOT_GAP - DOT)
"""The total height of the three-dot column, edge to edge."""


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
        """Keep the tongue; the tooltip says what clicking does."""
        self._shown = shown
        self.setToolTip(
            _("Hide the text of the score (Ctrl+T)")
            if shown
            else _("Show the text of the score (Ctrl+T)")
        )
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """Narrow: the ribbon covers the handle, the tongue sticks out of it."""
        return QSize(TONGUE_W, 40)

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt's names, N803 - Qt's argument
        """Draw the tongue at the top and three stacked dots in the middle of the handle."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        # The tongue: a rounded rectangle at the top, wider than the handle so it sticks out.
        tongue = QRectF(
            (self.width() - TONGUE_W) / 2,
            MARGIN,
            TONGUE_W,
            TONGUE_H,
        )
        painter.setPen(QPen(palette.color(QPalette.ColorRole.Dark), 1.0))
        painter.setBrush(palette.color(QPalette.ColorRole.Base))
        painter.drawRoundedRect(tongue, RADIUS, RADIUS)
        # Three stacked dots at the vertical middle of the handle, in the text colour.
        colour = palette.color(QPalette.ColorRole.ButtonText)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        centre_x = self.width() / 2
        top = (self.height() - DOTS_BLOCK) / 2
        for i in range(3):
            y = top + DOT / 2 + i * DOT_GAP
            painter.drawEllipse(QPointF(centre_x, y), DOT / 2, DOT / 2)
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
        """Cover the whole handle between the two widgets, inside the splitter's own bounds.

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
        height = self._splitter.height() - 2 * MARGIN
        self.setGeometry(
            max(edge - WIDTH // 2, MARGIN),
            corner.y() + MARGIN,
            WIDTH,
            max(height, WIDTH),
        )
        self.raise_()
        self.setVisible(self._splitter.isVisible() and self._splitter.count() > 1)
