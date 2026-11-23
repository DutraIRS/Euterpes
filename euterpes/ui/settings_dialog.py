"""Options: the look of the program, the editor, practice, sound and LilyPond."""

from __future__ import annotations

from PySide6.QtCore import QSize, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from euterpes import APP_NAME, settings
from euterpes.adapters.lilypond import LilyPondAdapter
from euterpes.i18n import N_, _
from euterpes.ui import papers
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.lilypond_options import LilyPondOptions
from euterpes.ui.sound_options import SoundOptions
from euterpes.ui.theme import SCORE_THEMES, THEMES

PAGES = [
    N_("General"),
    N_("Practice"),
    N_("Sound"),
]
NAV_WIDTH = 160
NAV_ROW_HEIGHT = 34

EFFECT_LABELS = {
    "head": N_("Throb the head of the note at the cursor"),
    "halo": N_("Expanding halo ring"),
    "glow": N_("Glowing aura"),
    "sparks": N_("Flying sparks"),
    "stars": N_("Twinkling stars"),
    "hearts": N_("Floating hearts"),
}
CURSOR_STYLES = [
    ("bar", N_("Vertical bar")),
    ("dot", N_("Dot above the staff")),
    ("bounce", N_("Bouncing dot")),
    ("emoji", N_("Emoji")),
]


