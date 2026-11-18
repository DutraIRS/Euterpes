"""Options: the look of the program, the editor, practice and updates."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from euterpes import APP_NAME, settings
from euterpes.adapters.lilypond import LilyPondAdapter
from euterpes.i18n import _
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.lilypond_options import LilyPondOptions
from euterpes.ui.sound_options import SoundOptions
from euterpes.ui.theme import SCORE_THEMES, THEMES


class OptionsDialog(QDialog):
    """Changes take effect at once and are kept."""

    theme_changed = Signal(str)
    score_theme_changed = Signal(str)
    font_size_changed = Signal(int)

    def __init__(
        self,
        parent: QWidget | None = None,
        lilypond: LilyPondAdapter | None = None,
        editor: LilyPondEditor | None = None,
    ) -> None:
        super().__init__(parent)
        self._lilypond = lilypond
        self._editor: LilyPondEditor | None = None
        self.setWindowTitle(_("Options"))
        self.setMinimumWidth(420)
        self.theme = QComboBox()
        self.score_theme = QComboBox()
        self.font_size = QSpinBox()
        self.delay = QSpinBox()
        self.pendulum = QCheckBox(_("Swing a pendulum while the music clicks"))
        self.wrap = QCheckBox(_("Break long lines in the editor at the window's edge"))
        self.updates = QCheckBox(_("Check for updates at startup"))
        self._editor: LilyPondEditor | None = None
        self._editor = editor
        self._build()

    def _build(self) -> None:
        for value, name in THEMES.items():
            self.theme.addItem(_(name), value)
        self.theme.setCurrentIndex(max(self.theme.findData(settings.get(settings.THEME)), 0))
        self.theme.currentIndexChanged.connect(self._theme_chosen)
        for value, name in SCORE_THEMES.items():
            self.score_theme.addItem(_(name), value)
        self.score_theme.setCurrentIndex(
            max(self.score_theme.findData(settings.get(settings.SCORE_THEME)), 0)
        )
        self.score_theme.currentIndexChanged.connect(self._score_theme_chosen)
        self.font_size.setRange(8, 28)
        self.font_size.setSuffix(" pt")
        self.font_size.setValue(settings.get(settings.EDITOR_FONT_SIZE))
        self.font_size.valueChanged.connect(self._font_size_chosen)
        self.delay.setRange(0, 400)
        self.delay.setSuffix(" ms")
        self.delay.setValue(settings.get(settings.PRACTICE_DELAY_MS))
        self.delay.setToolTip(_("Raise it when notes played on time count as late."))
        self.delay.valueChanged.connect(lambda ms: settings.put(settings.PRACTICE_DELAY_MS, ms))
        self.pendulum.setChecked(settings.get(settings.SHOW_PENDULUM))
        self.pendulum.toggled.connect(lambda on: settings.put(settings.SHOW_PENDULUM, on))
        self.wrap.setChecked(settings.get(settings.EDITOR_WRAP))
        self.wrap.toggled.connect(self._wrap_chosen)
        self.updates.setChecked(settings.get(settings.UPDATE_CHECK))
        self.updates.toggled.connect(lambda on: settings.put(settings.UPDATE_CHECK, on))
        form = QFormLayout()
        form.addRow(_("Theme"), self.theme)
        form.addRow(_("Theme of the score"), self.score_theme)
        form.addRow(_("Text size of the editor"), self.font_size)
        form.addRow(_("Input delay when practising"), self.delay)
        form.addRow("", self.pendulum)
        form.addRow("", self.wrap)
        form.addRow("", self.updates)
        privacy = QLabel(
            _("{name} keeps your scores and settings on this computer.").format(name=APP_NAME)
            + " "
            + _("The microphone opens only while the tuner or practice listens; nothing is kept.")
        )
        privacy.setWordWrap(True)
        privacy.setProperty("role", "caption")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        column = QVBoxLayout(self)
        column.addLayout(form)
        self.sound = SoundOptions()
        column.addWidget(self.sound)
        if self._lilypond is not None:
            self.lilypond = LilyPondOptions(self._lilypond)
            column.addWidget(self.lilypond)
        column.addWidget(privacy)
        column.addWidget(buttons)

    def _theme_chosen(self) -> None:
        value = str(self.theme.currentData())
        settings.put(settings.THEME, value)
        self.theme_changed.emit(value)

    def _score_theme_chosen(self) -> None:
        value = str(self.score_theme.currentData())
        settings.put(settings.SCORE_THEME, value)
        self.score_theme_changed.emit(value)

    def _font_size_chosen(self, size: int) -> None:
        settings.put(settings.EDITOR_FONT_SIZE, size)
        self.font_size_changed.emit(size)

    def _wrap_chosen(self, on: bool) -> None:
        settings.put(settings.EDITOR_WRAP, on)
        if self._editor is not None:
            self._editor.set_wrap(on)
