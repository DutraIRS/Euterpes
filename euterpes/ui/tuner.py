"""The tuner: the note you play, how many cents it is off, and a needle to bring to the middle.

It can also sound the note to tune to, alone or for each string of an instrument, and compare
with that one note instead of the nearest. A chart and a summary follow the tuning while the
tuner listens. Sound is analysed in memory, on this computer; nothing is stored, not even the
numbers.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QFont, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.core.frames import PitchFrame
from euterpes.core.tuning import (
    IN_TUNE_CENTS,
    STRINGS,
    TunerReading,
    TuningLog,
    frequency_of,
    note_name,
    reading,
    reading_against,
)
from euterpes.dsp.sf2 import SoundfontError
from euterpes.dsp.tone import STRIKE_SECONDS, ReferenceTone
from euterpes.i18n import N_, _
from euterpes.ui import names, soundfonts, theme
from euterpes.ui.tuner_charts import TuningChart, session_text
from euterpes.ui.volvelle import Volvelle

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
        name = names.display(f"{self.reading.name}{self.reading.octave}") if self.reading else "–"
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

OLD_HISTORY = "tuner/sessions"
"""Where past sessions were once kept; removed when the tuner opens."""

_CHART_EVERY = 4


class TunerPage(QWidget):
    """The note wheel, the gauge, listening, the tone to tune by, and how in tune it is."""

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
        self.log = TuningLog()
        self._wheel = Volvelle()
        self._steps: list[QPushButton] = []
        self._listen = QPushButton(_("Listen"))
        self._fixed = QCheckBox(_("Set as goal note"))
        self._reference = QDoubleSpinBox()
        self._instrument = QComboBox()
        self._strings = QWidget()
        self._play = QPushButton(_("Long tone"))
        self._strike = QPushButton(_("Strike"))
        self._struck = QTimer(self)
        self._sound = QComboBox()
        self._summary = QLabel()
        self._quiet = 0
        self._frames = 0
        self._listening = False
        self._target = int(settings.get(settings.TUNER_TONE))
        self._build()
        self._show_strings()
        self._wheel.show_note(self._target)
        self._lock(self._fixed.isChecked())
        settings.store().remove(OLD_HISTORY)  # the history of sessions is no more

    def _build(self) -> None:
        column = QVBoxLayout(self)
        column.setContentsMargins(24, 18, 24, 12)
        title = QLabel(_("Tuner"))
        title.setProperty("role", "title")
        column.addWidget(title)
        column.addLayout(self._goal_row())
        self._wheel.chosen.connect(self._wheel_moved)
        column.addWidget(self._wheel)
        column.addLayout(self._step_row())
        column.addWidget(self.gauge, 3)
        self._listen.setProperty("accent", True)
        self._listen.setCheckable(True)
        self._listen.setMinimumHeight(52)
        self._listen.toggled.connect(self._toggled)
        column.addWidget(self._listen)
        column.addWidget(self._group(_("Reference tone"), self._target_row(), self._tone_row()))
        heading = QLabel(_("This session"))
        heading.setProperty("role", "subtitle")
        column.addWidget(heading)
        column.addWidget(self.chart, 2)
        self._summary.setProperty("role", "secondary")
        column.addWidget(self._summary)
        caption = QLabel(
            _("Sound is analysed on this computer while the tuner listens, and never stored.")
        )
        caption.setProperty("role", "caption")
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(caption)

    @staticmethod
    def _group(title: str, *rows: QHBoxLayout | QVBoxLayout) -> QGroupBox:
        """A captioned box round rows of controls that belong together."""
        box = QGroupBox(title)
        inside = QVBoxLayout(box)
        for row in rows:
            inside.addLayout(row)
        return box

    def _goal_row(self) -> QHBoxLayout:
        """The goal note's check mark, and A4 beside it."""
        row = QHBoxLayout()
        row.addStretch(1)
        self._fixed.setToolTip(
            _("Lock the wheel on the note it shows, and measure the sound against that note")
        )
        self._fixed.setChecked(settings.get(settings.TUNER_FIXED))
        self._fixed.toggled.connect(self._goal_toggled)
        row.addWidget(self._fixed)
        row.addSpacing(24)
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

    def _step_row(self) -> QHBoxLayout:
        """Four buttons beside the wheel: an octave, then a semitone, either way."""
        row = QHBoxLayout()
        row.addStretch(1)
        for text, tip, steps in (
            ("‹‹", _("Down an octave"), -12),
            ("‹", _("Down a semitone"), -1),
            ("›", _("Up a semitone"), 1),
            ("››", _("Up an octave"), 12),
        ):
            button = QPushButton(text)
            button.setToolTip(tip)
            button.setAccessibleName(tip)
            button.clicked.connect(lambda _checked=False, s=steps: self._wheel.step(s))
            self._steps.append(button)
            row.addWidget(button)
        row.addStretch(1)
        return row

    def _target_row(self) -> QHBoxLayout:
        """What to tune: any note, or an instrument with a button for each of its strings."""
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(QLabel(_("Tuning for")))
        self._instrument.setToolTip(
            _("What to tune: any note, or an instrument, with a button for each string")
        )
        self._instrument.setAccessibleName(_("What to tune"))
        for value, name in INSTRUMENTS.items():
            self._instrument.addItem(_(name), value)
        chosen = self._instrument.findData(settings.get(settings.TUNER_INSTRUMENT))
        self._instrument.setCurrentIndex(max(chosen, 0))
        self._instrument.currentIndexChanged.connect(self._instrument_changed)
        row.addWidget(self._instrument)
        QHBoxLayout(self._strings).setContentsMargins(0, 0, 0, 0)
        row.addWidget(self._strings)
        row.addStretch(1)
        return row

    def _tone_row(self) -> QVBoxLayout:
        """The tone: held or struck, at equal width, and the instrument it sounds like."""
        column = QVBoxLayout()
        buttons = QHBoxLayout()
        self._play.setCheckable(True)
        self._play.setProperty("tone", "go")
        self._play.setToolTip(_("Hold the note on the wheel at the tuning of A4"))
        self._play.toggled.connect(self._play_toggled)
        self._strike.setToolTip(_("Sound the note on the wheel once, dying away"))
        self._strike.clicked.connect(self.strike)
        self._struck.setSingleShot(True)
        self._struck.setInterval(round(STRIKE_SECONDS * 1000))
        self._struck.timeout.connect(self._strike_done)
        buttons.addWidget(self._play, 1)
        buttons.addWidget(self._strike, 1)
        column.addLayout(buttons)
        choice = QHBoxLayout()
        choice.addStretch(1)
        choice.addWidget(QLabel(_("Instrument")))
        self._sound.setAccessibleName(_("Instrument of the tone"))
        self._sound.setToolTip(_("What the reference tone sounds like"))
        self._sound.activated.connect(self._sound_chosen)
        choice.addWidget(self._sound)
        choice.addStretch(1)
        column.addLayout(choice)
        self.refresh_sounds()
        return column

    # The tone ---------------------------------------------------------------------------

    @property
    def reference(self) -> float:
        """The frequency of A4, in hertz."""
        return self._reference.value()

    @property
    def target(self) -> int:
        """The note on the wheel, as a MIDI number: what the tone sounds and goal mode compares."""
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
        instrument = self._instrument.currentData() or ""
        settings.put(settings.TUNER_INSTRUMENT, instrument)
        self._show_strings()
        self._tie_sound(instrument)

    def _tie_sound(self, instrument: str) -> None:
        """A bowed instrument holds its own sound: choose it for the tone when the soundfont has it.

        Plucked instruments die away: their sound is the Strike button's, and the held tone keeps
        the sound already chosen.
        """
        try:
            font = soundfonts.chosen_font()
        except SoundfontError:
            return
        key = soundfonts.instrument_key(font, instrument) if font else ""
        preset = soundfonts.choose_preset(font, key) if font and key else None
        if preset is None or not soundfonts.sustaining(preset):
            return
        settings.put(settings.SOUNDFONT_TUNER, key)
        soundfonts.notify()
        self.refresh_sounds()

    def refresh_names(self) -> None:
        """Show the notes again in the naming system Options now chooses."""
        self._show_strings()
        self._wheel.update()

    def _show_strings(self) -> None:
        """A button for each string of the instrument; the wheel alone for any note."""
        strings = STRINGS.get(self._instrument.currentData() or "", ())
        layout = self._strings.layout()
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for midi in strings:
            name, octave = note_name(midi)
            button = QPushButton(names.display(f"{name}{octave}"))
            button.setCheckable(True)
            button.setChecked(midi == self._target)
            button.clicked.connect(lambda _checked=False, midi=midi: self.choose(midi))
            layout.addWidget(button)
        self._strings.setVisible(bool(strings))
        if strings and self._target not in strings:
            self.choose(strings[0])

    def _wheel_moved(self, midi: int) -> None:
        """The wheel was slid, pressed or stepped: its note is the one chosen."""
        self.choose(midi)

    def choose(self, midi: int) -> None:
        """Choose the note on the wheel: the one to sound and to compare with."""
        settings.put(settings.TUNER_TONE, midi)
        self._aim(midi)
        self._retune()

    def _aim(self, midi: int) -> None:
        """Show a note on the wheel and in the strings, without sounding it or saving it."""
        self._target = midi
        self._wheel.show_note(midi)
        name, octave = note_name(midi)
        for button in self._strings.findChildren(QPushButton):
            button.setChecked(button.text() == names.display(f"{name}{octave}"))

    def _goal_toggled(self, on: bool) -> None:
        settings.put(settings.TUNER_FIXED, on)
        self._lock(on)

    def _lock(self, on: bool) -> None:
        """Set on a goal note, the wheel stays on it and its buttons stop moving it."""
        self._wheel.locked = on
        self._wheel.setCursor(Qt.CursorShape.ArrowCursor if on else Qt.CursorShape.OpenHandCursor)
        for button in self._steps:
            button.setEnabled(not on)

    def _play_toggled(self, on: bool) -> None:
        self._play.setText(_("Stop tone") if on else _("Long tone"))
        if on:
            self._end_strike()
            self._retune()
        else:
            self.tone.stop()
        self.tone_toggled.emit(on)

    def stop_tone(self) -> None:
        """Silence the tone, as when leaving the page."""
        self._play.setChecked(False)
        self._end_strike()

    def strike(self) -> None:
        """Sound the note on the wheel once, dying away, in the sound chosen for the tone."""
        self._play.setChecked(False)
        use = getattr(self.tone, "use", None)  # the app's tone can change its sound
        if use is not None:
            use(
                soundfonts.strike_tone(
                    self._instrument.currentData() or "",
                    settings.get(settings.SOUNDFONT_TUNER),
                    self.tone.sample_rate,
                )
            )
        self.tone.strike(frequency_of(self._target, self.reference))
        self._struck.start()

    @property
    def striking(self) -> bool:
        """Whether a struck note is still dying away."""
        return self._struck.isActive()

    def _strike_done(self) -> None:
        self.tone.stop()
        if getattr(self.tone, "use", None) is not None:
            soundfonts.notify()  # the held tone's own sound again

    def _end_strike(self) -> None:
        if self._struck.isActive():
            self._struck.stop()
            self._strike_done()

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
        for preset in soundfonts.in_order(font) if font else ():
            if soundfonts.sustaining(preset):  # a held tone needs a sound that holds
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

    def show_reference(self, hertz: float) -> None:
        """Tune to this A4, as when Options changed it; the listener follows."""
        self._reference.setValue(hertz)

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

    @property
    def play_button(self) -> QWidget:
        """The Long tone button, for the adventure to point at."""
        return self._play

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
        """Show the pitch of a frame; silence keeps the last note a moment, then clears it.

        With no goal note set, the wheel turns to the note heard. The tone keeps the note it was
        given: it follows the wheel only when the wheel is moved.
        """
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
            self._aim(found.midi)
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
        """Listening stopped: say how it went, then start afresh. Nothing is kept."""
        summary = self.log.summary()
        if summary is not None:
            self._summary.setText(session_text(_("Last session"), summary))
        self.log.clear()
        self.chart.set_readings(())
