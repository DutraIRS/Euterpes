"""The Practice page: its piano, its microphone and its MIDI keyboard."""

import threading

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtWidgets import QProgressBar

from euterpes import settings
from euterpes.dsp.pitch import YinTracker
from euterpes.services.listening import Listener
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import IDLE_TICK_MS, PRACTICE, TICK_MS, WRITE, MainWindow
from euterpes.ui.nav_rail import METRONOME, TUNER
from euterpes.ui.practice_panel import KEYBOARD, MICROPHONE, MIDI_PREFIX
from euterpes.ui.score_view import load_music_font
from euterpes.ui.window_parts import Outside
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth

KEYS = MIDI_PREFIX + "Keys"


class FakeSource:
    """A microphone that only says whether it is open."""

    sample_rate = 44100

    def __init__(self):
        self.open = False

    def names(self):
        return []

    def choose(self, name):
        pass

    def start(self, on_block):
        self.open = True

    def stop(self):
        self.open = False


class FakeMidi:
    """MIDI keyboards, one port open at a time, as the real adapter."""

    def __init__(self):
        self.callback = None

    def port_names(self):
        return ["Keys", "Broken"]

    def open(self, name, on_note, on_pedal=None):
        self.callback = None  # the port open before is closed first
        if name == "Broken":
            raise RuntimeError("busy")
        self.callback = on_note

    def close(self):
        self.callback = None


@pytest.fixture
def practice(qt, tmp_path):
    clock = FakeClock(10.0)
    source, midi = FakeSource(), FakeMidi()
    listener = Listener(source, YinTracker(source.sample_rate), clock)
    shown = MainWindow(
        Session(minuet()),
        Player(clock, RecordingSynth()),
        load_music_font(),
        Outside(listener=listener, midi=midi, takes_dir=tmp_path / "takes"),
    )
    shown.show()
    shown.show_page(PRACTICE)
    qt.processEvents()
    yield shown, clock, source, midi
    shown.close()


def pick(shown, data):
    """Choose a practice input, as a click in the list does."""
    box = shown._panel._input
    box.setCurrentIndex(box.findData(data))
    box.activated.emit(box.currentIndex())


def record_with(shown, data):
    """Open the Record window and start recording from an input."""
    shown.files.record_dialog()
    recording = shown._parts.recording
    box = recording.dialog._input
    box.setCurrentIndex(box.findData(data))
    recording.start()
    return recording


