"""Options: every preference of the program, each on the page of its subject.

**General**: the language, the note names, the library, starting and updating, exporting.
**Appearance**: the themes and colours of the program and the score, and the text editor.
**Score view**: the paper and its spacing, how the score shows, the reading aids.
**Practice** and **Sound** follow. :data:`PAGES` lists what is on each, one record an option
(:mod:`euterpes.ui.option_rows`); the dialog builds the pages from it and does what follows
from a change. What a page of the program keeps for itself as it is used (the window's place,
the zoom, the bars of a loop, the Metronome's and the Tuner's own choices) stays there:
:data:`KEPT_ELSEWHERE` names each such setting and why.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractButton,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from euterpes import APP_NAME, i18n, settings
from euterpes.adapters.lilypond import LilyPondAdapter
from euterpes.core import naming
from euterpes.core.looping import MAX_PERCENT, MIN_PERCENT
from euterpes.i18n import N_, _
from euterpes.ui import names, papers
from euterpes.ui.colour_choices import ColourChoice, NoteSwatch
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.lilypond_options import LilyPondOptions
from euterpes.ui.loop_box import MAX_STEP
from euterpes.ui.option_rows import (
    Caption,
    Choice,
    Column,
    Custom,
    Group,
    Measure,
    Option,
    Row,
    Switch,
    Whole,
)
from euterpes.ui.sound_options import SoundOptions
from euterpes.ui.theme import SCORE_THEMES, THEMES

KEPT_ELSEWHERE: dict[str, str] = {
    settings.LIBRARY_SEED: "a note from the installer to fill a new library at the first start",
    settings.LAST_FOLDER: "where the file dialogs last were",
    settings.LAST_PIECE: "the piece open when the program closed, for the option that reopens it",
    settings.RECENT_FILES: "the File menu's list",
    settings.WINDOW_PLACE: "the window's last size and place",
    settings.SCORE_ZOOM: "the zoom, set on the View tab and with Ctrl and the wheel",
    settings.TEXT_PANEL: "the text beside the score, shown and hidden with its tab",
    settings.PRACTICE_PANEL: "the practice panel at the left, folded and opened with its tab",
    settings.PRACTICE_PANEL_WIDTH: "the width it was dragged to",
    settings.PRACTICE_PIANO: "the piano under the score, folded down and raised with its tab",
    settings.TEXT_PANEL_WIDTH: "the width it was dragged to",
    settings.RIBBON_COLLAPSED: "the ribbon folded with its arrow",
    settings.LOOP_ON: "the loop of the piece open, on the practice panel",
    settings.LOOP_FROM: "the loop's first bar, of the piece open",
    settings.LOOP_TO: "the loop's last bar, of the piece open",
    settings.PULSE_PER_MINUTE: "the Metronome page's tempo",
    settings.PULSE_BEATS: "the Metronome page's beats in a bar",
    settings.PULSE_VIEW: "how the Metronome page shows the beat",
    settings.TUNER_TONE: "the note the Tuner page sounds",
    settings.TUNER_INSTRUMENT: "the strings the Tuner page offers",
    settings.TUNER_FIXED: "the Tuner page's comparison with the chosen note",
    settings.UPDATE_NOTIFIED: "the version already announced",
    settings.TUTORIAL_STATE: "the adventure's progress, from the Help menu",
    settings.TUTORIAL_CHAPTER: "the adventure's chapter",
    settings.TUTORIAL_CLUES: "the adventure's solved chapters",
    settings.LIBRARY_AUDIO: "which renderer made the library's audio",
}
"""Settings not shown in Options, each kept by the part of the program that uses it."""

VIEW_MODES = [
    ("scroll", N_("One long scroll")),
    ("pages", N_("Pages, one at a time")),
    ("follow", N_("One line, the music moving past the cursor")),
]
PRACTICE_SWITCHES = [
    (settings.PRACTICE_HEAR_PART, N_("Hear my part played too")),
    (settings.PRACTICE_ECHO, N_("Sound the notes I play")),
    (settings.PRACTICE_OCTAVE_FREE, N_("Accept a right note in any octave")),
    (settings.PRACTICE_SHADOW, N_("Show the notes I played, as shadows")),
    (settings.PRACTICE_PULSE, N_("Make the note at the cursor throb")),
    (settings.PRACTICE_BARS, N_("Show how long each note was held")),
    (settings.PRACTICE_RECORD, N_("Record each practice run, to watch it again")),
]
AUTOMATIC_DELAY = -1
"""The picture delay's value meaning "as long as the sound card reports"."""
MAX_PICTURE_DELAY_MS = 500
NAV_WIDTH = 160
NAV_ROW_HEIGHT = 34

