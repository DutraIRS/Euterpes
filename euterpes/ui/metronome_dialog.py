"""The stand-alone metronome dialog: a tempo, a metre, start and stop."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

if TYPE_CHECKING:
    from euterpes.app import Player

METRES = (("4/4", (4, 4)), ("3/4", (3, 4)), ("2/4", (2, 4)), ("6/8", (6, 8)))
"""The metres offered, in display order."""


class MetronomeDialog(QDialog):
    """A small dialog that runs the endless metronome through the app's Player."""

    def __init__(self, player: Player, parent=None) -> None:
        super().__init__(parent)
        self._player = player
        self.setWindowTitle("Metronome")
        self._bpm = QDoubleSpinBox()
        self._metre = QComboBox()
        self._start = QPushButton("Start")
        self._stop = QPushButton("Stop")
        self._build()
        self._connect()

    def _build(self) -> None:
        """Lay out tempo, metre and the two buttons."""
        self._bpm.setRange(20.0, 300.0)
        self._bpm.setValue(90.0)
        self._bpm.setDecimals(0)
        self._bpm.setSuffix(" bpm")
        for label, _value in METRES:
            self._metre.addItem(label)
        self._stop.setEnabled(False)
        row = QHBoxLayout()
        row.addWidget(QLabel("Tempo"))
        row.addWidget(self._bpm)
        row.addWidget(QLabel("Metre"))
        row.addWidget(self._metre)
        buttons = QHBoxLayout()
        buttons.addWidget(self._start)
        buttons.addWidget(self._stop)
        column = QVBoxLayout(self)
        column.addLayout(row)
        column.addLayout(buttons)

    def _connect(self) -> None:
        """Wire the buttons to the Player's standalone metronome."""
        self._start.clicked.connect(self._on_start)
        self._stop.clicked.connect(self._on_stop)

    def _on_start(self) -> None:
        """Start the endless click track at the chosen tempo and metre."""
        index = self._metre.currentIndex()
        metre = METRES[index if index >= 0 else 0][1]
        self._player.start_standalone_metronome(metre, float(self._bpm.value()))
        self._start.setEnabled(False)
        self._stop.setEnabled(True)

    def _on_stop(self) -> None:
        """Stop the click track."""
        self._player.stop_standalone_metronome()
        self._start.setEnabled(True)
        self._stop.setEnabled(False)

    def reject(self) -> None:
        """Closing the dialog stops the metronome."""
        self._on_stop()
        super().reject()
