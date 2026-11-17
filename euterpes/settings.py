r"""User preferences, kept by QSettings.

On Windows they live in the registry under ``HKCU\Software\Euterpes\Euterpes``. Only QtCore is
used here, so anything without a window can read the same preferences as the interface.

Every key is a constant of this module and has a default in :data:`DEFAULTS`. The type of the
default is the type :func:`get` returns, whatever the store handed back: the registry and INI
files both return text for numbers and booleans.
"""

from __future__ import annotations

import os
from typing import Any

from PySide6.QtCore import QSettings

from euterpes import APP_NAME, ORG_NAME

# Keys -----------------------------------------------------------------------
THEME = "ui/theme"  # system | light | dark
UI_LANGUAGE = "ui/language"  # system, or a code from i18n.LANGUAGES
LAST_FOLDER = "files/lastFolder"  # where the file dialogs open
RECENT_FILES = "files/recent"
EDITOR_FONT_SIZE = "editor/fontSize"  # points
SCORE_ZOOM = "score/zoom"  # pixels per staff space
CONSTANT_SPEED = "score/constantSpeed"  # lay the score out at one cursor speed
METRONOME_ON = "playback/metronome"  # click along with the score
COUNT_IN_BARS = "playback/countInBars"
PULSE_PER_MINUTE = "metronome/perMinute"  # the stand-alone metronome
PULSE_BEATS = "metronome/beatsPerBar"

DEFAULTS: dict[str, Any] = {
    THEME: "system",
    UI_LANGUAGE: "system",
    LAST_FOLDER: "",
    EDITOR_FONT_SIZE: 11,
    SCORE_ZOOM: 10.0,
    CONSTANT_SPEED: False,
    METRONOME_ON: False,
    COUNT_IN_BARS: 0,
    PULSE_PER_MINUTE: 90,
    PULSE_BEATS: 4,
}

SETTINGS_FILE_VARIABLE = "EUTERPES_SETTINGS_FILE"
"""When set, preferences go to this INI file. Tests and the screenshot tool use it."""

_TRUE = (True, "true", "True", "1", 1)


def store() -> QSettings:
    """The place preferences are kept: the system's own, or the file named in the environment."""
    override = os.environ.get(SETTINGS_FILE_VARIABLE)
    if override:
        return QSettings(override, QSettings.Format.IniFormat)
    return QSettings(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, ORG_NAME, APP_NAME)


def get(key: str) -> Any:
    """The value of a preference, as the type of its default."""
    fallback = DEFAULTS.get(key)
    value = store().value(key, fallback)
    if isinstance(fallback, bool):
        return value in _TRUE
    if isinstance(fallback, int | float):
        try:
            return type(fallback)(value)
        except (TypeError, ValueError):
            return fallback
    return value


def put(key: str, value: Any) -> None:
    """Store a preference at once."""
    settings = store()
    settings.setValue(key, value)
    settings.sync()


def get_list(key: str) -> list[str]:
    """A preference that is a list of strings. Missing means empty."""
    value = store().value(key, [])
    if isinstance(value, str):
        return [value] if value else []
    return [str(item) for item in (value or [])]
