"""Number boxes and drop-down lists, polished as each first shows.

A number box's inner line edit ignores the style sheet's padding, so the text sat against the
border: it gets a text margin. Both kinds take keyboard focus by Tab or a click only, never by a
turn of the mouse wheel passing over them (Qt's default), which showed a cursor or a highlight.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QWidget,
)

TEXT_MARGIN = 6
"""Pixels between a number box's left edge and its text."""


def ok_cancel_buttons(dialog: QDialog) -> QDialogButtonBox:
    """Create a standard Ok / Cancel button box connected to accept/reject (clean code)."""
    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
    )
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    return buttons


def pad(box: QAbstractSpinBox) -> None:
    """Give one number box its left margin."""
    box.lineEdit().setTextMargins(TEXT_MARGIN, 0, 0, 0)


def polish(widget: QWidget) -> None:
    """Polish a number box or a drop-down list: no focus from the wheel, text room."""
    if isinstance(widget, QAbstractSpinBox):
        pad(widget)
    widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)


class FieldPolish(QObject):
    """Polishes every number box and drop-down list in the program as it is shown."""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt's name)
        """Polish a number box or drop-down list the first time it is shown."""
        if (
            event.type() == QEvent.Type.Show
            and isinstance(watched, QAbstractSpinBox | QComboBox)
            and not watched.property("padded")
        ):
            polish(watched)
            watched.setProperty("padded", True)
        return False


def install(app: QApplication) -> FieldPolish:
    """Polish every number box and drop-down list in the program; the app keeps the filter."""
    found = FieldPolish(app)
    app.installEventFilter(found)
    return found
