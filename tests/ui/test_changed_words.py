"""The words of the text that an edit made on the staff changed are tinted."""

import pytest
from PySide6.QtTest import QTest

from euterpes.core.lilypond.editing import TextEdit
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.editor import LilyPondEditor, words_changed
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

MELODY = r"\relative c' { \time 4/4 c4 d e r | f2 r2 } % 🎵"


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


def _tinted(editor):
    return [each.cursor.selectedText() for each in editor._changed]


def _select(shown, *indexes):
    events = list(shown._document.score.events())
    shown._staff_editor._choose([events[index].id for index in indexes])


@pytest.mark.parametrize(
    ("before", "edit", "words"),
    [
        ("c4 d e", TextEdit(2, 2, "-."), "c4-."),  # a mark put to a note: the note with it
        ("c4-. d e", TextEdit(2, 4, ""), "c4"),  # and taken away
        ("c4 d e", TextEdit(4, 4, " a8"), "a8"),  # a new word: it alone
        ("c4 d e", TextEdit(0, 6, "c4 dis e"), "dis"),  # what is written again as it was: no
        ("c4 d e", TextEdit(0, 6, "c4( d e)"), "c4( d e)"),
        ("aa a", TextEdit(0, 2, "aaa"), "aaa"),
        ("c", TextEdit(0, 1, ""), ""),
    ],
)
def test_the_words_an_edit_changed(before, edit, words):
    start, end = words_changed(before, edit)
    assert edit.apply(before)[start:end] == words


def test_an_edit_on_the_staff_tints_its_words_and_typing_ends_it(window, qt):
    _select(window, 1)
    window._staff_editor.command("mark staccato")
    assert _tinted(window._editor) == ["d-."]
    window._reread_now()
    assert _tinted(window._editor) == ["d-."], "reading the text again keeps it"
    window.activateWindow()
    window._editor.setFocus()
    qt.processEvents()
    assert _tinted(window._editor) == []


def test_one_step_on_several_notes_tints_each(window):
    _select(window, 0, 2)
    window._staff_editor.command("mark accent")
    assert sorted(_tinted(window._editor)) == ["c4->", "e->"]
    _select(window, 1)
    window._staff_editor.command("sharp")
    assert _tinted(window._editor) == ["dis"], "the next step takes the tint over"


def test_a_note_clicked_takes_the_tint_away(window):
    _select(window, 1)
    window._staff_editor.command("mark staccato")
    window._note_clicked(next(iter(window._document.score.events())).id)
    assert _tinted(window._editor) == []


def test_typing_is_never_tinted(qt):
    editor = LilyPondEditor()
    editor.setPlainText("c d")
    editor.show()
    editor.activateWindow()
    editor.setFocus()
    qt.processEvents()
    assert editor.hasFocus()
    QTest.keyClicks(editor, "e")
    editor.apply_edit(TextEdit(0, 1, "cis"))
    assert _tinted(editor) == []
    editor.deleteLater()
