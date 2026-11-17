"""LilyPond text editor with syntax highlighting and diagnostics."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QSyntaxHighlighter, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import QPlainTextEdit, QWidget

try:
    from pygments.lexer import RegexLexer
    from pygments.token import Comment, Keyword, Name, Number, Operator, Punctuation, String
except ImportError:
    RegexLexer = None
    Comment = Keyword = Name = Number = Operator = Punctuation = String = None


class LilyPondLexer(RegexLexer):
    """Pygments lexer for LilyPond syntax (simplified)."""

    name = "LilyPond"
    aliases = ["lilypond", "ly"]
    filenames = ["*.ly"]

    tokens = {
        "root": [
            # Comments
            (r"%\{.*?\}%", Comment.Multiline),
            (r"%.*$", Comment.Single),
            # Strings
            (r'"(?:\\.|[^"\\])*"', String.Double),
            # Keywords and structure
            (r'\b(version|score|layout|midi|relative|absolute|new|context|staff|voice)\b', Keyword),
            # Note names
            (r'\b([a-g])(([ei]s)?(?:is|es)?)?', Name.Variable),
            # Durations (1, 2, 4, 8, etc.)
            (r'[0-9]+(?:\.[0-9]*)?', Number.Integer),
            # Clefs and other commands
            (r'\\[a-zA-Z]+', Name.Builtin),
            # Operators
            (r'[{}()\[\]<>|=]', Punctuation),
            (r'[*+/.-]', Operator),
            # Whitespace
            (r'\s+', Punctuation),
        ]
    }


class LilyPondHighlighter(QSyntaxHighlighter):
    """Highlight LilyPond syntax using simple regex patterns."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_formats()

    def _setup_formats(self):
        """Create QTextCharFormat objects for each token type."""
        self.formats = {}

        # Comment format (gray)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor("#888888"))
        fmt.setFontItalic(True)
        self.formats[Comment] = fmt

        # Keyword format (blue, bold)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor("#0000FF"))
        fmt.setFontWeight(700)
        self.formats[Keyword] = fmt

        # String format (red)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor("#DD0000"))
        self.formats[String.Double] = fmt

        # Note names (green)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor("#00AA00"))
        self.formats[Name.Variable] = fmt

        # Numbers (purple)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor("#990099"))
        self.formats[Number.Integer] = fmt

        # Commands (blue)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor("#0066CC"))
        self.formats[Name.Builtin] = fmt

    def highlightBlock(self, text: str) -> None:
        """Highlight one block of text (simple regex-based approach)."""
        if not text.strip():
            return

        import re

        # Simple patterns for LilyPond
        patterns = [
            (r'%\{.*?\}%', Comment),  # Multi-line comments (simplified)
            (r'%.*$', Comment),  # Line comments
            (r'"(?:\\.|[^"\\])*"', String.Double),  # Strings
            (r'\b(version|score|layout|midi|relative|absolute|new|context|staff|voice)\b', Keyword),
            (r'\\[a-zA-Z]+', Name.Builtin),  # Commands like \relative, \clef
            (r'\b[a-g](?:[ei]s)?(?:is|es)?\b', Name.Variable),  # Note names
            (r'\b\d+(?:\.\d+)?\b', Number.Integer),  # Durations
        ]

        for pattern, token_type in patterns:
            for match in re.finditer(pattern, text):
                fmt = self.formats.get(token_type, QTextCharFormat())
                self.setFormat(match.start(), match.end() - match.start(), fmt)


class LilyPondTextEditor(QPlainTextEdit):
    """A plain text editor for LilyPond with syntax highlighting.
    
    Use the inherited textChanged signal from QPlainTextEdit.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFont(QFont("Courier New", 10))
        self._setup_highlighter()
        self.setPlaceholderText("Paste or write LilyPond score here...\nIt updates live on the right.")

    def _setup_highlighter(self) -> None:
        """Attach the syntax highlighter."""
        highlighter = LilyPondHighlighter(self.document())

    def go_to_line(self, line_number: int) -> None:
        """Move cursor to a specific line (1-indexed)."""
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        for _ in range(line_number - 1):
            cursor.movePosition(QTextCursor.MoveOperation.Down)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