EFFECT_LABELS = {
    "head": N_("Throb the head of each note you hit"),
    "shake": N_("Grow and shake the whole note you hit"),
    "halo": N_("Expanding halo ring"),
    "glow": N_("Glowing aura"),
    "sparks": N_("Flying sparks"),
    "stars": N_("Twinkling stars"),
    "hearts": N_("Floating hearts"),
    "fireworks": N_("Fireworks: up, over and falling"),
}
EFFECT_PALETTE_NAMES = (
    ("rainbow", N_("Rainbow: every colour, turning from note to note")),
    ("warm", N_("Warm: reds, oranges and yellows")),
    ("cool", N_("Cool: blues, teals and violets")),
    ("pastel", N_("Pastel: soft colours")),
    ("gold", N_("Gold")),
    ("custom", N_("My own three colours")),
)
"""The palettes the particles of the practice effects can take, and what each is called."""
CURSOR_STYLES = [
    ("bar", N_("Vertical bar")),
    ("dot", N_("Dot above the staff")),
    ("bounce", N_("Bouncing dot")),
    ("emoji", N_("Emoji")),
    ("bounce_emoji", N_("Bouncing emoji")),
]
CURSOR_EMOJI = ("🎵", "🎶", "⭐", "💜", "🔥", "✨", "🎹", "🎤")
"""The emoji offered for the cursor; any other can be typed."""

COLOUR_CHOICES = (
    ("accent", N_("Accent colour"), N_("Buttons, tabs, check boxes and the other accents")),
    ("text", N_("Text colour"), N_("The text of the whole program")),
    ("link", N_("Link colour"), N_("Links, such as those on the tutorial's cards")),
    ("highlight", N_("Selection colour"), N_("Selected text, and selected notes on the score")),
)
"""The colours a person may choose over the theme: setting name, label, what it colours."""

NOTE_COLOUR_LABELS = (
    ("sharp", N_("Sharps")),
    ("flat", N_("Flats")),
    *((f"name:{name}", name) for name in "CDEFGAB"),
)
"""The colour keys of the reading aids and what each is called."""


def _fixed(*choices: tuple[str, str]) -> Callable[[], list[tuple[str, str]]]:
    """Choices in the order written, their words marked for translation."""
    return lambda: [(value, _(words)) for value, words in choices]


def _sorted(named: Mapping[str, str]) -> Callable[[], list[tuple[str, str]]]:
    """Choices in the order of their translated words."""
    return lambda: sorted(
        ((value, _(words)) for value, words in named.items()), key=lambda item: item[1].casefold()
    )


def _languages() -> list[tuple[str, str]]:
    own = sorted(i18n.LANGUAGES.items(), key=lambda item: item[1].casefold())
    return [(i18n.SYSTEM, _("The same as the system")), *own]


def _papers() -> list[tuple[str, str]]:
    sheets = [(paper.key, _(paper.name)) for paper in (*papers.PAPERS, papers.FIT)]
    return [*sheets, ("custom", _("Custom…"))]


def _inputs() -> list[tuple[str, str]]:
    """What practice can be played with; a MIDI keyboard chosen earlier is listed too."""
    found = [
        ("keyboard", _("On-screen and computer keys")),
        ("microphone", _("Microphone (one voice)")),
    ]
    stored = settings.get(settings.PRACTICE_INPUT)
    if stored not in dict(found):
        found.append((stored, stored.removeprefix("midi:")))
    return found


