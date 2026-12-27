r"""User preferences, kept by QSettings.

On Windows they live in the registry under ``HKCU\Software\Euterpes\Euterpes``. Only QtCore is
used here, so anything without a window can read the same preferences as the interface.

Every key is a constant of this module and has a default in :data:`DEFAULTS`. The type of the
default is the type :func:`get` returns, whatever the store handed back: the registry and INI
files both return text for numbers and booleans.
"""

from __future__ import annotations

import math
import os
from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QSettings

from euterpes import APP_NAME, ORG_NAME

# Keys -----------------------------------------------------------------------
CALM_MOTION = (
    "ui/calmMotion"  # stop the throb, breathing, shake, bursts, bounce and spotlight pulse
)
TELL_NOTE = "ui/tellNote"  # in Edit, name the note the mouse rests on, its bar and its beat
UI_SCALE = "ui/scalePercent"  # the size of the whole program, 100 to 200; QT_SCALE_FACTOR wins
THEME = "ui/theme"  # system | light | dark | sepia | midnight | black | contrast
THEME_COLOUR = "ui/colour/"  # + a name from THEME_COLOURS: "#rrggbb", or "" for the theme's own
THEME_COLOURS = ("accent", "text", "link", "highlight")
"""The colours a person may choose over any theme (G22, G24)."""
UI_LANGUAGE = "ui/language"  # system, or a code from i18n.LANGUAGES
LAST_FOLDER = "files/lastFolder"  # where the file dialogs open
NOTE_NAMES = "interface/noteNames"  # letters (C D E) | german (C D E … H) | solfege (Do Re Mi)
OPEN_LAST_PIECE = "startup/openLastPiece"  # start on the piece that was open when it closed
LAST_PIECE = "startup/lastPiece"  # "file:<path>", "library:<folder>\n<name>", or ""
RECENT_FILES = "files/recent"
EDITOR_FONT_SIZE = "editor/fontSize"  # points
EDITOR_WRAP = "editor/wrapLongLines"  # break long lines at the window's edge
SCORE_ZOOM = "score/zoom"  # pixels per staff space
WINDOW_PLACE = "window/place"  # the main window's last size and place, from saveGeometry
SCORE_PAGE_MODE = "score/pageMode"  # show the score one page at a time
SCORE_PAPER = "score/paper"  # the paper of the pages: A3..A5, Letter, Legal, Tabloid, custom, fit
SCORE_PAPER_LANDSCAPE = "score/paperLandscape"  # lay the sheet out sideways
SCORE_PAPER_WIDTH = "score/paperWidth"  # a custom sheet's width, in millimetres
SCORE_PAPER_HEIGHT = "score/paperHeight"  # a custom sheet's height, in millimetres
SCORE_FOLLOW = "score/follow"  # one system on show, the bars moving past a fixed cursor
LATEX_PATH = "latex/program"  # the LaTeX program for annotation blocks, when not found by itself
PAGE_NUMBERS = "score/pageNumbers"  # off, top-right, top-center, bottom-center or bottom-right
PAGE_NUMBER_START = "score/pageNumberStart"  # the number of the first page
PAGE_NUMBER_ON_FIRST = "score/pageNumberOnFirst"  # number the first page too
PAGE_HEADER = "score/pageHeader"  # the running header, from the second page on
PAGE_FOOTER = "score/pageFooter"  # the footer of every page
SCORE_TWO_PAGES = "score/twoPages"  # page mode: two sheets side by side, as a book's spread
SCORE_MARGIN = "score/marginMm"  # the blank rim of a printed page, in millimetres
SCORE_PAGE_SCALE = "score/pageScalePercent"  # physical staff size relative to automatic
# Repeat a staff's full name on later lines where the file gives no short name (old key name).
SCORE_REPEAT_INSTRUMENT_NAMES = "score/abbreviateInstruments"
SCORE_LINE_SPACE = "score/lineSpace"  # free room between lines of music, in staff spaces
SCORE_STAFF_SPACE = "score/staffSpace"  # free room between the staves of a line, in staff spaces
SCORE_TITLE_GAP = "score/titleGap"  # free room between title and subtitle, in staff spaces
SCORE_SUBTITLE_GAP = "score/subtitleGap"  # free room above the composer, in staff spaces
SCORE_THEME = "score/theme"  # match | light | dark | sepia | midnight | black | contrast
PRACTICE_PANEL = "practice/panelShown"  # the practice panel at the left, open or folded
PRACTICE_PANEL_WIDTH = "practice/panelWidth"  # its width when shown, in pixels
PRACTICE_PIANO = "practice/pianoShown"  # the piano under the score, up or folded down
PRACTICE_SETUP = "practice/setupShown"  # the ribbon's choices that are made once, open or folded
TEXT_PANEL = "write/textPanel"  # whether the text of the score is shown beside it
TEXT_PANEL_WIDTH = "write/textPanelWidth"  # its width when shown, in pixels
RIBBON_COLLAPSED = "write/ribbonCollapsed"  # the ribbon folded away to its tabs
CONSTANT_SPEED = "score/constantSpeed"  # lay the score out at one cursor speed
COUNT_IN_BARS = "playback/countInBars"
PULSE_PER_MINUTE = "metronome/perMinute"  # the stand-alone metronome
PULSE_BEATS = "metronome/beatsPerBar"
PULSE_VIEW = "metronome/view"  # how the page shows the beat: a key of beat_views.VIEWS
METRONOME_GHOST = "metronome/behindScore"  # the metronome shows, pale, behind the notes
METRONOME_GHOST_SIZE = "metronome/behindScoreSize"  # in hundredths of what fits in the view
SHOW_PENDULUM = "playback/showPendulum"  # swing a small pendulum while the score plays
SOUND_MUTED = "sound/muted"  # the whole program is silent
MIC_MUTED = "sound/microphoneMuted"  # the microphone stays closed, whatever asks for it
MICROPHONE = "sound/microphone"  # its name; "" means the system's own
PICTURE_DELAY_MS = "sound/pictureDelayMs"  # cursor and pendulums behind the clock; -1: automatic
PRACTICE_MODE = "practice/mode"  # wait | tempo
PRACTICE_INPUT = "practice/input"  # keyboard | microphone | midi:<port name>
VERDICT_COLOURS = "practice/verdictColours"  # theme | distinct: never red against green
PRACTICE_HEAR_PART = "practice/hearPart"
PRACTICE_ECHO = "practice/soundMyNotes"
PRACTICE_OCTAVE_FREE = "practice/anyOctave"
PRACTICE_SHADOW = "practice/showShadow"  # draw the notes you played, faintly, on the staff
PRACTICE_PULSE = "practice/pulseCurrentNote"  # the note at the cursor swells and shrinks
PRACTICE_EFFECTS = "practice/effects"  # head, shake, halo, glow, sparks, stars, hearts, fireworks
PRACTICE_CURSOR_STYLE = "practice/cursorStyle"  # bar, dot, bounce, emoji
PRACTICE_CURSOR_EMOJI = "practice/cursorEmoji"  # the emoji character when style is emoji
PRACTICE_CURSOR_SIZE = "practice/cursorSizePercent"  # the dot's or emoji's size, 40 to 300
NOTES_COLOUR_ACCIDENTALS = "notes/colourAccidentals"  # sharps and flats in colours of their own
NOTES_COLOUR_NAMES = "notes/colourNames"  # every note coloured by its name
NOTES_COLOUR = "notes/colour/"  # + a key of core.note_colours.KEYS: "#rrggbb"
PRACTICE_EFFECT_PALETTE = "practice/effectPalette"  # rainbow | warm | cool | pastel | gold | custom
PRACTICE_EFFECT_COLOUR = "practice/effectColour/"  # + "1" to "3": "#rrggbb" of the custom palette
PRACTICE_RECORD = "practice/record"  # keep a recording of each run
PRACTICE_BARS = "practice/durationBars"  # a bar as long as each note lasts
PRACTICE_DELAY_MS = "practice/inputDelayMs"
RHYTHM_LEVEL = "exercises/rhythmLevel"  # the rhythm game's level, 1 to 3
RHYTHM_BARS = "exercises/rhythmBars"  # its bars, 1 to 8
RHYTHM_TEMPO = "exercises/rhythmTempo"  # its beats a minute; 0 means the level's own
DICTATION_LEVEL = "exercises/dictationLevel"  # the dictation's level, 1 to 3
DICTATION_BARS = "exercises/dictationBars"  # its bars, 1 to 8
DICTATION_CLEF = "exercises/dictationClef"  # its clef, as LilyPond names it
SIGHT_LEVEL = "exercises/sightLevel"  # sight-reading's level, 1 to 3
SIGHT_BARS = "exercises/sightBars"  # its bars, 1 to 8
SIGHT_CLEF = "exercises/sightClef"  # its clef, as LilyPond names it
SIGHT_TEMPO = "exercises/sightTempo"  # its beats a minute; 0 means the level's own
EXERCISE_ZOOM = "exercises/zoom"  # the games' staves, in pixels per staff space
LOOP_ON = "loop/on"  # repeat the chosen bars
LOOP_FROM = "loop/fromBar"
LOOP_TO = "loop/toBar"
LOOP_TOLD = "loop/told"  # it has been said, once, how bars are chosen on the score
LOOP_SLOWER = "loop/startSlower"  # begin slowly and play each pass faster
LOOP_START_PERCENT = "loop/startPercent"
LOOP_STEP_PERCENT = "loop/stepPercent"
TUNER_REFERENCE = "tuner/referenceHz"  # the frequency of A4
UPDATE_CHECK = "updates/check"
UPDATE_NOTIFIED = "updates/notifiedVersion"
TUNER_TONE = "tuner/toneMidi"  # the note the tuner sounds, as a MIDI number
TUNER_INSTRUMENT = "tuner/instrument"  # whose strings the tuner offers
TUNER_FIXED = "tuner/fixedNote"  # compare with the chosen note, not the nearest
TUTORIAL_STATE = "tutorial/state"  # "" | active | paused | declined | finished
TUTORIAL_CHAPTER = "tutorial/chapter"
TUTORIAL_CLUES = "tutorial/clues"  # the chapters solved
LIBRARY_PATH = "library/path"  # where the piece library lives; "" means not yet chosen
LIBRARY_AUDIO = "library/audioVersion"  # the renderer that made the library's audio
LIBRARY_OFFERED = "library/offeredPieces"  # the bundled pieces already offered to this library
LIBRARY_SEED = "library/seed"  # the installer chose a new library: fill it at the first start
SOUNDFONT_PATH = "sound/soundfont"  # the SF2 file the user added; "" means none
SOUNDFONT_PLAYBACK = "sound/playbackPreset"  # "bank:program" of the preset; "" means built-in
SOUNDFONT_TUNER = "sound/tunerPreset"  # the same, for the tuner's tone; "" means a pure tone
SOUNDFONT_COPY = "sound/copyIntoProgramFolder"  # keep a copy of an added file
SOUNDFONT_KNOWN = "sound/knownFiles"  # paths of the files the user added and kept in place
LILYPOND_PATH = "lilypond/path"  # LilyPond's file or folder; "" means look in the usual places
EXPORT_COPY = "export/scoreCopy"  # keep a copy of the score inside every exported file
EXPORT_WARN = "export/warnLosses"  # say what a format cannot hold before exporting to it

