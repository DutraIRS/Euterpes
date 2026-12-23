"""Typing lyrics under the notes, note by note, in the real window."""

import pytest

pytest.importorskip("PySide6.QtWidgets")

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextCursor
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
    shown.toggle_edit_state()  # typing lyrics changes the score: Edit state, not Read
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


def test_the_score_is_laid_out_once_the_box_closes_not_after_every_syllable(window):
    first = next(e for e in window._document.score.events() if e.notes)
    window._view.note_pressed.emit(first.id, 0)
    window.type_lyrics()
    box = window._lyrics._box
    shown = []
    window._view.score_shown.connect(lambda: shown.append(True))
    for syllable in ("Twin", "kle", "lit"):
        QTest.keyClicks(box, syllable)
        QTest.keyClick(box, Qt.Key.Key_Space)
    assert shown == [] and box.isVisible()  # typing on: the layout waits
    assert _sung(window)[:3] == [["Twin"], ["kle"], ["lit"]]  # the text is read every time
    QTest.keyClick(box, Qt.Key.Key_Return)
    assert len(shown) == 1


def test_the_box_stays_under_its_note_when_the_score_is_laid_out_again(window):
    first = next(e for e in window._document.score.events() if e.notes)
    window._view.note_pressed.emit(first.id, 0)
    window.type_lyrics()
    box = window._lyrics._box
    QTest.keyClicks(box, "Twin")
    QTest.keyClick(box, Qt.Key.Key_Space)
    QTest.keyClicks(box, "kl")
    window._reread_now()  # the typing paused
    assert box.isVisible() and box.text() == "kl"  # what is being typed is kept
    second = window._view.event_rect(window._lyrics._note)
    assert abs(box.geometry().center().x() - second.center().x()) <= 2  # whole pixels


def _open_on(shown, index):
    note = [e for e in shown._document.score.events() if e.notes][index]
    shown._view.note_pressed.emit(note.id, 0)
    shown.type_lyrics()
    return shown._lyrics._box


def _change(shown, old, new):
    """Change the text elsewhere, as Undo and another edit do; it is not read yet."""
    cursor = QTextCursor(shown._editor.document())
    at = shown._editor.toPlainText().index(old)
    cursor.setPosition(at)
    cursor.setPosition(at + len(old), QTextCursor.MoveMode.KeepAnchor)
    cursor.insertText(new)


@pytest.mark.parametrize("shown_first", [True, False])
def test_the_box_stays_on_its_note_when_notes_are_added_before_it(window, shown_first):
    box = _open_on(window, 1)
    _change(window, "4/4 ", "4/4 c8 c ")
    if shown_first:
        window._reread_now()
        assert box.isVisible()
    QTest.keyClicks(box, "la")
    QTest.keyClick(box, Qt.Key.Key_Return)
    assert _sung(window) == [[], [], [], ["la"], [], [], []]


def test_the_box_closes_when_its_note_became_a_rest(window):
    box = _open_on(window, 1)
    _change(window, "c4 d", "c4 r")
    QTest.keyClicks(box, "la")
    QTest.keyClick(box, Qt.Key.Key_Space)
    assert not box.isVisible() and not window._lyrics.active
    assert "addlyrics" not in window._editor.toPlainText()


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


def test_clicking_lyrics_with_no_selection_arms_it_and_clicking_a_note_opens_entry(window):
    window._staff_editor.command("cancel")
    assert window._staff_editor.selected is None
    button = window.tool_button("lyrics")
    window.type_lyrics()
    assert window._staff_editor.armed == "lyrics"
    if button is not None:
        assert button.isChecked()
    first = next(e for e in window._document.score.events() if e.notes)
    window._view.note_pressed.emit(first.id, 0)
    assert window._staff_editor.armed is None
    if button is not None:
        assert not button.isChecked()
    assert window._lyrics.active
    assert window._lyrics._box.isVisible()
    QTest.keyClick(window._lyrics._box, Qt.Key.Key_Escape)


def test_clicking_a_slurred_note_then_lyrics_opens_box_on_slur_start(window):
    events = [e for e in window._document.score.events() if e.notes]
    # TUNE is \relative c' { \time 4/4 c4 d e( f) | g1 }
    # e( f) has e as start of slur (index 2) and f as slurred note (index 3)
    slurred_note = events[3]
    window._view.note_pressed.emit(slurred_note.id, 0)
    window.type_lyrics()
    assert window._lyrics.active
    assert window._lyrics._box.isVisible()
    # Should resolve to start of slur (events[2])
    assert window._lyrics._note == events[2].id
    QTest.keyClick(window._lyrics._box, Qt.Key.Key_Escape)
