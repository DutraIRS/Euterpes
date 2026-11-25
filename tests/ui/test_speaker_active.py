"""The speaker in the bottom bar is coloured while the program makes sound."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from euterpes.ui.transport_bar import TransportBar
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


def test_the_speaker_changes_colour_and_tip_while_sounding_and_back_at_rest(qt):
    bar = TransportBar()
    resting = bar._sound.icon().pixmap(24, 24).toImage()
    tip = bar._sound.toolTip()
    bar.show_sounding(True)
    assert bar.sounding
    assert bar._sound.icon().pixmap(24, 24).toImage() != resting
    assert bar._sound.toolTip() != tip
    bar.show_sounding(False)
    assert not bar.sounding
    assert bar._sound.icon().pixmap(24, 24).toImage() == resting
    assert bar._sound.toolTip() == tip


def test_a_muted_speaker_stays_the_muted_colour_even_while_sounding(qt):
    bar = TransportBar()
    bar.show_sound(True)
    muted = bar._sound.icon().pixmap(24, 24).toImage()
    bar.show_sounding(True)
    assert bar._sound.icon().pixmap(24, 24).toImage() == muted


def test_the_window_lights_the_speaker_while_the_music_plays(qt):
    clock = FakeClock(10.0)
    shown = MainWindow(Session(minuet()), Player(clock, RecordingSynth()), load_music_font())
    shown.show()
    qt.processEvents()
    try:
        shown._tick()
        assert not shown._bar.sounding
        shown._player.play()
        shown._tick()
        assert shown._bar.sounding
        shown._player.stop()
        shown._tick()
        assert not shown._bar.sounding
    finally:
        shown._session.set_text(shown._session._saved)
        shown.close()
