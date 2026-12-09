"""Runs practice from its panel: notes in from every input, marks out on the score.

MIDI notes arrive on the MIDI thread. They go straight to the practice service, which is safe
for that, and into a small bounded queue that the interface empties on each tick to show the
keys held. The MIDI port and the microphone are open only while the Practice page needs them.
The Record window borrows the MIDI port for as long as it records.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime

from PySide6.QtCore import QObject, Signal, Slot
from PySide6.QtWidgets import QWidget

from euterpes import settings
from euterpes.core.general_midi import holds_its_sound
from euterpes.core.model import Score
from euterpes.core.ports import MidiInput, Synth
from euterpes.core.practice import HeardNote
from euterpes.i18n import _
from euterpes.services.listening import Listener
from euterpes.services.player import Player
from euterpes.services.practice import Practice, PracticeOptions
from euterpes.services.progress import Progress
from euterpes.services.takes import RunInfo, TakeRecorder
from euterpes.ui.calibration_dialog import CalibrationDialog
from euterpes.ui.keyboard import PianoKeyboard
from euterpes.ui.practice_display import chosen_effects
from euterpes.ui.practice_panel import MICROPHONE, MIDI_PREFIX, PracticePanel
from euterpes.ui.score_view import ScoreView

LIVE_LIMIT = 256
"""The most key presses kept for display between two ticks."""

HEARD_VELOCITY = 80
"""The loudness given to notes heard through the microphone."""

LISTENING = "practice"
"""Who the microphone is held for here: the Record window may be listening at the same time."""


@dataclass(frozen=True, slots=True)
class PracticeExtras:
    """What a practice run uses besides the panel, the keys and the score, each optional.

    Attributes:
        midi: The MIDI keyboards.
        listener: The microphone.
        progress: What is remembered of past runs.
        recorder: What records a run.
        describe: Gives the open piece's title and text, for a recording.
        woodblock: The rhythm game's own synthesiser; the practice player's when None.
    """

    midi: MidiInput | None = None
    listener: Listener | None = None
    progress: Progress | None = None
    recorder: TakeRecorder | None = None
    describe: Callable[[], tuple[str, str]] = lambda: ("", "")
    woodblock: Synth | None = None


class PracticeController(QObject):
    """Connects the practice panel, the on-screen keyboard and the inputs to the service."""

    problem = Signal(str)
    """Something the user should know, such as a MIDI keyboard that cannot be opened."""

    running_changed = Signal(bool)
    """A run started (True) or ended (False)."""

    recorded = Signal()
    """A recording of a run was kept."""

    _midi_tapped = Signal(float)
    """A MIDI key pressed during a calibration, with its time: sent from the MIDI thread."""

    def __init__(
        self,
        practice: Practice,
        player: Player,
        panel: PracticePanel,
        keyboard: PianoKeyboard,
        view: ScoreView,
        extras: PracticeExtras | None = None,
    ) -> None:
        super().__init__(panel)
        extras = extras or PracticeExtras()
        self._recorder = extras.recorder
        self._describe = extras.describe
        self._progress = extras.progress
        self._score: Score | None = None
        panel.suggestions.forget_requested.connect(self._forget)
        self._practice = practice
        self._player = player
        self._panel = panel
        self._keyboard = keyboard
        self._view = view
        self._midi = extras.midi
        self._listener = extras.listener
        self._woodblock = extras.woodblock
        self._live: deque[tuple[int, int]] = deque(maxlen=LIVE_LIMIT)
        self._held: set[int] = set()
        self._singing: int | None = None
        """The note the microphone is hearing, not yet ended."""
        self._midi_open = ""
        self._midi_lent = False
        """Whether the Record window has the MIDI port."""
        self._microphone_taken = False
        """Whether the microphone was opened here, for a run or an exercise, and not closed."""
        self._was_running = False
        self._active = False
        self._calibrating: CalibrationDialog | None = None
        self._sink: Callable[[int, int, float | None], None] | None = None
        self._pedal_sink: Callable[[bool, float | None], None] | None = None
        """Where notes go instead of a run while an exercise is open."""
        self._midi_tapped.connect(self._tap_calibration)
        panel.start_clicked.connect(self.start)
        panel.stop_clicked.connect(self.stop)
        panel.restart_clicked.connect(self.restart)
        panel.input_chosen.connect(lambda _choice: self._input_chosen())
        panel.refresh_clicked.connect(self.refresh_ports)
        panel.calibrate_clicked.connect(self.calibrate)
        panel.display_changed.connect(self._show_display)
        panel.loop_requested.connect(self._loop_these)
        keyboard.note.connect(self._key)
        panel.show_summary(practice.summary())

    @property
    def start_button(self) -> QWidget:
        """The panel's Start button, for the adventure to point at."""
        return self._panel.start_button

    @property
    def running(self) -> bool:
        """Whether a run is going on."""
        return self._practice.active

    @property
    def live(self) -> bool:
        """Whether something may have to be shown or judged at any moment.

        A run, an exercise, a measure of the delay, or an open MIDI keyboard, whose keys light
        the piano as they are played.
        """
        return (
            self.running
            or self._sink is not None
            or self._calibrating is not None
            or bool(self._midi_open)
        )

    # The page --------------------------------------------------------------------------------

    def activate(self) -> None:
        """The Practice page is shown: look for MIDI keyboards and open the chosen input."""
        self.refresh_ports()
        self._active = True
        self._show_display()
        self._show_suggestions()
        self._keyboard.setFocus()

    def _loop_these(self, first_bar: int, last_bar: int, staff: int) -> None:
        """A suggestion's 'Loop these bars': loop them, and practice that staff alone."""
        self._panel.loop.set_bars(first_bar, last_bar)
        self._panel.loop.set_enabled(True)
        self._panel.choose_staves({staff})

    def refresh_display(self) -> None:
        """Show the practice effects and switches as they are set now, as Options changes them."""
        self._show_display()
        self._panel.show_summary(self._practice.summary())

    def _show_display(self) -> None:
        """Show on the score the parts the panel has switched on, only while practicing."""
        shadow, pulse, bars = self._panel.display() if self._active else (False, False, False)
        display = self._view.practice
        display.shadow, display.pulse, display.bars = shadow, pulse, bars
        display.calm = settings.get(settings.CALM_MOTION)
        display.effects = chosen_effects() if self._active else set()
        if not self._active:
            display.clear_bursts()
        self._view.set_cursor_style(
            settings.get(settings.PRACTICE_CURSOR_STYLE),
            settings.get(settings.PRACTICE_CURSOR_EMOJI),
            settings.get(settings.PRACTICE_CURSOR_SIZE),
        )
        self._view.update()

    def deactivate(self) -> None:
        """The Practice page is left: stop the run and close the inputs."""
        self._active = False
        self._show_display()
        self.stop()
        self._close_midi()
        self._keyboard.release_all()
        self._clear_run()  # the run's colours and shadows stay on the Practice page

    def _clear_run(self) -> None:
        """Take the last run's verdict colours and shadow notes off the score."""
        self._view.set_marks({})
        self._view.practice.set_played((), ())
        self._view.update()

    def set_score(self, score: Score) -> None:
        """A new reading of the text: offer its staves, and drop marks that no longer fit."""
        self._panel.set_score(score)
        self._score = score
        if not self.running:
            self._clear_run()
            self._show_suggestions()

    def refresh_ports(self) -> None:
        """List the MIDI keyboards connected now, and open the chosen input."""
        names = self._midi.port_names() if self._midi is not None else []
        self._panel.set_midi_ports(names)
        self.open_input()

    def open_input(self) -> None:
        """Open the MIDI keyboard chosen in the panel, or close the one that is open."""
        if self._midi_lent:
            return  # opened again once the Record window gives it back
        choice = self._panel.input()
        name = choice.removeprefix(MIDI_PREFIX) if choice.startswith(MIDI_PREFIX) else ""
        if name == self._midi_open:
            return
        self._close_midi()
        if name and self._midi is not None:
            try:
                self._midi.open(name, self._midi_note, self._midi_pedal)
            except RuntimeError as error:
                self.problem.emit(
                    _("Could not open {name}: {error}").format(name=name, error=error)
                )
                return
            self._midi_open = name

    def _close_midi(self) -> None:
        if self._midi is not None and self._midi_open:
            self._midi.close()
        self._midi_open = ""

    def lend_midi(self) -> None:
        """The Record window is about to open a MIDI port: the one open here is closed by that."""
        self._midi_lent = True
        self._midi_open = ""

    def take_back_midi(self) -> None:
        """The Record window is done with MIDI: listen to the chosen keyboard again."""
        self._midi_lent = False
        if self._active:
            self.open_input()

    def _input_chosen(self) -> None:
        """Another input was picked, perhaps in the middle of a run or an exercise."""
        self.open_input()
        if self._panel.input() != MICROPHONE:
            self._release_heard(None)
            self._release_microphone()
        elif self.running or self._sink is not None:
            self._take_microphone()

    def _take_microphone(self) -> bool:
        """Open the microphone, or say why it cannot be. Returns whether it was asked to."""
        if self._listener is None:
            self.problem.emit(_("There is no microphone to listen with."))
            return False
        if self._listener.muted:
            self.problem.emit(
                _("The microphone is muted. Unmute it in the bottom bar to practice with it.")
            )
            return False
        try:
            self._listener.start(LISTENING)
        except RuntimeError as error:
            self.problem.emit(_("The microphone could not be opened: {error}").format(error=error))
            return False
        self._microphone_taken = True
        return True

    def _release_microphone(self) -> None:
        """Close the microphone if it was opened here, whatever input is chosen now."""
        if self._microphone_taken and self._listener is not None:
            self._listener.stop(LISTENING)
        self._microphone_taken = False
        self._singing = None

    # Running ---------------------------------------------------------------------------------

    def start(self) -> None:
        """Start a run with the panel's choices."""
        options = self._panel.options(settings.get(settings.PRACTICE_DELAY_MS) / 1000)
        if not options.staves:
            self.problem.emit(
                _("Tick at least one staff as your part.")
                if self._score is not None and self._score.staves
                else _("There is nothing to practice yet: the score has no staff.")
            )
            return
        if self._panel.input() == MICROPHONE and not self._take_microphone():
            return
        options = replace(options, lengths=self.lengths_heard(options.staves))
        self._view.set_marks({})
        self._record(options)
        self._practice.start(options)
        self._panel.set_running(True)
        self._was_running = True
        # While a run goes on the keys play the on-screen piano, even with the score focused.
        self._view.key_sink = self._keyboard
        self._keyboard.setFocus()
        self.running_changed.emit(True)

    def lengths_heard(self, staves: frozenset[int]) -> bool:
        """Whether where a note is let go can be told, so how long it is held is judged.

        Keys and a MIDI keyboard always tell it. The microphone hears it only from an
        instrument that holds its sound, a flute or a voice: a piano or a guitar fades by
        itself, and a staff with no sound named (an exercise's) is not trusted.
        """
        if self.keys_tell_lengths():
            return True
        chosen = [s for s in self._score.staves if s.number in staves] if self._score else []
        return bool(chosen) and all(holds_its_sound(staff.program) for staff in chosen)

    def keys_tell_lengths(self) -> bool:
        """Whether the input chosen tells where a note is let go: keys do, the microphone not."""
        return self._panel.input() != MICROPHONE

    def for_a_game(self, options: PracticeOptions) -> PracticeOptions:
        """A game's options, with the panel's input choices: any octave, and lengths judged.

        A game's bars name no sound the microphone could trust, so with the microphone where
        a note ends is not judged.
        """
        return replace(
            options, octave_free=self._panel.octave_free, lengths=self.keys_tell_lengths()
        )

    def _record(self, options: PracticeOptions) -> None:
        """Begin recording the run, if the panel asks for it."""
        if self._recorder is None or not self._panel.record.isChecked():
            return
        title, text = self._describe()
        info = RunInfo(
            title=title,
            created=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            score=text,
            staves=tuple(sorted(options.staves)),
            mode=options.mode.value,
            delay=options.delay,
            microphone=self._panel.input() == MICROPHONE,
        )
        try:
            self._recorder.start(info)
        except OSError as error:
            self.problem.emit(_("This run cannot be recorded: {error}").format(error=error))

    def _keep_recording(self) -> None:
        """Save the recording of the run that ended."""
        if self._recorder is None or not self._recorder.recording:
            return
        try:
            kept = self._recorder.stop()
        except OSError as error:
            self.problem.emit(_("The recording could not be saved: {error}").format(error=error))
            return
        if kept is not None:
            self.recorded.emit()

    def restart(self) -> None:
        """Begin the run again from the start; with no run going, start one.

        The marks are cleared and the unfinished run is not counted in the history.
        """
        if self._practice.active:
            self._was_running = False  # an abandoned run does not count
            if self._recorder is not None:
                self._recorder.discard()
            self._release_microphone()
        self.start()

    def stop(self) -> None:
        """Stop the run where it is."""
        if self._practice.active:
            self._practice.stop()
        self._finished()

    def _finished(self) -> None:
        self._keep_recording()
        self._release_microphone()
        self._panel.set_running(False)
        self._view.key_sink = None
        self._view.set_awaited(())
        self._keyboard.set_hints(())
        self.running_changed.emit(False)
        self._panel.show_summary(self._practice.summary())
        if self._was_running and self._progress is not None and self._score is not None:
            self._progress.record(self._score, self._practice.marks.items())
        self._show_suggestions()
        self._was_running = False

    def _show_suggestions(self) -> None:
        """Show what to practice next, from the history, for the score being practiced."""
        if self._progress is not None and self._score is not None:
            self._panel.show_suggestions(self._progress.suggestions(self._score), self._score)

    def _forget(self) -> None:
        """Delete the practice history."""
        if self._progress is not None:
            self._progress.forget()
        self._show_suggestions()

    # Calibration --------------------------------------------------------------------------------

    def calibrate(self) -> None:
        """Measure the input delay by tapping along with clicks from the chosen input."""
        self.stop()
        dialog = CalibrationDialog(self._player, self._panel)
        self._calibrating = dialog
        dialog.finished.connect(self._calibration_done)
        dialog.start()
        dialog.show()

    def _calibration_done(self) -> None:
        if self._calibrating is not None:
            self._calibrating.deleteLater()
        self._calibrating = None

    @Slot(float)
    def _tap_calibration(self, at: float | None = None) -> None:
        if self._calibrating is not None:
            self._calibrating.tap(at)

    # Exercises ---------------------------------------------------------------------------------

    def companion(self, woodblock: bool = False) -> Player:
        """A player for an exercise's own score, on the practice player's clock.

        It plays on the practice player's sound, or on the rhythm game's woodblock when
        ``woodblock`` is asked and there is one.
        """
        return self._player.companion(self._woodblock if woodblock else None)

    def divert(
        self,
        sink: Callable[[int, int, float | None], None] | None,
        pedal: Callable[[bool, float | None], None] | None = None,
    ) -> None:
        """Send the notes played to ``sink`` instead of a run, or to runs again with None.

        An exercise is told every key of the MIDI keyboard and, when the microphone is the
        input, every note it hears, which it listens for while the notes go to the exercise.
        ``sink`` is called with the pitch, the velocity (0 for a release) and the clock time
        (None for now), from any thread; ``pedal`` with the sustain pedal's state and the time.
        """
        self.stop()  # which closes the microphone of the exercise left
        self._sink = sink
        self._pedal_sink = pedal
        if sink is not None and self._listener is not None and self._panel.input() == MICROPHONE:
            self._take_microphone()

    def _note(self, pitch: int, velocity: int, at: float | None = None) -> None:
        """Hand a played note to the open exercise, or to the run."""
        sink = self._sink
        if sink is not None:
            sink(pitch, velocity, at)
        else:
            self._practice.note(pitch, velocity, at)

    # Notes in ----------------------------------------------------------------------------------

    def _key(self, pitch: int, velocity: int) -> None:
        """A key of the on-screen keyboard, on the interface thread."""
        if velocity > 0:
            self._tap_calibration()
        self._note(pitch, velocity)
        if self._panel.echo:
            self._player.sound(pitch, velocity)

    def _midi_pedal(self, down: bool) -> None:
        """The sustain pedal of a MIDI keyboard, on the MIDI thread: keys it holds stay held."""
        pedal = self._pedal_sink
        if self._sink is not None:
            if pedal is not None:
                pedal(down, None)
        else:
            self._practice.pedal(down)

    def _midi_note(self, pitch: int, velocity: int) -> None:
        """A key of a MIDI keyboard, on the MIDI thread: no widgets are touched here."""
        if velocity > 0 and self._calibrating is not None:
            self._midi_tapped.emit(self._player.now())  # the dialog takes it on its own thread
        self._note(pitch, velocity)
        if self._panel.echo:
            self._player.sound(pitch, velocity)
        self._live.append((pitch, velocity))

    def heard(self, notes: list[HeardNote], quiet: bool = False) -> None:
        """Notes the microphone heard, during a run that listens to it.

        The microphone tells only where notes begin, so a note ends when the next one begins,
        or when the sound falls ``quiet``.
        """
        listening = self.running or self._sink is not None
        if not (listening and self._panel.input() == MICROPHONE):
            self._singing = None
            return
        for note in notes:
            self._release_heard(note.time)
            self._note(note.pitch, HEARD_VELOCITY, note.time)
            self._singing = note.pitch
        if quiet and not notes:
            self._release_heard(None)

    def _release_heard(self, at: float | None) -> None:
        if self._singing is not None:
            self._note(self._singing, 0, at)
            self._singing = None

    # Marks out ----------------------------------------------------------------------------------

    def tick(self) -> None:
        """Judge what was played, and show it on the score, the keyboard and the panel."""
        while self._live:
            pitch, velocity = self._live.popleft()
            if velocity:
                self._held.add(pitch)
            else:
                self._held.discard(pitch)
        self._keyboard.set_shown(self._held)
        judgements = self._practice.tick()
        if self._recorder is not None:
            self._recorder.judged(judgements)
            if self._practice.active:
                self._recorder.sample()
        if judgements:
            self._view.practice.hit(judgements)
            self._view.set_marks(self._practice.marks)
            self._panel.show_summary(self._practice.summary())
            self._panel.show_last(judgements[-1])
        if self._practice.active:
            self._view.set_awaited(self._practice.awaited)
            self._keyboard.set_hints(self._practice.hints)
            self._view.practice.set_played(self._practice.played, self._panel.chosen_staves())
            self._view.tick_animation()
        elif self._was_running:
            self._finished()