DEFAULTS: dict[str, Any] = {
    CALM_MOTION: False,
    TELL_NOTE: True,
    UI_SCALE: 100,
    THEME: "system",
    UI_LANGUAGE: "system",
    LAST_FOLDER: "",
    NOTE_NAMES: "letters",
    PRACTICE_EFFECT_PALETTE: "rainbow",
    OPEN_LAST_PIECE: False,
    NOTES_COLOUR_ACCIDENTALS: False,
    NOTES_COLOUR_NAMES: False,
    LAST_PIECE: "",
    EDITOR_FONT_SIZE: 11,
    EDITOR_WRAP: False,
    SCORE_ZOOM: 10.0,
    WINDOW_PLACE: "",
    SCORE_PAGE_MODE: True,
    SCORE_PAPER: "A4",
    SCORE_PAPER_LANDSCAPE: False,
    SCORE_PAPER_WIDTH: 210.0,
    SCORE_PAPER_HEIGHT: 297.0,
    SCORE_FOLLOW: False,
    LATEX_PATH: "",
    PAGE_NUMBERS: "bottom-center",
    PAGE_NUMBER_START: 1,
    PAGE_NUMBER_ON_FIRST: False,
    PAGE_HEADER: "",
    PAGE_FOOTER: "",
    SCORE_TWO_PAGES: False,
    SCORE_MARGIN: 20.0,
    SCORE_PAGE_SCALE: 100,
    SCORE_REPEAT_INSTRUMENT_NAMES: False,
    SCORE_LINE_SPACE: 6.0,
    SCORE_STAFF_SPACE: 7.0,
    SCORE_TITLE_GAP: 1.2,
    SCORE_SUBTITLE_GAP: 0.6,
    SCORE_THEME: "light",
    PRACTICE_PANEL: True,
    PRACTICE_PANEL_WIDTH: 290,
    PRACTICE_PIANO: True,
    PRACTICE_SETUP: False,
    TEXT_PANEL: True,
    TEXT_PANEL_WIDTH: 380,
    RIBBON_COLLAPSED: False,
    CONSTANT_SPEED: False,
    COUNT_IN_BARS: 0,
    PULSE_PER_MINUTE: 90,
    PULSE_BEATS: 4,
    PULSE_VIEW: "pendulum",
    METRONOME_GHOST: False,
    METRONOME_GHOST_SIZE: 60,
    SHOW_PENDULUM: True,
    SOUND_MUTED: False,
    MIC_MUTED: False,
    MICROPHONE: "",
    PICTURE_DELAY_MS: -1,
    PRACTICE_MODE: "wait",
    PRACTICE_INPUT: "keyboard",
    VERDICT_COLOURS: "theme",
    PRACTICE_HEAR_PART: False,
    PRACTICE_ECHO: True,
    PRACTICE_OCTAVE_FREE: False,
    PRACTICE_SHADOW: True,
    PRACTICE_PULSE: True,
    PRACTICE_EFFECTS: ["head"],
    PRACTICE_CURSOR_STYLE: "bar",
    PRACTICE_CURSOR_EMOJI: "🎵",
    PRACTICE_CURSOR_SIZE: 100,
    PRACTICE_BARS: False,
    PRACTICE_RECORD: False,
    PRACTICE_DELAY_MS: 0,
    RHYTHM_LEVEL: 1,
    RHYTHM_BARS: 4,
    RHYTHM_TEMPO: 0,
    DICTATION_LEVEL: 1,
    DICTATION_BARS: 4,
    DICTATION_CLEF: "treble",
    SIGHT_LEVEL: 1,
    SIGHT_BARS: 4,
    SIGHT_CLEF: "treble",
    SIGHT_TEMPO: 0,
    EXERCISE_ZOOM: 10.0,
    LOOP_ON: False,
    LOOP_FROM: 1,
    LOOP_TO: 4,
    LOOP_TOLD: False,
    LOOP_SLOWER: False,
    LOOP_START_PERCENT: 60,
    LOOP_STEP_PERCENT: 10,
    TUNER_REFERENCE: 440.0,
    UPDATE_CHECK: True,
    UPDATE_NOTIFIED: "",
    TUNER_TONE: 69,
    TUNER_INSTRUMENT: "chromatic",
    TUNER_FIXED: False,
    TUTORIAL_STATE: "",
    TUTORIAL_CHAPTER: "",
    TUTORIAL_CLUES: [],
    LIBRARY_PATH: "",
    LIBRARY_AUDIO: 0,
    LIBRARY_OFFERED: [],
    LIBRARY_SEED: False,
    SOUNDFONT_PATH: "",
    SOUNDFONT_PLAYBACK: "",
    SOUNDFONT_TUNER: "",
    SOUNDFONT_COPY: False,
    SOUNDFONT_KNOWN: [],
    LILYPOND_PATH: "",
    EXPORT_COPY: True,
    EXPORT_WARN: True,
}

