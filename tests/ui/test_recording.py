"""The recording window and its controller, with a fake clock and fake inputs."""

from fractions import Fraction

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QMessageBox

from euterpes import i18n
from euterpes.core.practice import HeardNote
from euterpes.services.player import Player
from euterpes.services.recorder import Recorder
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.practice_panel import MICROPHONE, MIDI_PREFIX
from euterpes.ui.recording_controller import RecordingController
from euterpes.ui.recording_dialog import RecordingDialog
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


class FakeMidi:
    def __init__(self, fail=False):
        self.fail, self.callback, self.opened, self.closed = fail, None, [], 0

    def port_names(self):
        return ["Keys"]

    def open(self, name, on_note, on_pedal=None):
        if self.fail:
            raise RuntimeError("busy")
        self.opened.append(name)
        self.callback = on_note

    def close(self):
        self.closed += 1


class FakeListener:
    def __init__(self):
        self.started = self.stopped = 0
        self.muted = False

    def start(self, _user=""):
        self.started += 1

    def stop(self, _user=None):
        self.stopped += 1


@pytest.fixture
def setup(qt):
    clock = FakeClock(10.0)
    player = Player(clock, RecordingSynth())
    midi, listener = FakeMidi(), FakeListener()
    controller = RecordingController(None, player, Recorder(player), midi, listener)
    scores, problems = [], []
    controller.opened.connect(lambda text, note: scores.append((text, note)))
    controller.problem.connect(problems.append)
    controller.show()
    return controller, player, clock, midi, listener, scores, problems


def choose(controller, data):
    box = controller.dialog._input
    box.setCurrentIndex(box.findData(data))


def test_the_inputs_offered_are_keys_midi_ports_and_the_microphone(setup):
    controller = setup[0]
    box = controller.dialog._input
    assert [box.itemData(i) for i in range(box.count())] == [
        "keyboard",
        MIDI_PREFIX + "Keys",
        MICROPHONE,
    ]


def test_midi_notes_become_a_new_score(setup):
    controller, player, clock, midi, _listener, scores, _problems = setup
    choose(controller, MIDI_PREFIX + "Keys")
    controller.dialog._count_in.setValue(0)
    controller.start()
    assert midi.opened == ["Keys"]
    origin = player.pulse_origin
    for number, pitch in enumerate((60, 62, 64, 65)):
        clock.time = origin + number * 0.75
        midi.callback(pitch, 90)
        clock.time += 0.7
        midi.callback(pitch, 0)
    controller.finish()
    assert midi.closed == 1
    [(text, note)] = scores
    assert "\\score" in text and "c'" in text
    assert "rounded to" in note
    assert not controller.running


def test_the_on_screen_keys_record_too(setup):
    controller, player, clock, _midi, _listener, scores, _problems = setup
    controller.dialog._count_in.setValue(0)
    controller.start()
    clock.time = player.pulse_origin
    controller.dialog.keyboard.note.emit(60, 90)
    clock.time += 1.0
    controller.dialog.keyboard.note.emit(60, 0)
    controller.finish()
    assert len(scores) == 1


def test_the_microphone_is_opened_for_recording_and_closed_after(setup):
    controller, player, clock, _midi, listener, scores, _problems = setup
    choose(controller, MICROPHONE)
    controller.dialog._count_in.setValue(0)
    controller.start()
    assert listener.started == 1
    origin = player.pulse_origin
    controller.heard([HeardNote(origin + 0.0, 60, 0.5), HeardNote(origin + 0.5, 62, 0.5)])
    clock.time = origin + 1.0
    controller.finish()
    assert listener.stopped == 1
    assert len(scores) == 1


def test_recording_from_a_muted_microphone_says_so_and_does_not_start(setup):
    controller, _player, _clock, _midi, listener, _scores, problems = setup
    listener.muted = True
    choose(controller, MICROPHONE)
    controller.start()
    assert not controller.running and listener.started == 0
    assert problems and "muted" in problems[0]
    listener.muted = False
    controller.start()
    assert controller.running and listener.started == 1


def test_nothing_played_makes_no_score(setup):
    controller, _player, _clock, _midi, _listener, scores, _problems = setup
    controller.start()
    controller.finish()
    assert scores == []


