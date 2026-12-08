"""A window that shows what LilyPond said when it could not engrave, with Go to line."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from euterpes.core.engraved import EngravingError, Problem
from euterpes.i18n import _


class EngravingErrorDialog(QDialog):
    """LilyPond's own message, and its mistakes as a list that jumps to the line in the text."""

    go_to = Signal(int, int)
    """The line (from 1) and column (from 1) the chosen problem points at."""

    def __init__(self, error: EngravingError, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("LilyPond could not engrave this score"))
        self.setMinimumSize(520, 360)
        self.problems = QListWidget()
        self.output = QPlainTextEdit(error.output)
        self.output.setReadOnly(True)
        self.output.setLayoutDirection(Qt.LayoutDirection.LeftToRight)  # a program's own words
        self.go_button = QPushButton(_("Go to line"))
        for problem in error.problems:
            self.problems.addItem(self._item(problem))
        self.go_button.setEnabled(bool(error.problems))
        if error.problems:
            self.problems.setCurrentRow(0)
        self.go_button.clicked.connect(self._go)
        self.problems.itemActivated.connect(lambda _item: self._go())
        buttons = QDialogButtonBox()
        buttons.addButton(self.go_button, QDialogButtonBox.ButtonRole.ActionRole)
        buttons.addButton(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        column = QVBoxLayout(self)
        column.addWidget(QLabel(_("LilyPond said:")))
        if error.problems:
            self.problems.setMaximumHeight(110)
            column.addWidget(self.problems)
        else:
            self.problems.hide()
        column.addWidget(self.output, 1)
        column.addWidget(buttons)

    @staticmethod
    def _item(problem: Problem) -> QListWidgetItem:
        item = QListWidgetItem(
            _("Line {line}, column {column}: {message}").format(
                line=problem.line, column=problem.column, message=problem.message
            )
        )
        item.setData(Qt.ItemDataRole.UserRole, (problem.line, problem.column))
        return item

    def _go(self) -> None:
        item = self.problems.currentItem()
        if item is not None:
            line, column = item.data(Qt.ItemDataRole.UserRole)
            self.go_to.emit(line, column)
