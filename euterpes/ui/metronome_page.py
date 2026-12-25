"""The metronome page: the one metronome of the program.

There is one switch, here (Start and Stop) and on the bottom bar's metronome button alike:
turning it off anywhere turns it off everywhere. While it is on, the metronome clicks along
with the score when the score plays, at the score's tempo and in its metre, and ticks on its
own at this page's tempo when the score does not play. It is off at every start. The page also
holds the pendulum (drag its stick to start and set the tempo), the tempo's Italian name, tap
tempo, beats per bar, and the bars of count-in before the score.
"""

from __future__ import annotations

import time

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QStyle,
    QStyleOptionSlider,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.core.metronome import LONGEST_COUNT_IN, TapTempo
from euterpes.i18n import _, n_
from euterpes.services.player import Player
from euterpes.ui.beat_views import VIEWS, BallView, BarView, BeatView, CircleView, PolygonView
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


class JumpSlider(QSlider):
    """A horizontal slider where a click anywhere on the groove jumps straight to that position."""

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 - Qt's name
        """Move the handle under a click on the groove, then drag it from there."""
        if event.button() == Qt.MouseButton.LeftButton:
            opt = QStyleOptionSlider()
            self.initStyleOption(opt)
            style = self.style()
            handle = style.subControlRect(
                QStyle.ComplexControl.CC_Slider, opt, QStyle.SubControl.SC_SliderHandle, self
            )
            if not handle.contains(event.position().toPoint()):
                groove = style.subControlRect(
                    QStyle.ComplexControl.CC_Slider, opt, QStyle.SubControl.SC_SliderGroove, self
                )
                pos = event.position().x()
                half = handle.width() / 2.0
                available = groove.width() - handle.width()
                fraction = (pos - groove.left() - half) / available if available > 0 else 0.0
                clamped = min(max(fraction, 0.0), 1.0)
                val = round(self.minimum() + clamped * (self.maximum() - self.minimum()))
                self.setValue(val)
        super().mousePressEvent(event)