def test_a_keyboard_that_cannot_be_opened_is_reported(setup):
    controller, _player, _clock, midi, _listener, _scores, problems = setup
    midi.fail = True
    choose(controller, MIDI_PREFIX + "Keys")
    controller.start()
    assert not controller.running
    assert problems and "busy" in problems[0]


def test_closing_the_window_throws_the_recording_away(setup):
    controller, _player, _clock, midi, _listener, scores, _problems = setup
    choose(controller, MIDI_PREFIX + "Keys")
    controller.start()
    controller.dialog.reject()
    assert not controller.running and midi.closed == 1
    assert scores == []


@pytest.fixture
def main_window(qt):
    clock = FakeClock(10.0)
    shown = MainWindow(Session(minuet()), Player(clock, RecordingSynth()), load_music_font())
    shown.show()
    yield shown, clock
    shown._session.set_text(shown._session._saved)  # nothing unsaved: close without asking
    shown.close()


def play_one_note(shown, clock):
    """Record one note with the on-screen keys, ready to be made into a score."""
    recording = shown._parts.recording
    recording.dialog._count_in.setValue(0)
    recording.start()
    clock.time = shown._player.pulse_origin
    recording.dialog.keyboard.note.emit(60, 90)
    clock.time += 1.0
    recording.dialog.keyboard.note.emit(60, 0)


def answering(monkeypatch, *answers):
    """Answer the questions asked, one answer each; returns the list of questions."""
    asked, waiting = [], list(answers)

    def question(*args, **_kwargs):
        asked.append(args[2])
        return waiting.pop(0)

    monkeypatch.setattr(QMessageBox, "question", question)
    return asked


def test_a_recording_asks_before_it_replaces_edits_made_while_its_window_was_open(
    main_window, monkeypatch
):
    shown, clock = main_window
    buttons = QMessageBox.StandardButton
    asked = answering(monkeypatch, buttons.Cancel, buttons.Discard)
    shown.files.record_dialog()
    recording = shown._parts.recording
    shown._editor.insertPlainText("% my unsaved work\n")
    play_one_note(shown, clock)
    recording.finish()
    assert len(asked) == 1
    assert "my unsaved work" in shown._editor.toPlainText()
    # Refused, the take waits: Stop and make the score offers it again.
    assert recording.dialog.isVisible() and recording.dialog._stop.isEnabled()
    recording.dialog._stop.click()
    assert len(asked) == 2
    assert "my unsaved work" not in shown._editor.toPlainText()
    assert "\\score" in shown._editor.toPlainText()
    assert not recording.dialog.isVisible()


def test_changes_given_up_when_recording_was_asked_for_are_not_asked_about_again(
    main_window, monkeypatch
):
    shown, clock = main_window
    asked = answering(monkeypatch, QMessageBox.StandardButton.Discard)
    shown._editor.insertPlainText("% scrap\n")
    shown.files.record_dialog()
    play_one_note(shown, clock)
    shown._parts.recording.finish()
    assert len(asked) == 1
    assert "scrap" not in shown._editor.toPlainText()


def test_a_waiting_recording_is_thrown_away_when_its_window_closes(main_window, monkeypatch):
    shown, clock = main_window
    asked = answering(monkeypatch, QMessageBox.StandardButton.Cancel)
    shown.files.record_dialog()
    recording = shown._parts.recording
    shown._editor.insertPlainText("% mine\n")
    play_one_note(shown, clock)
    recording.finish()
    recording.dialog.reject()
    assert not recording.dialog._stop.isEnabled()
    recording.finish()
    assert len(asked) == 1
    assert "mine" in shown._editor.toPlainText()


@pytest.mark.parametrize(
    ("code", "name"), [("en", "sixteenth notes (1/16)"), ("de", "Sechzehntelnoten (1/16)")]
)
def test_the_rounding_is_named_inside_a_sentence_as_the_language_writes_it(code, name):
    try:
        i18n.load(code)
        assert RecordingDialog.grid_name(Fraction(1, 16)) == name
    finally:
        i18n.load("en")
