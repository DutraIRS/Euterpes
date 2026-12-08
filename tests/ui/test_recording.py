"""The recording window and its controller, with a fake clock and fake inputs."""

from fractions import Fraction

import pytest

from euterpes import i18n
from euterpes.core.practice import HeardNote
from euterpes.services.player import Player
from euterpes.services.recorder import Recorder
from euterpes.ui.practice_panel import MICROPHONE, MIDI_PREFIX
from euterpes.ui.recording_controller import RecordingController
from euterpes.ui.recording_dialog import RecordingDialog
from tests.fakes import FakeClock, RecordingSynth


class FakeMidi:
    def __init__(self, fail=False):
        self.fail, self.callback, self.opened, self.closed = fail, None, [], 0

    def port_names(self):
        return ["Keys"]

    def open(self, name, on_note):
        if self.fail:
            raise RuntimeError("busy")
        self.opened.append(name)
        self.callback = on_note

    def close(self):
        self.closed += 1


class FakeListener:
    def __init__(self):
        self.started = self.stopped = 0

    def start(self):
        self.started += 1

    def stop(self):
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


@pytest.mark.parametrize(
    ("code", "name"), [("en", "sixteenth notes (1/16)"), ("de", "Sechzehntelnoten (1/16)")]
)
def test_the_rounding_is_named_inside_a_sentence_as_the_language_writes_it(code, name):
    try:
        i18n.load(code)
        assert RecordingDialog.grid_name(Fraction(1, 16)) == name
    finally:
        i18n.load("en")
