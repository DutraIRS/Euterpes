"""The delay calibration: tap along with the clicks, and the input delay is measured."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.core.practice import Calibration
from euterpes.core.practice.calibration import MIN_TAPS
from euterpes.i18n import _
from euterpes.services.player import Player

QPM = 100.0
"""The tempo of the calibration clicks, in crotchets a minute."""

LEAD_IN = 0.6
"""Seconds before the first counted click: one click of the pulse, not counted."""

TAPS_WANTED = MIN_TAPS
"""How many counted taps end the run."""

CLICKS = tuple(LEAD_IN + number * 0.6 for number in range(16))
"""When the clicks are counted, in seconds from the first: more than the taps wanted, for those
who miss a few."""

TAIL = 1.5
"""Seconds of clicks past the last tap before the run is given up."""

DONE_MESSAGE_MS = 2500
"""How long the result is shown before the dialog closes itself."""

TICK_MS = 100
"""How often the dialog looks at the clock."""


class CalibrationDialog(QDialog):
    """Measures the input delay: click, tap, click, tap, and the median distance is kept.

    :meth:`start` sounds the clicks and :meth:`tap` records each tap; both are called with
    the player's clock, so a test can drive the whole run with a fake clock. The measured
    delay goes to the settings and to :attr:`measured`, and the dialog closes itself once
    the result has been read.
    """

    measured = Signal(int)
    """The measured input delay in milliseconds."""

    def __init__(self, player: Player, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(_("Measure the input delay"))
        self.setModal(True)
        self._player = player
        self._state = Calibration(CLICKS)
        self._deadline = float("inf")
        self._done_at: float | None = None
        self._text = QLabel(_("Tap any note in time with the clicks."))
        self._text.setProperty("role", "caption")
        self._text.setWordWrap(True)
        self._text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._progress = QProgressBar()
        self._progress.setRange(0, TAPS_WANTED)
        self._progress.setTextVisible(False)
        self._tap = QPushButton(_("Tap"))
        self._again = QPushButton(_("Try again"))
        self._again.setVisible(False)
        self._close = QPushButton(_("Close"))
        self._timer = QTimer(self)
        self._timer.setInterval(TICK_MS)
        self._build()
        self._connect()

    def _build(self) -> None:
        title = QLabel(_("Measure the input delay"))
        title.setProperty("role", "heading")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(self._tap)
        row.addWidget(self._again)
        row.addStretch(1)
        column = QVBoxLayout(self)
        column.addWidget(title)
        column.addWidget(self._text)
        column.addWidget(self._progress)
        column.addLayout(row)
        column.addWidget(self._close)
        self._tap.setFocus()

    def _connect(self) -> None:
        self._tap.clicked.connect(lambda _checked=False: self.tap())  # a tap is timed now
        self._again.clicked.connect(self.start)
        self._close.clicked.connect(self.reject)
        self.finished.connect(self._went)
        self._timer.timeout.connect(self._tick)

    def _went(self) -> None:
        """Stop the clicks when the dialog goes, whatever closed it."""
        self._timer.stop()
        self._player.stop_pulse()

    def start(self) -> None:
        """Sound the clicks from now; the player stands alone while they last."""
        self._player.pause()
        self._player.start_pulse(QPM, 4)
        self._state = Calibration(CLICKS)
        self._begin = self._player.now() + 0.05
        self._deadline = self._begin + self._state.clicks[-1] + TAIL
        self._done_at = None
        self._again.setVisible(False)
        self._text.setText(_("Tap any note in time with the clicks."))
        self._progress.setValue(0)
        self._timer.start()

    def tap(self, at: float | None = None) -> None:
        """Record a tap: from the button, a key press or a MIDI note."""
        if not self._player.pulse_running or self._done_at is not None:
            return
        when = self._player.now() if at is None else at
        self._state.tap(when - self._begin)
        self._progress.setValue(min(self._state.counted, TAPS_WANTED))
        if self._state.ready:
            self._finish()

    def _finish(self) -> None:
        delay = round((self._state.measure() or 0.0) * 1000)
        settings.put(settings.PRACTICE_DELAY_MS, delay)
        self._player.stop_pulse()
        self._done_at = self._player.now()
        self._text.setText(_("Input delay: {ms} ms. It is set for practicing.").format(ms=delay))
        self.measured.emit(delay)

    def _tick(self) -> None:
        now = self._player.now()
        if self._done_at is not None:
            if now - self._done_at >= DONE_MESSAGE_MS / 1000:
                self._timer.stop()
                self.accept()
        elif now > self._deadline:
            self._player.stop_pulse()
            self._timer.stop()
            self._text.setText(_("Too few taps were counted."))
            self._again.setVisible(True)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 - Qt's name
        """Any key counts as a tap; Escape closes."""
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        self.tap()
