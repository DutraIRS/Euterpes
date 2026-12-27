"""A few words at the hand: why a click on the score did nothing, or what it waits for."""

from __future__ import annotations

from PySide6.QtCore import QElapsedTimer, QPoint, QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtWidgets import QLabel, QWidget

SHORTEST_MS = 2000
"""How long the shortest words stay."""

READING_MS = 60
"""How much longer each letter of longer words keeps them, for them to be read."""

WIDEST = 380
"""The width, in pixels, from which the words take another line."""

ASIDE = 18
"""How far from the pointer the tag stands, in pixels: clear of the armed tool's icon."""

HAND_MS = 500
"""How long after a click the words are still about it, not about a key pressed since."""


class PointerTag(QLabel):
    """A small tag over a view, beside the last click or else the notes chosen."""

    def __init__(self, view: QWidget) -> None:
        super().__init__(view)
        self.setObjectName("PointerTag")
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._hand = QPointF()
        self._since = QElapsedTimer()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)
        self.hide()

    def hand_at(self, point: QPointF) -> None:
        """The mouse was pressed or let go here; what an older click was told is done with."""
        self._hand = point
        self._since.start()
        self.hide()

    def say(self, words: str, sight: QRect, chosen: QRectF | None) -> bool:
        """Show words beside the click just made, or beside what was chosen.

        Returns:
            Whether they are shown: not where neither is in ``sight``, the part of the view that is.
        """
        clicked = self._since.isValid() and self._since.elapsed() < HAND_MS
        at = self._hand if clicked else chosen.bottomRight() if chosen is not None else None
        if at is None or not sight.contains(at.toPoint()):
            self.hide()
            return False
        self.setText(words)
        self.setWordWrap(False)
        self.setMaximumWidth(WIDEST)
        self.setWordWrap(self.sizeHint().width() > WIDEST)
        self.resize(self.sizeHint().boundedTo(self.maximumSize()))
        if self.wordWrap():
            self.resize(WIDEST, self.heightForWidth(WIDEST))
        self.move(self._place(at.toPoint(), sight))
        self.show()
        self.raise_()
        self._timer.start(max(SHORTEST_MS, READING_MS * len(words)))
        return True

    def _place(self, at: QPoint, sight: QRect) -> QPoint:
        """Below the point and to its right, or on the other side where it would be cut."""
        x, y = at.x() + ASIDE, at.y() + ASIDE
        if x + self.width() > sight.right():
            x = at.x() - ASIDE - self.width()
        if y + self.height() > sight.bottom():
            y = at.y() - ASIDE - self.height()
        return QPoint(max(x, sight.left()), max(y, sight.top()))
