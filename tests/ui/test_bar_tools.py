"""The Score tab's Bars group: select, duplicate and delete whole bars on every staff (A6)."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.builders import minuet
from tests.fakes import FakeClock, RecordingSynth


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(minuet()), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.show()
    qt.processEvents()
    shown.toggle_edit_state()  # these tests edit the score: Edit state, not Read
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _button(window, name):
    return next(b for b, _glyph in window._tool_buttons if b.text() == name)


def _in_bar(window, index):
    score = window._document.score
    bar = score.bars[index]
    return [e for e in score.events() if bar.start <= e.onset < bar.end]


def _pitches_of_bar(window, index):
    return sorted("+".join(n.pitch.name() for n in e.notes) or "r" for e in _in_bar(window, index))


def test_select_duplicate_and_delete_bars_from_the_ribbon(window, qt):
    editor = window._staff_editor
    bars_before = len(window._document.score.bars)
    second = _pitches_of_bar(window, 1)
    editor._choose([_in_bar(window, 1)[0].id])
    _button(window, "Select bars").click()
    assert sorted(editor.chosen) == sorted(e.id for e in _in_bar(window, 1)), "both staves"
    _button(window, "Duplicate bars").click()
    window._reread_now()
    assert len(window._document.score.bars) == bars_before + 1
    assert _pitches_of_bar(window, 2) == second, "the copy sounds as the bar, on both staves"
    editor._choose([_in_bar(window, 2)[0].id])
    _button(window, "Delete bars").click()
    window._reread_now()
    assert len(window._document.score.bars) == bars_before
    assert _pitches_of_bar(window, 1) == second
    window._editor.undo()
    window._reread_now()
    assert len(window._document.score.bars) == bars_before + 1, "one Undo for one bar tool"


def test_without_a_selection_the_bar_tools_say_what_to_do(window, qt):
    window._staff_editor._choose([])
    before = window._document.text
    _button(window, "Duplicate bars").click()
    assert window._document.text == before
    assert "Select a note" in window._bar.message
