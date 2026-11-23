"""Practice with the metronome running: the run still waits for you, and Stop stops it all."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    from euterpes.ui.main_window import MainWindow

    clock = FakeClock(10.0)
    synth = RecordingSynth()
    shown = MainWindow(Session(minuet()), Player(clock, synth), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    yield shown, clock, synth
    shown._practice.stop()
    shown._metronome.stop()
    shown._session.set_text(shown._session._saved)
    shown.close()


def _run(window, clock, seconds):
    for _ in range(round(seconds * 60)):
        clock.advance(1 / 60)
        window._tick()


def _start_practice_with_the_metronome_on(shown, clock):
    from euterpes.ui.main_window import PRACTICE

    shown._metronome.set_on(True)
    _run(shown, clock, 1.0)
    shown.show_page(PRACTICE)
    shown._practice._panel._tempo.setChecked(False)  # Wait for me
    shown._practice.start()


def test_wait_for_me_waits_although_the_metronome_ticks(window):
    shown, clock, _synth = window
    _start_practice_with_the_metronome_on(shown, clock)
    _run(shown, clock, 4.0)
    assert shown._practice.running
    assert shown._player.position() < 1.0, "the score went on without the player"


def test_stopping_practice_stops_the_metronome_too(window):
    shown, clock, synth = window
    _start_practice_with_the_metronome_on(shown, clock)
    _run(shown, clock, 1.0)
    shown._practice.stop()
    _run(shown, clock, 0.2)
    assert not shown.metronome_on and not shown._bar.metronome_on
    heard = len(synth.of("click"))
    _run(shown, clock, 2.0)
    assert len(synth.of("click")) == heard, "something still clicks after Stop"


def test_wait_for_me_waits_in_clair_de_lune(qt):
    from euterpes.paths import resource_path
    from euterpes.ui.main_window import MainWindow

    text = next(resource_path("library_seed").rglob("*clair*.ly")).read_text(encoding="utf-8")
    clock = FakeClock(10.0)
    shown = MainWindow(Session(text), Player(clock, RecordingSynth()), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    try:
        _start_practice_with_the_metronome_on(shown, clock)
        _run(shown, clock, 6.0)
        print("position", shown._player.position(), "awaited", shown._practice._practice.awaited)
        assert shown._practice.running
        first = min(n.start for n in shown._player.notes)
        assert shown._player.position() < first + 1.0, "the score went on without the player"
    finally:
        shown._practice.stop()
        shown._metronome.stop()
        shown.close()


def test_play_on_the_practice_page_starts_a_run_and_stop_stops_everything(window):
    from euterpes.ui.main_window import PRACTICE

    shown, clock, synth = window
    shown._metronome.set_on(True)
    shown.show_page(PRACTICE)
    shown._bar.play_pause.emit()
    assert shown._practice.running, "Play on the Practice page starts practice"
    _run(shown, clock, 3.0)
    assert shown._player.position() < 1.0, "and it waits for the player"
    shown._bar.stop.emit()
    _run(shown, clock, 0.2)
    assert not shown._practice.running and not shown.metronome_on
    heard = len(synth.of("click"))
    _run(shown, clock, 2.0)
    assert len(synth.of("click")) == heard


def test_restart_begins_the_run_again_from_the_start(window):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    from euterpes.ui.main_window import PRACTICE

    shown, clock, _synth = window
    shown._metronome.set_on(True)
    shown.show_page(PRACTICE)
    panel = shown._practice._panel
    assert not panel._restart.isVisible(), "no Restart before a run"
    shown._practice.start()
    assert panel._restart.isVisible()
    # Play the awaited notes for a while so the run moves on.
    for _ in range(6):
        for pitch in sorted(shown._practice._practice.hints):
            shown._practice._key(pitch, 90)
            shown._practice._key(pitch, 0)
        _run(shown, clock, 0.6)
    moved = shown._player.position()
    assert moved > 0.5 and shown._practice._practice.summary().expected
    QTest.mouseClick(panel._restart, Qt.MouseButton.LeftButton)
    _run(shown, clock, 0.1)
    assert shown._practice.running
    assert shown._player.position() < 0.3, "back at the start"
    assert not shown._practice._practice.marks, "the marks are cleared"
    assert shown.metronome_on, "a restart is not a stop"
    shown.show_page(PRACTICE)
    shown._restart_practice()  # Ctrl+R does the same
    assert shown._practice.running
