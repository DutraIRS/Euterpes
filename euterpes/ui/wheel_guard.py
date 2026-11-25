"""The mouse wheel scrolls the page, never the value of a drop-down list or number box."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QAbstractSpinBox, QApplication, QComboBox


class WheelGuard(QObject):
    """Stops drop-down lists and number boxes taking wheel turns: the page scrolls instead."""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt's name)
        """Hand a wheel event on such a widget up its parents until one, the page, takes it.

        Qt does not pass a sent wheel event on by itself, so each parent is offered it in turn.
        """
        if event.type() != QEvent.Type.Wheel or not isinstance(
            watched, QComboBox | QAbstractSpinBox
        ):
            return False
        parent = watched.parentWidget()
        while parent is not None:
            event.ignore()
            QApplication.sendEvent(parent, event)
            if event.isAccepted():
                break
            parent = parent.parentWidget()
        return True


def install(app: QApplication) -> WheelGuard:
    """Guard every drop-down list and number box in the program; the app keeps the guard."""
    guard = WheelGuard(app)
    app.installEventFilter(guard)
    return guard
