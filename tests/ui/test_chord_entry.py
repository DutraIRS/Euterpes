"""Typing chord names above the notes, note by note, in the real window."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest

from euterpes.core.engraving import Text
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
    shown.toggle_edit_state()  # typing chords changes the score: Edit state, not Read
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _chords(shown):
    return [
        [t.text for t in e.texts if not t.below] for e in shown._document.score.events() if e.notes
    ]


def test_a_chord_name_is_written_above_its_note(window):
    first = next(e for e in window._document.score.events() if e.notes)
    window._view.note_pressed.emit(first.id, 0)
    window.type_chord()
    box = window._chords._box
    assert box.isVisible()
    QTest.keyClicks(box, "Am7")
    QTest.keyClick(box, Qt.Key.Key_Return)
    assert _chords(window) == [["Am7"], [], [], [], []]
    assert not box.isVisible()
    assert r"-\markup { Am7 }" in window._session.text


def test_a_double_click_on_a_chord_name_opens_it_for_editing(window, qt):
    first = next(e for e in window._document.score.events() if e.notes)
    window._view.note_pressed.emit(first.id, 0)
    window.type_chord()
    QTest.keyClicks(window._chords._box, "Am7")
    QTest.keyClick(window._chords._box, Qt.Key.Key_Return)
    qt.processEvents()
    view = window._view
    name = next(
        item
        for system in view.layout.systems
        for item in system.items
        if isinstance(item, Text) and item.text == "Am7"
    )
    point = _on_screen(view, name.x + 1.0, name.y - 0.5)
    QTest.mouseDClick(view, Qt.MouseButton.LeftButton, pos=point)
    box = window._chords._box
    assert box.isVisible()
    assert box.text() == "Am7"
    box.clear()
    QTest.keyClicks(box, "Dm")
    QTest.keyClick(box, Qt.Key.Key_Return)
    assert _chords(window)[0] == ["Dm"]


def _on_screen(view, x, y):
    """The pixel of the view that shows a point of the layout."""
    guess = QPoint(0, 0)
    for _step in range(4):  # the view's own mapping, turned round
        found = view._to_layout(QPointF(guess))
        assert found is not None
        guess += QPoint(round((x - found[0]) * view._zoom), round((y - found[1]) * view._zoom))
    return guess


def test_tab_writes_and_walks_the_notes(window):
    notes = [e.id for e in window._document.score.events() if e.notes]
    window._view.note_pressed.emit(notes[0], 0)
    window.type_chord()
    box = window._chords._box
    QTest.keyClicks(box, "C")
    QTest.keyClick(box, Qt.Key.Key_Tab)
    QTest.keyClicks(box, "G7")
    QTest.keyClick(box, Qt.Key.Key_Tab)
    QTest.keyClicks(box, "C")
    QTest.keyClick(box, Qt.Key.Key_Return)
    assert _chords(window) == [["C"], ["G7"], ["C"], [], []]


def test_escape_leaves_without_writing(window):
    first = next(e for e in window._document.score.events() if e.notes)
    window._view.note_pressed.emit(first.id, 0)
    window.type_chord()
    box = window._chords._box
    QTest.keyClicks(box, "Am7")
    QTest.keyClick(box, Qt.Key.Key_Escape)
    assert _chords(window) == [[], [], [], [], []]
    assert not box.isVisible()
    assert "Am7" not in window._session.text


def test_the_box_opens_with_the_name_the_note_already_has(window):
    notes = [e.id for e in window._document.score.events() if e.notes]
    window._view.note_pressed.emit(notes[0], 0)
    window.type_chord()
    box = window._chords._box
    QTest.keyClicks(box, "Am7")
    QTest.keyClick(box, Qt.Key.Key_Return)
    window._view.note_pressed.emit(notes[0], 0)
    window.type_chord()
    assert box.isVisible()
    assert box.text() == "Am7"
    QTest.keyClick(box, Qt.Key.Key_Escape)