class _PaperSide(Whole):
    """A side of the custom sheet, in whole millimetres; kept while the paper is custom."""

    def keep(self, dialog: Any, value: Any) -> None:
        dialog.keep_custom_paper()


class _Effect(Option):
    """One practice effect: a box that puts it into the list of those switched on, or out.

    Its ``name`` is the effect's.
    """

    def make(self, dialog: Any) -> QCheckBox:
        box = QCheckBox(_(self.label))
        box.setChecked(self.name in settings.get(self.key))
        box.toggled.connect(lambda on: dialog.toggle_effect(self.name, on))
        return box

    def place(self, dialog: Any, column: Column) -> None:
        box = self.make(dialog)
        dialog._effect_boxes[self.name] = box
        column.add(box)


class _Emoji(Option):
    """The emoji of the cursor: one of those offered, or any typed."""

    def make(self, dialog: Any) -> QComboBox:
        box = QComboBox()
        box.setEditable(True)
        for emoji in CURSOR_EMOJI:
            box.addItem(emoji, emoji)
        box.setCurrentText(settings.get(self.key))
        box.currentTextChanged.connect(lambda text: self.keep(dialog, text))
        return box


def _effects(*names_of: str) -> tuple[Row, ...]:
    return tuple(
        _Effect(name=name, key=settings.PRACTICE_EFFECTS, label=EFFECT_LABELS[name])
        for name in names_of
    )


def _spaced(dialog: Any, _value: Any) -> None:
    dialog.spacing_changed.emit()


def _cursor_changed(dialog: Any, _value: Any) -> None:
    dialog.cursor_changed.emit()


def _recoloured(dialog: Any, _value: Any) -> None:
    dialog.note_colours_changed.emit()


_GENERAL: tuple[Row, ...] = (
    Group(
        N_("Language and names"),
        (
            Choice(
                name="language",
                key=settings.UI_LANGUAGE,
                label=N_("Language"),
                tip=N_("Used from the next start."),
                choices=_languages,
            ),
            Choice(
                name="note_names",
                key=settings.NOTE_NAMES,
                label=N_("Note names"),
                tip=N_(
                    "How notes and keys are named on screen. The score's text keeps LilyPond's "
                    "names."
                ),
                choices=_fixed(
                    (naming.LETTERS, N_("Letters: C D E F G A B")),
                    (naming.SOLFEGE, N_("Solfège: Do Re Mi Fa Sol La Si")),
                ),
                then=lambda dialog, _value: dialog.show_note_names(),
            ),
            Custom(lambda dialog, column: dialog.library_row(column)),
        ),
    ),
    Group(
        N_("Starting up and updating"),
        (
            Switch(
                name="open_last",
                key=settings.OPEN_LAST_PIECE,
                label=N_("Start on the piece that was open last time"),
                tip=N_(
                    "Otherwise the program opens on the Epitaph of Seikilos, its opening score."
                ),
            ),
            Switch(
                name="updates", key=settings.UPDATE_CHECK, label=N_("Check for updates at startup")
            ),
        ),
    ),
    Group(
        N_("Exporting"),
        (
            Switch(
                name="export_copy",
                key=settings.EXPORT_COPY,
                label=N_("Keep a copy of the score inside exported files"),
                tip=N_(
                    "A PDF, picture, MIDI, MusicXML or audio file then opens here again with "
                    "nothing lost, as long as no other program has changed it."
                ),
            ),
            Switch(
                name="export_warn",
                key=settings.EXPORT_WARN,
                label=N_("Say what a format cannot hold before exporting to it"),
            ),
        ),
    ),
    Caption(
        lambda: (
            _("{name} keeps your scores and settings on this computer.").format(name=APP_NAME)
            + " "
            + _("The microphone opens only while the tuner or practice listens; nothing is kept.")
        )
    ),
)

