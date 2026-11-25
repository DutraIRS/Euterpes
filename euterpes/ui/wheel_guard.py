"""The mouse wheel scrolls the page, never the choice in a drop-down list it passes over."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject
from PySide6.QtWidgets import QApplication, QComboBox


class WheelGuard(QObject):
    """Stops drop-down lists from taking wheel turns, so the page under them scrolls instead."""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802 (Qt's name)
        """Hand a wheel event on a drop-down list up its parents until one, the page, takes it.

        Qt does not pass a sent wheel event on by itself, so each parent is offered it in turn.
        """
        if event.type() != QEvent.Type.Wheel or not isinstance(watched, QComboBox):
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
    """Guard every drop-down list in the program. Returns the guard, kept by the app."""
    guard = WheelGuard(app)
    app.installEventFilter(guard)
    return guard
