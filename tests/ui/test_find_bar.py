"""Finding and replacing words in the text, and going to a bar by its number."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QInputDialog

pytest.importorskip("PySide6.QtWidgets")

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.editor import MOST_TINTED, LilyPondEditor
from euterpes.ui.find_bar import FindBar
from euterpes.ui.main_window import MainWindow
from euterpes.ui.nav_rail import LIBRARY, WRITE
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

SCORE = r"""\version "2.26.0"
% a song for Maria 🎵
\score { \new Staff { \time 3/4 a'4 b'8 a'8 a'4 | a'4 b'8 a'8 c''4 | R2.*2 | d''2. } }
"""


@pytest.fixture
def window(qt):
    shown = MainWindow(Session(SCORE), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1280, 800)
    shown.show()
    shown.activateWindow()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _chosen(editor: LilyPondEditor) -> tuple[int, str]:
    cursor = editor.textCursor()
    return editor.offset(cursor.selectionStart()), cursor.selectedText()


def test_it_looks_for_the_text_of_the_note_clicked_and_goes_round(window, qt):
    first, second = (SCORE.index("b'8", start) for start in (0, SCORE.index("|")))
    event = window._document.event_at(first)
    window._note_clicked(event.id)
    window.find_in_text(False)
    bar = window._find
    assert bar._words.text() == "b'8" and bar._count.text() == "1 of 2"
    QTest.keyClick(bar._words, Qt.Key.Key_Return)
    assert _chosen(window._editor) == (second, "b'8") and bar._count.text() == "2 of 2"
    assert window._view._selected == {window._document.event_at(second).id}, "the score follows"
    QTest.keyClick(bar._words, Qt.Key.Key_Return)
    assert _chosen(window._editor)[0] == first
    QTest.keyClick(bar._words, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
    assert _chosen(window._editor)[0] == second
    QTest.keyClick(bar._words, Qt.Key.Key_Escape)
    assert not bar.isVisible() and window._editor.hasFocus()
    assert not window._editor.extraSelections()


def test_small_letters_find_capitals_and_a_capital_only_itself(qt):
    editor = LilyPondEditor()
    editor.setPlainText("Maria maria")
    bar = FindBar(editor)
    bar.open(False)
    for words, found in (("maria", 2), ("Maria", 1), ("MARIA", 0), ("", 0), (".", 0)):
        bar._words.setText(words)
        assert len(bar._found) == found, words
        assert len(editor.extraSelections()) == found
    bar._words.setText("nothing")
    assert bar._count.text() == "Not found"


def test_replacing_one_goes_to_the_next_and_replacing_all_is_one_step(window, qt):
    window.find_in_text(True)
    bar, editor = window._find, window._editor
    bar._words.setText("a'")
    count = SCORE.count("a'")
    bar._new.setText("fis'")
    QTest.keyClick(bar._new, Qt.Key.Key_Return)
    assert editor.toPlainText() == SCORE.replace("a'", "fis'", 1)
    assert bar._count.text() == f"1 of {count - 1}"
    assert _chosen(editor)[0] == editor.toPlainText().index("a'")
    bar._all.click()
    assert editor.toPlainText() == SCORE.replace("a'", "fis'")
    assert bar._count.text() == f"Replaced: {count - 1}"
    window.undo()
    assert editor.toPlainText() == SCORE.replace("a'", "fis'", 1)
    editor.setReadOnly(True)
    bar._all.click()
    bar._one.click()
    assert editor.toPlainText() == SCORE.replace("a'", "fis'", 1), "nothing while practicing"
    editor.setReadOnly(False)


def test_a_letter_found_everywhere_is_not_tinted(qt):
    editor = LilyPondEditor()
    editor.setPlainText("a " * (MOST_TINTED + 1))
    bar = FindBar(editor)
    bar.open(False)
    bar._words.setText("a")
    assert bar._count.text() == f"1 of {MOST_TINTED + 1}"
    assert not editor.extraSelections()


def test_it_fits_the_narrowest_text(window, qt):
    window.find_in_text(True)
    bar = window._find
    for width in (130, 400):
        bar.resize(width, bar.height())
        qt.processEvents()
        bar.layout().activate()
        for button in (bar._one, bar._all):
            assert button.width() >= button.sizeHint().width(), width
        assert (bar._one.y() == bar._all.y()) is (width == 400)


@pytest.mark.parametrize(
    ("number", "text"), [(1, "a'4"), (2, "a'4"), (3, "R2.*2"), (4, "R2.*2"), (5, "d''2.")]
)
def test_going_to_a_bar_moves_the_text_the_score_and_play(window, qt, monkeypatch, number, text):
    asked = []
    monkeypatch.setattr(QInputDialog, "getInt", lambda *a: (asked.append(a[3:]), (number, True))[1])
    window.show_page(LIBRARY)
    window.go_to_bar()
    assert asked == [(1, 1, 5)]
    assert window.page == WRITE
    assert _chosen(window._editor)[1] == text
    bar = window._document.score.bars[number - 1]
    (event,) = (e for e in window._document.score.events() if e.id in window._view._selected)
    assert event.onset == bar.start
    assert abs(window._player.shown_written_position() - bar.start) < 1e-6
