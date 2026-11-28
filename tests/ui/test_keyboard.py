"""The piano under the score on the Practice page: it folds down behind a strip and comes back."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, QPointF, QRect, Qt
from PySide6.QtTest import QTest

from euterpes import settings
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.keyboard import VELOCITY
from euterpes.ui.text_ribbon import SASH_WIDTH, TAB_FOOT, CollapseButton, FoldStrip
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


def _open(qt, folded: bool = False):
    """A window on the Practice page, the piano up or folded down as asked."""
    from euterpes.ui.main_window import PRACTICE, MainWindow
    from euterpes.ui.score_view import load_music_font

    settings.put(settings.PRACTICE_PIANO, not folded)
    window = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    window.resize(1300, 700)
    window.show()
    qt.processEvents()
    window.show_page(PRACTICE)
    qt.processEvents()
    return window


def _close(window) -> None:
    settings.put(settings.PRACTICE_PIANO, True)
    window._session.set_text(window._session._saved)
    window.close()


@pytest.fixture
def window(qt):
    window = _open(qt)
    yield window
    _close(window)


def test_the_piano_has_its_wall_and_tab_like_the_text(window):
    strip = window._piano_strip
    tab = window._piano_tab
    assert isinstance(strip, FoldStrip)
    assert strip.height() == SASH_WIDTH, "the strip over the piano is the sash's width"
    assert window._keyboard.geometry().top() == strip.geometry().bottom() + 1
    assert isinstance(tab, CollapseButton) and tab.isVisible()
    assert tab.width() >= 2.5 * tab.height(), "the text's tab lying down"
    wall = QRect(strip.mapTo(tab.parentWidget(), QPoint(0, 0)), strip.size())
    assert tab.geometry().right() == wall.right() - TAB_FOOT  # at the wall's far end
    assert tab.geometry().bottom() == wall.bottom(), "it stands on the wall"
    outline = tab.tab_path()
    assert outline.boundingRect().width() == pytest.approx(tab.width(), abs=0.5)
    assert outline.contains(QPointF(tab.width() / 2, tab.height() - 0.5)), "square on the wall"
    assert not outline.contains(QPointF(tab.width() - 0.5, 0.5)), "rounded where it is free"


def test_the_tab_folds_the_piano_down_and_brings_it_back(window, qt):
    tab = window._piano_tab
    assert window._keyboard.isVisible(), "the piano is there on arriving"
    assert tab.toolTip() == "Hide the piano"
    QTest.mouseClick(tab, Qt.MouseButton.LeftButton)
    qt.processEvents()
    assert not window._keyboard.isVisible()
    assert settings.get(settings.PRACTICE_PIANO) is False
    assert window._piano_strip.isVisible(), "the wall stays"
    assert tab.isVisible() and tab.toolTip() == "Show the piano"
    QTest.mouseClick(tab, Qt.MouseButton.LeftButton)
    qt.processEvents()
    assert window._keyboard.isVisible()
    assert settings.get(settings.PRACTICE_PIANO) is True
    assert tab.toolTip() == "Hide the piano"


def test_the_fold_leaves_with_the_page_and_comes_back_as_it_was(window, qt):
    from euterpes.ui.main_window import PRACTICE, WRITE

    height = window._keyboard.height()
    window.show_piano(False)
    window.show_page(WRITE)
    qt.processEvents()
    assert not window._piano_fold.isVisible(), "no strip on the score page"
    assert not window._piano_tab.isVisible(), "and no tab for it"
    window.show_page(PRACTICE)
    qt.processEvents()
    assert not window._keyboard.isVisible() and window._piano_tab.isVisible()
    window.show_piano(True)
    qt.processEvents()
    assert window._keyboard.height() == height, "up again at the same size: it only folds"


def test_a_piano_started_folded_points_the_way_it_will_come(qt):
    window = _open(qt, folded=True)
    try:
        assert not window._keyboard.isVisible()
        assert window._piano_tab._shown is False
        assert window._piano_tab.toolTip() == "Show the piano"
    finally:
        _close(window)


def test_a_key_under_the_mouse_still_plays_once_the_piano_is_back(window, qt):
    played: list[tuple[int, int]] = []
    window._keyboard.note.connect(lambda pitch, velocity: played.append((pitch, velocity)))
    window.show_piano(False)
    window.show_piano(True)
    qt.processEvents()
    on_c: QPoint = window._keyboard.key_rect(60).center().toPoint()
    QTest.mousePress(window._keyboard, Qt.MouseButton.LeftButton, pos=on_c)
    QTest.mouseRelease(window._keyboard, Qt.MouseButton.LeftButton, pos=on_c)
    assert played == [(60, VELOCITY), (60, 0)], "pressed, then released"
