"""The LilyPond text editor, highlighted from the same tokens the reader uses."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Iterable

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
)
from PySide6.QtWidgets import QPlainTextEdit, QTextEdit, QWidget

from euterpes.core.lilypond import Diagnostic, Severity, Token, TokenKind, tokenize

_COLOURS = {
    TokenKind.COMMENT: ("#7a7f87", False, True),
    TokenKind.STRING: ("#2e8b57", False, False),
    TokenKind.COMMAND: ("#2f6fd0", True, False),
    TokenKind.SCHEME: ("#9b51c0", False, False),
    TokenKind.NUMBER: ("#c06a12", False, False),
    TokenKind.ERROR: ("#d03030", True, False),
    TokenKind.OPEN_BRACE: ("#8a6d3b", True, False),
    TokenKind.CLOSE_BRACE: ("#8a6d3b", True, False),
    TokenKind.OPEN_SIMULTANEOUS: ("#8a6d3b", True, False),
    TokenKind.CLOSE_SIMULTANEOUS: ("#8a6d3b", True, False),
}


def _format(colour: str, bold: bool, italic: bool) -> QTextCharFormat:
    style = QTextCharFormat()
    style.setForeground(QColor(colour))
    if bold:
        style.setFontWeight(QFont.Weight.Bold)
    style.setFontItalic(italic)
    return style


class LilyPondHighlighter(QSyntaxHighlighter):
    """Colours the text by token kind. The whole text is lexed once per change."""

    def __init__(self, document: QTextDocument) -> None:
        super().__init__(document)
        self._formats = {kind: _format(*style) for kind, style in _COLOURS.items()}
        self._revision = -1
        self._tokens: tuple[Token, ...] = ()
        self._starts: list[int] = []

    def highlightBlock(self, text: str) -> None:  # noqa: N802 - Qt's name
        """Colour one line from the tokens that overlap it."""
        document = self.document()
        if document.revision() != self._revision:
            self._revision = document.revision()
            self._tokens = tokenize(document.toPlainText())
            self._starts = [token.start for token in self._tokens]
        begin = self.currentBlock().position()
        end = begin + len(text)
        index = max(bisect_right(self._starts, begin) - 1, 0)
        while index < len(self._tokens) and self._tokens[index].start < end:
            token = self._tokens[index]
            style = self._formats.get(token.kind)
            if style is not None and token.end > begin:
                start = max(token.start, begin)
                self.setFormat(start - begin, min(token.end, end) - start, style)
            index += 1


class LilyPondEditor(QPlainTextEdit):
    """A plain text editor for LilyPond, with highlighting and marked problems."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        font.setPointSize(11)
        self.setFont(font)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 2)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._highlighter = LilyPondHighlighter(self.document())

    def select_span(self, start: int, end: int) -> None:
        """Select a stretch of the text and scroll to it."""
        cursor = self.textCursor()
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def mark(self, diagnostics: Iterable[Diagnostic]) -> None:
        """Underline the places of errors and warnings."""
        marks = []
        for diagnostic in diagnostics:
            if diagnostic.severity is Severity.INFO:
                continue
            selection = QTextEdit.ExtraSelection()
            selection.format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
            colour = "#d03030" if diagnostic.severity is Severity.ERROR else "#d08a10"
            selection.format.setUnderlineColor(QColor(colour))
            cursor = QTextCursor(self.document())
            cursor.setPosition(diagnostic.span.start)
            cursor.setPosition(
                max(diagnostic.span.end, diagnostic.span.start + 1), QTextCursor.MoveMode.KeepAnchor
            )
            selection.cursor = cursor
            marks.append(selection)
        self.setExtraSelections(marks)

    def keyPressEvent(self, event) -> None:  # type: ignore[no-untyped-def]  # noqa: N802
        """Let Ctrl+Space reach the window's play shortcut instead of the editor."""
        if (
            event.key() == Qt.Key.Key_Space
            and event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            event.ignore()
            return
        super().keyPressEvent(event)
