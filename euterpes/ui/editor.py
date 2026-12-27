"""The LilyPond text editor, highlighted from the same tokens the reader uses."""

from __future__ import annotations

import re
from bisect import bisect_left
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from itertools import takewhile

from PySide6.QtCore import QEvent, QMimeData, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFocusEvent,
    QFont,
    QFontDatabase,
    QHelpEvent,
    QKeySequence,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
)
from PySide6.QtWidgets import QPlainTextEdit, QTextEdit, QToolTip, QWidget

from euterpes import settings
from euterpes.core.lilypond import Diagnostic, Severity, TokenKind
from euterpes.core.lilypond.editing import TextEdit
from euterpes.i18n import _
from euterpes.ui import theme
from euterpes.ui.relexing import Tokens

_ASTRAL = re.compile("[\U00010000-\U0010ffff]")
"""A character that Qt counts twice, being two UTF-16 units."""

MOST_TINTED = 1000
"""The most places of a search that are tinted: a letter's thousands would slow the typing."""

_STYLES = {
    TokenKind.COMMENT: ("comment", False, True),
    TokenKind.STRING: ("string", False, False),
    TokenKind.COMMAND: ("command", True, False),
    TokenKind.SCHEME: ("scheme", False, False),
    TokenKind.NUMBER: ("number", False, False),
    TokenKind.ERROR: ("error", True, False),
    TokenKind.OPEN_BRACE: ("brace", True, False),
    TokenKind.CLOSE_BRACE: ("brace", True, False),
    TokenKind.OPEN_SIMULTANEOUS: ("brace", True, False),
    TokenKind.CLOSE_SIMULTANEOUS: ("brace", True, False),
}
"""How each kind of token looks: a colour of the theme's syntax, bold, italic."""


def _alike(one: Iterable[str], other: Iterable[str]) -> int:
    """How many characters two texts have in common before they first differ."""
    pairs = zip(one, other, strict=False)
    return sum(1 for _pair in takewhile(lambda pair: pair[0] == pair[1], pairs))


def words_changed(before: str, edit: TextEdit) -> tuple[int, int]:
    """Where the words that an edit changed stand in the text after it.

    What the edit writes again as it was is left out at both ends; a word changed in part, as by
    a dot put to a note, counts whole.
    """
    old, new, after = before[edit.start : edit.end], edit.text, edit.apply(before)
    same = _alike(old, new)
    alike = _alike(reversed(old[same:]), reversed(new[same:]))
    start, end = edit.start + same, edit.start + len(new) - alike
    while start < end and after[start].isspace():
        start += 1
    while start < end and after[end - 1].isspace():
        end -= 1
    while start > 0 and not after[start - 1].isspace():
        start -= 1
    while end < len(after) and not after[end].isspace():
        end += 1
    return start, end


def _tint() -> QTextCharFormat:
    """The look of a place in the text that is pointed out."""
    look = QTextCharFormat()
    look.setBackground(QColor(theme.current().accent_subtle))
    return look


def _painted(cursor: QTextCursor, look: QTextCharFormat) -> QTextEdit.ExtraSelection:
    """A stretch of the text with a look over the text's own."""
    selection = QTextEdit.ExtraSelection()
    selection.cursor, selection.format = cursor, look
    return selection


def _format(colour: str, bold: bool, italic: bool) -> QTextCharFormat:
    style = QTextCharFormat()
    style.setForeground(QColor(colour))
    if bold:
        style.setFontWeight(QFont.Weight.Bold)
    style.setFontItalic(italic)
    return style


_NUMBERS = {kind: number for number, kind in enumerate(_STYLES, 1)}
"""A number for each coloured kind, from 1, for the state of a line."""


