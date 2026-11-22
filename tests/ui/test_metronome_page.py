"""The one metronome: the bottom bar's button opens its page, which holds every metronome setting.

The stand-alone metronome, the click along with the score and the count-in all live on the
Metronome page; the bar shows a small swinging pendulum whenever any of them ticks, so a
metronome left running is never out of sight.
"""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui import pendulum
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    from euterpes.ui.main_window import MainWindow

    clock = FakeClock(10.0)
    synth = RecordingSynth()
    shown = MainWindow(Session(minuet()), Player(clock, synth), load_music_font())
    shown.resize(1100, 760)
    shown.show()
    qt.processEvents()
    yield shown, clock, synth
    shown._player.stop_pulse()
    shown._session.set_text(shown._session._saved)
    shown.close()


def _run(window, clock, seconds: float) -> None:
    for _ in range(round(seconds * 60)):
        clock.advance(1 / 60)
        window._tick()


def test_the_bar_button_opens_the_metronome_page_and_sounds_nothing(window):
    from euterpes.ui.main_window import METRONOME

    shown, clock, synth = window
    QTest.mouseClick(shown._bar.metronome_button, Qt.MouseButton.LeftButton)
    assert shown.page == METRONOME
    assert not shown._player.pulse_running
    _run(shown, clock, 1.0)
    assert synth.of("click") == []


def test_the_click_along_with_the_music_is_set_on_the_page(window):
    shown, clock, synth = window
    page = shown._metronome
    page._click.setChecked(True)
    assert settings.get(settings.METRONOME_ON) is True
    assert shown._bar._clicking, "the bar's button lights up while the score clicks"
    page._count_in.setValue(2)
    assert settings.get(settings.COUNT_IN_BARS) == 2
    shown._player_toggle()
    _run(shown, clock, 2.0)
    shown._player_stop()
    assert synth.of("click"), "the score did not click along"
    page._click.setChecked(False)
    page._count_in.setValue(0)
    assert not shown._bar._clicking


def test_the_stored_clicks_show_on_the_page_at_start(qt):
    from euterpes.ui.main_window import MainWindow

    settings.put(settings.METRONOME_ON, True)
    settings.put(settings.COUNT_IN_BARS, 3)
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    try:
        assert shown._metronome._click.isChecked()
        assert shown._metronome._count_in.value() == 3
        assert shown._bar._clicking
    finally:
        settings.put(settings.METRONOME_ON, False)
        settings.put(settings.COUNT_IN_BARS, 0)
        shown._session.set_text(shown._session._saved)
        shown.close()


def test_playing_the_score_stops_the_metronome_and_its_button_says_so(window):
    from euterpes.ui.main_window import METRONOME

    shown, clock, _synth = window
    shown.show_page(METRONOME)
    page = shown._metronome
    page.toggle()
    assert page._start.text() == "Stop"
    shown._player_toggle()  # the score plays: the stand-alone metronome stops
    _run(shown, clock, 0.2)
    assert not shown._player.pulse_running
    assert page._start.text() == "Start"
    shown._player_stop()


def test_a_metronome_left_running_swings_in_the_bar_on_every_other_page(window):
    from euterpes.ui.main_window import METRONOME, WRITE

    shown, clock, _synth = window
    shown.show_page(METRONOME)
    shown._metronome.toggle()
    _run(shown, clock, 0.2)
    assert not shown._bar.pendulum.isVisible(), "the page shows its own pendulum"
    shown.show_page(WRITE)
    _run(shown, clock, 0.6)
    assert shown._bar.pendulum.isVisible()
    angles = set()
    for _ in range(20):
        _run(shown, clock, 0.05)
        angles.add(round(shown._bar.pendulum.angle()))
    assert len(angles) > 3, "the bar's pendulum stands still"
    shown._metronome.stop()
    _run(shown, clock, 0.1)
    assert not shown._bar.pendulum.isVisible()


def test_the_slider_and_the_stick_share_one_range_of_tempos(window):
    shown, _clock, _synth = window
    slider = shown._metronome._slider
    assert (slider.minimum(), slider.maximum()) == (pendulum.SLOWEST, pendulum.FASTEST)
