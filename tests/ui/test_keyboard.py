"""The on-screen piano: the wall between the hands, and the collapse of the whole keyboard."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.keyboard import WALL_AT, PianoKeyboard, is_black
from tests.builders import MINUET
from tests.fakes import FakeClock, RecordingSynth


def test_the_wall_stands_before_the_f_nearest_the_middle(qt):
    keyboard = PianoKeyboard()
    keyboard.resize(610, 100)
    left = keyboard.key_rect(WALL_AT - 1)
    right = keyboard.key_rect(WALL_AT)
    assert not is_black(WALL_AT - 1) and not is_black(WALL_AT), "an E/F seam between white keys"
    assert left.right() <= keyboard.wall_x() <= right.left()
    assert keyboard.wall_x() == pytest.approx(keyboard.width() / 2, abs=keyboard.width() * 0.05)


def test_the_wall_is_drawn_over_the_keys(qt):
    keyboard = PianoKeyboard()
    keyboard.resize(610, 100)
    image = keyboard.grab().toImage()
    x = round(keyboard.wall_x())
    colours = {image.pixelColor(x, y).rgba() for y in range(10, 90, 10)}
    assert len(colours) == 1, "one colour down the whole height: a wall, not a key"


def test_the_practice_piano_collapses_and_returns(qt):
    from euterpes.ui.main_window import PRACTICE, WRITE, MainWindow
    from euterpes.ui.score_view import load_music_font

    shown = MainWindow(
        Session(MINUET.read_text(encoding="utf-8")),
        Player(FakeClock(10.0), RecordingSynth()),
        load_music_font(),
    )
    shown.resize(1300, 700)
    shown.show()
    qt.processEvents()
    try:
        shown.show_page(PRACTICE)
        qt.processEvents()
        assert shown._keyboard_row.isVisible()
        assert shown._keyboard.isVisible(), "the piano is there on arriving"
        shown._keyboard_toggle.setChecked(False)
        qt.processEvents()
        assert not shown._keyboard.isVisible()
        assert shown._keyboard_row.isVisible(), "the switch stays to hand"
        shown._keyboard_toggle.setChecked(True)
        qt.processEvents()
        assert shown._keyboard.isVisible()
        shown.show_page(WRITE)
        qt.processEvents()
        assert not shown._keyboard_row.isVisible(), "no piano on the score page"
        shown.show_page(PRACTICE)
        qt.processEvents()
        assert shown._keyboard.isVisible(), "the choice survives leaving and coming back"
    finally:
        shown.close()
