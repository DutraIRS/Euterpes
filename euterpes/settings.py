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
THEME = "ui/theme"  # system | light | dark | sepia | midnight | contrast
UI_LANGUAGE = "ui/language"  # system, or a code from i18n.LANGUAGES
LAST_FOLDER = "files/lastFolder"  # where the file dialogs open
RECENT_FILES = "files/recent"
EDITOR_FONT_SIZE = "editor/fontSize"  # points
SCORE_ZOOM = "score/zoom"  # pixels per staff space
TEXT_PANEL = "write/textPanel"  # whether the text of the score is shown beside it
TEXT_PANEL_WIDTH = "write/textPanelWidth"  # its width when shown, in pixels
CONSTANT_SPEED = "score/constantSpeed"  # lay the score out at one cursor speed
METRONOME_ON = "playback/metronome"  # click along with the score
COUNT_IN_BARS = "playback/countInBars"
PULSE_PER_MINUTE = "metronome/perMinute"  # the stand-alone metronome
PULSE_BEATS = "metronome/beatsPerBar"
SHOW_PENDULUM = "playback/showPendulum"  # swing a small pendulum while the score plays
SOUND_MUTED = "sound/muted"  # the whole program is silent
MIC_MUTED = "sound/microphoneMuted"  # the microphone stays closed, whatever asks for it
PRACTICE_MODE = "practice/mode"  # wait | tempo
PRACTICE_INPUT = "practice/input"  # keyboard | microphone | midi:<port name>
PRACTICE_HEAR_PART = "practice/hearPart"
PRACTICE_ECHO = "practice/soundMyNotes"
PRACTICE_OCTAVE_FREE = "practice/anyOctave"
PRACTICE_DELAY_MS = "practice/inputDelayMs"
TUNER_REFERENCE = "tuner/referenceHz"  # the frequency of A4
UPDATE_CHECK = "updates/check"
UPDATE_NOTIFIED = "updates/notifiedVersion"
TUNER_TONE = "tuner/toneMidi"  # the note the tuner sounds, as a MIDI number
TUNER_INSTRUMENT = "tuner/instrument"  # whose strings the tuner offers
TUNER_FIXED = "tuner/fixedNote"  # compare with the chosen note, not the nearest
TUNER_SESSIONS = "tuner/sessions"  # summaries of past sessions, as JSON
TUTORIAL_STATE = "tutorial/state"  # "" | active | paused | declined | finished
TUTORIAL_CHAPTER = "tutorial/chapter"
TUTORIAL_CLUES = "tutorial/clues"  # the chapters solved
LIBRARY_PATH = "library/path"  # where the piece library lives; "" means not yet chosen
LIBRARY_AUDIO = "library/audioVersion"  # the renderer that made the library's audio

DEFAULTS: dict[str, Any] = {
    THEME: "system",
    UI_LANGUAGE: "system",
    LAST_FOLDER: "",
    EDITOR_FONT_SIZE: 11,
    SCORE_ZOOM: 10.0,
    TEXT_PANEL: True,
    TEXT_PANEL_WIDTH: 380,
    CONSTANT_SPEED: False,
    METRONOME_ON: False,
    COUNT_IN_BARS: 0,
    PULSE_PER_MINUTE: 90,
    PULSE_BEATS: 4,
    SHOW_PENDULUM: True,
    SOUND_MUTED: False,
    MIC_MUTED: False,
    PRACTICE_MODE: "wait",
    PRACTICE_INPUT: "keyboard",
    PRACTICE_HEAR_PART: False,
    PRACTICE_ECHO: True,
    PRACTICE_OCTAVE_FREE: False,
    PRACTICE_DELAY_MS: 0,
    TUNER_REFERENCE: 440.0,
    UPDATE_CHECK: True,
    UPDATE_NOTIFIED: "",
    TUNER_TONE: 69,
    TUNER_INSTRUMENT: "chromatic",
    TUNER_FIXED: False,
    TUNER_SESSIONS: "[]",
    TUTORIAL_STATE: "",
    TUTORIAL_CHAPTER: "",
    TUTORIAL_CLUES: [],
    LIBRARY_PATH: "",
    LIBRARY_AUDIO: 0,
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
