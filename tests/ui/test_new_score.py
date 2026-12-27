"""New: an empty score, or one for the players of the score that is open."""

import pytest
from PySide6.QtWidgets import QDialog, QMessageBox

from euterpes.core.lilypond.blank import BLANK_SCORE
from euterpes.core.model import EventKind
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.new_score_dialog import NewScoreDialog
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _choose(monkeypatch, bars: int | None = None, like: bool = False, accept: bool = True) -> list:
    """Answer the dialog so; what it offered as its number of bars is kept in the list."""
    offered: list[int] = []

    def answer(dialog: NewScoreDialog) -> QDialog.DialogCode:
        offered.append(dialog._bars.value())
        assert dialog._empty.isChecked() and not dialog._bars.isEnabled(), "an empty one first"
        if like:
            dialog._like.setChecked(True)
            assert dialog._bars.isEnabled()
        if bars is not None:
            dialog._bars.setValue(bars)
        return QDialog.DialogCode.Accepted if accept else QDialog.DialogCode.Rejected

    monkeypatch.setattr(NewScoreDialog, "exec", answer)
    return offered


def test_an_empty_score_is_the_one_there_always_was(window, monkeypatch):
    _choose(monkeypatch)
    window.new_file()
    assert window._editor.toPlainText() == BLANK_SCORE


def test_a_score_like_the_open_one_has_its_staves_and_only_rests(window, monkeypatch):
    before = window._document.score
    offered = _choose(monkeypatch, bars=5, like=True)
    window.new_file()
    after = window._document.score
    assert offered == [len(before.bars)]
    assert len(after.bars) == 5 and len(after.staves) == len(before.staves)
    assert {event.kind for event in after.events()} == {EventKind.MEASURE_REST}
    assert after.groups == before.groups and not after.title
    assert window._session.path is None and not window._session.dirty


def test_cancel_leaves_the_open_score_and_asks_nothing_more(window, monkeypatch):
    window._editor.setPlainText(minuet() + "% changed\n")
    text = window._editor.toPlainText()
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *args: asked.append(args))
    _choose(monkeypatch, like=True, accept=False)
    window.new_file()
    assert window._editor.toPlainText() == text
    assert asked == []


def test_a_text_without_a_staff_is_followed_by_an_empty_score_at_once(window, monkeypatch):
    window._editor.setPlainText("% nothing yet\n")
    window._reread_now()
    offered = _choose(monkeypatch)
    window.new_file()
    assert offered == []
    assert window._editor.toPlainText() == BLANK_SCORE
