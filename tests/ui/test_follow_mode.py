"""Follow mode: the piece on one endless line sliding left under a cursor that stays put.

The clefs, key and time signatures in force are held still at the left edge while the bars
move under them, and clicks still find the note under the mouse.
"""

from __future__ import annotations

from fractions import Fraction

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from euterpes import settings
from euterpes.core.engraving import Glyph
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth

KEY_CHANGE = (
    "\\relative c'' { \\key g \\major \\time 4/4 "
    + "g4 a b c | " * 6
    + "\\key f \\major "
    + "f4 g a bes | " * 6
    + "}\n"
)


def _window(qt, text: str):
    settings.put(settings.TEXT_PANEL, False)
    clock = FakeClock(10.0)
    shown = MainWindow(Session(text), Player(clock, RecordingSynth()), load_music_font())
    shown.resize(900, 500)
    shown.show()
    qt.processEvents()
    shown.set_follow_mode(True)
    qt.processEvents()
    return shown, clock


@pytest.fixture
def window(qt):
    shown, clock = _window(qt, minuet())
    yield shown, clock
    shown._player_stop()
    shown._session.set_text(shown._session._saved)
    shown.close()


def _play(shown, clock, qt, seconds: float):
    shown._player_toggle()
    for _ in range(int(seconds / 0.1)):
        clock.advance(0.1)
        shown._tick()
    qt.processEvents()


def test_the_whole_piece_is_set_on_one_line(window):
    shown, _clock = window
    layout = shown._view.layout
    assert len(layout.systems) == 1
    assert layout.systems[0].bars == tuple(bar.index for bar in shown._document.score.bars)


def test_nothing_slides_before_the_cursor_reaches_its_place(window):
    shown, _clock = window
    view = shown._view
    view.set_cursor(Fraction(0))
    assert view.x_shift == 0.0
    assert view.cursor_rect().center().x() < view.follow_anchor()


def test_the_cursor_stands_still_while_the_music_moves(window, qt):
    shown, clock = window
    view = shown._view
    shown._player_toggle()
    places = []
    for _ in range(80):
        clock.advance(0.1)
        shown._tick()
        if view.x_shift > 0:
            places.append(view.cursor_rect().center().x())
    assert len(places) > 10
    assert max(places) - min(places) < 1.0
    assert places[0] == pytest.approx(view.follow_anchor(), abs=1.0)


def test_clefs_key_and_time_are_held_still_while_the_bars_move(window, qt):
    shown, clock = window
    view = shown._view
    _play(shown, clock, qt, 6.0)
    assert view.x_shift > 0
    names = {item.name for item in view._pinned[0] if isinstance(item, Glyph)}
    assert {"gClef", "fClef", "accidentalSharp", "timeSig3", "timeSig4"} <= names
    image = view.grab().toImage()
    right = int(view._pinned[1] * view.zoom)
    ink = sum(
        1
        for x in range(0, right, 2)
        for y in range(0, image.height(), 2)
        if image.pixelColor(x, y).lightness() < 90
    )
    assert ink > 50, "the held signs are not drawn"


def test_the_held_key_follows_a_change_of_key(qt):
    shown, _clock = _window(qt, KEY_CHANGE)
    try:
        view = shown._view
        bars = shown._document.score.bars
        view.set_cursor(bars[8].start)
        names = {item.name for item in view._pinned[0] if isinstance(item, Glyph)}
        assert "accidentalFlat" in names and "accidentalSharp" not in names
    finally:
        shown._session.set_text(shown._session._saved)
        shown.close()


def test_a_click_finds_the_note_under_the_mouse_while_the_music_is_moved(window, qt):
    shown, clock = window
    view = shown._view
    _play(shown, clock, qt, 6.0)
    shown._player_toggle()
    target = next(
        event_id
        for event_id in sorted(view.layout.boxes)
        if view.event_rect(event_id).left() > view.follow_anchor() + 30
    )
    clicked = []
    view.note_clicked.connect(clicked.append)
    QTest.mouseClick(
        view,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
        view.event_rect(target).center().toPoint(),
    )
    assert clicked == [target]


def test_a_click_on_the_bare_staff_finds_the_moment_under_the_mouse(window, qt):
    shown, clock = window
    view = shown._view
    _play(shown, clock, qt, 6.0)
    shown._player_toggle()
    system = view.layout.systems[0]
    stop = next(s for s in system.stops if view.view_point(s.x, 0).x() > view.follow_anchor() + 30)
    point = view.view_point(stop.x + 0.6, system.staff_tops[0] - 2.5)
    places = []
    view.place_clicked.connect(places.append)
    QTest.mouseClick(
        view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point.toPoint()
    )
    assert places and places[0].position == stop.position


def test_the_bouncing_cursor_lands_on_each_note(window):
    shown, _clock = window
    view = shown._view
    view.set_cursor_style("bounce")
    stops = view.layout.systems[0].stops
    onset, following = stops[1].position, stops[2].position
    view.set_cursor(onset)
    assert view._bounce(view.layout.cursor(onset)) == pytest.approx(0.0)
    middle = (onset + following) / 2
    view.set_cursor(middle)
    assert view._bounce(view.layout.cursor(middle)) == pytest.approx(1.0)


def test_switching_back_shows_every_line(window):
    shown, _clock = window
    shown.set_follow_mode(False)
    view = shown._view
    assert len(view._panes) == 1
    assert view._panes[0].systems == view.layout.systems
    assert view.x_shift == 0.0


def test_the_two_modes_are_never_on_at_once(window):
    shown, _clock = window
    shown.set_page_mode(True)
    assert not shown._view.follow_mode
    shown.set_follow_mode(True)
    assert not shown._view.page_mode


def test_the_line_rides_the_middle_of_the_view(window, qt):
    """As the track of a rhythm game: the one line centred, however tall the window."""
    shown, _clock = window
    view = shown._view
    for height in (500, 800):
        shown.resize(900, height)
        qt.processEvents()
        system = view.layout.systems[0]
        middle = view.view_point(0, (system.top + system.bottom) / 2).y()
        assert middle == pytest.approx(view.height() / 2, abs=2)