class LilyPondHighlighter(QSyntaxHighlighter):
    """Colours the text by token kind. After a change, only what it touched is lexed again.

    Python counts characters and Qt counts UTF-16 units, so the places Qt gives are turned into
    the tokens' and back wherever the text has a character beyond U+FFFF.
    """

    def __init__(self, document: QTextDocument) -> None:
        super().__init__(None)
        self.setParent(document)
        self._formats: dict[TokenKind, QTextCharFormat] = {}
        self._tokens = Tokens()
        self._wide: list[int] = []  # where Qt has each character that it counts twice
        self._stale = True  # whether the text may have changed since the tokens were taken
        # Connected before Qt connects its own, so that a change is known before lines are done.
        document.contentsChange.connect(self._changed)
        self.setDocument(document)
        self.refresh_colours()

    def refresh_colours(self) -> None:
        """Take the colours of the current theme and colour the text again."""
        syntax = theme.current().syntax
        self._formats = {
            kind: _format(syntax.get(name, theme.current().text), bold, italic)
            for kind, (name, bold, italic) in _STYLES.items()
        }
        self._stale = True
        self.rehighlight()

    def _changed(self, *_span: int) -> None:
        self._stale = True

    def highlightBlock(self, text: str) -> None:  # noqa: N802 - Qt's name
        """Colour one line from the tokens that overlap it.

        The line's state tells which token goes on past its end, and how far before the end of
        the text it stops (0 for none): when that changes, as it does when ``%{`` is typed, Qt
        colours the next line too.
        """
        if self._stale:  # once per change: asking for the whole text is slow on a long one
            self._stale = False
            whole = self.document().toPlainText()
            self._tokens.update(whole)
            self._wide = [found.start() + n for n, found in enumerate(_ASTRAL.finditer(whole))]
        position = self.currentBlock().position()
        begin = position - bisect_left(self._wide, position)
        end = begin + len(text)
        inside = [found.start() for found in _ASTRAL.finditer(text)]
        carried = 0
        for kind, start, stop in self._tokens.overlapping(begin, end + 1):  # the line's break too
            style = self._formats.get(kind)
            if style is None:
                continue
            if stop > end + 1:
                carried = (len(self._tokens.text) - stop) * (len(_NUMBERS) + 1) + _NUMBERS[kind]
            first, last = max(start, begin) - begin, min(stop, end) - begin
            first += bisect_left(inside, first)
            last += bisect_left(inside, last)
            if last > first:
                self.setFormat(first, last - first, style)
        self.setCurrentBlockState(carried)


def problem_text(diagnostic: Diagnostic) -> str:
    """A diagnostic in the interface language, with its values filled in."""
    return _(diagnostic.message).format(**dict(diagnostic.arguments))


