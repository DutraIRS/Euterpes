"""Options: every preference of the program, each on the page of its subject.

**General**: the language, the note names, the library, starting and updating, exporting.
**Appearance**: the themes and colours of the program and the score, and the text editor.
**Score view**: the paper and its spacing, how the score shows, the reading aids.
**Practice** and **Sound** follow. What a page of the program keeps for itself as it is used
(the window's place, the zoom, the bars of a loop, the Metronome's and the Tuner's own
choices) stays there: :data:`KEPT_ELSEWHERE` names each such setting and why.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractButton,
    QButtonGroup,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSpinBox,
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
from euterpes.ui import theme as themes
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.lilypond_options import LilyPondOptions
from euterpes.ui.loop_box import MAX_STEP
from euterpes.ui.sound_options import SoundOptions
from euterpes.ui.theme import SCORE_THEMES, THEMES

PAGES = [
    N_("General"),
    N_("Appearance"),
    N_("Score view"),
    N_("Practice"),
    N_("Sound"),
]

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


COLOUR_CHOICES = (
    ("accent", N_("Accent colour"), N_("Buttons, tabs, check boxes and the other accents")),
    ("text", N_("Text colour"), N_("The text of the whole program")),
    ("link", N_("Link colour"), N_("Links, such as those on the tutorial's cards")),
    ("highlight", N_("Selection colour"), N_("Selected text, and selected notes on the score")),
)
"""The colours a person may choose over the theme: setting name, label, what it colours."""


class ColourChoice(QWidget):
    """A swatch that opens a colour picker, and a button back to the theme's own colour."""

    changed = Signal(str, str)
    """A colour was chosen (its name, and ``#rrggbb``), or put back to the theme's (empty)."""

    def __init__(self, name: str, title: str, value: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.name = name
        self.title = title
        self.value = ""
        self.swatch = QPushButton()
        self.swatch.setAccessibleName(title)
        self.swatch.clicked.connect(self._pick)
        self.reset = QPushButton(_("Use the theme's colour"))
        self.reset.setFlat(True)
        self.reset.clicked.connect(lambda: self.choose(""))
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.swatch)
        row.addWidget(self.reset)
        row.addStretch(1)
        self._show(value)

    def shown(self) -> str:
        """The colour the swatch shows: the chosen one, or the theme's own."""
        return self.value or str(getattr(themes.current(), self.name))

    def choose(self, value: str) -> None:
        """Take a colour (or "" for the theme's), show it and say so."""
        if value != self.value:
            self._show(value)
            self.changed.emit(self.name, value)

    def _show(self, value: str) -> None:
        self.value = value
        swatch = QPixmap(28, 16)
        swatch.fill(QColor(self.shown()))
        self.swatch.setIcon(QIcon(swatch))
        self.swatch.setIconSize(QSize(28, 16))
        self.swatch.setText(value.upper() if value else _("The theme's"))
        self.reset.setVisible(bool(value))

    def _pick(self) -> None:
        colour = QColorDialog.getColor(QColor(self.shown()), self, self.title)
        if colour.isValid():
            self.choose(colour.name())


NOTE_COLOUR_LABELS = (
    ("sharp", N_("Sharps")),
    ("flat", N_("Flats")),
    *((f"name:{name}", name) for name in "CDEFGAB"),
)
"""The colour keys of the reading aids and what each is called."""


