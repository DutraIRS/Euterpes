"""A thin wrapper over QSettings: persistent little preferences.

Only scalar key/value pairs with defaults belong here. Anything structured lives in a file
under :func:`euterpes.paths.data_dir` instead, so this stays a convenience and never a
database.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QSettings

from euterpes import APP_NAME, ORG_NAME

DEFAULTS: dict[str, Any] = {
    "editor/wrap": False,
    "view/constant_speed": False,
    "view/theme": "dark",
}
"""The value returned for a key nobody has written yet."""


class Settings:
    """Persistent preferences, stored by the operating system for the application."""

    def __init__(self) -> None:
        self._store = QSettings(ORG_NAME, APP_NAME)

    def get(self, key: str) -> Any:
        """The stored value of ``key``, or the default when none is stored."""
        return self._store.value(key, DEFAULTS.get(key))

    def set(self, key: str, value: Any) -> None:
        """Store ``value`` under ``key`` immediately."""
        self._store.setValue(key, value)
        self._store.sync()
