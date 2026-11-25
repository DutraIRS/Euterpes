"""Scrolling while the music plays: the view stays where it is put, then follows again (G21)."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QAbstractSlider, QApplication

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.score_view import HAND_SCROLL_HOLD, load_music_font
from tests.fakes import FakeClock, RecordingSynth
from tests.ui.test_page_mode import LONG


@pytest.fixture
def playing(qt):
    from euterpes.ui.main_window import MainWindow

    settings.put(settings.SCORE_PAGE_MODE, False)
    settings.put(settings.TEXT_PANEL, False)
    clock = FakeClock(10.0)
    shown = MainWindow(Session(LONG), Player(clock, RecordingSynth()), load_music_font())
    shown.resize(1000, 700)  # the view must be taller than the cursor
    shown.show()
    qt.processEvents()
    shown._view.clock = clock.now
    shown._player_toggle()
    yield shown, clock
    shown._player_stop()
    shown._session.set_text(shown._session._saved)
    shown.close()


def _play(shown, clock, qt, seconds: float, step: float = 0.1) -> None:
    for _ in range(round(seconds / step)):
        clock.advance(step)
        shown._tick()
        qt.processEvents()


def _in_sight(shown) -> bool:
    rect = shown._view.cursor_rect()
    bar = shown._scroll.verticalScrollBar()
    height = shown._scroll.viewport().height()
    return bar.value() - 1 <= rect.top() and rect.bottom() <= bar.value() + height + 1


def test_the_scroll_bar_moves_the_view_while_playing_and_following_comes_back(playing, qt):
    shown, clock = playing
    bar = shown._scroll.verticalScrollBar()
    _play(shown, clock, qt, 0.5)
    assert bar.maximum() > 0, "the score must be taller than the view"
    assert _in_sight(shown)
    bar.triggerAction(QAbstractSlider.SliderAction.SliderToMaximum)  # as a drag to the end
    put = bar.value()
    _play(shown, clock, qt, HAND_SCROLL_HOLD - 1)
    assert bar.value() == put and not _in_sight(shown), "playback pulled the view back"
    _play(shown, clock, qt, 1.5)  # a few seconds untouched
    assert _in_sight(shown)


def test_the_wheel_moves_the_view_while_playing(playing, qt):
    shown, clock = playing
    bar = shown._scroll.verticalScrollBar()
    view = shown._view
    _play(shown, clock, qt, 0.5)
    viewport = shown._scroll.viewport()  # where a real wheel over the score ends up
    for _ in range(15):
        spot = QPointF(viewport.width() / 2, 100)
        wheel = QWheelEvent(
            spot,
            viewport.mapToGlobal(spot),
            QPoint(0, 0),
            QPoint(0, -120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        QApplication.sendEvent(viewport, wheel)
    qt.processEvents()
    put = bar.value()
    assert put > 0 and not _in_sight(shown)
    assert view.follow_held(view.cursor_rect())
    _play(shown, clock, qt, 1.0)
    assert bar.value() == put


def test_the_hold_ends_once_the_cursor_is_in_sight_again(playing, qt):
    shown, clock = playing
    view = shown._view
    _play(shown, clock, qt, 0.5)
    view.note_hand_scroll()  # a small scroll that keeps the cursor in sight
    assert not view.follow_held(view.cursor_rect())
    assert view._hand_scrolled is None
