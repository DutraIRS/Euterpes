"""The tuner: the note you play, how many cents it is off, and a needle to bring to the middle.

It can also sound the note to tune to, alone or for each string of an instrument, and compare
with that one note instead of the nearest. A chart and a summary follow the tuning while the
tuner listens. Sound is analysed in memory, on this computer; nothing is stored, not even the
numbers.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from euterpes import settings
from euterpes.core.frames import PitchFrame
from euterpes.core.tuning import (
    STRINGS,
    TuningLog,
    frequency_of,
    note_name,
    reading,
    reading_against,
)
from euterpes.dsp.sf2 import SoundfontError
from euterpes.dsp.tone import STRIKE_SECONDS, ReferenceTone
from euterpes.i18n import N_, _
from euterpes.ui import names, soundfonts
from euterpes.ui.tuner_charts import TuningChart, session_text
from euterpes.ui.tuner_dial import ListenButton, StepButton, TunerDial

EASING = 0.35
"""How far the needle moves towards a new reading at each frame: steady, but quick."""

CARD_WIDTH = 1040
"""The widest the page's cards grow, in pixels."""

HOLD_FRAMES = 40
"""Frames of silence before the last note fades from the display."""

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
        self._listen = ListenButton(_("Listen"))
        self.gauge = TunerDial(self._listen)
        self._wheel = self.gauge
        self.chart = TuningChart()
        self.log = TuningLog()
        self._steps: list[StepButton] = []
        self._fixed = QCheckBox(_("Set as goal note"))
        self._reference = QDoubleSpinBox()
        self._reference_label = QLabel()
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
        self.refresh_names()
        self._wheel.show_note(self._target)
        self._lock(self._fixed.isChecked())
        settings.store().remove(OLD_HISTORY)  # the history of sessions is no more

    def _build(self) -> None:
        column = QVBoxLayout(self)
        column.setContentsMargins(24, 14, 24, 8)
        column.setSpacing(10)
        title = QLabel(_("Tuner"))
        title.setProperty("role", "title")
        column.addWidget(title)
        column.addWidget(self._centred(self._dial_card()), 5)
        column.addWidget(self._centred(self._tone_card()))
        column.addWidget(self._centred(self._chart_card()), 2)
        caption = QLabel(
            _("Sound is analysed on this computer while the tuner listens, and never stored.")
        )
        caption.setProperty("role", "caption")
        caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(caption)

    @staticmethod
    def _centred(card: QFrame) -> QWidget:
        """A card in the middle of the page, no wider than reads comfortably."""
        holder = QWidget()
        row = QHBoxLayout(holder)
        row.setContentsMargins(0, 0, 0, 0)
        card.setMaximumWidth(CARD_WIDTH)
        row.addStretch(1)
        row.addWidget(card, 1000)
        row.addStretch(1)
        return holder

    @staticmethod
    def _card() -> tuple[QFrame, QGridLayout]:
        card = QFrame()
        card.setObjectName("Card")
        grid = QGridLayout(card)
        grid.setContentsMargins(16, 10, 16, 12)
        return card, grid

    def _dial_card(self) -> QFrame:
        """The dial, its step buttons at the sides, the goal and A4 in the lower corners."""
        card, grid = self._card()
        self.gauge.chosen.connect(self._wheel_moved)
        self._listen.toggled.connect(self._toggled)
        sides = (
            ((-12, _("Down an octave")), (-1, _("Down a semitone"))),
            ((1, _("Up a semitone")), (12, _("Up an octave"))),
        )
        for column, pair in zip((0, 2), sides, strict=True):
            row = QHBoxLayout()
            row.addStretch(1)
            for semitones, tip in pair:
                button = StepButton(semitones, tip)
                button.clicked.connect(lambda _checked=False, s=semitones: self._step(s))
                self._steps.append(button)
                row.addWidget(button)
            row.addStretch(1)
            grid.addLayout(row, 0, column, Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(self.gauge, 0, 1, 2, 1)
        self._fixed.setToolTip(
            _("Lock the wheel on the note it shows, and measure the sound against that note")
        )
        self._fixed.setChecked(settings.get(settings.TUNER_FIXED))
        self._fixed.toggled.connect(self._goal_toggled)
        grid.addWidget(self._fixed, 1, 0, Qt.AlignmentFlag.AlignCenter)
        tuning = QHBoxLayout()
        tuning.addStretch(1)
        tuning.addWidget(self._reference_label)
        self._reference.setRange(400.0, 480.0)
        self._reference.setDecimals(1)
        self._reference.setSingleStep(1.0)
        self._reference.setSuffix(" Hz")
        self._reference.setValue(settings.get(settings.TUNER_REFERENCE))
        self._reference.valueChanged.connect(self._reference_changed)
        tuning.addWidget(self._reference)
        tuning.addStretch(1)
        grid.addLayout(tuning, 1, 2)
        grid.setColumnStretch(1, 1)
        grid.setRowStretch(0, 1)
        return card

    def _tone_card(self) -> QFrame:
        """The reference tone: its instrument and two buttons, and what is being tuned."""
        card, grid = self._card()
        grid.setHorizontalSpacing(10)
        grid.addWidget(QLabel(_("Instrument (soundfont)")), 0, 0, 1, 2)
        self._sound.setAccessibleName(_("Instrument of the tone"))
        self._sound.setToolTip(_("What the reference tone sounds like"))
        self._sound.activated.connect(self._sound_chosen)
        grid.addWidget(self._sound, 1, 0, 1, 2)
        self._play.setCheckable(True)
        self._play.toggled.connect(self._play_toggled)
        self._strike.setToolTip(_("Sound the note on the wheel once, dying away"))
        self._strike.clicked.connect(self.strike)
        self._struck.setSingleShot(True)
        self._struck.setInterval(round(STRIKE_SECONDS * 1000))
        self._struck.timeout.connect(self._strike_done)
        for column, button in enumerate((self._play, self._strike)):
            button.setMinimumSize(140, 34)
            grid.addWidget(button, 2, column)
        grid.addWidget(QLabel(_("Tuning for")), 0, 3)
        self._instrument.setToolTip(
            _("What to tune: any note, or an instrument, with a button for each string")
        )
        self._instrument.setAccessibleName(_("What to tune"))
        for value, name in INSTRUMENTS.items():
            self._instrument.addItem(_(name), value)
        chosen = self._instrument.findData(settings.get(settings.TUNER_INSTRUMENT))
        self._instrument.setCurrentIndex(max(chosen, 0))
        self._instrument.currentIndexChanged.connect(self._instrument_changed)
        grid.addWidget(self._instrument, 1, 3, Qt.AlignmentFlag.AlignLeft)
        QHBoxLayout(self._strings).setContentsMargins(0, 0, 0, 0)
        grid.addWidget(self._strings, 2, 3, Qt.AlignmentFlag.AlignLeft)
        grid.setColumnMinimumWidth(2, 24)
        grid.setColumnStretch(3, 1)
        self.refresh_sounds()
        return card

    def _chart_card(self) -> QFrame:
        """How the tuning went over this session."""
        card, grid = self._card()
        heading = QLabel(_("Tuning evolution"))
        heading.setProperty("role", "subtitle")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(heading, 0, 0)
        grid.addWidget(self.chart, 1, 0)
        self._summary.setProperty("role", "secondary")
        self._summary.setAlignment(Qt.AlignmentFlag.AlignCenter)
        grid.addWidget(self._summary, 2, 0)
        grid.setRowStretch(1, 1)
        return card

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
        a4 = names.display("A4")
        self._reference_label.setText(_("{note} =").format(note=a4))
        hold = _("Hold the note on the wheel at the tuning of {note}")
        self._play.setToolTip(hold.format(note=a4))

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

    def _step(self, semitones: int) -> None:
        """A step button: turn the free wheel, or move the goal note itself."""
        if self._fixed.isChecked():
            self.choose((self._target + semitones) % 128)
        else:
            self.gauge.step(semitones)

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
        """Set on a goal note, the wheel stays on it; the step buttons move the goal itself."""
        self._wheel.locked = on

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
        box.addItem(_("Plain tuning tone"), "")
        presets = [p for p in soundfonts.in_order(font) if soundfonts.sustaining(p)] if font else []
        presets.sort(key=lambda preset: (preset.name.casefold(), preset.bank, preset.program))
        for preset in presets:
            box.addItem(preset.name, soundfonts.preset_key(preset))
        box.setCurrentIndex(max(box.findData(settings.get(settings.SOUNDFONT_TUNER)), 0))
        box.setEnabled(font is not None)
        box.setToolTip(
            _("The sound of the tone: a plain steady tone, or an instrument of your soundfont")
            if font is not None
            else _("Add a soundfont under Options ▸ Sound to give the tone an instrument's sound")
        )
        box.blockSignals(False)

    def _sound_chosen(self) -> None:
        """Sound the tone with the chosen instrument from now on; a held tone carries on."""
        settings.put(settings.SOUNDFONT_TUNER, self._sound.currentData())
        soundfonts.notify()

    def showEvent(self, event) -> None:  # noqa: N802 - Qt's name
        """Come back with the soundfont's instruments and the note names as they are now."""
        self.refresh_sounds()
        self.refresh_names()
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
        self.log.add(frame.time, found.cents, unfolded=self._fixed.isChecked())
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
