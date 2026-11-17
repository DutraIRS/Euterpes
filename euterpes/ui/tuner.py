"""The tuner: the note you play, how many cents it is off, and a needle to bring to the middle.

Sound is analysed in memory, on this computer, while the tuner listens; nothing is stored.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QFont, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.core.frames import PitchFrame
from euterpes.core.tuning import IN_TUNE_CENTS, TunerReading, reading
from euterpes.dsp.tone import ReferenceTone
from euterpes.i18n import _
from euterpes.ui import theme

SWEEP_DEGREES = 50.0
"""How far the needle leans at 50 cents."""

EASING = 0.35
"""How far the needle moves towards a new reading at each frame: steady, but quick."""

HOLD_FRAMES = 40
"""Frames of silence before the last note fades from the display."""


class TunerGauge(QWidget):
    """An arc from -50 to +50 cents with a needle, and the note in the middle."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(320, 220)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.reading: TunerReading | None = None
        self.needle = 0.0
        """The cents the needle shows, eased towards the reading."""

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 - Qt's name
        """Paint the scale, the needle and the note."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        current = theme.current()
        radius = min(self.width() / 2.2, self.height() / 1.35)
        centre = QPointF(self.width() / 2, self.height() * 0.08 + radius)
        self._scale(painter, centre, radius)
        in_tune = self.reading is not None and abs(self.needle) <= IN_TUNE_CENTS
        colour = current.q("success" if in_tune else "accent")
        if self.reading is None:
            colour = current.q("text_muted")
        angle = math.radians(max(min(self.needle, 50.0), -50.0) / 50.0 * SWEEP_DEGREES)
        tip = QPointF(
            centre.x() + radius * 0.92 * math.sin(angle),
            centre.y() - radius * 0.92 * math.cos(angle),
        )
        painter.setPen(
            QPen(colour, max(2.0, radius / 70), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        )
        painter.drawLine(centre, tip)
        painter.setBrush(colour)
        painter.drawEllipse(centre, radius / 30, radius / 30)
        self._note(painter, centre, radius, colour)
        painter.end()

    def _scale(self, painter: QPainter, centre: QPointF, radius: float) -> None:
        current = theme.current()
        box = QRectF(centre.x() - radius, centre.y() - radius, 2 * radius, 2 * radius)
        zone = QPainterPath()
        zone.arcMoveTo(box, 90 - IN_TUNE_CENTS / 50 * SWEEP_DEGREES)
        zone.arcTo(
            box, 90 - IN_TUNE_CENTS / 50 * SWEEP_DEGREES, 2 * IN_TUNE_CENTS / 50 * SWEEP_DEGREES
        )
        painter.setPen(
            QPen(current.q("success"), radius / 16, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap)
        )
        painter.drawPath(zone)
        for cents in range(-50, 51, 10):
            angle = math.radians(cents / 50 * SWEEP_DEGREES)
            inner = radius * (0.86 if cents % 50 else 0.82)
            painter.setPen(QPen(current.q("text_secondary"), 1.5 if cents else 2.5))
            painter.drawLine(
                QPointF(centre.x() + inner * math.sin(angle), centre.y() - inner * math.cos(angle)),
                QPointF(
                    centre.x() + radius * math.sin(angle), centre.y() - radius * math.cos(angle)
                ),
            )
        font = QFont()
        font.setPixelSize(max(10, int(radius / 14)))
        painter.setFont(font)
        painter.setPen(current.q("text_muted"))
        for cents, text in ((-50, "−50"), (50, "+50")):
            angle = math.radians(cents / 50 * SWEEP_DEGREES)
            spot = QPointF(
                centre.x() + radius * 1.08 * math.sin(angle),
                centre.y() - radius * 1.08 * math.cos(angle),
            )
            painter.drawText(
                QRectF(spot.x() - 30, spot.y() - 12, 60, 24), Qt.AlignmentFlag.AlignCenter, text
            )

    def _note(self, painter: QPainter, centre: QPointF, radius: float, colour) -> None:  # type: ignore[no-untyped-def]
        current = theme.current()
        name_font = QFont()
        name_font.setPixelSize(max(18, int(radius / 3.2)))
        name_font.setBold(True)
        painter.setFont(name_font)
        painter.setPen(current.q("text") if self.reading else current.q("text_muted"))
        name = f"{self.reading.name}{self.reading.octave}" if self.reading else "–"
        area = QRectF(centre.x() - radius, centre.y() - radius * 0.62, 2 * radius, radius * 0.4)
        painter.drawText(area, Qt.AlignmentFlag.AlignCenter, name)
        if self.reading is None:
            return
        detail = QFont()
        detail.setPixelSize(max(11, int(radius / 11)))
        painter.setFont(detail)
        painter.setPen(colour)
        cents = f"{self.needle:+.0f} ¢"
        painter.drawText(
            QRectF(centre.x() - radius, centre.y() - radius * 0.24, 2 * radius, radius * 0.16),
            Qt.AlignmentFlag.AlignCenter,
            f"{cents}   ·   {self.reading.frequency:.1f} Hz",
        )


class TunerPage(QWidget):
    """The gauge, a button to listen and the tuning of A4."""

    listen_toggled = Signal(bool)
    """Whether the tuner wants the microphone."""
    reference_changed = Signal(float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self.gauge = TunerGauge()
        self._listen = QPushButton(_("Listen"))
        self._reference = QDoubleSpinBox()
        self._note = QLabel()
        self._quiet = 0
        self._listening = False
        self.tone = ReferenceTone(44100)
        self._build()

    def _build(self) -> None:
        column = QVBoxLayout(self)
        column.setContentsMargins(24, 18, 24, 18)
        title = QLabel(_("Tuner"))
        title.setProperty("role", "title")
        column.addWidget(title)
        column.addWidget(self.gauge, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        self._listen.setProperty("accent", True)
        self._listen.setCheckable(True)
        self._listen.toggled.connect(self._toggled)
        row.addWidget(self._listen)
        row.addSpacing(18)
        row.addWidget(QLabel(_("A4 =")))
        self._reference.setRange(400.0, 480.0)
        self._reference.setDecimals(1)
        self._reference.setSingleStep(1.0)
        self._reference.setSuffix(" Hz")
        self._reference.setValue(settings.get(settings.TUNER_REFERENCE))
        self._reference.valueChanged.connect(self._reference_changed)
        row.addWidget(self._reference)
        row.addStretch(1)
        column.addLayout(row)
        self._note.setText(
            _("The sound is analysed on this computer while the tuner listens. Nothing is kept.")
        )
        self._note.setProperty("role", "caption")
        self._note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(self._note)

    @property
    def reference(self) -> float:
        """The frequency of A4, in hertz."""
        return self._reference.value()

    @property
    def listening(self) -> bool:
        """Whether the tuner is listening for input."""
        return self._listening

    @property
    def tone_playing(self) -> bool:
        """Whether the reference tone is playing."""
        return self.tone.playing

    def _reference_changed(self, hertz: float) -> None:
        settings.put(settings.TUNER_REFERENCE, hertz)
        self.reference_changed.emit(hertz)

    def _toggled(self, on: bool) -> None:
        self._listening = on
        self._listen.setText(_("Stop listening") if on else _("Listen"))
        if not on:
            self.show_frame(None)
        self.listen_toggled.emit(on)

    def set_listening(self, on: bool) -> None:
        """Show the button as listening or not, without asking for the microphone again."""
        self._listen.blockSignals(True)
        self._listen.setChecked(on)
        self._listen.setText(_("Stop listening") if on else _("Listen"))
        self._listen.blockSignals(False)

    def show_frame(self, frame: PitchFrame | None) -> None:
        """Show the pitch of a frame; silence keeps the last note a moment, then clears it."""
        gauge = self.gauge
        if frame is None or frame.frequency is None:
            self._quiet += 1
            if frame is None or self._quiet > HOLD_FRAMES:
                gauge.reading = None
                gauge.needle = 0.0
        else:
            self._quiet = 0
            found = reading(frame.frequency, self.reference)
            if gauge.reading is None or found.midi != gauge.reading.midi:
                gauge.needle = found.cents
            else:
                gauge.needle += (found.cents - gauge.needle) * EASING
            gauge.reading = found
        gauge.update()