_APPEARANCE: tuple[Row, ...] = (
    Group(
        N_("The program"),
        (
            Choice(
                name="theme",
                key=settings.THEME,
                label=N_("Theme"),
                choices=_sorted(THEMES),
                then=lambda dialog, value: dialog.theme_changed.emit(value),
            ),
            Custom(lambda dialog, column: dialog.colour_rows(column)),
        ),
    ),
    Group(
        N_("The score"),
        (
            Choice(
                name="score_theme",
                key=settings.SCORE_THEME,
                label=N_("Theme of the score"),
                choices=_sorted(SCORE_THEMES),
                then=lambda dialog, value: dialog.score_theme_changed.emit(value),
            ),
        ),
    ),
    Group(
        N_("The text editor"),
        (
            Whole(
                name="font_size",
                key=settings.EDITOR_FONT_SIZE,
                label=N_("Text size of the editor"),
                low=8,
                high=28,
                suffix=" pt",
                then=lambda dialog, size: dialog.font_size_changed.emit(size),
            ),
            Switch(
                name="wrap",
                key=settings.EDITOR_WRAP,
                label=N_("Break long lines in the editor at the window's edge"),
                then=lambda dialog, on: dialog.wrap_editor(on),
            ),
        ),
    ),
)

_VIEW: tuple[Row, ...] = (
    Group(
        N_("Paper"),
        (
            Choice(
                name="paper",
                key=settings.SCORE_PAPER,
                label=N_("Paper"),
                tip=N_("The paper the partiture's pages and a PDF export are laid out on."),
                choices=_papers,
                then=lambda dialog, _value: dialog.show_custom_paper(),
            ),
            Switch(
                name="landscape",
                key=settings.SCORE_PAPER_LANDSCAPE,
                label=N_("Lay the page out sideways"),
                in_form=True,
            ),
            _PaperSide(
                name="paper_width",
                key=settings.SCORE_PAPER_WIDTH,
                label=N_("Custom width"),
                low=20,
                high=2000,
                suffix=" mm",
            ),
            _PaperSide(
                name="paper_height",
                key=settings.SCORE_PAPER_HEIGHT,
                label=N_("Custom height"),
                low=20,
                high=2000,
                suffix=" mm",
            ),
            Measure(
                name="margin",
                key=settings.SCORE_MARGIN,
                label=N_("Page margins"),
                tip=N_("The blank rim around the music on each page, and in a PDF."),
                low=5.0,
                high=50.0,
                suffix=" mm",
                then=_spaced,
            ),
        ),
        form="paper_form",
        then=lambda dialog: dialog.show_custom_paper(),
    ),
    Group(
        N_("Spacing"),
        (
            Measure(
                name="line_space",
                key=settings.SCORE_LINE_SPACE,
                label=N_("Space between lines of music"),
                tip=N_(
                    "The free room between two lines of music, in staff spaces (the gap between "
                    "two lines of a staff)."
                ),
                low=2.0,
                high=24.0,
                step=0.5,
                then=_spaced,
            ),
            Measure(
                name="staff_space",
                key=settings.SCORE_STAFF_SPACE,
                label=N_("Space between staves"),
                tip=N_("The free room between the staves of one line of music, in staff spaces."),
                low=3.0,
                high=24.0,
                step=0.5,
                then=_spaced,
            ),
            Measure(
                name="title_gap",
                key=settings.SCORE_TITLE_GAP,
                label=N_("Space between title and subtitle"),
                tip=N_("The free room between the title and the subtitle, in staff spaces."),
                low=0.0,
                high=12.0,
                step=0.2,
                then=_spaced,
            ),
            Measure(
                name="subtitle_gap",
                key=settings.SCORE_SUBTITLE_GAP,
                label=N_("Space above the composer"),
                tip=N_(
                    "The free room between the subtitle (or the title) and the composer, in "
                    "staff spaces."
                ),
                low=0.0,
                high=12.0,
                step=0.2,
                then=_spaced,
            ),
        ),
    ),
    Group(
        N_("Show the score"),
        (
            Custom(lambda dialog, column: dialog.view_mode_buttons(column)),
            Switch(
                name="constant",
                key=settings.CONSTANT_SPEED,
                label=N_("Space the notes by time, so the cursor moves at one speed"),
            ),
        ),
    ),
    Group(
        N_("Colour the notes to read them"),
        (
            Switch(
                name="colour_accidentals",
                key=settings.NOTES_COLOUR_ACCIDENTALS,
                label=N_("Colour sharps and flats"),
                then=_recoloured,
            ),
            Switch(
                name="colour_names",
                key=settings.NOTES_COLOUR_NAMES,
                label=N_("Colour every note by its name (all the Cs alike…)"),
                then=_recoloured,
            ),
            Custom(lambda dialog, column: dialog.note_colour_swatches(column)),
            Caption(
                lambda: _(
                    "An altered note takes its accidental's colour; the others take their name's."
                )
            ),
        ),
    ),
)

