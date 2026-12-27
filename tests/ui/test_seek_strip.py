"""The strip over the bottom bar: the whole piece, where playback is, and going elsewhere."""

from fractions import Fraction

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import RHYTHM_TAB, MainWindow
from euterpes.ui.nav_rail import PRACTICE, WRITE
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth

LEFT = Qt.MouseButton.LeftButton


@pytest.fixture
def window(qt):
    clock = FakeClock(10.0)
    shown = MainWindow(Session(minuet()), Player(clock, RecordingSynth()), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    shown._follow_playback()
    yield shown, clock
    shown._session.set_text(shown._session._saved)
    shown.close()


def _in_bar(shown, index: int) -> QPoint:
    """A point of the strip in the middle of a bar."""
    strip, bar = shown._bar.strip, shown._document.score.bars[index]
    return QPoint(round(strip._x((bar.start + bar.end) / 2)), 5)


def test_a_click_goes_to_the_bar_and_the_score_shows_it(window):
    shown, _clock = window
    last = len(shown._document.score.bars) - 1
    shown._scroll.verticalScrollBar().setValue(0)
    QTest.mouseClick(shown._bar.strip, LEFT, pos=_in_bar(shown, last))
    assert shown._player.written_position() == shown._document.score.bars[last].start
    assert not shown._player.playing
    assert shown._view._in_sight(shown._view.cursor_rect())
    assert shown._bar.strip._position == shown._document.score.bars[last].start


def test_a_drag_goes_to_each_bar_once(window):
    shown, _clock = window
    strip, bars = shown._bar.strip, shown._document.score.bars
    asked = []
    strip.sought.connect(asked.append)
    QTest.mousePress(strip, LEFT, pos=_in_bar(shown, 1))
    for index in (1, 2, 2, 3):
        QTest.mouseMove(strip, _in_bar(shown, index))
    QTest.mouseMove(strip, QPoint(strip.width() + 400, 5))  # held past the end: the last bar
    QTest.mouseRelease(strip, LEFT, pos=_in_bar(shown, 3))
    assert asked == [bars[1].start, bars[2].start, bars[3].start, bars[-1].start]


def test_playing_goes_on_from_the_bar_clicked(window):
    shown, clock = window
    shown._player_toggle()
    shown._player.tick()
    QTest.mouseClick(shown._bar.strip, LEFT, pos=_in_bar(shown, 4))
    assert shown._player.playing
    clock.advance(0.1)
    shown._player.tick()
    bar = shown._document.score.bars[4]
    assert bar.start <= shown._player.written_position() < bar.end


def test_bars_take_room_by_their_length(window):
    shown, _clock = window
    strip, bars = shown._bar.strip, shown._document.score.bars
    assert strip.width() == shown._bar.width()
    assert strip._x(Fraction(0)) == 0 and strip._x(bars[-1].end) == strip.width()
    assert strip._x(bars[2].start) == pytest.approx(
        strip.width() * float(bars[2].start / bars[-1].end)
    )
    assert [strip._bar_at(strip._x(bar.start) + 1).index for bar in bars] == list(range(len(bars)))


def test_what_has_gone_by_and_what_repeats_are_drawn(window, qt):
    shown, _clock = window
    strip = shown._bar.strip
    shown._panel.loop.set_bars(3, 4)
    shown._panel.loop.set_enabled(True)
    shown._play_from(shown._document.score.bars[2].start)
    picture = strip.grab().toImage()
    ratio = picture.devicePixelRatio()

    def colour(index: int, y: int):
        x = _in_bar(shown, index).x()
        return picture.pixelColor(round(x * ratio), round(y * ratio))

    assert colour(0, 5) != colour(6, 5), "gone by, and still to come"
    assert colour(2, 1) != colour(6, 1), "repeating, and not"


def test_a_practice_run_is_not_to_be_jumped_out_of(window, monkeypatch):
    shown, _clock = window
    monkeypatch.setattr(type(shown._practice), "running", property(lambda _practice: True))
    shown._follow_playback()
    assert not shown._bar.strip.isEnabled()


def test_in_a_game_it_only_tells(window, qt):
    shown, _clock = window
    strip = shown._bar.strip
    before = shown._player.written_position()
    shown.show_page(PRACTICE)
    shown._toolbar.tabs.setCurrentIndex(RHYTHM_TAB)
    shown._follow_playback()
    assert not strip.isEnabled()
    QTest.mouseClick(strip, LEFT, pos=QPoint(600, 5))
    assert shown._player.written_position() == before
    game = shown.rhythm_page.player.score
    assert game is not None and strip._bars is game.bars, "the game's own music"
    shown.show_page(WRITE)
    shown._follow_playback()
    assert strip.isEnabled() and strip._bars is shown._document.score.bars


def test_without_bars_there_is_nothing_to_click(window):
    shown, _clock = window
    strip = shown._bar.strip
    strip.show_piece((), Fraction(0))
    asked = []
    strip.sought.connect(asked.append)
    QTest.mouseClick(strip, LEFT, pos=QPoint(300, 5))
    assert asked == [] and strip.cursor().shape() == Qt.CursorShape.ArrowCursor