class MetronomePage(QWidget):
    """Runs the player's stand-alone metronome, shows its pendulum, and sets the score's clicks."""

    switched = Signal(bool)
    """The one metronome was switched on or off, from this page or by :meth:`set_on`."""

    count_in_changed = Signal(int)
    """Bars of clicks before the music when the score plays from the top."""

    def __init__(self, player: Player, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self._player = player
        self._taps = TapTempo()
        self.pendulum = PendulumView()
        self.views: dict[str, BeatView] = {
            "bar": BarView(),
            "ball": BallView(),
            "circle": CircleView(),
            "polygon": PolygonView(),
        }
        self._shown = QStackedWidget()
        self._view = QComboBox()
        self._number = QLabel()
        self._word = QLabel()
        self._slider = JumpSlider(Qt.Orientation.Horizontal)
        self._beats = QSpinBox()
        self._start = QPushButton(_("Start"))
        self._count_in = QSpinBox()
        self._on = False
        self._was_playing = False
        self._build()
        self._set_tempo(settings.get(settings.PULSE_PER_MINUTE))

    def _build(self) -> None:
        column = QVBoxLayout(self)
        column.setContentsMargins(24, 18, 24, 18)
        title = QLabel(_("Metronome"))
        title.setProperty("role", "title")
        column.addWidget(title)
        self._shown.addWidget(self.pendulum)
        for view in self.views.values():
            self._shown.addWidget(view)
        column.addWidget(self._shown, 1)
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
        self.pendulum.stopped.connect(self.stop)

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
        row.addWidget(QLabel(_("View")))
        for key, name in VIEWS.items():
            self._view.addItem(_(name), key)
        self._view.setAccessibleName(_("How the beat is shown"))
        self._view.currentIndexChanged.connect(self._view_chosen)
        self._view.setCurrentIndex(max(self._view.findData(settings.get(settings.PULSE_VIEW)), 0))
        self._view_chosen()
        row.addWidget(self._view)
        tap = QPushButton(_("Tap"))
        tap.setToolTip(_("Tap at the tempo you want"))
        tap.clicked.connect(self._tap)
        row.addWidget(tap)
        self._start.setProperty("accent", True)
        self._start.clicked.connect(self.toggle)
        row.addWidget(self._start)
        row.addStretch(1)
        return row

    def _score_row(self) -> QVBoxLayout:
        """The count-in before the score, and what the metronome does while it plays."""
        column = QVBoxLayout()
        row = QHBoxLayout()
        row.addStretch(1)
        count_label = QLabel(_("Count-in before the score starts:"))
        count_label.setBuddy(self._count_in)
        row.addWidget(count_label)
        self._count_in.setRange(0, LONGEST_COUNT_IN)
        self._count_in.setSpecialValueText(_("Off"))
        self._count_in.setMinimumWidth(110)
        self._count_in.setToolTip(
            _("Press Play and the metronome clicks this many bars first, then the music starts")
        )
        self._count_in.valueChanged.connect(self._count_in_edited)
        self._count_in_suffix(self._count_in.value())
        row.addWidget(self._count_in)
        row.addStretch(1)
        column.addLayout(row)
        note = QLabel(_("While the score plays, the metronome clicks at the score's tempo."))
        note.setProperty("role", "secondary")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(note)
        return column

    def _count_in_suffix(self, bars: int) -> None:
        """Say "bar" or "bars" after the number."""
        self._count_in.setSuffix(" " + n_("bar", "bars", bars))

    def _count_in_edited(self, bars: int) -> None:
        self._count_in_suffix(bars)
        self.count_in_changed.emit(bars)

    def show_count_in(self, bars: int) -> None:
        """Show the stored bars of count-in, without a signal."""
        self._count_in.blockSignals(True)
        self._count_in.setValue(bars)
        self._count_in.blockSignals(False)
        self._count_in_suffix(bars)

    @property
    def start_button(self) -> QWidget:
        """The Start and Stop button, for the adventure to point at."""
        return self._start

    # The stand-alone metronome -----------------------------------------------------------

    def _dragged(self, tempo: float) -> None:
        """A held stick shows the tempo it is dragged to; it clicks only once let go.

        Taking hold of a stick that swings silences it: a held stick does not beat (C14).
        """
        if self._player.pulse_running:
            self._player.stop_pulse()
        self._set_tempo(int(tempo))

    def _released(self, tempo: float) -> None:
        """A stick let go: the metronome starts at that tempo, the swing from where it was."""
        self._set_tempo(int(tempo))
        if not self._on:
            self.set_on(True)
        elif not self._player.playing and not self._player.pulse_running:
            self._player.start_pulse(self.per_minute, self._beats.value())

    @property
    def per_minute(self) -> int:
        """The tempo in beats a minute."""
        return self._slider.value()

    @property
    def beats_per_bar(self) -> int:
        """The beats in a bar of the metronome on its own."""
        return self._beats.value()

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

    @property
    def on(self) -> bool:
        """Whether the metronome is switched on."""
        return self._on

    def set_on(self, on: bool) -> None:
        """Switch the one metronome: with the score while it plays, on its own otherwise."""
        changed = on != self._on
        self._on = on
        self._player.set_metronome(on)
        if not on:
            self._player.stop_pulse()
        elif not self._player.playing and not self._player.pulse_running:
            self._player.start_pulse(self.per_minute, self._beats.value())
        self._show_running()
        if changed:
            self.switched.emit(on)

    def toggle(self) -> None:
        """Start the metronome, or stop it."""
        self.set_on(not self._on)

    def stop(self) -> None:
        """Stop the metronome if it runs."""
        self.set_on(False)

    def follow(self, playing: bool) -> None:
        """Called on every tick: when the score stops playing, a metronome left on ticks alone."""
        if self._on and self._was_playing and not playing and not self._player.pulse_running:
            self._player.start_pulse(self.per_minute, self._beats.value())
        self._was_playing = playing

    def _show_running(self) -> None:
        text = _("Stop") if self._on else _("Start")
        if self._start.text() != text:
            self._start.setText(text)

    def showEvent(self, event) -> None:  # noqa: N802 - Qt's name
        """Come back showing whether the metronome still runs."""
        self._show_running()
        super().showEvent(event)

    @property
    def view(self) -> str:
        """How the beat is shown: a key of :data:`~euterpes.ui.beat_views.VIEWS`."""
        return self._view.currentData() or "pendulum"

    def choose_view(self, key: str) -> None:
        """Show the beat another way."""
        self._view.setCurrentIndex(max(self._view.findData(key), 0))

    def _view_chosen(self) -> None:
        settings.put(settings.PULSE_VIEW, self.view)
        self._shown.setCurrentWidget(self.views.get(self.view, self.pendulum))
        self.refresh()

    def refresh(self) -> None:
        """Move the pendulum, or the view shown, to where the metronome is now."""
        swing = self._player.swing() if self._on else None
        self.pendulum.set_swing(swing, self.per_minute)
        if self.view in self.views:
            self.views[self.view].set_swing(swing, self._beats.value())
        self._show_running()
