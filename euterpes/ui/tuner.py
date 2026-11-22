"""The tuner: the note you play, how many cents it is off, and a needle to bring to the middle.

It can also sound the note to tune to, alone or for each string of an instrument, and compare
with that one note instead of the nearest. A chart follows the session, and a summary of each
session is kept (numbers only) to show how tuning goes over time. Sound is analysed in memory,
on this computer, while the tuner listens; no sound is stored.
"""

from __future__ import annotations

import json
import math
from datetime import date

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QFont, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.core.frames import PitchFrame
from euterpes.core.tuning import (
    IN_TUNE_CENTS,
    SHARP_NAMES,
    STRINGS,
    SessionSummary,
    TunerReading,
    TuningLog,
    frequency_of,
    note_name,
    reading,
    reading_against,
)
from euterpes.dsp.sf2 import SoundfontError
from euterpes.dsp.tone import ReferenceTone
from euterpes.i18n import N_, _
from euterpes.ui import soundfonts, theme
from euterpes.ui.tuner_charts import SessionChart, TuningChart, session_text

SWEEP_DEGREES = 50.0
"""How far the needle leans at 50 cents."""

EASING = 0.35
"""How far the needle moves towards a new reading at each frame: steady, but quick."""

HOLD_FRAMES = 40
"""Frames of silence before the last note fades from the display."""

NEEDLE_FROM = 0.72
"""Where the needle starts, as a share of the arc's radius: outside the note and the cents."""


