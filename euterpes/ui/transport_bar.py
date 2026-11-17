"""The transport bar: play, stop, tempo, metronome, count-in and constant-speed layout.

Only widgets and signals: the bar knows nothing about the player it drives.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QWidget,
)

from euterpes.i18n import _


class TransportBar(QWidget):
    """The row of playback controls under the score."""

    play_pause = Signal()
    stop = Signal()
    tempo_changed = Signal(int)
    """The tempo in per cent of the written tempo."""
    metronome_toggled = Signal(bool)
    count_in_changed = Signal(int)
    constant_speed_toggled = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._play = QPushButton(_("Play"))
        self._stop = QPushButton(_("Stop"))
        self._tempo = QSpinBox()
        self._metronome = QCheckBox(_("Metronome"))
        self._count_in = QSpinBox()
        self._constant = QCheckBox(_("Constant speed"))
        self._where = QLabel()
        self._build()
        self._connect()

    def _build(self) -> None:
        self._play.setToolTip(_("Play or pause (Ctrl+Space)"))
        self._stop.setToolTip(_("Stop and go back to the start (Ctrl+.)"))
        self._tempo.setRange(25, 200)
        self._tempo.setSingleStep(5)
        self._tempo.setValue(100)
        self._tempo.setSuffix(" %")
        self._tempo.setToolTip(_("Tempo, in per cent of the written tempo"))
        self._count_in.setRange(0, 4)
        self._count_in.setSuffix(_(" bar(s) count-in"))
        self._constant.setToolTip(_("Space the notes by time, so the cursor moves at one speed"))
        row = QHBoxLayout(self)
        row.setContentsMargins(8, 4, 8, 4)
        for widget in (self._play, self._stop, QLabel(_("Tempo")), self._tempo):
            row.addWidget(widget)
        row.addSpacing(12)
        for widget in (self._metronome, self._count_in, self._constant):
            row.addWidget(widget)
        row.addStretch(1)
        row.addWidget(self._where)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    def _connect(self) -> None:
        self._play.clicked.connect(self.play_pause)
        self._stop.clicked.connect(self.stop)
        self._tempo.valueChanged.connect(self.tempo_changed)
        self._metronome.toggled.connect(self.metronome_toggled)
        self._count_in.valueChanged.connect(self.count_in_changed)
        self._constant.toggled.connect(self.constant_speed_toggled)

    def show_state(self, playing: bool, where: str) -> None:
        """Label the play button for the state, and show where playback is."""
        self._play.setText(_("Pause") if playing else _("Play"))
        self._where.setText(where)

    def set_options(self, metronome: bool, count_in: int, constant: bool) -> None:
        """Show stored options without emitting signals for them."""
        for widget, value in ((self._metronome, metronome), (self._constant, constant)):
            widget.blockSignals(True)
            widget.setChecked(value)
            widget.blockSignals(False)
        self._count_in.blockSignals(True)
        self._count_in.setValue(count_in)
        self._count_in.blockSignals(False)