_PRACTICE: tuple[Row, ...] = (
    Group(
        N_("A practice run"),
        (
            Choice(
                name="practice_mode",
                key=settings.PRACTICE_MODE,
                label=N_("Practice mode"),
                choices=_fixed(("wait", N_("Wait for me")), ("tempo", N_("Keep tempo"))),
            ),
            Choice(
                name="practice_input",
                key=settings.PRACTICE_INPUT,
                label=N_("Play with"),
                choices=_inputs,
            ),
            Custom(lambda dialog, column: dialog.practice_switch_boxes(column)),
        ),
    ),
    Group(
        N_("A slow loop"),
        (
            Switch(
                name="loop_slower",
                key=settings.LOOP_SLOWER,
                label=N_("A loop starts slower, then speeds up"),
            ),
            Whole(
                name="loop_start",
                key=settings.LOOP_START_PERCENT,
                label=N_("A slow loop begins at"),
                low=MIN_PERCENT,
                high=MAX_PERCENT,
                suffix=" %",
            ),
            Whole(
                name="loop_step",
                key=settings.LOOP_STEP_PERCENT,
                label=N_("Faster by, each pass"),
                low=0,
                high=MAX_STEP,
                suffix=" %",
            ),
        ),
    ),
    Group(
        N_("Timing"),
        (
            Whole(
                name="delay",
                key=settings.PRACTICE_DELAY_MS,
                label=N_("Input delay when practicing"),
                tip=N_("Raise it when notes played on time count as late."),
                low=0,
                high=400,
                suffix=" ms",
            ),
            Switch(
                name="pendulum",
                key=settings.SHOW_PENDULUM,
                label=N_("Swing a pendulum while the music clicks"),
            ),
        ),
    ),
    Group(N_("The note you hit"), _effects("head", "shake")),
    Group(
        N_("Bursts from each note you hit"),
        (
            Caption(lambda: _("As in a rhythm game, each hit throws these out around its note.")),
            *_effects("halo", "glow", "sparks", "stars", "hearts"),
        ),
    ),
    Group(N_("Fireworks"), _effects("fireworks")),
    Group(
        N_("Effect colours"),
        (
            Caption(
                lambda: _(
                    "The halo and the glow always take the colour of how the note went (green in "
                    "time, amber early or late). The sparks, stars, hearts and fireworks use "
                    "this palette."
                )
            ),
            Choice(
                name="effect_palette",
                key=settings.PRACTICE_EFFECT_PALETTE,
                label=N_("Palette"),
                choices=_sorted(dict(EFFECT_PALETTE_NAMES)),
                then=lambda dialog, _value: dialog.use_effect_palette(),
            ),
            Custom(lambda dialog, column: dialog.own_effect_colours(column)),
        ),
    ),
    Group(
        N_("The cursor"),
        (
            Choice(
                name="cursor_style",
                key=settings.PRACTICE_CURSOR_STYLE,
                label=N_("Cursor style"),
                choices=_sorted(dict(CURSOR_STYLES)),
                then=lambda dialog, _value: dialog.use_cursor_style(),
            ),
            _Emoji(
                name="cursor_emoji",
                key=settings.PRACTICE_CURSOR_EMOJI,
                label=N_("Cursor emoji"),
                then=_cursor_changed,
            ),
            Whole(
                name="cursor_size",
                key=settings.PRACTICE_CURSOR_SIZE,
                label=N_("Cursor size"),
                tip=N_("How big the dot or the emoji is; 100 % is the usual size."),
                low=40,
                high=300,
                suffix=" %",
                then=_cursor_changed,
            ),
        ),
        form="_cursor_form",
        then=lambda dialog: dialog.show_cursor_rows(),
    ),
)

