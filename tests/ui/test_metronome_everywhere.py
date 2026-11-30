"""The bar's metronome belongs to no page: only music, a practice run or the tuner stop it."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import LIBRARY, METRONOME, PRACTICE, TUNER, WRITE
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth

PAGES = (WRITE, PRACTICE, TUNER, METRONOME, LIBRARY)


@pytest.fixture
def window(qt):
    clock = FakeClock(10.0)
    shown = MainWindow(Session(minuet()), Player(clock, RecordingSynth()), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    yield shown, clock
    shown._metronome.stop()
    shown._session.set_text(shown._session._saved)
    shown.close()


@pytest.mark.parametrize("start", PAGES)
@pytest.mark.parametrize("target", PAGES)
def test_going_from_any_page_to_any_other_leaves_the_metronome_running(window, qt, start, target):
    shown, _clock = window
    shown.show_page(start)
    shown._bar._metronome.setChecked(True)  # the button below, as clicked
    qt.processEvents()
    assert shown.metronome_on and shown._player.pulse_running
    shown.show_page(target)
    qt.processEvents()
    shown._tick()
    assert shown.metronome_on and shown._player.pulse_running
    assert shown._bar.metronome_on


def test_the_bar_button_and_the_pages_start_both_work_on_the_metronome_page(window, qt):
    shown, _clock = window
    shown.show_page(METRONOME)
    shown._bar._metronome.setChecked(True)
    shown._tick()
    assert shown._player.pulse_running
    assert shown._bar.swinging, "the little pendulum below swings on the metronome page too"
    shown._metronome.stop()
    shown._tick()
    assert not shown._player.pulse_running
    shown._metronome._start.click()  # the page's own Start
    shown._tick()
    assert shown._player.pulse_running and shown._bar.metronome_on
    assert shown._bar.swinging


def test_the_tuner_listening_or_sounding_its_tone_stops_the_metronome(window, qt):
    shown, _clock = window
    shown.show_page(TUNER)
    shown._metronome.set_on(True)
    shown.sound.tone_toggled(True)
    assert not shown.metronome_on
    shown._metronome.set_on(True)
    shown.sound.tone_toggled(False)
    assert shown.metronome_on, "silencing the tone is not a reason to stop it"


def test_both_pendulums_swing_in_the_same_direction(window, qt):
    shown, _clock = window
    shown.show_page(METRONOME)
    shown._metronome.pendulum.side = -1.0
    shown._metronome._start.click()
    shown._tick()
    assert shown._bar.pendulum.side == -1.0
    assert (shown._metronome.pendulum.angle() < 0) == (shown._bar.pendulum.angle() < 0)
