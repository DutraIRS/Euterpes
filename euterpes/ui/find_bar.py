"""The bar under the text of the score that finds words in it, and replaces them.

Every place found is tinted, and the one shown is selected, as a click on a note selects its
text: the score highlights the note it belongs to.
"""

from __future__ import annotations

import re
from bisect import bisect_left

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QKeyEvent, QKeySequence, QResizeEvent, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from euterpes.core.lilypond.editing import TextEdit
from euterpes.i18n import _
from euterpes.ui import icons
from euterpes.ui.editor import LilyPondEditor


class _Field(QLineEdit):
    """A line to write in, where Enter goes on and Escape leaves."""

    entered = Signal(int)
    """Enter was pressed: 1, or -1 with Shift."""

    left = Signal()
    """Escape was pressed."""

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Tell of Enter and Escape; the rest is typed."""
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            back = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
            self.entered.emit(-1 if back else 1)
        elif event.key() == Qt.Key.Key_Escape:
            self.left.emit()
        else:
            super().keyPressEvent(event)


class FindBar(QWidget):
    """Finds words in the editor's text and replaces them; hidden until it is opened."""

    def __init__(self, editor: LilyPondEditor, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._editor = editor
        self._found: list[tuple[int, int]] = []
        self._words = _Field()
        self._words.setPlaceholderText(_("Find in the text"))
        self._words.setAccessibleName(_("Find in the text"))
        self._new = _Field()
        self._new.setPlaceholderText(_("Replace with"))
        self._new.setAccessibleName(_("Replace with"))
        self._count = QLabel()
        self._count.setProperty("role", "caption")
        self._buttons: list[tuple[QToolButton, str]] = []
        back = self._button("back", _("The one before (Shift+Enter)"))
        forward = self._button("forward", _("The next one (Enter)"))
        close = self._button("clear", _("Close (Esc)"))
        self._one = QPushButton(_("Replace"))
        self._all = QPushButton(_("Replace all"))
        self._replacing = QWidget()
        self._replacers = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        self._lay_out(back, forward, close)
        self.refresh_icons()

        self._words.textChanged.connect(self._search)
        self._words.entered.connect(self._step)
        self._new.entered.connect(lambda _way: self._replace())
        back.clicked.connect(lambda: self._step(-1))
        forward.clicked.connect(lambda: self._step(1))
        self._one.clicked.connect(self._replace)
        self._all.clicked.connect(self._replace_all)
        for leaving in (close.clicked, self._words.left, self._new.left):
            leaving.connect(self.leave)
        editor.textChanged.connect(self._look_again)
        for keys, way in (("F3", 1), ("Shift+F3", -1)):
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.setContext(Qt.ShortcutContext.WindowShortcut)
            shortcut.activated.connect(lambda w=way: self._step(w))
        self.hide()

    def _button(self, glyph: str, tip: str) -> QToolButton:
        button = QToolButton()
        button.setIconSize(QSize(16, 16))
        button.setToolTip(tip)
        button.setAccessibleName(tip)
        self._buttons.append((button, glyph))
        return button

    def _lay_out(self, back: QToolButton, forward: QToolButton, close: QToolButton) -> None:
        """Rows short enough for the narrowest the text can be."""
        column = QVBoxLayout(self)
        column.setContentsMargins(6, 6, 6, 2)
        finding = QHBoxLayout()
        finding.addWidget(self._words, 1)
        finding.addWidget(close)
        steps = QHBoxLayout()
        steps.addWidget(self._count, 1)
        steps.addWidget(back)
        steps.addWidget(forward)
        replacing = QVBoxLayout(self._replacing)
        replacing.setContentsMargins(0, 0, 0, 0)
        replacing.addWidget(self._new)
        replacing.addLayout(self._replacers)
        self._replacers.addWidget(self._one)
        self._replacers.addWidget(self._all)
        for row in (column, finding, steps, replacing, self._replacers):
            row.setSpacing(4)
        column.addLayout(finding)
        column.addLayout(steps)
        column.addWidget(self._replacing)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802 - Qt's name
        """Put the two buttons that replace one under the other where their words do not fit."""
        super().resizeEvent(event)
        room = self.contentsRect().width() - 12  # the margins' width
        needed = self._one.sizeHint().width() + self._all.sizeHint().width() + 4
        ways = QBoxLayout.Direction
        self._replacers.setDirection(ways.LeftToRight if needed <= room else ways.TopToBottom)

    @property
    def active(self) -> bool:
        """Whether the keys go to the bar: what it finds is then what the score shows."""
        focused = QApplication.focusWidget()
        return focused is not None and self.isAncestorOf(focused)

    def refresh_icons(self) -> None:
        """Draw the icons again, in the colours of the current theme."""
        for button, glyph in self._buttons:
            button.setIcon(icons.icon(glyph))

    def open(self, replacing: bool) -> None:
        """Show the bar, looking for the text selected, as that of the note clicked."""
        chosen = self._editor.textCursor().selectedText()
        self._replacing.setVisible(replacing)
        self.show()
        if chosen and "\u2029" not in chosen:  # Qt's end of a line: a longer stretch is no word
            self._words.setText(chosen)
        self._words.setFocus()
        self._words.selectAll()
        self._search()

    def leave(self) -> None:
        """Hide the bar and go back to the text, at the place found."""
        self.hide()
        self._editor.highlight([])
        self._editor.setFocus()

    def _look_again(self) -> None:
        """Find every place again, the text or the words having changed; the cursor stays."""
        if self.isHidden():
            return
        self._found = [found.span() for found in self._pattern.finditer(self._editor.toPlainText())]
        self._editor.highlight(self._found)
        self._show_count()

    @property
    def _pattern(self) -> re.Pattern[str]:
        """What is looked for: small letters find capitals too, a capital only itself."""
        words = self._words.text()
        case = re.IGNORECASE if words == words.lower() else re.NOFLAG
        return re.compile(re.escape(words) if words else r"(?!)", case)  # no words, no place

    def _search(self) -> None:
        """Show the first place from the cursor on."""
        self._look_again()
        start, _end = self._chosen()
        self._show_from(start)

    def _step(self, way: int) -> None:
        """Go to the next place (1) or the one before (-1), round the ends of the text."""
        start, end = self._chosen()
        if way > 0:
            self._show_from(end if end > start else start + 1)
        elif self._found:
            self._select(self._found[bisect_left(self._found, (start,)) - 1])

    def _show_from(self, offset: int) -> None:
        """Select the first place at or after an offset, else the first of all."""
        if self._found:
            self._select(self._found[bisect_left(self._found, (offset,)) % len(self._found)])

    def _select(self, place: tuple[int, int]) -> None:
        self._editor.select_span(*place)
        self._show_count()

    def _chosen(self) -> tuple[int, int]:
        """The stretch selected in the text, as offsets."""
        cursor = self._editor.textCursor()
        return (
            self._editor.offset(cursor.selectionStart()),
            self._editor.offset(cursor.selectionEnd()),
        )

    def _show_count(self) -> None:
        """Which of the places found is shown, and how many there are."""
        words = ""
        if self._found:
            place = min(bisect_left(self._found, (self._chosen()[0],)), len(self._found) - 1)
            words = _("{place} of {count}").format(place=place + 1, count=len(self._found))
        elif self._words.text():
            words = _("Not found")
        self._count.setText(words)

    def _replace(self) -> None:
        """Replace the place shown and go to the next; without one shown, only go there."""
        place = self._chosen()
        if place in self._found and not self._editor.isReadOnly():
            new = self._new.text()
            self._editor.apply_edit(TextEdit(*place, new), _("Replace"))
            after = place[0] + len(new)
            self._editor.select_span(after, after)
        self._show_from(self._chosen()[1])

    def _replace_all(self) -> None:
        """Replace every place, as one step for Undo."""
        count = len(self._found)
        if not count or self._editor.isReadOnly():
            return
        start, end = self._found[0][0], self._found[-1][1]
        new = self._new.text()
        text = self._pattern.sub(lambda _match: new, self._editor.toPlainText()[start:end])
        self._editor.apply_edit(TextEdit(start, end, text), _("Replace all"))
        self._editor.select_span(start, start)  # the first of them, not what lies between them
        self._count.setText(_("Replaced: {count}").format(count=count))
