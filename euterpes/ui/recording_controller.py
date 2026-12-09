"""Runs the recording window: inputs in, the take notated and opened as a new score.

Notes from a MIDI keyboard arrive on the MIDI thread and go straight to the recorder, which is
safe for that. The microphone is opened only while recording and closed at the end. What is
played stays in memory; nothing is saved until the user saves the score.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QWidget

from euterpes.core.importers.writing import write_score
from euterpes.core.ports import MidiInput
from euterpes.core.practice import HeardNote
from euterpes.core.recording import MAX_SECONDS, take_to_score
from euterpes.i18n import _, n_
from euterpes.services.listening import Listener
from euterpes.services.player import Player
from euterpes.services.recorder import Recorder
from euterpes.ui.practice_panel import MICROPHONE, MIDI_PREFIX
from euterpes.ui.recording_dialog import RecordingDialog, RecordingOptions

TICK_MS = 40
"""How often the recorder is looked at while recording."""

HEARD_VELOCITY = 80
"""The loudness given to notes heard through the microphone."""

LISTENING = "recording"
"""Who the microphone is held for here: practice may be listening at the same time."""


class RecordingController(QObject):
    """Opens the recording window and turns what is played into a score."""

    opened = Signal(str, str)
    """A score to open as new: its LilyPond text and a note to show with it."""
    problem = Signal(str)
    """Something the user should know, such as a keyboard that cannot be opened."""
    midi_taken = Signal()
    """A MIDI port is about to be opened here, which closes the one open before."""
    midi_freed = Signal()
    """The MIDI port is no longer used here."""

    def __init__(
        self,
        window: QWidget,
        player: Player,
        recorder: Recorder,
        midi: MidiInput | None = None,
        listener: Listener | None = None,
    ) -> None:
        super().__init__(window)
        self._player = player
        self._recorder = recorder
        self._midi = midi
        self._listener = listener
        self._dialog = RecordingDialog(window)
        self._options: RecordingOptions | None = None
        self._midi_open = False
        self._microphone_open = False
        self._waiting: tuple[str, str] | None = None
        """A score made and not yet opened: its text and the note to show with it."""
        self.may_replace: Callable[[], bool] = lambda: True
        """Whether the open score may give way to the one just recorded."""
        self._timer = QTimer(self)
        self._timer.setInterval(TICK_MS)
        self._timer.timeout.connect(self.tick)
        self._dialog.start_clicked.connect(self.start)
        self._dialog.stop_clicked.connect(self.finish)
        self._dialog.refresh_clicked.connect(self.refresh_ports)
        self._dialog.keyboard.note.connect(self._key)
        self._dialog.finished.connect(lambda _result: self.cancel())

    @property
    def dialog(self) -> RecordingDialog:
        """The window."""
        return self._dialog

    @property
    def running(self) -> bool:
        """Whether a recording is going on."""
        return self._recorder.active

    def show(self) -> None:
        """Open the window, listing the MIDI keyboards connected now."""
        self.refresh_ports()
        self._dialog.show()
        self._dialog.raise_()

    def refresh_ports(self) -> None:
        """List the MIDI keyboards connected now."""
        self._dialog.set_inputs(self._midi.port_names() if self._midi is not None else [])

    # Running ------------------------------------------------------------------------------------

    def start(self) -> None:
        """Open the chosen input and begin recording."""
        options = self._dialog.options()
        if not self._open_input(options.source):
            return
        self._waiting = None  # recording again gives up the take not opened
        self._options = options
        self._recorder.start(
            options.tempo,
            options.time,
            options.count_in,
            options.metronome,
            single_voice=options.source == MICROPHONE,
        )
        self._dialog.set_running(True)
        self._dialog.show_status(
            _("Recording… play when the count-in ends, then press Stop and make the score.")
        )
        self._timer.start()

    def _open_input(self, source: str) -> bool:
        if source == MICROPHONE:
            return self._open_microphone()
        if source.startswith(MIDI_PREFIX) and self._midi is not None:
            self.midi_taken.emit()
            try:
                self._midi.open(source.removeprefix(MIDI_PREFIX), self._midi_note)
            except RuntimeError as error:
                self.midi_freed.emit()
                self.problem.emit(_("Could not open the keyboard: {error}").format(error=error))
                return False
            self._midi_open = True
        return True

    def _open_microphone(self) -> bool:
        if self._listener is None:
            self.problem.emit(_("There is no microphone to listen with."))
            return False
        if self._listener.muted:  # it would hear nothing of what is played
            self.problem.emit(
                _("The microphone is muted. Unmute it in the bottom bar to record with it.")
            )
            return False
        try:
            self._listener.start(LISTENING)
        except RuntimeError as error:
            self.problem.emit(_("The microphone could not be opened: {error}").format(error=error))
            return False
        self._microphone_open = True
        return True

    def _close_inputs(self) -> None:
        self._timer.stop()
        if self._midi is not None and self._midi_open:
            self._midi.close()
            self._midi_open = False
            self.midi_freed.emit()
        if self._listener is not None and self._microphone_open:
            self._listener.stop(LISTENING)
        self._microphone_open = False
        self._dialog.keyboard.release_all()
        self._dialog.set_running(False)

    def tick(self) -> None:
        """Show where the recording is, and finish when it reaches its limit."""
        progress = self._recorder.tick()
        if not self._recorder.active:
            self.finish()
        elif progress.counting_in:
            self._dialog.show_status(_("Count-in… get ready."))
        else:
            self._dialog.show_status(
                _("Recording: bar {bar}, beat {beat}.").format(bar=progress.bar, beat=progress.beat)
            )

    def cancel(self) -> None:
        """Throw away a recording in progress or waiting, as when the window is closed."""
        if self._recorder.active:
            self._recorder.stop()
        self._waiting = None
        self._close_inputs()

    def finish(self) -> None:
        """End the recording, notate it and open it as a new score.

        When the open score may not give way, the new one waits in this window, and calling
        this again offers it again.
        """
        if self._timer.isActive():
            self._waiting = self._notated()
        if self._waiting is None:
            return
        if not self.may_replace():
            self._dialog.offer_score()
            return
        text, note = self._waiting
        self._waiting = None
        self._dialog.set_running(False)
        self._dialog.hide()
        self.opened.emit(text, note)

    def _notated(self) -> tuple[str, str] | None:
        """Stop recording and write down what was played: the text and a note, if any."""
        options = self._options
        take = self._recorder.stop()
        self._close_inputs()
        if options is None:
            return None
        if not take.notes:
            self._dialog.show_status(_("Nothing was played. Press Start to try again."))
            return None
        score = take_to_score(take, options.tempo, options.time, options.grid, title=_("Recording"))
        note = _(
            "Recorded and rounded to {grid}: edit the text to tidy the rhythm, "
            "or record again from File > Record from keyboard or microphone."
        ).format(grid=self._dialog.grid_name(options.grid))
        if take.truncated:
            minutes = MAX_SECONDS // 60
            note += " " + n_(
                "Recording stopped at {minutes} minute.",
                "Recording stopped at {minutes} minutes.",
                minutes,
            ).format(minutes=minutes)
        return write_score(score), note

    # Notes in -----------------------------------------------------------------------------------

    def _key(self, pitch: int, velocity: int) -> None:
        """A key of the on-screen keyboard, on the interface thread."""
        self._recorder.note(pitch, velocity)
        self._player.sound(pitch, velocity)

    def _midi_note(self, pitch: int, velocity: int) -> None:
        """A key of a MIDI keyboard, on the MIDI thread: no widgets are touched here."""
        self._recorder.note(pitch, velocity)
        self._player.sound(pitch, velocity)

    def heard(self, notes: list[HeardNote]) -> None:
        """Notes the microphone heard, while recording from it."""
        if self.running and self._options and self._options.source == MICROPHONE:
            for note in notes:
                self._recorder.note(note.pitch, HEARD_VELOCITY, note.time)