SETTINGS_FILE_VARIABLE = "EUTERPES_SETTINGS_FILE"
"""When set, preferences go to this INI file. Tests and the screenshot tool use it."""

_TRUE = (True, "true", "True", "1", 1)

_staged: dict[str, Any] | None = None
"""Changes held back while Options is open, until Apply or OK; None when nothing is held."""
_on_staged: Callable[[], None] | None = None
"""Told each time a change is held back: Options greys its Apply button in or out by it."""


def store() -> QSettings:
    """The place preferences are kept: the system's own, or the file named in the environment."""
    override = os.environ.get(SETTINGS_FILE_VARIABLE)
    if override:
        return QSettings(override, QSettings.Format.IniFormat)
    return QSettings(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, ORG_NAME, APP_NAME)


def _value(key: str, fallback: Any) -> Any:
    """A preference as stored, or as changed and held back while Options is open."""
    if _staged is not None and key in _staged:
        return _staged[key]
    return store().value(key, fallback)


def get(key: str) -> Any:
    """The value of a preference, as the type of its default.

    The default itself when what is stored is none: settings files are also written by hand,
    where a comma without quotes makes a list of a folder's name.
    """
    fallback = DEFAULTS.get(key)
    value = _value(key, fallback)
    if isinstance(fallback, bool):
        return value in _TRUE
    if isinstance(fallback, int | float):
        try:
            number = type(fallback)(value)
        except (TypeError, ValueError):
            return fallback
        return number if math.isfinite(number) else fallback
    if isinstance(fallback, str) and not isinstance(value, str):
        return fallback
    return value


