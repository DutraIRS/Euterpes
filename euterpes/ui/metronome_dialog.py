"""The stand-alone metronome: a tempo, beats per bar, start and stop, and tap tempo."""

from __future__ import annotations

import time

from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QWidget,
)

from euterpes import settings
from euterpes.core.metronome import TapTempo
from euterpes.i18n import _
from euterpes.services.player import Player


class MetronomeDialog(QDialog):
    """Runs the player's stand-alone metronome."""

    def __init__(self, player: Player, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Metronome"))
        self._player = player
        self._taps = TapTempo()
        self._tempo = QSpinBox()
        self._beats = QSpinBox()
        self._start = QPushButton(_("Start"))
        self._tap = QPushButton(_("Tap"))
        self._build()

    def _build(self) -> None:
        self._tempo.setRange(20, 320)
        self._tempo.setValue(settings.get(settings.PULSE_PER_MINUTE))
        self._tempo.setSuffix(_(" beats a minute"))
        self._beats.setRange(1, 12)
        self._beats.setValue(settings.get(settings.PULSE_BEATS))
        self._tap.setToolTip(_("Tap at the tempo you want"))
        grid = QGridLayout(self)
        grid.addWidget(QLabel(_("Tempo")), 0, 0)
        grid.addWidget(self._tempo, 0, 1)
        grid.addWidget(QLabel(_("Beats per bar")), 1, 0)
        grid.addWidget(self._beats, 1, 1)
        grid.addWidget(self._tap, 2, 0)
        grid.addWidget(self._start, 2, 1)
        self._start.clicked.connect(self._toggle)
        self._tap.clicked.connect(self._on_tap)
        self._tempo.valueChanged.connect(self._restart)
        self._beats.valueChanged.connect(self._restart)

    def _toggle(self) -> None:
        if self._player.pulse_running:
            self._player.stop_pulse()
        else:
            self._player.start_pulse(self._tempo.value(), self._beats.value())
            settings.put(settings.PULSE_PER_MINUTE, self._tempo.value())
            settings.put(settings.PULSE_BEATS, self._beats.value())
        self._start.setText(_("Stop") if self._player.pulse_running else _("Start"))

    def _restart(self) -> None:
        if self._player.pulse_running:
            self._player.start_pulse(self._tempo.value(), self._beats.value())

    def _on_tap(self) -> None:
        tempo = self._taps.tap(time.monotonic())
        if tempo is not None:
            self._tempo.setValue(round(tempo))

    def done(self, result: int) -> None:
        """Closing the dialog stops the metronome."""
        self._player.stop_pulse()
        self._start.setText(_("Start"))
        super().done(result)
