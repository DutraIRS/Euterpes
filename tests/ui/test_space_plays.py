"""Space plays and pauses wherever the score has the keys, and stays a space in the text."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from euterpes.core.transport import TransportState
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import PRACTICE
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

MELODY = r"\relative c' { \time 4/4 c4 d e f | g2 r2 }"


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(MELODY), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.show()
    qt.processEvents()
    yield shown
    shown._player.stop()
    shown._practice.stop()
    shown._session.set_text(shown._session._saved)
    shown.close()


def test_space_on_the_score_plays_and_pauses_from_the_start_on(window):
    assert window.focusWidget() is window._view, "no click is needed first"
    QTest.keyClick(window._view, Qt.Key.Key_Space)
    assert window._player.state is TransportState.PLAYING
    QTest.keyClick(window._view, Qt.Key.Key_Space)
    assert window._player.state is TransportState.PAUSED


def test_space_in_the_text_is_a_space(window):
    QTest.keyClick(window._editor, Qt.Key.Key_Space)
    assert window._editor.toPlainText() == " " + MELODY
    assert window._player.state is TransportState.STOPPED


def test_in_a_practice_run_space_belongs_to_the_run(window):
    window.show_page(PRACTICE)
    QTest.keyClick(window._view, Qt.Key.Key_Space)
    assert window._practice.running, "as Play does on this page"
    before = window._player.state
    QTest.keyClick(window._view, Qt.Key.Key_Space)
    assert window._practice.running and window._player.state is before