_SOUND: tuple[Row, ...] = (
    Switch(name="muted", key=settings.SOUND_MUTED, label=N_("Silence the whole program")),
    Switch(
        name="mic_muted",
        key=settings.MIC_MUTED,
        label=N_("Keep the microphone closed, whatever asks for it"),
    ),
    Whole(
        name="count_in",
        key=settings.COUNT_IN_BARS,
        label=N_("Count-in before playing, in bars"),
        tip=N_("Bars of clicks before the music starts; 0 starts it at once."),
        low=0,
        high=4,
    ),
    Measure(
        name="reference",
        key=settings.TUNER_REFERENCE,
        label=N_("Pitch of A4 for the tuner"),
        low=400.0,
        high=480.0,
        suffix=" Hz",
    ),
    # How long the cursor, the pendulums and the beat views wait for the sound to be heard.
    # Its lowest value is Automatic: as long as the sound card reports. It applies at once, so
    # it can be set by ear while the music or the metronome plays.
    Whole(
        name="picture_delay",
        key=settings.PICTURE_DELAY_MS,
        label=N_("Delay the cursor to match the sound"),
        tip=N_("How long the cursor and the pendulum wait for the sound to be heard."),
        low=AUTOMATIC_DELAY,
        high=MAX_PICTURE_DELAY_MS,
        step=10,
        suffix=" ms",
        lowest=lambda dialog: dialog.automatic_delay(),
        then=lambda dialog, _value: dialog.picture_delay_changed.emit(),
    ),
    Caption(
        lambda: _(
            "If the notes or clicks are heard after the cursor or the pendulum passes them, "
            "raise it while the music plays until they meet. Automatic waits as long as "
            "the sound card says it takes."
        )
    ),
    Custom(lambda dialog, column: dialog.sound_sources(column)),
)

PAGES: tuple[tuple[str, tuple[Row, ...]], ...] = (
    (N_("General"), _GENERAL),
    (N_("Appearance"), _APPEARANCE),
    (N_("Score view"), _VIEW),
    (N_("Practice"), _PRACTICE),
    (N_("Sound"), _SOUND),
)
"""The pages, in order: each its name and what is on it."""


