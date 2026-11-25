"""A grid of symbols and emoji to put into a line of text, as a word processor offers.

``attach`` puts a small button beside a text box; it opens the grid under the button, and a click
on a character writes it into the box where the cursor is. The grid has tabs for music signs,
arrows, maths and Greek, punctuation, letters with accents, and emoji. It stays open while you
pick several, and closes with Esc or a click elsewhere.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from euterpes.i18n import N_, _

SYMBOL_SETS: tuple[tuple[str, str], ...] = (
    (N_("Music"), "♩♪♫♬♭♮♯°ø‖¦‼†‡§¶"),
    (N_("Arrows"), "←↑→↓↔↕↗↘↙↖⇐⇒⇑⇓⇄↺↻⟲⟳➜➔▲▼◀▶△▽"),
    (N_("Maths"), "½⅓¼¾⅔±×÷≈≠≤≥∞√∑∫πΔΩαβγδεθλμσφω%‰²³¹⁰"),
    (N_("Text"), "–—…«»‹›‘’“”„•·◦★☆✓✗✔✘©®™€£¥¢¿¡№"),
    (N_("Letters"), "àáâãäåæçèéêëìíîïñòóôõöøœùúûüýÿßÀÉÈÖÜÑÇÅÆŒĄĘŁŃŚŹŻąęłńśźż"),
    (
        N_("Emoji"),
        "🎵🎶🎼🎹🎸🎻🎺🎷🥁🪕🎤🎧🎙️🔔🔥✨⭐🌟💫💥❤️🧡💛💚💙💜🖤🤍💔👏🙌👍👎👌✌️🤞💪🙏"
        "😀😃😄😁😆😅😂🙂😉😊😍🥰😘😎🤩🥳🤔😐😴😢😭😡😱🤯😇🤗🤫🥲😮‍💨"
        "🌞🌙⚡🌈🌸🌹🍀🎉🎊🎂🏆🥇👑💎🎯🚀⏱️⏳👀🧠🐦🦋🐱🐶",
    ),
)
"""The tabs of the grid: a name, and the characters on it."""

COLUMNS = 10
"""How many characters stand in a row of the grid."""


def characters(chars: str) -> list[str]:
    """The characters of a tab as the person sees them, an emoji with its modifiers kept whole."""
    found: list[str] = []
    for char in chars:
        if char in "️‍" or (found and found[-1].endswith("‍")):
            found[-1] += char  # a variation selector, or the next part of a joined emoji
        else:
            found.append(char)
    return found


class SymbolPicker(QWidget):
    """The pop-up grid of characters."""

    chosen = Signal(str)
    """A character was clicked."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.WindowType.Popup)
        self.setObjectName("SymbolPicker")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        column = QVBoxLayout(self)
        column.setContentsMargins(6, 6, 6, 6)
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setUsesScrollButtons(False)
        self.buttons: list[QToolButton] = []
        for name, chars in SYMBOL_SETS:
            self.tabs.addTab(self._grid(chars), _(name))
        column.addWidget(self.tabs)

    def _grid(self, chars: str) -> QWidget:
        page = QWidget()
        grid = QGridLayout(page)
        grid.setContentsMargins(4, 6, 4, 4)
        grid.setSpacing(2)
        for index, char in enumerate(characters(chars)):
            button = QToolButton()
            button.setText(char)
            button.setAutoRaise(True)
            button.setFixedSize(34, 34)
            button.setToolTip(char)
            button.setAccessibleName(char)
            button.clicked.connect(lambda _checked=False, char=char: self.chosen.emit(char))
            grid.addWidget(button, index // COLUMNS, index % COLUMNS)
            self.buttons.append(button)
        return page


def attach(line: QLineEdit) -> QToolButton:
    """A button that opens the grid under it and writes a clicked character into ``line``."""
    button = QToolButton()
    button.setText("☺")
    button.setAutoRaise(True)
    font = button.font()
    font.setPointSize(font.pointSize() + 5)
    button.setFont(font)
    button.setFixedSize(36, 32)
    button.setToolTip(_("Symbols and emoji"))
    button.setAccessibleName(_("Symbols and emoji"))
    picker = SymbolPicker(button)

    def insert(char: str) -> None:
        line.insert(char)
        line.setFocus()

    def show() -> None:
        picker.move(button.mapToGlobal(button.rect().bottomLeft()))
        picker.show()

    picker.chosen.connect(insert)
    button.clicked.connect(show)
    button.picker = picker  # type: ignore[attr-defined]
    return button


def with_picker(line: QLineEdit) -> QWidget:
    """A text box with its symbols button beside it, to put in a form or a layout."""
    holder = QWidget()
    row = QHBoxLayout(holder)
    row.setContentsMargins(0, 0, 0, 0)
    row.addWidget(line, 1)
    row.addWidget(attach(line))
    return holder


class TextMarkDialog(QDialog):
    """Asks for the words, or emoji, to write above a note, with the symbols grid at hand."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Text above the note"))
        column = QVBoxLayout(self)
        column.addWidget(QLabel(_("Write text, an emoji, or leave it empty to clear:")))
        self.line = QLineEdit()
        self.line.setMinimumWidth(320)
        column.addWidget(with_picker(self.line))
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        column.addWidget(buttons)

    def text(self) -> str:
        """What was written, without spaces at its ends."""
        return self.line.text().strip()
