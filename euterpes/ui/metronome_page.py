"""The metronome page: the one metronome of the program.

A swinging pendulum, the tempo with its Italian name and tap tempo run the stand-alone
metronome. Below them, the clicks that go with the score: a click along with the music and the
bars of count-in before it. The metronome button in the bottom bar only opens this page.
"""

from __future__ import annotations

import time

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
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
from euterpes.ui.pendulum import FASTEST, SLOWEST, PendulumView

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
    """Runs the player's stand-alone metronome, shows its pendulum, and sets the score's clicks."""

    click_toggled = Signal(bool)
    """Whether the score should click along with the music when it plays."""

    count_in_changed = Signal(int)
    """Bars of clicks before the music when the score plays from the top."""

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
        self._click = QCheckBox(_("Click along with the music"))
        self._count_in = QSpinBox()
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
        column.addLayout(self._tempo_row())
        column.addLayout(self._running_row())
        column.addSpacing(10)
        column.addLayout(self._score_row())
        self.pendulum.dragged.connect(self._dragged)
        self.pendulum.released.connect(self._released)

    def _tempo_row(self) -> QHBoxLayout:
        tempo = QHBoxLayout()
        slower, faster = QPushButton("−"), QPushButton("+")
        slower.setToolTip(_("Slower"))
        faster.setToolTip(_("Faster"))
        slower.setAccessibleName(_("Slower"))
        faster.setAccessibleName(_("Faster"))
        slower.clicked.connect(lambda: self._set_tempo(self._slider.value() - 1))
        faster.clicked.connect(lambda: self._set_tempo(self._slider.value() + 1))
        self._slider.setRange(int(SLOWEST), int(FASTEST))
        self._slider.setAccessibleName(_("Tempo"))
        self._slider.valueChanged.connect(self._set_tempo)
        tempo.addWidget(slower)
        tempo.addWidget(self._slider, 1)
        tempo.addWidget(faster)
        return tempo

    def _running_row(self) -> QHBoxLayout:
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
        return row

    def _score_row(self) -> QHBoxLayout:
        """The clicks of the score: along with the music, and before it."""
        row = QHBoxLayout()
        row.addStretch(1)
        heading = QLabel(_("With the score:"))
        heading.setProperty("role", "subtitle")
        row.addWidget(heading)
        row.addSpacing(6)
        self._click.setToolTip(
            _("Click on every beat while the score plays, at its tempo and in its metre")
        )
        self._click.toggled.connect(self.click_toggled)
        row.addWidget(self._click)
        row.addSpacing(12)
        self._count_in.setRange(0, 4)
        self._count_in.setPrefix(_("Count-in "))
        self._count_in.setSuffix(_(" bars"))
        self._count_in.setToolTip(_("Bars of clicks before the music starts"))
        self._count_in.valueChanged.connect(self.count_in_changed)
        row.addWidget(self._count_in)
        row.addStretch(1)
        return row

    def show_score_options(self, click: bool, count_in: int) -> None:
        """Show the stored clicks of the score, without emitting signals for them."""
        for widget, setter, value in (
            (self._click, self._click.setChecked, click),
            (self._count_in, self._count_in.setValue, count_in),
        ):
            widget.blockSignals(True)
            setter(value)
            widget.blockSignals(False)

    @property
    def click_box(self) -> QWidget:
        """The Click along with the music switch, for the adventure to point at."""
        return self._click

    # The stand-alone metronome -----------------------------------------------------------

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
        per_minute = min(max(int(per_minute), int(SLOWEST)), int(FASTEST))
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
        self._show_running()

    def stop(self) -> None:
        """Stop the metronome if it runs."""
        self._player.stop_pulse()
        self._show_running()

    def _show_running(self) -> None:
        """Start or Stop, as the metronome is now: playing the score stops it, for one."""
        text = _("Stop") if self._player.pulse_running else _("Start")
        if self._start.text() != text:
            self._start.setText(text)

    def showEvent(self, event) -> None:  # noqa: N802 - Qt's name
        """Come back showing whether the metronome still runs."""
        self._show_running()
        super().showEvent(event)

    def refresh(self) -> None:
        """Move the pendulum to where the metronome is now."""
        swing = self._player.swing() if self._player.pulse_running else None
        self.pendulum.set_swing(swing, self.per_minute)
        self._show_running()