class NoteSwatch(QPushButton):
    """A swatch that opens a colour picker and keeps the colour of one note colour key."""

    chosen = Signal()
    """A colour was picked and kept."""

    def __init__(
        self,
        key: str,
        title: str,
        parent: QWidget | None = None,
        prefix: str = "",
        lookup: Callable[[str], str] | None = None,
    ) -> None:
        super().__init__(parent)
        self.key = key
        self.title = title
        self.prefix = prefix or settings.NOTES_COLOUR
        self.lookup = lookup or settings.note_colour
        self.setAccessibleName(title)
        self.setFixedWidth(64)
        self.clicked.connect(self._pick)
        self.show_colour()

    def show_colour(self) -> None:
        """Draw the swatch in the colour now kept."""
        swatch = QPixmap(40, 16)
        swatch.fill(QColor(self.lookup(self.key)))
        self.setIcon(QIcon(swatch))
        self.setIconSize(QSize(40, 16))

    def _pick(self) -> None:
        colour = QColorDialog.getColor(QColor(self.lookup(self.key)), self, self.title)
        if colour.isValid():
            settings.put(self.prefix + self.key, colour.name())
            self.show_colour()
            self.chosen.emit()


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
        self.setWindowTitle(_("Options"))
        self.setMinimumSize(640, 480)
        self._build()

    def _build(self) -> None:
        self.nav = QListWidget()
        self.nav.setFixedWidth(NAV_WIDTH)
        self.nav.setAccessibleName(_("Option pages"))
        self.nav.setSpacing(1)
        self.pages = QStackedWidget()
        builders = [
            self._general_page,
            self._appearance_page,
            self._view_page,
            self._practice_page,
            self._sound_page,
        ]
        for name, build in zip(PAGES, builders, strict=True):
            item = QListWidgetItem(_(name))
            item.setSizeHint(QSize(0, NAV_ROW_HEIGHT))
            self.nav.addItem(item)
            holder = QWidget()
            lay = QVBoxLayout(holder)
            lay.setContentsMargins(18, 4, 8, 4)
            heading = QLabel(_(name))
            heading.setProperty("role", "heading")
            lay.addWidget(heading)
            build(lay)
            lay.addStretch(1)
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QScrollArea.Shape.NoFrame)
            scroll.setWidget(holder)
            self.pages.addWidget(scroll)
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

    def _general_page(self, lay: QVBoxLayout) -> None:
        """Words, names and the library; starting and updating; exporting; the privacy note."""
        self.note_names = QComboBox()
        self.note_names.addItem(_("Letters: C D E F G A B"), naming.LETTERS)
        self.note_names.addItem(_("Solfège: Do Re Mi Fa Sol La Si"), naming.SOLFEGE)
        self.note_names.setCurrentIndex(
            max(self.note_names.findData(settings.get(settings.NOTE_NAMES)), 0)
        )
        self.note_names.setToolTip(
            _("How notes and keys are named on screen. The score's text keeps LilyPond's names.")
        )
        self.note_names.currentIndexChanged.connect(self._note_names_chosen)
        self.language = QComboBox()
        self.language.addItem(_("The same as the system"), i18n.SYSTEM)
        for code, name in sorted(i18n.LANGUAGES.items(), key=lambda item: item[1].casefold()):
            self.language.addItem(name, code)
        self.language.setCurrentIndex(
            max(self.language.findData(settings.get(settings.UI_LANGUAGE)), 0)
        )
        self.language.setToolTip(_("Used from the next start."))
        self.language.currentIndexChanged.connect(
            lambda: settings.put(settings.UI_LANGUAGE, str(self.language.currentData()))
        )
        self.library = QLabel(settings.get(settings.LIBRARY_PATH) or _("Not chosen yet"))
        self.library.setWordWrap(True)
        library_button = QPushButton(_("Change…"))
        library_button.clicked.connect(self._library_clicked)
        library_row = QHBoxLayout()
        library_row.addWidget(self.library, 1)
        library_row.addWidget(library_button)
        words, words_box = self._group(_("Language and names"))
        form = QFormLayout()
        form.addRow(_("Language"), self.language)
        form.addRow(_("Note names"), self.note_names)
        form.addRow(_("Library"), library_row)
        words.addLayout(form)
        lay.addWidget(words_box)
        self.open_last = QCheckBox(_("Start on the piece that was open last time"))
        self.open_last.setToolTip(
            _("Otherwise the program opens on the Epitaph of Seikilos, its opening score.")
        )
        self.open_last.setChecked(settings.get(settings.OPEN_LAST_PIECE))
        self.open_last.toggled.connect(lambda on: settings.put(settings.OPEN_LAST_PIECE, on))
        self.updates = QCheckBox(_("Check for updates at startup"))
        self.updates.setChecked(settings.get(settings.UPDATE_CHECK))
        self.updates.toggled.connect(lambda on: settings.put(settings.UPDATE_CHECK, on))
        starting, starting_box = self._group(_("Starting up and updating"))
        starting.addWidget(self.open_last)
        starting.addWidget(self.updates)
        lay.addWidget(starting_box)
        self.export_copy = QCheckBox(_("Keep a copy of the score inside exported files"))
        self.export_copy.setToolTip(
            _(
                "A PDF, picture, MIDI, MusicXML or audio file then opens here again with "
                "nothing lost, as long as no other program has changed it."
            )
        )
        self.export_copy.setChecked(settings.get(settings.EXPORT_COPY))
        self.export_copy.toggled.connect(lambda on: settings.put(settings.EXPORT_COPY, on))
        self.export_warn = QCheckBox(_("Say what a format cannot hold before exporting to it"))
        self.export_warn.setChecked(settings.get(settings.EXPORT_WARN))
        self.export_warn.toggled.connect(lambda on: settings.put(settings.EXPORT_WARN, on))
        exporting, exporting_box = self._group(_("Exporting"))
        exporting.addWidget(self.export_copy)
        exporting.addWidget(self.export_warn)
        lay.addWidget(exporting_box)
        privacy = QLabel(
            _("{name} keeps your scores and settings on this computer.").format(name=APP_NAME)
            + " "
            + _("The microphone opens only while the tuner or practice listens; nothing is kept.")
        )
        privacy.setWordWrap(True)
        privacy.setProperty("role", "caption")
        lay.addWidget(privacy)

    def _appearance_page(self, lay: QVBoxLayout) -> None:
        """The themes and colours of the program and of the score, and the text editor."""
        self.theme = QComboBox()
        for value, name in sorted(THEMES.items(), key=lambda item: _(item[1]).casefold()):
            self.theme.addItem(_(name), value)
        self.theme.setCurrentIndex(max(self.theme.findData(settings.get(settings.THEME)), 0))
        self.theme.currentIndexChanged.connect(self._theme_chosen)
        chosen = settings.theme_colours()
        self.colours: list[ColourChoice] = []
        for key, title, tip in COLOUR_CHOICES:
            choice = ColourChoice(key, _(title), chosen.get(key, ""))
            choice.setToolTip(_(tip))
            choice.changed.connect(self._colour_chosen)
            self.colours.append(choice)
        program, program_box = self._group(_("The program"))
        form = QFormLayout()
        form.addRow(_("Theme"), self.theme)
        for choice in self.colours:
            form.addRow(choice.title, choice)
        program.addLayout(form)
        lay.addWidget(program_box)
        self.score_theme = QComboBox()
        for value, name in sorted(SCORE_THEMES.items(), key=lambda item: _(item[1]).casefold()):
            self.score_theme.addItem(_(name), value)
        self.score_theme.setCurrentIndex(
            max(self.score_theme.findData(settings.get(settings.SCORE_THEME)), 0)
        )
        self.score_theme.currentIndexChanged.connect(self._score_theme_chosen)
        score, score_box = self._group(_("The score"))
        score_form = QFormLayout()
        score_form.addRow(_("Theme of the score"), self.score_theme)
        score.addLayout(score_form)
        lay.addWidget(score_box)
        self.font_size = QSpinBox()
        self.font_size.setRange(8, 28)
        self.font_size.setSuffix(" pt")
        self.font_size.setValue(settings.get(settings.EDITOR_FONT_SIZE))
        self.font_size.valueChanged.connect(self._font_size_chosen)
        self.wrap = QCheckBox(_("Break long lines in the editor at the window's edge"))
        self.wrap.setChecked(settings.get(settings.EDITOR_WRAP))
        self.wrap.toggled.connect(self._wrap_chosen)
        editor, editor_box = self._group(_("The text editor"))
        editor_form = QFormLayout()
        editor_form.addRow(_("Text size of the editor"), self.font_size)
        editor.addLayout(editor_form)
        editor.addWidget(self.wrap)
        lay.addWidget(editor_box)

    def _view_page(self, lay: QVBoxLayout) -> None:
        """Paper and its spacing, how the score is shown, and the reading aids."""
        self.paper = QComboBox()
        for paper in (*papers.PAPERS, papers.FIT):
            self.paper.addItem(_(paper.name), paper.key)
        self.paper.addItem(_("Custom…"), "custom")
        self.paper.setCurrentIndex(max(self.paper.findData(settings.get(settings.SCORE_PAPER)), 0))
        self.paper.currentIndexChanged.connect(self._paper_chosen)
        self.paper.setToolTip(
            _("The paper the partiture's pages and a PDF export are laid out on.")
        )
        self.paper_width = QSpinBox()
        self.paper_width.setRange(20, 2000)
        self.paper_width.setSuffix(" mm")
        self.paper_width.setValue(round(settings.get(settings.SCORE_PAPER_WIDTH)))
        self.paper_width.valueChanged.connect(self._paper_measures_changed)
        self.paper_height = QSpinBox()
        self.paper_height.setRange(20, 2000)
        self.paper_height.setSuffix(" mm")
        self.paper_height.setValue(round(settings.get(settings.SCORE_PAPER_HEIGHT)))
        self.paper_height.valueChanged.connect(self._paper_measures_changed)
        self.landscape = QCheckBox(_("Lay the page out sideways"))
        self.landscape.setChecked(settings.get(settings.SCORE_PAPER_LANDSCAPE))
        self.landscape.toggled.connect(self._paper_turned)
        self.margin = self._measure(settings.SCORE_MARGIN, 5.0, 50.0, 1.0, " mm")
        self.margin.setToolTip(_("The blank rim around the music on each page, and in a PDF."))
        paper, paper_box = self._group(_("Paper"))
        self.paper_form = QFormLayout()
        """The paper's rows, so the custom size shows only for a custom paper."""
        self.paper_form.addRow(_("Paper"), self.paper)
        self.paper_form.addRow("", self.landscape)
        self.paper_form.addRow(_("Custom width"), self.paper_width)
        self.paper_form.addRow(_("Custom height"), self.paper_height)
        self.paper_form.addRow(_("Page margins"), self.margin)
        self._custom_visible()
        paper.addLayout(self.paper_form)
        lay.addWidget(paper_box)
        self.line_space = self._measure(settings.SCORE_LINE_SPACE, 2.0, 24.0, 0.5, "")
        self.line_space.setToolTip(
            _(
                "The free room between two lines of music, in staff spaces (the gap between "
                "two lines of a staff)."
            )
        )
        self.staff_space = self._measure(settings.SCORE_STAFF_SPACE, 3.0, 24.0, 0.5, "")
        self.staff_space.setToolTip(
            _("The free room between the staves of one line of music, in staff spaces.")
        )
        self.title_gap = self._measure(settings.SCORE_TITLE_GAP, 0.0, 12.0, 0.2, "")
        self.title_gap.setToolTip(
            _("The free room between the title and the subtitle, in staff spaces.")
        )
        self.subtitle_gap = self._measure(settings.SCORE_SUBTITLE_GAP, 0.0, 12.0, 0.2, "")
        self.subtitle_gap.setToolTip(
            _(
                "The free room between the subtitle (or the title) and the composer, in staff "
                "spaces."
            )
        )
        spacing, spacing_box = self._group(_("Spacing"))
        spacing_form = QFormLayout()
        spacing_form.addRow(_("Space between lines of music"), self.line_space)
        spacing_form.addRow(_("Space between staves"), self.staff_space)
        spacing_form.addRow(_("Space between title and subtitle"), self.title_gap)
        spacing_form.addRow(_("Space above the composer"), self.subtitle_gap)
        spacing.addLayout(spacing_form)
        lay.addWidget(spacing_box)
        self.view_modes = QButtonGroup(self)
        mode = (
            "pages"
            if settings.get(settings.SCORE_PAGE_MODE)
            else "follow"
            if settings.get(settings.SCORE_FOLLOW)
            else "scroll"
        )
        shown, shown_box = self._group(_("Show the score"))
        for value, name in VIEW_MODES:
            button = QRadioButton(_(name))
            button.setProperty("mode", value)
            button.setChecked(value == mode)
            self.view_modes.addButton(button)
            shown.addWidget(button)
        self.view_modes.buttonToggled.connect(self._view_mode_chosen)
        self.constant = self._switch(
            settings.CONSTANT_SPEED, _("Space the notes by time, so the cursor moves at one speed")
        )
        shown.addWidget(self.constant)
        lay.addWidget(shown_box)
        lay.addWidget(self._reading_aids())

    def _reading_aids(self) -> QGroupBox:
        """Colour the notes to read them: sharps and flats, or every note by its name."""
        box = QGroupBox(_("Colour the notes to read them"))
        column = QVBoxLayout(box)
        self.colour_accidentals = self._switch(
            settings.NOTES_COLOUR_ACCIDENTALS, _("Colour sharps and flats")
        )
        self.colour_names = self._switch(
            settings.NOTES_COLOUR_NAMES, _("Colour every note by its name (all the Cs alike…)")
        )
        for switch in (self.colour_accidentals, self.colour_names):
            switch.toggled.connect(lambda _on: self.note_colours_changed.emit())
        column.addWidget(self.colour_accidentals)
        column.addWidget(self.colour_names)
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
        column.addLayout(grid)
        note = QLabel(
            _("An altered note takes its accidental's colour; the others take their name's.")
        )
        note.setWordWrap(True)
        note.setProperty("role", "caption")
        column.addWidget(note)
        return box

    def _view_mode_chosen(self, button: QAbstractButton, on: bool) -> None:
        if on:
            mode = button.property("mode")
            settings.put(settings.SCORE_PAGE_MODE, mode == "pages")
            settings.put(settings.SCORE_FOLLOW, mode == "follow")

    def _switch(self, key: str, label: str) -> QCheckBox:
        """A box for an on-or-off preference, kept in the settings as it changes."""
        box = QCheckBox(label)
        box.setChecked(bool(settings.get(key)))
        box.toggled.connect(lambda on: settings.put(key, on))
        return box

    def _spin(self, key: str, low: int, high: int, suffix: str) -> QSpinBox:
        """A box for a whole-number preference, kept in the settings as it changes."""
        box = QSpinBox()
        box.setRange(low, high)
        box.setSuffix(suffix)
        box.setValue(int(settings.get(key)))
        box.valueChanged.connect(lambda value: settings.put(key, value))
        return box

    def _library_clicked(self) -> None:
        self.library_requested.emit()
        self.library.setText(settings.get(settings.LIBRARY_PATH) or _("Not chosen yet"))

    def _practice_choices(self, lay: QVBoxLayout) -> None:
        """How practice listens and waits, and the loop's pace: the panel's choices too."""
        self.practice_mode = QComboBox()
        self.practice_mode.addItem(_("Wait for me"), "wait")
        self.practice_mode.addItem(_("Keep tempo"), "tempo")
        self.practice_mode.setCurrentIndex(
            max(self.practice_mode.findData(settings.get(settings.PRACTICE_MODE)), 0)
        )
        self.practice_mode.currentIndexChanged.connect(
            lambda: settings.put(settings.PRACTICE_MODE, str(self.practice_mode.currentData()))
        )
        self.practice_input = QComboBox()
        self.practice_input.addItem(_("On-screen and computer keys"), "keyboard")
        self.practice_input.addItem(_("Microphone (one voice)"), "microphone")
        stored = settings.get(settings.PRACTICE_INPUT)
        if self.practice_input.findData(stored) < 0:
            self.practice_input.addItem(stored.removeprefix("midi:"), stored)  # a MIDI keyboard
        self.practice_input.setCurrentIndex(self.practice_input.findData(stored))
        self.practice_input.currentIndexChanged.connect(
            lambda: settings.put(settings.PRACTICE_INPUT, str(self.practice_input.currentData()))
        )
        self.loop_start = self._spin(settings.LOOP_START_PERCENT, MIN_PERCENT, MAX_PERCENT, " %")
        self.loop_step = self._spin(settings.LOOP_STEP_PERCENT, 0, MAX_STEP, " %")
        run, run_box = self._group(_("A practice run"))
        form = QFormLayout()
        form.addRow(_("Practice mode"), self.practice_mode)
        form.addRow(_("Play with"), self.practice_input)
        run.addLayout(form)
        self.practice_switches = [self._switch(key, _(label)) for key, label in PRACTICE_SWITCHES]
        for box in self.practice_switches:
            run.addWidget(box)
        lay.addWidget(run_box)
        loop, loop_box = self._group(_("A slow loop"))
        self.loop_slower = self._switch(
            settings.LOOP_SLOWER, _("A loop starts slower, then speeds up")
        )
        loop.addWidget(self.loop_slower)
        loop_form = QFormLayout()
        loop_form.addRow(_("A slow loop begins at"), self.loop_start)
        loop_form.addRow(_("Faster by, each pass"), self.loop_step)
        loop.addLayout(loop_form)
        lay.addWidget(loop_box)

    @staticmethod
    def _group(title: str) -> tuple[QVBoxLayout, QGroupBox]:
        """A captioned box for the options of one subject, and the column to fill it with."""
        box = QGroupBox(title)
        column = QVBoxLayout(box)
        return column, box

    def _practice_page(self, lay: QVBoxLayout) -> None:
        self._practice_choices(lay)
        self._timing_group(lay)
        self._effects_group(lay)
        self._colours_group(lay)
        self._cursor_group(lay)

    def _timing_group(self, lay: QVBoxLayout) -> None:
        """Input delay and the pendulum that swings with the clicks."""
        column, box = self._group(_("Timing"))
        self.delay = QSpinBox()
        self.delay.setRange(0, 400)
        self.delay.setSuffix(" ms")
        self.delay.setValue(settings.get(settings.PRACTICE_DELAY_MS))
        self.delay.setToolTip(_("Raise it when notes played on time count as late."))
        self.delay.valueChanged.connect(lambda ms: settings.put(settings.PRACTICE_DELAY_MS, ms))
        self.pendulum = QCheckBox(_("Swing a pendulum while the music clicks"))
        self.pendulum.setChecked(settings.get(settings.SHOW_PENDULUM))
        self.pendulum.toggled.connect(lambda on: settings.put(settings.SHOW_PENDULUM, on))
        form = QFormLayout()
        form.addRow(_("Input delay when practicing"), self.delay)
        column.addLayout(form)
        column.addWidget(self.pendulum)
        lay.addWidget(box)

    def _effects_group(self, lay: QVBoxLayout) -> None:
        """What happens on the score when a note is hit: the head, the bursts, the fireworks."""
        self._effect_boxes: dict[str, QCheckBox] = {}
        active = set(settings.get(settings.PRACTICE_EFFECTS))

        def effect(key: str) -> QCheckBox:
            box = QCheckBox(_(EFFECT_LABELS[key]))
            box.setChecked(key in active)
            box.toggled.connect(lambda on, k=key: self._toggle_effect(k, on))
            self._effect_boxes[key] = box
            return box

        note, note_box = self._group(_("The note you hit"))
        note.addWidget(effect("head"))
        note.addWidget(effect("shake"))
        lay.addWidget(note_box)
        bursts, bursts_box = self._group(_("Bursts from each note you hit"))
        caption = QLabel(_("As in a rhythm game, each hit throws these out around its note."))
        caption.setProperty("role", "caption")
        caption.setWordWrap(True)
        bursts.addWidget(caption)
        for key in ("halo", "glow", "sparks", "stars", "hearts"):
            bursts.addWidget(effect(key))
        lay.addWidget(bursts_box)
        fireworks, fireworks_box = self._group(_("Fireworks"))
        fireworks.addWidget(effect("fireworks"))
        lay.addWidget(fireworks_box)

    def _colours_group(self, lay: QVBoxLayout) -> None:
        """The colours of the sparks, stars, hearts and fireworks."""
        column, box = self._group(_("Effect colours"))
        caption = QLabel(
            _(
                "The halo and the glow always take the colour of how the note went (green in "
                "time, amber early or late). The sparks, stars, hearts and fireworks use this "
                "palette."
            )
        )
        caption.setProperty("role", "caption")
        caption.setWordWrap(True)
        column.addWidget(caption)
        self.effect_palette = QComboBox()
        for value, name in sorted(EFFECT_PALETTE_NAMES, key=lambda item: _(item[1]).casefold()):
            self.effect_palette.addItem(_(name), value)
        self.effect_palette.setCurrentIndex(
            max(self.effect_palette.findData(settings.get(settings.PRACTICE_EFFECT_PALETTE)), 0)
        )
        self.effect_palette.currentIndexChanged.connect(self._effect_palette_chosen)
        form = QFormLayout()
        form.addRow(_("Palette"), self.effect_palette)
        column.addLayout(form)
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
        column.addWidget(self._own_colours)
        self._show_own_colours()
        lay.addWidget(box)

    def _effect_palette_chosen(self) -> None:
        settings.put(settings.PRACTICE_EFFECT_PALETTE, str(self.effect_palette.currentData()))
        self._show_own_colours()
        self.effects_changed.emit()

    def _show_own_colours(self) -> None:
        """The three swatches of one's own palette matter only when that palette is chosen."""
        self._own_colours.setVisible(self.effect_palette.currentData() == "custom")

    def _cursor_group(self, lay: QVBoxLayout) -> None:
        """How the playback and practice cursor looks."""
        column, box = self._group(_("The cursor"))
        cursor_form = QFormLayout()
        self.cursor_style = QComboBox()
        for value, name in sorted(CURSOR_STYLES, key=lambda item: _(item[1]).casefold()):
            self.cursor_style.addItem(_(name), value)
        self.cursor_style.setCurrentIndex(
            max(self.cursor_style.findData(settings.get(settings.PRACTICE_CURSOR_STYLE)), 0)
        )
        self.cursor_style.currentIndexChanged.connect(self._cursor_style_chosen)
        cursor_form.addRow(_("Cursor style"), self.cursor_style)
        self.cursor_emoji = QComboBox()
        self.cursor_emoji.setEditable(True)
        for emoji in ("🎵", "🎶", "⭐", "💜", "🔥", "✨", "🎹", "🎤"):
            self.cursor_emoji.addItem(emoji, emoji)
        self.cursor_emoji.setCurrentText(settings.get(settings.PRACTICE_CURSOR_EMOJI))
        self.cursor_emoji.currentTextChanged.connect(self._cursor_emoji_chosen)
        cursor_form.addRow(_("Cursor emoji"), self.cursor_emoji)
        self.cursor_size = self._spin(settings.PRACTICE_CURSOR_SIZE, 40, 300, " %")
        self.cursor_size.setToolTip(_("How big the dot or the emoji is; 100 % is the usual size."))
        self.cursor_size.valueChanged.connect(lambda _value: self.cursor_changed.emit())
        cursor_form.addRow(_("Cursor size"), self.cursor_size)
        self._cursor_form = cursor_form
        self._show_emoji_row()
        column.addLayout(cursor_form)
        lay.addWidget(box)

    def _sound_page(self, lay: QVBoxLayout) -> None:
        self.muted = self._switch(settings.SOUND_MUTED, _("Silence the whole program"))
        self.mic_muted = self._switch(
            settings.MIC_MUTED, _("Keep the microphone closed, whatever asks for it")
        )
        self.count_in = self._spin(settings.COUNT_IN_BARS, 0, 4, "")
        self.count_in.setToolTip(_("Bars of clicks before the music starts; 0 starts it at once."))
        self.reference = QDoubleSpinBox()
        self.reference.setRange(400.0, 480.0)
        self.reference.setDecimals(1)
        self.reference.setSuffix(" Hz")
        self.reference.setValue(settings.get(settings.TUNER_REFERENCE))
        self.reference.valueChanged.connect(
            lambda hertz: settings.put(settings.TUNER_REFERENCE, float(hertz))
        )
        lay.addWidget(self.muted)
        lay.addWidget(self.mic_muted)
        self.picture_delay = self._picture_delay_box()
        form = QFormLayout()
        form.addRow(_("Count-in before playing, in bars"), self.count_in)
        form.addRow(_("Pitch of A4 for the tuner"), self.reference)
        form.addRow(_("Delay the cursor to match the sound"), self.picture_delay)
        lay.addLayout(form)
        hint = QLabel(
            _(
                "If the notes or clicks are heard after the cursor or the pendulum passes them, "
                "raise it while the music plays until they meet. Automatic waits as long as "
                "the sound card says it takes."
            )
        )
        hint.setWordWrap(True)
        hint.setProperty("role", "caption")
        lay.addWidget(hint)
        self.sound = SoundOptions()
        lay.addWidget(self.sound)
        if self._lilypond is not None:
            self.lilypond = LilyPondOptions(self._lilypond)
            lay.addWidget(self.lilypond)

    def _picture_delay_box(self) -> QSpinBox:
        """How long the cursor, the pendulums and the beat views wait for the sound to be heard.

        Its lowest value is Automatic: as long as the sound card reports. Changes apply at once,
        so it can be set by ear while the music or the metronome plays.
        """
        box = QSpinBox()
        box.setRange(AUTOMATIC_DELAY, MAX_PICTURE_DELAY_MS)
        box.setSingleStep(10)
        box.setSuffix(" ms")
        automatic = round(self._device_latency * 1000)
        box.setSpecialValueText(_("Automatic ({ms} ms)").format(ms=automatic))
        box.setValue(int(settings.get(settings.PICTURE_DELAY_MS)))
        box.setToolTip(_("How long the cursor and the pendulum wait for the sound to be heard."))
        box.valueChanged.connect(self._picture_delay_chosen)
        return box

    def _picture_delay_chosen(self, ms: int) -> None:
        settings.put(settings.PICTURE_DELAY_MS, ms)
        self.picture_delay_changed.emit()

    def _toggle_effect(self, key: str, on: bool) -> None:
        effects = set(settings.get(settings.PRACTICE_EFFECTS))
        effects.add(key) if on else effects.discard(key)
        settings.put(settings.PRACTICE_EFFECTS, sorted(effects))
        self.effects_changed.emit()

    def _note_names_chosen(self) -> None:
        settings.put(settings.NOTE_NAMES, str(self.note_names.currentData()))
        names.refresh()
        for label, letter in self._name_labels:
            label.setText(names.display(letter))
        self.note_names_changed.emit()

    def _cursor_style_chosen(self) -> None:
        settings.put(settings.PRACTICE_CURSOR_STYLE, str(self.cursor_style.currentData()))
        self._show_emoji_row()
        self.cursor_changed.emit()

    def _show_emoji_row(self) -> None:
        """The emoji row matters for the emoji cursors, the size row for all but the bar."""
        style = self.cursor_style.currentData()
        self._cursor_form.setRowVisible(self.cursor_emoji, style in ("emoji", "bounce_emoji"))
        self._cursor_form.setRowVisible(self.cursor_size, style != "bar")

    def _cursor_emoji_chosen(self, text: str) -> None:
        settings.put(settings.PRACTICE_CURSOR_EMOJI, text)
        self.cursor_changed.emit()

    def _theme_chosen(self) -> None:
        value = str(self.theme.currentData())
        settings.put(settings.THEME, value)
        self.theme_changed.emit(value)

    def _colour_chosen(self, name: str, value: str) -> None:
        """Keep a colour chosen over the theme, and show the theme with it at once."""
        settings.put(settings.THEME_COLOUR + name, value)
        self.theme_changed.emit(str(self.theme.currentData()))
        for choice in self.colours:
            choice._show(choice.value)  # the swatches of the theme's own colours follow it

    def _score_theme_chosen(self) -> None:
        value = str(self.score_theme.currentData())
        settings.put(settings.SCORE_THEME, value)
        self.score_theme_changed.emit(value)

    def _paper_chosen(self) -> None:
        settings.put(settings.SCORE_PAPER, str(self.paper.currentData()))
        self._custom_visible()

    def _paper_measures_changed(self, _value: int) -> None:
        if settings.get(settings.SCORE_PAPER) == "custom":
            settings.put(settings.SCORE_PAPER_WIDTH, float(self.paper_width.value()))
            settings.put(settings.SCORE_PAPER_HEIGHT, float(self.paper_height.value()))

    def _measure(
        self, key: str, low: float, high: float, step: float, suffix: str
    ) -> QDoubleSpinBox:
        """A box for one measure of the page, kept in the settings as it changes."""
        box = QDoubleSpinBox()
        box.setRange(low, high)
        box.setSingleStep(step)
        box.setDecimals(1)
        box.setSuffix(suffix)
        box.setValue(settings.get(key))
        box.valueChanged.connect(lambda value: self._measure_chosen(key, value))
        return box

    def _measure_chosen(self, key: str, value: float) -> None:
        settings.put(key, float(value))
        self.spacing_changed.emit()

    def _paper_turned(self, on: bool) -> None:
        settings.put(settings.SCORE_PAPER_LANDSCAPE, on)

    def _custom_visible(self) -> None:
        custom = self.paper.currentData() == "custom"
        self.paper_form.setRowVisible(self.paper_width, custom)
        self.paper_form.setRowVisible(self.paper_height, custom)

    def _font_size_chosen(self, size: int) -> None:
        settings.put(settings.EDITOR_FONT_SIZE, size)
        self.font_size_changed.emit(size)

    def _wrap_chosen(self, on: bool) -> None:
        settings.put(settings.EDITOR_WRAP, on)
        if self._editor is not None:
            self._editor.set_wrap(on)
