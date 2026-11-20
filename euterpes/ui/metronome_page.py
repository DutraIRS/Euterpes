"""The metronome page: a swinging pendulum, the tempo with its Italian name, and tap tempo."""

from __future__ import annotations

import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.core.metronome import TapTempo
from euterpes.i18n import _
from euterpes.services.player import Player
from euterpes.ui.pendulum import PendulumView

SLOWEST, FASTEST = 30, 250
MARKINGS = (
    (40, "Grave"),
    (60, "Largo"),
    (66, "Larghetto"),
    (76, "Adagio"),
    (108, "Andante"),
    (120, "Moderato"),
    (156, "Allegro"),
    (176, "Vivace"),
    (200, "Presto"),
)


def marking(per_minute: float) -> str:
    """The Italian tempo word musicians use for a tempo, such as ``Andante``."""
    return next((name for limit, name in MARKINGS if per_minute < limit), "Prestissimo")


class MetronomePage(QWidget):
    """Runs the player's stand-alone metronome and shows its pendulum."""

    def __init__(self, player: Player, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self._player = player
        self._taps = TapTempo()
        self.pendulum = PendulumView()
        self._number = QLabel()
        self._word = QLabel()
        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._beats = QSpinBox()
        self._start = QPushButton(_("Start"))
        self._build()
        self._set_tempo(settings.get(settings.PULSE_PER_MINUTE))

    def _build(self) -> None:
        column = QVBoxLayout(self)
        column.setContentsMargins(24, 18, 24, 18)
        title = QLabel(_("Metronome"))
        title.setProperty("role", "title")
        column.addWidget(title)
        column.addWidget(self.pendulum, 1)
        self._number.setProperty("role", "hero")
        self._word.setProperty("role", "secondary")
        for label in (self._number, self._word):
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            column.addWidget(label)
        tempo = QHBoxLayout()
        slower, faster = QPushButton("−"), QPushButton("+")
        slower.setToolTip(_("Slower"))
        faster.setToolTip(_("Faster"))
        slower.clicked.connect(lambda: self._set_tempo(self._slider.value() - 1))
        faster.clicked.connect(lambda: self._set_tempo(self._slider.value() + 1))
        self._slider.setRange(SLOWEST, FASTEST)
        self._slider.valueChanged.connect(self._set_tempo)
        tempo.addWidget(slower)
        tempo.addWidget(self._slider, 1)
        tempo.addWidget(faster)
        column.addLayout(tempo)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(QLabel(_("Beats per bar")))
        self._beats.setRange(1, 12)
        self._beats.setValue(settings.get(settings.PULSE_BEATS))
        self._beats.valueChanged.connect(self._beats_changed)
        row.addWidget(self._beats)
        tap = QPushButton(_("Tap"))
        tap.setToolTip(_("Tap at the tempo you want"))
        tap.clicked.connect(self._tap)
        row.addWidget(tap)
        self._start.setProperty("accent", True)
        self._start.clicked.connect(self.toggle)
        row.addWidget(self._start)
        row.addStretch(1)
        column.addLayout(row)
        self.pendulum.dragged.connect(self._dragged)
        self.pendulum.released.connect(self._released)

    def _dragged(self, tempo: float) -> None:
        """A held stick: the metronome starts and follows the tempo it is dragged to."""
        self._set_tempo(int(tempo))
        if not self._player.pulse_running:
            self.toggle()

    def _released(self, tempo: float) -> None:
        """A stick let go: the tempo it was dragged to is kept."""
        self._set_tempo(int(tempo))

    @property
    def per_minute(self) -> int:
        """The tempo in beats a minute."""
        return self._slider.value()

    def _set_tempo(self, per_minute: int) -> None:
        per_minute = min(max(int(per_minute), SLOWEST), FASTEST)
        if self._slider.value() != per_minute:
            self._slider.setValue(per_minute)
            return
        self._number.setText(_("{tempo} a minute").format(tempo=per_minute))
        self._word.setText(marking(per_minute))
        settings.put(settings.PULSE_PER_MINUTE, per_minute)
        self._restart()

    def _beats_changed(self, beats: int) -> None:
        settings.put(settings.PULSE_BEATS, beats)
        self._restart()

    def _restart(self) -> None:
        if self._player.pulse_running:
            self._player.start_pulse(self.per_minute, self._beats.value())

    def _tap(self) -> None:
        tempo = self._taps.tap(time.monotonic())
        if tempo is not None:
            self._set_tempo(round(tempo))

    def toggle(self) -> None:
        """Start the metronome, or stop it."""
        if self._player.pulse_running:
            self._player.stop_pulse()
        else:
            self._player.start_pulse(self.per_minute, self._beats.value())
        self._start.setText(_("Stop") if self._player.pulse_running else _("Start"))

    def stop(self) -> None:
        """Stop the metronome if it runs."""
        self._player.stop_pulse()
        self._start.setText(_("Start"))

    def refresh(self) -> None:
        """Move the pendulum to where the metronome is now."""
        swing = self._player.swing() if self._player.pulse_running else None
        self.pendulum.set_swing(swing, self.per_minute)