def put(key: str, value: Any) -> None:
    """Store a preference at once, or hold it back while changes are staged (Options open)."""
    if _staged is not None:
        _staged[key] = value
        if _on_staged is not None:
            _on_staged()
        return
    settings = store()
    settings.setValue(key, value)
    settings.sync()


def put_now(key: str, value: Any) -> None:
    """Store a preference at once, even while changes are staged.

    For what a button does to files there and then (a soundfont added or deleted, the library
    moved): the files have changed, so Cancel must not put the old setting back.
    """
    if _staged is not None:
        _staged.pop(key, None)
    settings = store()
    settings.setValue(key, value)
    settings.sync()


def stage(on_change: Callable[[], None] | None = None) -> None:
    """Hold every change back from now on, until :func:`commit_staged` or :func:`discard_staged`.

    Options does this while it is open, so that what is chosen there takes effect on Apply or
    OK, and Cancel leaves everything as it was. Reading a preference meanwhile gives the value
    chosen, so the window and what it opens agree with themselves. ``on_change`` is told each
    time a change is held back.
    """
    global _staged, _on_staged
    if _staged is None:
        _staged = {}
    _on_staged = on_change


def staged() -> bool:
    """Whether a change is held back, waiting for Apply."""
    return bool(_staged)


def commit_staged() -> None:
    """Store every change held back; go on holding the next ones back."""
    global _staged
    held, _staged = _staged or {}, None
    try:
        for key, value in held.items():
            put(key, value)
    finally:
        _staged = {}


