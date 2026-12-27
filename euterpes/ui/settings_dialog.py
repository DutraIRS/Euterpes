"""Options: every preference of the program, each on the page of its subject.

**General**: the language, the note names, the library, starting and updating, exporting.
**Appearance**: the themes and colours of the program and the score, and the text editor.
**Accessibility**: the size of the whole program, calm motion, the colours of the practice
verdicts. **Score view**: the paper and its spacing, how the score shows, the reading aids.
**Practice** and **Sound** follow. :mod:`euterpes.ui.option_pages` lists what is on each, one
record an option; the dialog builds the pages from it and does what follows from a change.
What a page of the program keeps for itself as it is used (the window's place, the zoom, the
bars of a loop, the Metronome's and the Tuner's own choices) stays there:
:data:`KEPT_ELSEWHERE` names each such setting and why.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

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

from euterpes import settings
from euterpes.adapters.lilypond import LilyPondAdapter
from euterpes.i18n import _
from euterpes.ui import names
from euterpes.ui.colour_choices import ColourChoice, NoteSwatch
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.lilypond_options import LilyPondOptions
from euterpes.ui.option_pages import (
    COLOUR_CHOICES,
    NOTE_COLOUR_LABELS,
    PAGES,
    PRACTICE_SWITCHES,
    VIEW_MODES,
)
from euterpes.ui.option_rows import A4, Column, Row, Switch
from euterpes.ui.practice_display import chosen_effects
from euterpes.ui.sound_options import SoundOptions

KEPT_ELSEWHERE: dict[str, str] = {
    settings.LIBRARY_SEED: "a note from the installer to fill a new library at the first start",
    settings.LAST_FOLDER: "where the file dialogs last were",
    settings.LAST_PIECE: "the piece open when the program closed, for the option that reopens it",
    settings.RECENT_FILES: "the File menu's list",
    settings.WINDOW_PLACE: "the window's last size and place",
    settings.SCORE_ZOOM: "the zoom, set on the View tab and with Ctrl and the wheel",
    settings.SCORE_TWO_PAGES: "two pages side by side, a toggle of the View tab's Pages group",
    settings.TEXT_PANEL: "the text beside the score, shown and hidden with its tab",
    settings.PRACTICE_PANEL: "the practice panel at the left, folded and opened with its tab",
    settings.PRACTICE_PANEL_WIDTH: "the width it was dragged to",
    settings.PRACTICE_PIANO: "the piano under the score, folded down and raised with its tab",
    settings.PRACTICE_SETUP: "the choices behind the Practice tab's Setup button",
    settings.TEXT_PANEL_WIDTH: "the width it was dragged to",
    settings.RIBBON_COLLAPSED: "the ribbon folded with its arrow",
    settings.LOOP_ON: "the loop of the piece open, on the practice panel",
    settings.LOOP_FROM: "the loop's first bar, of the piece open",
    settings.LOOP_TO: "the loop's last bar, of the piece open",
    settings.LOOP_TOLD: "a tip that is given once",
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
    settings.LIBRARY_OFFERED: "the pieces Euterpes ships that were already offered to the library",
    settings.RHYTHM_LEVEL: "the Rhythm tab's level",
    settings.RHYTHM_BARS: "the Rhythm tab's bars",
    settings.RHYTHM_TEMPO: "the Rhythm tab's tempo",
    settings.DICTATION_LEVEL: "the Dictation tab's level",
    settings.DICTATION_BARS: "the Dictation tab's bars",
    settings.DICTATION_CLEF: "the Dictation tab's clef",
    settings.SIGHT_LEVEL: "the Sight-reading tab's level",
    settings.SIGHT_BARS: "the Sight-reading tab's bars",
    settings.SIGHT_CLEF: "the Sight-reading tab's clef",
    settings.SIGHT_TEMPO: "the Sight-reading tab's tempo",
    settings.EXERCISE_ZOOM: "the games' zoom, Ctrl and the wheel on their staves",
}
"""Settings not shown in Options, each kept by the part of the program that uses it."""

NAV_WIDTH = 160
NAV_ROW_HEIGHT = 34
ROOM_AROUND = 48
"""The width the dialog's margins and a scroll bar take beside the pages."""


