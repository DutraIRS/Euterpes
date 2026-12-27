"""Words in a row of controls, which must not make the row taller or wider."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QResizeEvent, QTextLayout
from PySide6.QtWidgets import QLabel, QSizePolicy

LINES = 2
"""The most lines the words take."""


class BriefLabel(QLabel):
    """Words in two lines at most, cut with an ellipsis where they need more; all in the tip."""

    def __init__(self) -> None:
        super().__init__()
        self._words = ""
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    @property
    def words(self) -> str:
        """All the words, also those there is no room for."""
        return self._words

    def say(self, words: str) -> None:
        """Show these words."""
        self._words = words
        self.setToolTip(words)
        self.setAccessibleName(words)
        self._fit()

    def _fit(self) -> None:
        """Break the words into the lines there are, the last one cut where it is too long."""
        layout = QTextLayout(self._words, self.font())
        layout.beginLayout()
        lines = []
        start = 0
        while len(lines) < LINES - 1:
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(self.width())
            lines.append(self._words[start : start + line.textLength()].rstrip())
            start += line.textLength()
        layout.endLayout()
        rest = self._words[start:]
        if rest:
            cut = Qt.TextElideMode.ElideRight
            lines.append(self.fontMetrics().elidedText(rest, cut, self.width()))
        self.setText("\n".join(lines))

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """As tall as its lines, whatever it says, so that the row never grows or shrinks."""
        return QSize(self.minimumWidth(), LINES * self.fontMetrics().lineSpacing())

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt's name
        """The same: any width will do."""
        return self.sizeHint()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt's name
        """Fit the words to the new width."""
        super().resizeEvent(event)
        self._fit()