def discard_staged() -> None:
    """Forget every change held back, and store changes at once again."""
    global _staged, _on_staged
    _staged, _on_staged = None, None


def theme_colours() -> dict[str, str]:
    """The colours chosen over the theme, by name (THEME_COLOURS); unset ones left out."""
    chosen = {name: str(_value(THEME_COLOUR + name, "") or "") for name in THEME_COLOURS}
    return {name: value for name, value in chosen.items() if value}


NOTE_COLOUR_DEFAULTS = {
    "sharp": "#d93636",
    "flat": "#2f6fe0",
    "name:C": "#d93636",
    "name:D": "#e8832a",
    "name:E": "#d4b012",
    "name:F": "#3aa655",
    "name:G": "#2f6fe0",
    "name:A": "#7b4fd1",
    "name:B": "#c64a9a",
}
"""The colour of each key of ``core.note_colours`` until the person chooses another."""


def note_colour(key: str) -> str:
    """The ``#rrggbb`` colour for a note colour key: the chosen one, or the default."""
    chosen = str(_value(NOTES_COLOUR + key, "") or "")
    return chosen or NOTE_COLOUR_DEFAULTS.get(key, "")


EFFECT_COLOUR_DEFAULTS = {"1": "#ff5a5f", "2": "#ffc233", "3": "#4cc3ff"}
"""The three colours of the custom palette of the practice effects, until chosen."""


def effect_colour(key: str) -> str:
    """The ``#rrggbb`` of one colour of the custom palette: the chosen one, or the default."""
    chosen = str(_value(PRACTICE_EFFECT_COLOUR + key, "") or "")
    return chosen or EFFECT_COLOUR_DEFAULTS.get(key, "")


def has(key: str) -> bool:
    """Whether a preference was ever stored, rather than left at its default."""
    return (_staged is not None and key in _staged) or store().contains(key)


def get_list(key: str) -> list[str]:
    """A preference that is a list of strings. Missing means empty."""
    value = _value(key, [])
    if isinstance(value, str):
        return [value] if value else []
    return [str(item) for item in (value or [])]