class OptionsDialog(QDialog):
    """Changes take effect at once and are kept. Pages on the left, content on the right."""

    theme_changed = Signal(str)
    score_theme_changed = Signal(str)
    spacing_changed = Signal()
    cursor_changed = Signal()
    """The cursor's style or emoji was chosen: show it at once."""
    """The page margin or the room between lines or staves of the score changed."""
    font_size_changed = Signal(int)

    def __init__(
        self,
        parent: QWidget | None = None,
        lilypond: LilyPondAdapter | None = None,
        editor: LilyPondEditor | None = None,
    ) -> None:
        super().__init__(parent)
        self._lilypond = lilypond
        self._editor = editor
        self.setWindowTitle(_("Options"))
        self.setMinimumSize(640, 480)
        self._build()

    def _build(self) -> None:
        self.nav = QListWidget()
        self.nav.setFixedWidth(NAV_WIDTH)
        self.nav.setAccessibleName(_("Option pages"))
        self.nav.setSpacing(1)
        self.pages = QStackedWidget()
        builders = [self._general_page, self._practice_page, self._sound_page]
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
            self.pages.addWidget(holder)
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.nav.setCurrentRow(0)
        body = QVBoxLayout()
        row = QVBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        from PySide6.QtWidgets import QHBoxLayout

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
        self.theme = QComboBox()
        for value, name in THEMES.items():
            self.theme.addItem(_(name), value)
        self.theme.setCurrentIndex(max(self.theme.findData(settings.get(settings.THEME)), 0))
        self.theme.currentIndexChanged.connect(self._theme_chosen)
        self.score_theme = QComboBox()
        for value, name in SCORE_THEMES.items():
            self.score_theme.addItem(_(name), value)
        self.score_theme.setCurrentIndex(
            max(self.score_theme.findData(settings.get(settings.SCORE_THEME)), 0)
        )
        self.score_theme.currentIndexChanged.connect(self._score_theme_chosen)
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
        self._custom_visible()
        self.margin = self._measure(settings.SCORE_MARGIN, 5.0, 50.0, 1.0, " mm")
        self.margin.setToolTip(_("The blank rim around the music on each page, and in a PDF."))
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
        self.font_size = QSpinBox()
        self.font_size.setRange(8, 28)
        self.font_size.setSuffix(" pt")
        self.font_size.setValue(settings.get(settings.EDITOR_FONT_SIZE))
        self.font_size.valueChanged.connect(self._font_size_chosen)
        self.wrap = QCheckBox(_("Break long lines in the editor at the window's edge"))
        self.wrap.setChecked(settings.get(settings.EDITOR_WRAP))
        self.wrap.toggled.connect(self._wrap_chosen)
        self.updates = QCheckBox(_("Check for updates at startup"))
        self.updates.setChecked(settings.get(settings.UPDATE_CHECK))
        self.updates.toggled.connect(lambda on: settings.put(settings.UPDATE_CHECK, on))
        form = QFormLayout()
        form.addRow(_("Theme"), self.theme)
        form.addRow(_("Theme of the score"), self.score_theme)
        form.addRow(_("Paper"), self.paper)
        form.addRow("", self.landscape)
        form.addRow(_("Custom width"), self.paper_width)
        form.addRow(_("Custom height"), self.paper_height)
        form.addRow(_("Page margins"), self.margin)
        form.addRow(_("Space between lines of music"), self.line_space)
        form.addRow(_("Space between staves"), self.staff_space)
        form.addRow(_("Space between title and subtitle"), self.title_gap)
        form.addRow(_("Space above the composer"), self.subtitle_gap)
        form.addRow(_("Text size of the editor"), self.font_size)
        lay.addLayout(form)
        lay.addWidget(self.wrap)
        lay.addWidget(self.updates)
        privacy = QLabel(
            _("{name} keeps your scores and settings on this computer.").format(name=APP_NAME)
            + " "
            + _("The microphone opens only while the tuner or practice listens; nothing is kept.")
        )
        privacy.setWordWrap(True)
        privacy.setProperty("role", "caption")
        lay.addWidget(privacy)

    def _practice_page(self, lay: QVBoxLayout) -> None:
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
        lay.addLayout(form)
        lay.addWidget(self.pendulum)
        lay.addWidget(QLabel(_("Effects")))
        self._effect_boxes: dict[str, QCheckBox] = {}
        active_effects = set(settings.get(settings.PRACTICE_EFFECTS))
        for key, label in EFFECT_LABELS.items():
            if key == "halo":
                bursts = QLabel(_("Bursting from each note you hit, as in a rhythm game:"))
                bursts.setProperty("role", "caption")
                lay.addWidget(bursts)
            box = QCheckBox(_(label))
            box.setChecked(key in active_effects)
            box.toggled.connect(lambda on, k=key: self._toggle_effect(k, on))
            self._effect_boxes[key] = box
            lay.addWidget(box)
        cursor_form = QFormLayout()
        self.cursor_style = QComboBox()
        for value, name in CURSOR_STYLES:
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
        lay.addLayout(cursor_form)

    def _sound_page(self, lay: QVBoxLayout) -> None:
        self.sound = SoundOptions()
        lay.addWidget(self.sound)
        if self._lilypond is not None:
            self.lilypond = LilyPondOptions(self._lilypond)
            lay.addWidget(self.lilypond)

    def _toggle_effect(self, key: str, on: bool) -> None:
        effects = set(settings.get(settings.PRACTICE_EFFECTS))
        effects.add(key) if on else effects.discard(key)
        settings.put(settings.PRACTICE_EFFECTS, sorted(effects))

    def _cursor_style_chosen(self) -> None:
        settings.put(settings.PRACTICE_CURSOR_STYLE, str(self.cursor_style.currentData()))
        self.cursor_changed.emit()

    def _cursor_emoji_chosen(self, text: str) -> None:
        settings.put(settings.PRACTICE_CURSOR_EMOJI, text)
        self.cursor_changed.emit()

    def _theme_chosen(self) -> None:
        value = str(self.theme.currentData())
        settings.put(settings.THEME, value)
        self.theme_changed.emit(value)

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
        self.paper_width.setVisible(custom)
        self.paper_height.setVisible(custom)

    def _font_size_chosen(self, size: int) -> None:
        settings.put(settings.EDITOR_FONT_SIZE, size)
        self.font_size_changed.emit(size)

    def _wrap_chosen(self, on: bool) -> None:
        settings.put(settings.EDITOR_WRAP, on)
        if self._editor is not None:
            self._editor.set_wrap(on)
