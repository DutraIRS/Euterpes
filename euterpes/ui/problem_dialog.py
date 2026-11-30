"""The window that says what is wrong with the text at the next marked place."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout, QWidget

from euterpes.i18n import _


class ProblemDialog(QDialog):
    """One problem explained, with a button to go to the next; the text stays usable."""

    def __init__(self, next_one: Callable[[], None], parent: QWidget | None = None) -> None:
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
        following = buttons.addButton(_("Next problem"), QDialogButtonBox.ButtonRole.ActionRole)
        following.clicked.connect(lambda _checked=False: next_one())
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
        self.show()
        self.raise_()
