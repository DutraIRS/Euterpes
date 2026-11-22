"""Typing lyrics under the notes, note by note, in the real window."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

TUNE = r"\relative c' { \time 4/4 c4 d e( f) | g1 }"


@pytest.fixture
def window(qt):
    shown = MainWindow(Session(TUNE), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _sung(shown):
    return [[s.text for s in e.lyrics] for e in shown._document.score.events() if e.notes]


def test_typing_walks_the_notes_and_skips_the_slurred_one(window):
    first = next(e for e in window._document.score.events() if e.notes)
    window._view.note_pressed.emit(first.id, 0)
    window.type_lyrics()
    box = window._lyrics._box
    assert box.isVisible()
    QTest.keyClicks(box, "Twin")
    QTest.keyClick(box, Qt.Key.Key_Minus)
    QTest.keyClicks(box, "kle")
    QTest.keyClick(box, Qt.Key.Key_Space)
    QTest.keyClicks(box, "lit")
    QTest.keyClick(box, Qt.Key.Key_Minus)
    QTest.keyClicks(box, "tle")
    QTest.keyClick(box, Qt.Key.Key_Return)
    assert _sung(window) == [["Twin"], ["kle"], ["lit"], [], ["tle"]]
    assert not box.isVisible()
    assert r"\addlyrics { Twin -- kle lit -- tle }" in window._session.text


def test_escape_leaves_without_singing_and_one_undo_takes_a_syllable_back(window):
    first = next(e for e in window._document.score.events() if e.notes)
    window._view.note_pressed.emit(first.id, 0)
    window.type_lyrics()
    box = window._lyrics._box
    QTest.keyClicks(box, "la")
    QTest.keyClick(box, Qt.Key.Key_Return)
    assert _sung(window)[0] == ["la"]
    window._editor.undo()
    window._reread_now()
    assert _sung(window)[0] == []
    window._view.note_pressed.emit(first.id, 0)
    window.type_lyrics()
    QTest.keyClicks(window._lyrics._box, "zz")
    QTest.keyClick(window._lyrics._box, Qt.Key.Key_Escape)
    assert _sung(window)[0] == []