def test_the_practice_page_always_raises_its_piano(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.show()
    qt.processEvents()
    try:
        shown.show_piano(False)
        shown.show_page(PRACTICE)
        qt.processEvents()
        assert shown._keyboard.isVisible()
    finally:
        shown.close()


@pytest.mark.parametrize(
    ("chosen", "connected", "found"),
    [
        ("Piano 1", ["Synth 0", "Piano 2"], "Piano 2"),  # as Windows numbers them
        ("P-45:P-45 MIDI 1 20:0", ["P-45:P-45 MIDI 1 24:0"], "P-45:P-45 MIDI 1 24:0"),  # Linux
        ("Piano 1", ["Piano 0", "Piano 1"], "Piano 1"),
        ("Piano 1", ["Synth 0"], None),
    ],
)
def test_the_midi_keyboard_chosen_is_found_under_another_number(practice, chosen, connected, found):
    settings.put(settings.PRACTICE_INPUT, MIDI_PREFIX + chosen)
    panel = practice[0]._panel
    panel.set_midi_ports(connected)
    assert panel.input() == (MIDI_PREFIX + found if found else KEYBOARD)


def test_the_microphone_follows_an_input_chosen_during_a_run(practice):
    shown, _clock, source, _midi = practice
    pick(shown, MICROPHONE)
    shown._practice.start()
    assert source.open
    pick(shown, KEYBOARD)
    assert not source.open
    pick(shown, MICROPHONE)
    assert source.open and shown._practice.running
    pick(shown, KEYBOARD)
    shown._practice.stop()
    assert not source.open


def test_the_text_holds_still_while_a_run_goes_on(practice):
    shown, _clock, _source, _midi = practice
    editor = shown._editor
    editor.insertPlainText("% a change to undo\n")
    text = editor.toPlainText()
    shown._practice.start()
    assert editor.isReadOnly()
    shown.undo()  # waits for the run to end
    assert editor.toPlainText() == text
    shown._practice.stop()
    assert not editor.isReadOnly()
    shown.undo()
    assert editor.toPlainText() != text
    shown._session.set_text(shown._session._saved)


def test_a_run_closes_its_microphone_even_when_options_changed_the_input(practice):
    shown, _clock, source, _midi = practice
    pick(shown, MICROPHONE)
    shown._practice.start()
    settings.put(settings.PRACTICE_INPUT, KEYBOARD)
    shown.apply_preferences()
    shown._practice.stop()
    assert not source.open


def test_restarting_with_another_input_closes_the_microphone(practice):
    shown, _clock, source, _midi = practice
    pick(shown, MICROPHONE)
    shown._practice.start()
    settings.put(settings.PRACTICE_INPUT, KEYBOARD)
    shown.apply_preferences()
    shown._practice.restart()
    assert not source.open


def test_an_exercise_closes_the_microphone_it_opened(practice):
    shown, _clock, source, _midi = practice
    pick(shown, MICROPHONE)
    shown._practice.divert(lambda *_note: None)
    assert source.open
    pick(shown, KEYBOARD)
    assert not source.open
    pick(shown, MICROPHONE)
    assert source.open
    settings.put(settings.PRACTICE_INPUT, KEYBOARD)
    shown.apply_preferences()
    shown._practice.divert(None)
    assert not source.open


def test_a_run_that_stops_leaves_the_microphone_to_the_record_window(practice):
    shown, _clock, source, _midi = practice
    pick(shown, MICROPHONE)
    shown._practice.start()
    recording = record_with(shown, MICROPHONE)
    shown._practice.stop()
    assert source.open and recording.running
    shown._practice.start()
    recording.dialog.reject()
    assert source.open  # and the other way round
    shown._practice.stop()
    assert not source.open


def test_there_is_nothing_to_practice_in_a_score_without_staves(practice):
    shown, _clock, _source, _midi = practice
    said = []
    shown._practice.problem.disconnect()
    shown._practice.problem.connect(said.append)
    shown._editor.setPlainText("")
    shown._reread_now()
    shown._practice.start()
    assert said == ["There is nothing to practice yet: the score has no staff."]
    assert not shown._practice.running


def test_the_window_ticks_slowly_until_there_is_something_to_move(practice):
    shown, _clock, _source, _midi = practice

    def interval():
        shown._tick()
        return shown._ticker.interval()

    pick(shown, KEYBOARD)
    assert interval() == IDLE_TICK_MS
    pick(shown, KEYS)  # its keys light the piano as they are played
    assert interval() == TICK_MS
    pick(shown, MICROPHONE)
    assert interval() == IDLE_TICK_MS  # not opened until a run
    shown._practice.start()
    assert interval() == TICK_MS
    shown._practice.stop()
    shown.show_page(METRONOME)
    assert interval() == IDLE_TICK_MS
    shown._metronome.toggle()
    assert interval() == TICK_MS
    shown._metronome.toggle()
    assert interval() == IDLE_TICK_MS
    shown.show_page(TUNER)
    assert interval() == IDLE_TICK_MS


def test_a_calibration_tapped_on_a_midi_keyboard_stays_off_the_midi_thread(
    practice, qt, monkeypatch
):
    shown, clock, _source, _midi = practice
    pick(shown, KEYS)
    shown._practice.calibrate()
    dialog = shown._practice._calibrating
    clock.time = dialog._begin + dialog._state.clicks[0] + 0.1
    on_main = []
    set_value = QProgressBar.setValue

    def watched(bar, value):
        on_main.append(threading.current_thread() is threading.main_thread())
        set_value(bar, value)

    monkeypatch.setattr(QProgressBar, "setValue", watched)
    keyboard = threading.Thread(target=lambda: shown._practice._midi_note(60, 90))
    keyboard.start()
    keyboard.join()
    assert on_main == [], "a widget was touched from the MIDI thread"
    clock.advance(0.4)  # the tap counts from when the key was pressed, not from when it is shown
    qt.processEvents()
    assert on_main == [True]
    assert [tap.at for tap in dialog._state.taps] == [pytest.approx(dialog._state.clicks[0] + 0.1)]
    dialog.reject()


def test_the_tap_button_of_a_calibration_counts(practice):
    shown, clock, _source, _midi = practice
    shown._practice.calibrate()
    dialog = shown._practice._calibrating
    clock.time = dialog._begin + dialog._state.clicks[0] + 0.1
    dialog._tap.click()  # whose signal says whether it is checked, which is no time
    assert [tap.at for tap in dialog._state.taps] == [pytest.approx(dialog._state.clicks[0] + 0.1)]
    dialog.reject()


def test_the_practice_keyboard_listens_again_after_the_record_window_used_it(practice):
    shown, _clock, _source, midi = practice
    pick(shown, KEYS)
    assert midi.callback == shown._practice._midi_note
    recording = record_with(shown, KEYS)
    assert midi.callback == recording._midi_note
    recording.dialog.reject()
    assert midi.callback == shown._practice._midi_note


def test_leaving_practice_does_not_close_the_keyboard_being_recorded(practice):
    shown, _clock, _source, midi = practice
    pick(shown, KEYS)
    recording = record_with(shown, KEYS)
    shown.show_page(WRITE)
    assert midi.callback == recording._midi_note
    recording.dialog.reject()
    assert midi.callback is None
    shown.show_page(PRACTICE)
    assert midi.callback == shown._practice._midi_note


def test_a_keyboard_the_record_window_could_not_open_stays_with_practice(practice, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    shown, _clock, _source, midi = practice
    pick(shown, KEYS)
    said = []
    monkeypatch.setattr(QMessageBox, "information", lambda _parent, _title, text: said.append(text))
    record_with(shown, MIDI_PREFIX + "Broken")
    assert len(said) == 1
    assert midi.callback == shown._practice._midi_note
