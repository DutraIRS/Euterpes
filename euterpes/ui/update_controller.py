"""Looking for a newer version at startup, when the option asks."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QWidget

from euterpes import settings
from euterpes.adapters.updates import Update
from euterpes.ui.background import run_in_background


class Updates(QObject):
    """Checks for a newer version in the background and says so once.

    Attributes:
        action: The Help menu's check box for checking at startup, once there is one.
        notice: The notice shown, or None.
    """

    def __init__(self, window: QWidget, check: Callable[[], Update | None] | None) -> None:
        super().__init__(window)
        self._window = window
        self._check = check
        self._checking = False
        self.action: QAction | None = None
        self.notice: QWidget | None = None

    def set_enabled(self, enabled: bool) -> None:
        """Save the startup update-check preference."""
        settings.put(settings.UPDATE_CHECK, enabled)
        self.show_preference()
        if enabled:
            self.check()

    def show_preference(self) -> None:
        """Check or clear the menu's box as the setting is."""
        if self.action is not None:
            self.action.setChecked(settings.get(settings.UPDATE_CHECK))

    def check(self) -> None:
        """Check in the background, if a check function was provided and is enabled."""
        if self._check is None or not settings.get(settings.UPDATE_CHECK) or self._checking:
            return
        self._checking = True
        run_in_background(self._check, self.show_notice)

    def show_notice(self, found: object) -> None:
        """Say that this release is out, unless it was said before."""
        self._checking = False
        if (
            not isinstance(found, Update)
            or not settings.get(settings.UPDATE_CHECK)
            or found.version == settings.get(settings.UPDATE_NOTIFIED)
        ):
            return
        settings.put(settings.UPDATE_NOTIFIED, found.version)
        from euterpes.ui.update_notice import UpdateNotice

        self.notice = UpdateNotice(self._window, found)
        self.notice.show()
