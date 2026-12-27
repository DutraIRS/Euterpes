"""The window that says what is wrong with the text at the next marked place."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout, QWidget

from euterpes.i18n import _


class ProblemDialog(QDialog):
    """One problem explained, with buttons to the others; the text stays usable.

    Args:
        go: Goes to another problem: back to the one before if True, on to the next if not.
        parent: The window it belongs to.
    """

    def __init__(self, go: Callable[[bool], None], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Problem in the text"))
        column = QVBoxLayout(self)
        self.where = QLabel()
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.line = QLabel()
        self.line.setTextFormat(Qt.TextFormat.PlainText)
        self.line.setWordWrap(True)
        self.line.setProperty("role", "caption")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.others = []
        for text, back in ((_("Previous problem"), True), (_("Next problem"), False)):
            button = buttons.addButton(text, QDialogButtonBox.ButtonRole.ActionRole)
            button.clicked.connect(lambda _checked=False, way=back: go(way))
            self.others.append(button)
        self.others[1].setDefault(True)
        buttons.rejected.connect(self.close)
        for widget in (self.where, self.message, self.line, buttons):
            column.addWidget(widget)
        self.setMinimumWidth(420)

    def explain(self, number: int, total: int, line: int, message: str, written: str) -> None:
        """Show a problem: which of how many, its line, what is wrong and the line's text."""
        self.where.setText(
            _("Problem {number} of {total}, line {line}").format(
                number=number, total=total, line=line
            )
        )
        self.message.setText(message)
        self.line.setText(written.strip())
        for button in self.others:
            button.setEnabled(total > 1)
        self.show()
        self.raise_()
