"""Number boxes get room between their left edge and their text.

A spin box's inner line edit ignores the style sheet's padding, so the text sat against the
border. The margin is set on that line edit as each box first shows.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QAbstractSpinBox, QApplication

TEXT_MARGIN = 6
"""Pixels between a number box's left edge and its text."""


def pad(box: QAbstractSpinBox) -> None:
    """Give one number box its left margin."""
    box.lineEdit().setTextMargins(TEXT_MARGIN, 0, 0, 0)


class FieldPolish(QObject):
    """Pads every number box in the program as it is shown."""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt's name)
        """Pad a number box the first time it is shown."""
        if (
            event.type() == QEvent.Type.Show
            and isinstance(watched, QAbstractSpinBox)
            and not watched.property("padded")
        ):
            pad(watched)
            watched.setProperty("padded", True)
        return False


def install(app: QApplication) -> FieldPolish:
    """Pad every number box in the program; the app keeps the filter."""
    polish = FieldPolish(app)
    app.installEventFilter(polish)
    return polish
