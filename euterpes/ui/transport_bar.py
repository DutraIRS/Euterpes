"""The transport bar: play, pause, stop, tempo scale, metronome, constant speed.

Pure widgets and signals: the bar knows nothing about the transport it drives.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QPushButton,
    QSizePolicy,
    QWidget,
)


class TransportBar(QWidget):
    """The row of playback controls at the bottom of the main window."""

    play_requested = Signal()
    pause_requested = Signal()
    stop_requested = Signal()
    tempo_scale_changed = Signal(float)
    metronome_toggled = Signal(bool)
    constant_speed_toggled = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._play = QPushButton("Play")
        self._pause = QPushButton("Pause")
        self._stop = QPushButton("Stop")
        self._tempo = QDoubleSpinBox()
        self._metronome = QCheckBox("Metronome")
        self._constant = QCheckBox("Constant speed")
        self._build()
        self._connect()

    def _build(self) -> None:
        """Lay out the controls in one row."""
        self._play.setToolTip("Start or resume playback (Space is not bound yet)")
        self._tempo.setRange(0.25, 4.0)
        self._tempo.setSingleStep(0.05)
        self._tempo.setValue(1.0)
        self._tempo.setSuffix("×")
        self._tempo.setToolTip("Tempo scale: 1.0 is the written tempo")
        self._constant.setToolTip("Lay the score out at one speed for the cursor")
        row = QHBoxLayout(self)
        row.setContentsMargins(8, 4, 8, 4)
        for widget in (
            self._play,
            self._pause,
            self._stop,
            self._tempo,
            self._metronome,
            self._constant,
        ):
            row.addWidget(widget)
        row.addStretch(1)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

    def _connect(self) -> None:
        """Forward widget signals as the bar's own."""
        self._play.clicked.connect(self.play_requested)
        self._pause.clicked.connect(self.pause_requested)
        self._stop.clicked.connect(self.stop_requested)
        self._tempo.valueChanged.connect(self.tempo_scale_changed)
        self._metronome.toggled.connect(self.metronome_toggled)
        self._constant.toggled.connect(self.constant_speed_toggled)

    def set_state(self, state: str) -> None:
        """Enable and label the buttons for a transport state name."""
        playing = state == "PLAYING"
        self._play.setEnabled(not playing)
        self._pause.setEnabled(playing)
        self._stop.setEnabled(state != "STOPPED")