class OptionsDialog(QDialog):
    """Changes take effect at once and are kept. Pages on the left, content on the right."""

    note_names_changed = Signal()
    """The way notes are named (letters or solfège) was chosen: show it at once."""
    note_colours_changed = Signal()
    """A reading aid (coloured accidentals or note names) or one of its colours changed."""
    theme_changed = Signal(str)
    score_theme_changed = Signal(str)
    spacing_changed = Signal()
    cursor_changed = Signal()
    """The cursor's style or emoji was chosen: show it at once."""
    effects_changed = Signal()
    """A practice effect was switched on or off: use it from the next note on."""
    font_size_changed = Signal(int)
    library_requested = Signal()
    """Asked to choose where the library lives."""
    picture_delay_changed = Signal()
    """The picture's delay behind the sound was changed: apply it at once."""

    def __init__(
        self,
        parent: QWidget | None = None,
        lilypond: LilyPondAdapter | None = None,
        editor: LilyPondEditor | None = None,
        device_latency: float = 0.0,
    ) -> None:
        super().__init__(parent)
        self._lilypond = lilypond
        self._editor = editor
        self._device_latency = device_latency
        self._name_labels: list[tuple[QLabel, str]] = []
        """The labels that name a note, to show again when the naming system changes."""
        self._effect_boxes: dict[str, QCheckBox] = {}
        self.setWindowTitle(_("Options"))
        self.setMinimumSize(640, 480)
        self._build()

    def _build(self) -> None:
        self.nav = QListWidget()
        self.nav.setFixedWidth(NAV_WIDTH)
        self.nav.setAccessibleName(_("Option pages"))
        self.nav.setSpacing(1)
        self.pages = QStackedWidget()
        for name, rows in PAGES:
            item = QListWidgetItem(_(name))
            item.setSizeHint(QSize(0, NAV_ROW_HEIGHT))
            self.nav.addItem(item)
            self.pages.addWidget(self._page(name, rows))
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.nav.setCurrentRow(0)
        body = QVBoxLayout()
        row = QVBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        inner = QHBoxLayout()
        inner.setContentsMargins(0, 0, 0, 0)
        inner.addWidget(self.nav)
        inner.addWidget(self.pages, 1)
        row.addLayout(inner)
        body.addLayout(row, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        body.addWidget(buttons)
        self.setLayout(body)

    def _page(self, name: str, rows: tuple[Row, ...]) -> QScrollArea:
        """One page: its heading and its rows, scrolling when the window is low."""
        holder = QWidget()
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(18, 4, 8, 4)
        heading = QLabel(_(name))
        heading.setProperty("role", "heading")
        layout.addWidget(heading)
        column = Column(layout)
        for row in rows:
            row.place(self, column)
        layout.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(holder)
        return scroll

    # The parts of the pages that are more than one option --------------------------------------

    def library_row(self, column: Column) -> None:
        """Where the library is, and the button that changes it."""
        self.library = QLabel(settings.get(settings.LIBRARY_PATH) or _("Not chosen yet"))
        self.library.setWordWrap(True)
        button = QPushButton(_("Change…"))
        button.clicked.connect(self._library_clicked)
        row = QHBoxLayout()
        row.addWidget(self.library, 1)
        row.addWidget(button)
        column.row(_("Library"), row)

    def colour_rows(self, column: Column) -> None:
        """The colours chosen over the theme."""
        chosen = settings.theme_colours()
        self.colours: list[ColourChoice] = []
        for key, title, tip in COLOUR_CHOICES:
            choice = ColourChoice(key, _(title), chosen.get(key, ""))
            choice.setToolTip(_(tip))
            choice.changed.connect(self._colour_chosen)
            self.colours.append(choice)
            column.row(choice.title, choice)

    def view_mode_buttons(self, column: Column) -> None:
        """The ways to show the score: one choice, kept as two settings."""
        self.view_modes = QButtonGroup(self)
        mode = "follow" if settings.get(settings.SCORE_FOLLOW) else "scroll"
        mode = "pages" if settings.get(settings.SCORE_PAGE_MODE) else mode
        for value, name in VIEW_MODES:
            button = QRadioButton(_(name))
            button.setProperty("mode", value)
            button.setChecked(value == mode)
            self.view_modes.addButton(button)
            column.add(button)
        self.view_modes.buttonToggled.connect(self._view_mode_chosen)

    def note_colour_swatches(self, column: Column) -> None:
        """A swatch for each colour of the reading aids, under what it colours."""
        grid = QHBoxLayout()
        self.note_swatches: list[NoteSwatch] = []
        for key, label in NOTE_COLOUR_LABELS:
            swatch = NoteSwatch(key, _(label))
            swatch.chosen.connect(self.note_colours_changed)
            self.note_swatches.append(swatch)
            cell = QVBoxLayout()
            is_note = key.startswith("name:")
            name = QLabel(names.display(label) if is_note else _(label))
            if is_note:
                self._name_labels.append((name, label))
            name.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            cell.addWidget(name)
            cell.addWidget(swatch)
            grid.addLayout(cell)
        grid.addStretch(1)
        column.add_layout(grid)

    def practice_switch_boxes(self, column: Column) -> None:
        """The on-or-off choices of a practice run."""
        self.practice_switches: list[QWidget] = []
        for number, (key, label) in enumerate(PRACTICE_SWITCHES):
            switch = Switch(name=f"practice_switch_{number}", key=key, label=label)
            self.practice_switches.append(switch.build(self))
            column.add(self.practice_switches[-1])

    def own_effect_colours(self, column: Column) -> None:
        """The three swatches of one's own palette."""
        self._own_colours = QWidget()
        own = QHBoxLayout(self._own_colours)
        own.setContentsMargins(0, 0, 0, 0)
        self.effect_swatches: list[NoteSwatch] = []
        for key in settings.EFFECT_COLOUR_DEFAULTS:
            swatch = NoteSwatch(
                key,
                _("Colour {number}").format(number=key),
                prefix=settings.PRACTICE_EFFECT_COLOUR,
                lookup=settings.effect_colour,
            )
            swatch.chosen.connect(self.effects_changed)
            self.effect_swatches.append(swatch)
            own.addWidget(swatch)
        own.addStretch(1)
        column.add(self._own_colours)
        self._show_own_colours()

    def sound_sources(self, column: Column) -> None:
        """The soundfont, and LilyPond when the program can use it."""
        self.sound = SoundOptions()
        column.add(self.sound)
        if self._lilypond is not None:
            self.lilypond = LilyPondOptions(self._lilypond)
            column.add(self.lilypond)

    # What follows from a choice -----------------------------------------------------------------

    def _library_clicked(self) -> None:
        self.library_requested.emit()
        self.library.setText(settings.get(settings.LIBRARY_PATH) or _("Not chosen yet"))

    def _view_mode_chosen(self, button: QAbstractButton, on: bool) -> None:
        if on:
            mode = button.property("mode")
            settings.put(settings.SCORE_PAGE_MODE, mode == "pages")
            settings.put(settings.SCORE_FOLLOW, mode == "follow")

    def show_note_names(self) -> None:
        """Name the notes the way now chosen, here and everywhere."""
        names.refresh()
        for label, letter in self._name_labels:
            label.setText(names.display(letter))
        self.note_names_changed.emit()

    def _colour_chosen(self, name: str, value: str) -> None:
        """Keep a colour chosen over the theme, and show the theme with it at once."""
        settings.put(settings.THEME_COLOUR + name, value)
        self.theme_changed.emit(str(self.theme.currentData()))
        for choice in self.colours:
            choice.refresh()  # the swatches of the theme's own colours follow it

    def wrap_editor(self, on: bool) -> None:
        """Break the editor's lines, or let them run on."""
        if self._editor is not None:
            self._editor.set_wrap(on)

    def show_custom_paper(self) -> None:
        """The custom sheet's sides show only while the paper is custom."""
        custom = self.paper.currentData() == "custom"
        self.paper_form.setRowVisible(self.paper_width, custom)
        self.paper_form.setRowVisible(self.paper_height, custom)

    def keep_custom_paper(self) -> None:
        """Keep both sides of the custom sheet, while it is the paper chosen."""
        if settings.get(settings.SCORE_PAPER) == "custom":
            settings.put(settings.SCORE_PAPER_WIDTH, float(self.paper_width.value()))
            settings.put(settings.SCORE_PAPER_HEIGHT, float(self.paper_height.value()))

    def toggle_effect(self, key: str, on: bool) -> None:
        """Put a practice effect among those switched on, or take it out."""
        effects = set(settings.get(settings.PRACTICE_EFFECTS))
        effects.add(key) if on else effects.discard(key)
        settings.put(settings.PRACTICE_EFFECTS, sorted(effects))
        self.effects_changed.emit()

    def use_effect_palette(self) -> None:
        """Show what goes with the palette chosen, and tell of it."""
        self._show_own_colours()
        self.effects_changed.emit()

    def _show_own_colours(self) -> None:
        """The three swatches of one's own palette matter only when that palette is chosen."""
        self._own_colours.setVisible(self.effect_palette.currentData() == "custom")

    def use_cursor_style(self) -> None:
        """Show what goes with the cursor chosen, and tell of it."""
        self.show_cursor_rows()
        self.cursor_changed.emit()

    def show_cursor_rows(self) -> None:
        """The emoji row matters for the emoji cursors, the size row for all but the bar."""
        style = self.cursor_style.currentData()
        self._cursor_form.setRowVisible(self.cursor_emoji, style in ("emoji", "bounce_emoji"))
        self._cursor_form.setRowVisible(self.cursor_size, style != "bar")

    def automatic_delay(self) -> str:
        """The words for a picture delay left to the sound card."""
        return _("Automatic ({ms} ms)").format(ms=round(self._device_latency * 1000))
