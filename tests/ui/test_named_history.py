"""Undo and Redo say what they took back or did again."""

import pytest
from PySide6.QtTest import QTest

from euterpes.core.lilypond.editing import TextEdit
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.editor import LilyPondEditor
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

MELODY = r"\relative c' { \time 4/4 c4 d e r | f2 r2 }"


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(MELODY), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    shown.toggle_edit_state()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


@pytest.fixture
def editor(qt):
    shown = LilyPondEditor()
    shown.setPlainText("c d e f g a b")
    yield shown
    shown.deleteLater()


def _select(shown, index):
    event = list(shown._document.score.events())[index]
    shown._view.note_pressed.emit(event.id, 0 if event.notes else -1)


def _tip(shown, glyph):
    """The second line of the tip of Undo or Redo: what it would do."""
    button = next(b for b, g in shown.ribbon.buttons if g == glyph)
    return "".join(button.toolTip().split("\n")[1:])


def test_undo_and_redo_say_what_they_did(window):
    _select(window, 1)
    window._staff_editor.command("mark staccato")
    _select(window, 0)
    window._staff_editor.command("up")
    window.undo()
    assert window._bar.message == "Undone: Move"
    window.undo()
    assert window._bar.message == "Undone: Staccato"
    window.redo()
    assert window._bar.message == "Redone: Staccato"


def test_the_tips_of_undo_and_redo_name_the_next_step(window):
    assert _tip(window, "undo") == _tip(window, "redo") == ""
    _select(window, 1)
    window._staff_editor.command("sharp")
    assert _tip(window, "undo") == "Sharp"
    window._staff_editor.command("rest")
    assert _tip(window, "undo") == "Delete"
    window.undo()
    assert (_tip(window, "undo"), _tip(window, "redo")) == ("Sharp", "Delete")


@pytest.mark.parametrize(
    ("action", "deed"),
    [
        ("append", "Add a bar"),
        ("duplicate", "Duplicate bars"),
        ("clear", "Empty bars"),
        ("right", "Move bars"),
        ("delete", "Delete bars"),
    ],
)
def test_a_change_of_whole_bars_is_named_so(window, action, deed):
    _select(window, 0)
    window._staff_editor.bars.act(action)
    assert window._editor.last_deed == deed


def test_what_is_typed_after_an_edit_is_a_step_of_its_own(editor):
    editor.apply_edit(TextEdit(0, 1, "cis", 3), "Sharp")
    QTest.keyClicks(editor, "'")
    assert editor.last_deed == "Typing"
    editor.undo()
    assert editor.toPlainText() == "cis d e f g a b"
    assert (editor.last_deed, editor.next_deed) == ("Sharp", "Typing")


def test_a_group_is_one_step_with_the_name_of_the_group(editor):
    told = []
    editor.undid.connect(told.append)
    with editor.grouped("Slur"):
        editor.apply_edit(TextEdit(1, 1, "("), "Inside")
        editor.apply_edit(TextEdit(4, 4, ")"), "Inside")
    with editor.grouped("Refused"):
        pass
    editor.undo()
    editor.undo()  # nothing is left: nothing is said
    assert told == ["Slur"]
    assert editor.toPlainText() == "c d e f g a b"


def test_a_step_made_after_undo_takes_the_place_of_those_undone(editor):
    for deed in ("First", "Second"):
        editor.apply_edit(TextEdit(0, 1, "ces"), deed)
    editor.undo()
    editor.undo()
    QTest.keyClicks(editor, "x")
    assert (editor.last_deed, editor.next_deed) == ("Typing", "")


def test_another_text_begins_a_history_of_its_own(editor):
    editor.apply_edit(TextEdit(0, 1, "cis"), "Sharp")
    editor.setPlainText("c")
    assert (editor.last_deed, editor.next_deed) == ("", "")