class LilyPondEditor(QPlainTextEdit):
    """A plain text editor for LilyPond, with highlighting and marked problems."""

    undid = Signal(str)
    """Undo took back a step of the text: what that step had done."""

    redid = Signal(str)
    """Redo did a step of the text again: what it does."""

    named = Signal()
    """A step was given its name, a moment after Qt tells that there is one."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._deeds: dict[int, str] = {}  # each step's name, by how long the history was after it
        self.document().undoCommandAdded.connect(self._count_step)
        self.setObjectName("Editor")
        # LilyPond is written from left to right, also where the interface reads the other way:
        # the widget, and each line whatever letters its words and comments begin with.
        self.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        written = self.document().defaultTextOption()
        written.setTextDirection(Qt.LayoutDirection.LeftToRight)
        self.document().setDefaultTextOption(written)
        self.set_font_size(settings.get(settings.EDITOR_FONT_SIZE))
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.set_wrap(settings.get(settings.EDITOR_WRAP))
        self._highlighter = LilyPondHighlighter(self.document())
        self._diagnostics: tuple[Diagnostic, ...] = ()
        self._underlined: list[QTextEdit.ExtraSelection] = []
        self._found: list[QTextEdit.ExtraSelection] = []
        self._changed: list[QTextEdit.ExtraSelection] = []
        self._changing: list[QTextCursor] = []  # the words changed by the step now being made
        self._groups = 0  # how many grouped steps are open
        self._focus: QTextCursor | None = None  # where the cursor goes once they are closed
        self.before_undo: Callable[[], bool] | None = None
        """Asked before Undo: True when it took back something that is not text (a scribble)."""
        self.before_redo: Callable[[], bool] | None = None

    def undo(self) -> None:
        """Take back the last step: a scribble, when that came last, else the last edit."""
        if self.before_undo is not None and self.before_undo():
            return
        deed = self.last_deed
        super().undo()
        if deed:
            self.undid.emit(deed)

    def redo(self) -> None:
        """Do again what Undo took back."""
        if self.before_redo is not None and self.before_redo():
            return
        deed = self.next_deed
        super().redo()
        if deed:
            self.redid.emit(deed)

    @property
    def last_deed(self) -> str:
        """What the last step of the text did, which Undo would take back; empty without one."""
        steps = self.document().availableUndoSteps()
        return self._deeds.get(steps) or _("Typing") if steps else ""

    @property
    def next_deed(self) -> str:
        """What the step of the text that Redo would do again does; empty without one."""
        steps = self.document().availableUndoSteps()
        ahead = [after for after in self._deeds if after > steps]
        return self._deeds[min(ahead)] or _("Typing") if ahead else ""

    def _count_step(self) -> None:
        """A step was made: typing, until it is named. The steps it replaced are gone."""
        steps = self.document().availableUndoSteps()
        self._deeds = {after: name for after, name in self._deeds.items() if after < steps}
        self._deeds[steps] = ""

    def _name_step(self, deed: str) -> None:
        """Say what the step just made did."""
        self._deeds[self.document().availableUndoSteps()] = deed
        # Qt joins what is typed to the step before only in a document that was modified: what
        # is typed where an edit left the cursor is a step of its own.
        self.document().setModified(False)
        self.named.emit()

    def setPlainText(self, text: str) -> None:  # noqa: N802 - Qt's name
        """Hold another text, whose history begins here."""
        self._deeds.clear()
        super().setPlainText(text)

    def toPlainText(self) -> str:  # noqa: N802 - Qt's name
        """The text as it was written, no-break spaces included.

        Qt's own gives a plain space for each of them, which would change a file on saving.
        """
        text = self.document().toRawText()
        for break_ in (" ", " ", "﷐", "﷑"):  # Qt's ends of lines
            text = text.replace(break_, "\n")
        return text

    def set_wrap(self, on: bool) -> None:
        """Break long lines at the window's edge, or keep each bar on one line."""
        self.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.WidgetWidth if on else QPlainTextEdit.LineWrapMode.NoWrap
        )

    def set_font_size(self, points: int) -> None:
        """Show the text at another size."""
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        font.setPointSize(points)
        self.setFont(font)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 2)

    def refresh_colours(self) -> None:
        """Colour the text in the current theme."""
        self._highlighter.refresh_colours()

    def position(self, offset: int) -> int:
        """The editor's position of a text offset.

        Python counts characters; Qt counts UTF-16 units, two for a character beyond U+FFFF,
        such as an emoji or a musical symbol in a comment.
        """
        return offset + len(_ASTRAL.findall(self.toPlainText()[:offset]))

    def offset(self, position: int) -> int:
        """The text offset of an editor position: the opposite of :meth:`position`."""
        text, units, offset = self.toPlainText(), 0, 0
        for found in _ASTRAL.finditer(text):  # between two of them, units and offsets agree
            before = found.start() - offset
            if units + before >= position:
                break
            units += before + 2
            offset = found.start() + 1
            if units >= position:
                return offset
        return offset + min(max(position - units, 0), len(text) - offset)

    def select_span(self, start: int, end: int) -> None:
        r"""Select a stretch of the text, given as offsets, and scroll to it.

        A stretch past the end of the text, as of a note in a file read by ``\include``, is
        nowhere here: the cursor stays where it is.
        """
        if end > len(self.toPlainText()):
            return
        self._show_changed([])  # another place is shown now
        self.setTextCursor(self._over(start, end))
        self.ensureCursorVisible()

    def _over(self, start: int, end: int) -> QTextCursor:
        """A cursor that selects a stretch of the text, given as offsets."""
        cursor = QTextCursor(self.document())
        cursor.setPosition(self.position(start))
        cursor.setPosition(self.position(end), QTextCursor.MoveMode.KeepAnchor)
        return cursor

    def apply_edit(self, edit: TextEdit, deed: str = "") -> None:
        """Make an edit as one step that Undo takes back, and put the cursor at its focus.

        ``deed`` is what it does, in a word or two, for Undo to say. The words it changed are
        tinted until something else is done, unless the keys are typing here: it was made
        elsewhere then, on the staff for one, and here nothing else would tell where.
        """
        changed = words_changed(self.toPlainText(), edit)
        cursor = self._over(edit.start, edit.end)
        cursor.beginEditBlock()
        cursor.insertText(edit.text)
        cursor.endEditBlock()
        self._changing.append(self._over(*changed))  # kept in place by Qt through later edits
        if edit.focus is not None:
            self._focus = self._over(edit.focus, edit.focus)
        if not self._groups:
            self._name_step(deed)
            self._show_step()

    @contextmanager
    def grouped(self, deed: str = "") -> Iterator[None]:
        """Make every edit inside the block one step that Undo takes back, called ``deed``.

        The cursor moves only when the block is over: Qt has not laid the changed text out
        before that, and moving or scrolling to a place in it can crash the program.
        """
        cursor = QTextCursor(self.document())
        before = self.document().availableUndoSteps()
        cursor.beginEditBlock()
        self._groups += 1
        try:
            yield
        finally:
            self._groups -= 1
            cursor.endEditBlock()
            if not self._groups:
                if self.document().availableUndoSteps() > before:  # else every edit was refused
                    self._name_step(deed)
                self._show_step()

    def _show_step(self) -> None:
        """Put the cursor at the focus of the last edit, and show the words that were changed."""
        if self._focus is not None:
            self.setTextCursor(self._focus)
            self._focus = None
        self.ensureCursorVisible()
        self._show_changed([] if self.hasFocus() else self._changing)
        self._changing = []

    def _show_changed(self, places: Sequence[QTextCursor]) -> None:
        """Tint the words that were changed, and no longer those changed before."""
        self._changed = [_painted(place, _tint()) for place in places]
        self._show_marks()

    def _show_marks(self) -> None:
        self.setExtraSelections([*self._changed, *self._found, *self._underlined])

    def focusInEvent(self, event: QFocusEvent) -> None:  # noqa: N802 - Qt's name
        """The keys type here now: where the last edit was no longer has to be told."""
        self._show_changed([])
        super().focusInEvent(event)

    def mark(self, diagnostics: Iterable[Diagnostic]) -> None:
        """Underline the places of errors and warnings, which then explain themselves."""
        self._diagnostics = tuple(
            item for item in diagnostics if item.severity is not Severity.INFO
        )
        current = theme.current()
        looks, spans = [], []
        for diagnostic in self._diagnostics:
            look = QTextCharFormat()
            look.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
            colour = current.danger if diagnostic.severity is Severity.ERROR else current.warning
            look.setUnderlineColor(QColor(colour))
            looks.append(look)
            start = diagnostic.span.start
            spans.append((start, max(diagnostic.span.end, start + 1)))
        self._underlined = [
            _painted(place, look) for place, look in zip(self._places(spans), looks, strict=True)
        ]
        self._show_marks()

    def highlight(self, spans: Sequence[tuple[int, int]]) -> None:
        """Tint stretches of the text, given as offsets: the places a search found.

        More of them than can be told apart are left as they are.
        """
        shown = self._places(spans) if len(spans) <= MOST_TINTED else []
        self._found = [_painted(place, _tint()) for place in shown]
        self._show_marks()

    def _places(self, spans: Sequence[tuple[int, int]]) -> list[QTextCursor]:
        """Cursors that select stretches of the text, given as offsets: many at once, quickly."""
        text = self.toPlainText()
        wide = [found.start() for found in _ASTRAL.finditer(text)]
        places = []
        for start, end in spans:
            end = min(end, len(text))
            cursor = QTextCursor(self.document())
            cursor.setPosition(start + bisect_left(wide, start))
            cursor.setPosition(end + bisect_left(wide, end), QTextCursor.MoveMode.KeepAnchor)
            places.append(cursor)
        return places

    @property
    def problems(self) -> tuple[Diagnostic, ...]:
        """The errors and warnings marked in the text, in the order of the text."""
        return self._diagnostics

    def problem_at(self, offset: int) -> Diagnostic | None:
        """The error or warning marked at a text offset, if any."""
        return next(
            (
                item
                for item in self._diagnostics
                if item.span.start <= offset <= max(item.span.end, item.span.start + 1)
            ),
            None,
        )

    def event(self, event: QEvent) -> bool:
        """Show what is wrong with marked text when the mouse rests on it."""
        if event.type() == QEvent.Type.ToolTip and isinstance(event, QHelpEvent):
            under = self.cursorForPosition(self.viewport().mapFrom(self, event.pos()))
            found = self.problem_at(self.offset(under.position()))
            if found is not None:
                QToolTip.showText(event.globalPos(), problem_text(found), self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)

    def canInsertFromMimeData(self, source: QMimeData) -> bool:  # noqa: N802 - Qt's name
        """Not files dragged in from outside: the window opens or imports them instead."""
        if source.hasUrls() and any(url.isLocalFile() for url in source.urls()):
            return False
        return super().canInsertFromMimeData(source)

    def keyPressEvent(self, event) -> None:  # type: ignore[no-untyped-def]  # noqa: N802
        """Undo and Redo as the window's buttons do; Ctrl+Space is the window's, for playing.

        Qt's own Undo knows only the text: it would pass over a scribble that came last.
        """
        if not self.isReadOnly() and event.matches(QKeySequence.StandardKey.Undo):
            self.undo()
            return
        if not self.isReadOnly() and event.matches(QKeySequence.StandardKey.Redo):
            self.redo()
            return
        if (
            event.key() == Qt.Key.Key_Space
            and event.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            event.ignore()
            return
        super().keyPressEvent(event)