class OptionsDialog(QDialog):
    """Pages on the left, content on the right; OK, Cancel and Apply at the foot.

    Opened from the menu, changes wait for Apply or OK (:meth:`hold`); made without it, as in
    tests, a change takes effect at once.
    """

    note_names_changed = Signal()
    """The way notes are named (letters or solfège) was chosen: show it at once."""
    note_colours_changed = Signal()
    """A reading aid (coloured accidentals or note names) or one of its colours changed."""
    theme_changed = Signal(str)
    score_theme_changed = Signal(str)
    spacing_changed = Signal()
    page_dress_changed = Signal()
    """A page number, the header or the footer was changed: draw the sheets again."""
    cursor_changed = Signal()
    """The cursor's style or emoji was chosen: show it at once."""
    effects_changed = Signal()
    """A practice effect was switched on or off: use it from the next note on."""
    motion_changed = Signal()
    """Calm motion was switched on or off: the cursor and the practice view follow."""
    verdicts_changed = Signal()
    """The colours of the practice verdicts were chosen: draw them again."""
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
        microphones: Sequence[str] = (),
    ) -> None:
        super().__init__(parent)
        self._lilypond = lilypond
        self._editor = editor
        self._device_latency = device_latency
        self._microphones = tuple(microphones)
        self._name_labels: list[tuple[QLabel, str]] = []
        """The labels that name a note, to show again when the naming system changes."""
        self._name_captions: list[tuple[QLabel, str]] = []
        """Captions with a ``{note}`` in them, and their translated text, to name it again."""
        self._effect_boxes: dict[str, QCheckBox] = {}
        self._holding = False
        """Whether changes wait for Apply or OK (see hold); otherwise they apply at once."""
        self._waiting: dict[Callable[..., object], tuple[object, ...]] = {}
        """What the program does on Apply, each with the last values it was given."""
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
        # OK, Cancel and Apply, as Windows' own settings windows: see hold().
        standard = QDialogButtonBox.StandardButton
        buttons = QDialogButtonBox(standard.Ok | standard.Cancel | standard.Apply)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self.apply_button = buttons.button(standard.Apply)
        self.apply_button.clicked.connect(lambda: self.apply())
        self.apply_button.setEnabled(False)
        body.addWidget(buttons)
        self.setLayout(body)
        self._open_wide_enough()

    def hold(self) -> None:
        """Make changes wait for Apply or OK; Cancel forgets them.

        What is chosen is kept aside (see :func:`settings.stage`), and what the program does
        about it waits too (:meth:`later`), so a large score is not laid out again at each step
        of a number. Apply greys out until something changes. Buttons that act on files there
        and then (adding a soundfont, moving the library) still take effect at once.
        """
        self._holding = True
        settings.stage(on_change=lambda: self.apply_button.setEnabled(True))

    def later(self, react: Callable[..., object]) -> Callable[..., None]:
        """``react``, to be done on Apply while changes wait; at once otherwise."""

        def run(*values: object) -> None:
            if not self._holding:
                react(*values)
                return
            self._waiting.pop(react, None)  # done once, last, with the last values given
            self._waiting[react] = values
            self.apply_button.setEnabled(True)

        return run

    def apply(self) -> None:
        """Store what was chosen and let the program show it; the window stays open."""
        if not self._holding:
            return
        settings.commit_staged()
        waiting, self._waiting = self._waiting, {}
        for react, values in waiting.items():
            react(*values)
        self.apply_button.setEnabled(False)

    def accept(self) -> None:
        """OK: apply what was chosen, then close."""
        self.apply()
        self.release()
        super().accept()

    def reject(self) -> None:
        """Cancel, Esc or the window's close button: forget what was not applied, and close."""
        self.release()
        super().reject()

    def release(self) -> None:
        """Stop holding changes back; whatever was not applied is forgotten."""
        if self._holding:
            self._holding = False
            self._waiting.clear()
            settings.discard_staged()

    def _open_wide_enough(self) -> None:
        """Open as wide as the widest page needs, where the screen has the room."""
        widest = max(self.pages.widget(i).widget().sizeHint().width() for i in range(len(PAGES)))
        wanted = widest + NAV_WIDTH + ROOM_AROUND
        screen = self.screen().availableGeometry()
        self.resize(min(max(wanted, 640), screen.width()), min(560, screen.height()))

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

    def microphone_row(self, column: Column) -> None:
        """Which microphone listens; one chosen earlier is listed even while it is away."""
        self.microphone = QComboBox()
        self.microphone.addItem(_("The same as the system"), "")
        chosen = settings.get(settings.MICROPHONE)
        absent = [chosen] if chosen and chosen not in self._microphones else []
        for name in (*self._microphones, *absent):
            self.microphone.addItem(name, name)
        self.microphone.setCurrentIndex(max(self.microphone.findData(chosen), 0))
        self.microphone.setToolTip(
            _("A microphone plugged in later is listed after the program starts again.")
        )
        self.microphone.activated.connect(
            lambda: settings.put(settings.MICROPHONE, self.microphone.currentData())
        )
        column.row(_("Microphone"), self.microphone)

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
        for label, caption in self._name_captions:
            label.setText(caption.format(note=names.display(A4)))
        self.note_names_changed.emit()

    def name_caption(self, label: QLabel, caption: str) -> None:
        """Keep a caption that names a note, to name it again when the naming system changes."""
        self._name_captions.append((label, caption))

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
        effects = chosen_effects()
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