class TunerGauge(QWidget):
    """An arc from -50 to +50 cents with a needle, and the note in the middle."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(280, 140)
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

        def along(share: float) -> QPointF:
            return QPointF(
                centre.x() + radius * share * math.sin(angle),
                centre.y() - radius * share * math.cos(angle),
            )

        # The needle sweeps the outer ring only, so it never crosses the note's name.
        painter.setPen(
            QPen(colour, max(3.0, radius / 45), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        )
        painter.drawLine(along(NEEDLE_FROM), along(0.97))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(colour)
        painter.drawEllipse(along(NEEDLE_FROM), radius / 40, radius / 40)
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


INSTRUMENTS = {
    "chromatic": N_("Any note"),
    "guitar": N_("Guitar"),
    "bass": N_("Bass guitar"),
    "ukulele": N_("Ukulele"),
    "violin": N_("Violin"),
    "viola": N_("Viola"),
    "cello": N_("Cello"),
}
"""The instruments whose strings the tuner offers, by settings value."""

SESSION_LIMIT = 100
"""The most past sessions kept."""

SESSION_READINGS = 20
"""Readings a session needs to be kept: a moment of listening is not a session."""

_CHART_EVERY = 4


class TunerPage(QWidget):
    """The gauge, listening, the tone to tune by, and how in tune each session was."""

    listen_toggled = Signal(bool)
    """Whether the tuner wants the microphone."""
    reference_changed = Signal(float)
    tone_toggled = Signal(bool)
    """Whether the tone sounds."""

    def __init__(self, tone: ReferenceTone | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Page")
        self.tone = tone or ReferenceTone()
        self.gauge = TunerGauge()
        self.chart = TuningChart()
        self.sessions = SessionChart()
        self.log = TuningLog()
        self._listen = QPushButton(_("Listen"))
        self._fixed = QCheckBox(_("Compare with the chosen note"))
        self._reference = QDoubleSpinBox()
        self._instrument = QComboBox()
        self._strings = QWidget()
        self._note = QComboBox()
        self._octave = QSpinBox()
        self._play = QPushButton(_("Play tone"))
        self._sound = QComboBox()
        self._summary = QLabel()
        self._clear = QPushButton(_("Clear history"))
        self._quiet = 0
        self._frames = 0
        self._listening = False
        self._target = int(settings.get(settings.TUNER_TONE))
        self._build()
        self._show_strings()
        self._show_sessions()

    def _build(self) -> None:
        column = QVBoxLayout(self)
        column.setContentsMargins(24, 18, 24, 12)
        title = QLabel(_("Tuner"))
        title.setProperty("role", "title")
        column.addWidget(title)
        column.addWidget(self.gauge, 3)
        column.addLayout(self._listen_row())
        column.addLayout(self._tone_row())
        heading = QLabel(_("This session"))
        heading.setProperty("role", "subtitle")
        column.addWidget(heading)
        column.addWidget(self.chart, 2)
        self._summary.setProperty("role", "secondary")
        column.addWidget(self._summary)
        past = QHBoxLayout()
        heading = QLabel(_("In tune, session by session"))
        heading.setProperty("role", "subtitle")
        past.addWidget(heading, 1)
        self._clear.clicked.connect(self._clear_history)
        past.addWidget(self._clear)
        column.addLayout(past)
        column.addWidget(self.sessions, 1)
        caption = QLabel(
            _(
                "Sound is analysed on this computer while the tuner listens, and never stored. "
                "Only the numbers of each session are kept, here."
            )
        )
        caption.setProperty("role", "caption")
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(caption)

    def _listen_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addStretch(1)
        self._listen.setProperty("accent", True)
        self._listen.setCheckable(True)
        self._listen.toggled.connect(self._toggled)
        row.addWidget(self._listen)
        row.addSpacing(12)
        self._fixed.setToolTip(_("Measure against the note or string chosen below"))
        self._fixed.setChecked(settings.get(settings.TUNER_FIXED))
        self._fixed.toggled.connect(lambda on: settings.put(settings.TUNER_FIXED, on))
        row.addWidget(self._fixed)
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
        return row

    def _tone_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(QLabel(_("Tone")))
        for value, name in INSTRUMENTS.items():
            self._instrument.addItem(_(name), value)
        chosen = self._instrument.findData(settings.get(settings.TUNER_INSTRUMENT))
        self._instrument.setCurrentIndex(max(chosen, 0))
        self._instrument.currentIndexChanged.connect(self._instrument_changed)
        row.addWidget(self._instrument)
        QHBoxLayout(self._strings).setContentsMargins(0, 0, 0, 0)
        row.addWidget(self._strings)
        self._note.addItems(list(SHARP_NAMES))
        self._note.setCurrentIndex(self._target % 12)
        self._octave.setRange(0, 8)
        self._octave.setValue(self._target // 12 - 1)
        self._note.currentIndexChanged.connect(self._picked)
        self._octave.valueChanged.connect(self._picked)
        row.addWidget(self._note)
        row.addWidget(self._octave)
        self._play.setCheckable(True)
        self._play.setProperty("tone", "go")
        self._play.setToolTip(_("Sound the chosen note at the tuning of A4"))
        self._play.toggled.connect(self._play_toggled)
        row.addWidget(self._play)
        self._sound.setAccessibleName(_("Sound of the tone"))
        self._sound.activated.connect(self._sound_chosen)
        row.addWidget(self._sound)
        row.addStretch(1)
        self.refresh_sounds()
        return row

    # The tone ---------------------------------------------------------------------------

    @property
    def reference(self) -> float:
        """The frequency of A4, in hertz."""
        return self._reference.value()

    @property
    def target(self) -> int:
        """The chosen note, as a MIDI number: what the tone sounds and fixed mode compares to."""
        return self._target

    @property
    def tone_playing(self) -> bool:
        """Whether the tone sounds."""
        return self.tone.playing

    @property
    def listening(self) -> bool:
        """Whether the tuner is listening."""
        return self._listening

    def _instrument_changed(self) -> None:
        settings.put(settings.TUNER_INSTRUMENT, self._instrument.currentData())
        self._show_strings()

    def _show_strings(self) -> None:
        """A button for each string of the instrument, or note and octave for any note."""
        strings = STRINGS.get(self._instrument.currentData() or "", ())
        layout = self._strings.layout()
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for midi in strings:
            name, octave = note_name(midi)
            button = QPushButton(f"{name}{octave}")
            button.setCheckable(True)
            button.setChecked(midi == self._target)
            button.clicked.connect(lambda _checked=False, midi=midi: self.choose(midi))
            layout.addWidget(button)
        self._strings.setVisible(bool(strings))
        self._note.setVisible(not strings)
        self._octave.setVisible(not strings)
        if strings and self._target not in strings:
            self.choose(strings[0])

    def _picked(self) -> None:
        self.choose(12 * (self._octave.value() + 1) + self._note.currentIndex())

    def choose(self, midi: int) -> None:
        """Choose the note to sound and to compare with."""
        self._target = midi
        settings.put(settings.TUNER_TONE, midi)
        name, octave = note_name(midi)
        for button in self._strings.findChildren(QPushButton):
            button.setChecked(button.text() == f"{name}{octave}")
        self._note.blockSignals(True)
        self._octave.blockSignals(True)
        self._note.setCurrentIndex(midi % 12)
        self._octave.setValue(midi // 12 - 1)
        self._note.blockSignals(False)
        self._octave.blockSignals(False)
        self._retune()

    def _play_toggled(self, on: bool) -> None:
        self._play.setText(_("Stop tone") if on else _("Play tone"))
        if on:
            self._retune()
        else:
            self.tone.stop()
        self.tone_toggled.emit(on)

    def stop_tone(self) -> None:
        """Silence the tone, as when leaving the page."""
        self._play.setChecked(False)

    def refresh_sounds(self) -> None:
        """Offer the pure tone and every instrument of the chosen soundfont, the tone's ticked."""
        try:
            font = soundfonts.chosen_font()
        except SoundfontError:
            font = None
        box = self._sound
        box.blockSignals(True)
        box.clear()
        box.addItem(_("Pure tone"), "")
        for preset in font.presets if font else ():
            box.addItem(preset.name, soundfonts.preset_key(preset))
        box.setCurrentIndex(max(box.findData(settings.get(settings.SOUNDFONT_TUNER)), 0))
        box.setEnabled(font is not None)
        box.setToolTip(
            _("The sound of the tone: the pure tone, or an instrument of your soundfont")
            if font is not None
            else _("Add a soundfont under Options ▸ Sound to give the tone an instrument's sound")
        )
        box.blockSignals(False)

    def _sound_chosen(self) -> None:
        """Sound the tone with the chosen instrument from now on; a held tone carries on."""
        settings.put(settings.SOUNDFONT_TUNER, self._sound.currentData())
        soundfonts.notify()

    def showEvent(self, event) -> None:  # noqa: N802 - Qt's name
        """Come back with the soundfont's instruments as they are now."""
        self.refresh_sounds()
        super().showEvent(event)

    def _retune(self) -> None:
        if self._play.isChecked():
            self.tone.play(frequency_of(self._target, self.reference))

    def _reference_changed(self, hertz: float) -> None:
        settings.put(settings.TUNER_REFERENCE, hertz)
        self._retune()
        self.reference_changed.emit(hertz)

    # Listening --------------------------------------------------------------------------

    def _toggled(self, on: bool) -> None:
        self._show_listening(on)
        if not on:
            self.show_frame(None)
        self.listen_toggled.emit(on)

    def set_listening(self, on: bool) -> None:
        """Show the button as listening or not, without asking for the microphone again."""
        self._listen.blockSignals(True)
        self._listen.setChecked(on)
        self._listen.blockSignals(False)
        self._show_listening(on)

    def _show_listening(self, on: bool) -> None:
        self._listen.setText(_("Stop listening") if on else _("Listen"))
        if self._listening and not on:
            self.end_session()
        self._listening = on

    def show_frame(self, frame: PitchFrame | None) -> None:
        """Show the pitch of a frame; silence keeps the last note a moment, then clears it."""
        gauge = self.gauge
        if frame is None or frame.frequency is None:
            self._quiet += 1
            if frame is None or self._quiet > HOLD_FRAMES:
                gauge.reading = None
                gauge.needle = 0.0
            gauge.update()
            return
        self._quiet = 0
        if self._fixed.isChecked():
            found = reading_against(frame.frequency, self._target, self.reference)
        else:
            found = reading(frame.frequency, self.reference)
        if gauge.reading is None or found.midi != gauge.reading.midi:
            gauge.needle = found.cents
        else:
            gauge.needle += (found.cents - gauge.needle) * EASING
        gauge.reading = found
        gauge.update()
        self.log.add(frame.time, found.cents)
        self._frames += 1
        if self._frames % _CHART_EVERY == 0:
            self._show_log()

    def _show_log(self) -> None:
        self.chart.set_readings(self.log.readings, self.log.slice_seconds)
        summary = self.log.summary()
        self._summary.setText(session_text(_("This session"), summary) if summary else "")

    # Sessions ---------------------------------------------------------------------------

    def end_session(self) -> None:
        """Keep the summary of the session that just ended, if it was long enough."""
        summary = self.log.summary()
        if summary is not None and summary.readings >= SESSION_READINGS:
            kept = [*_stored_sessions(), (date.today().isoformat(), summary)][-SESSION_LIMIT:]
            data = [{"date": day, **item.to_mapping()} for day, item in kept]
            settings.put(settings.TUNER_SESSIONS, json.dumps(data))
            self._summary.setText(session_text(_("Last session"), summary))
        self.log.clear()
        self.chart.set_readings(())
        self._show_sessions()

    def _show_sessions(self) -> None:
        stored = _stored_sessions()
        self.sessions.set_sessions(stored)
        self._clear.setEnabled(bool(stored))
        self.sessions.setAccessibleDescription(
            "; ".join(session_text(day, item) for day, item in stored[-10:])
        )

    def _clear_history(self) -> None:
        settings.put(settings.TUNER_SESSIONS, "[]")
        self._show_sessions()


def _stored_sessions() -> list[tuple[str, SessionSummary]]:
    """The past sessions kept in the settings, oldest first; damaged entries are skipped."""
    try:
        data = json.loads(settings.get(settings.TUNER_SESSIONS) or "[]")
    except ValueError:
        return []
    sessions = []
    for item in data if isinstance(data, list) else []:
        try:
            sessions.append((str(item["date"]), SessionSummary.from_mapping(item)))
        except (KeyError, TypeError, ValueError):
            continue
    return sessions
