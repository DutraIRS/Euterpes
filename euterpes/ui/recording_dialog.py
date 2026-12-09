"""The window for recording: choose the input, the tempo and the bars, then play."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from euterpes.core.model import TimeSignature
from euterpes.core.recording import GRIDS
from euterpes.i18n import N_, _, language
from euterpes.ui.keyboard import PianoKeyboard
from euterpes.ui.practice_panel import KEYBOARD, MICROPHONE, MIDI_PREFIX

TIME_SIGNATURES = ((2, 4), (3, 4), (4, 4), (5, 4), (6, 8), (9, 8), (12, 8), (2, 2))
_GRID_NAMES = {
    Fraction(1, 8): N_("Eighth notes (1/8)"),
    Fraction(1, 16): N_("Sixteenth notes (1/16)"),
    Fraction(1, 32): N_("Thirty-second notes (1/32)"),
}
DEFAULT_TEMPO = 80


@dataclass(frozen=True, slots=True)
class RecordingOptions:
    """What the window asks for.

    Attributes:
        source: :data:`KEYBOARD`, :data:`MICROPHONE` or a MIDI port with its prefix.
        tempo: Crotchets a minute.
        time: The time signature.
        metronome: Whether to click while recording.
        count_in: Whole bars of clicks before the first bar.
        grid: The note value positions are rounded to.
    """

    source: str
    tempo: int
    time: TimeSignature
    metronome: bool
    count_in: int
    grid: Fraction


class RecordingDialog(QDialog):
    """Choices for a recording, a Start and Stop button, and an on-screen keyboard to play."""

    start_clicked = Signal()
    stop_clicked = Signal()
    refresh_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Record into notation"))
        self.keyboard = PianoKeyboard()
        self._input = QComboBox()
        self._tempo = QSpinBox()
        self._tempo.setRange(30, 240)
        self._tempo.setValue(DEFAULT_TEMPO)
        self._time = QComboBox()
        for upper, lower in TIME_SIGNATURES:
            self._time.addItem(f"{upper}/{lower}", (upper, lower))
        self._time.setCurrentIndex(TIME_SIGNATURES.index((4, 4)))
        self._metronome = QCheckBox(_("Metronome"))
        self._metronome.setChecked(True)
        self._count_in = QSpinBox()
        self._count_in.setRange(0, 4)
        self._count_in.setValue(1)
        self._count_in.setSuffix(_(" bar(s) count-in"))
        self._grid = QComboBox()
        for grid in GRIDS:
            self._grid.addItem(_(_GRID_NAMES[grid]), grid)
        self._grid.setCurrentIndex(GRIDS.index(Fraction(1, 16)))
        self._status = QLabel(_("Choose how to play, then press Start."))
        self._status.setWordWrap(True)
        self._status.setProperty("role", "caption")
        self._start = QPushButton(_("Start"))
        self._stop = QPushButton(_("Stop and make the score"))
        self._stop.setEnabled(False)
        self._build()
        self._start.clicked.connect(self.start_clicked)
        self._stop.clicked.connect(self.stop_clicked)
        self._metronome.toggled.connect(self._count_in.setEnabled)

    def _build(self) -> None:
        refresh = QPushButton(_("Look for keyboards"))
        refresh.clicked.connect(self.refresh_clicked)
        form = QFormLayout()
        row = QHBoxLayout()
        row.addWidget(self._input, 1)
        row.addWidget(refresh)
        form.addRow(_("Play with"), row)
        form.addRow(_("Tempo (quarter notes a minute)"), self._tempo)
        form.addRow(_("Time signature"), self._time)
        form.addRow(_("Round rhythm to"), self._grid)
        form.addRow(self._metronome, self._count_in)
        privacy = QLabel(
            _(
                "The microphone is analysed as you play and never recorded. Notes are kept "
                "in memory until you save the score."
            )
        )
        privacy.setWordWrap(True)
        privacy.setProperty("role", "caption")
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self._start)
        buttons.addWidget(self._stop)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self._status)
        layout.addWidget(self.keyboard)
        layout.addWidget(privacy)
        layout.addLayout(buttons)
        self.setMinimumWidth(560)

    def set_inputs(self, midi_ports: list[str]) -> None:
        """Offer the on-screen keys, these MIDI keyboards and the microphone."""
        keep = self._input.currentData()
        self._input.clear()
        self._input.addItem(_("On-screen and computer keys"), KEYBOARD)
        for name in midi_ports:
            self._input.addItem(_("MIDI: {name}").format(name=name), MIDI_PREFIX + name)
        self._input.addItem(_("Microphone (one voice)"), MICROPHONE)
        self._input.setCurrentIndex(max(self._input.findData(keep), 0))

    def options(self) -> RecordingOptions:
        """The choices made now."""
        upper, lower = self._time.currentData()
        return RecordingOptions(
            str(self._input.currentData() or KEYBOARD),
            self._tempo.value(),
            TimeSignature(upper, lower),
            self._metronome.isChecked(),
            self._count_in.value(),
            self._grid.currentData(),
        )

    @staticmethod
    def grid_name(grid: Fraction) -> str:
        """A grid's name in the user's language, inside a sentence: ``sixteenth notes (1/16)``.

        Its first letter is made small, except in German, where a noun keeps its capital.
        """
        name = _(_GRID_NAMES[grid])
        return name if language() == "de" else name[:1].lower() + name[1:]

    def set_running(self, running: bool) -> None:
        """Switch between choosing and recording."""
        self._start.setEnabled(not running)
        self._stop.setEnabled(running)
        for widget in (self._input, self._tempo, self._time, self._grid, self._metronome):
            widget.setEnabled(not running)
        self._count_in.setEnabled(not running and self._metronome.isChecked())
        if running:
            self.keyboard.setFocus()

    def offer_score(self) -> None:
        """A score was recorded and not opened: Stop and make the score offers it again."""
        self._stop.setEnabled(True)
        self.show_status(self._stop.text())

    def show_status(self, text: str) -> None:
        """Say what is happening."""
        self._status.setText(text)
