"""A tool armed and every note swept: one step for Undo, and no crash."""

from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

import euterpes
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

PIECE = Path(euterpes.__file__).parent / "resources/library_seed/petzold-minuet-in-g"


@pytest.fixture
def window(qt):
    shown = MainWindow(Session(), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1360, 860)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def test_ctrl_a_with_a_mark_armed_marks_every_note_in_one_step(window, qt):
    """Moving the text cursor inside the grouped step ended the program."""
    text = (PIECE / "petzold-minuet-in-g.ly").read_text(encoding="utf-8").replace("\r\n", "\n")
    window.files.open_text(text, "")
    qt.processEvents()
    notes = sum(1 for event in window._document.score.events() if event.notes)

    window._staff_editor.tool("mark staccato")
    window._view.setFocus()
    engraved = []
    show = window._view.set_score
    window._view.set_score = lambda *given: (engraved.append(1), show(*given))
    QTest.keyClick(window._view, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)

    assert len(engraved) == 1, "the score is engraved once, not after each note"
    qt.processEvents()
    marked = [e for e in window._document.score.events() if "staccato" in e.articulations]
    assert len(marked) == notes
    window._editor.undo()
    assert window._editor.toPlainText() == text
