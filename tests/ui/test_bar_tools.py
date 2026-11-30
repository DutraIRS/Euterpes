"""The two Bar tools: an armed click selects a bar; Ctrl+D duplicates, Delete removes (ADR 9 §6)."""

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


def _in_bar(window, index):
    score = window._document.score
    bar = score.bars[index]
    return [e for e in score.events() if bar.start <= e.onset < bar.end]


def _pitches_of_bar(window, index):
    return sorted("+".join(n.pitch.name() for n in e.notes) or "r" for e in _in_bar(window, index))


def test_an_armed_bar_tool_selects_the_whole_bar_on_every_staff(window):
    editor = window._staff_editor
    editor.tool("bar all")
    assert editor.armed == "bar all"
    window._view.note_pressed.emit(_in_bar(window, 1)[0].id, 0)
    assert sorted(editor.chosen) == sorted(e.id for e in _in_bar(window, 1)), "both staves"
    assert editor.bars.scope == -1


def test_the_this_staff_bar_tool_selects_only_its_staffs_notes(window):
    editor = window._staff_editor
    score = window._document.score
    editor.tool("bar one")
    window._view.note_pressed.emit(_in_bar(window, 1)[0].id, 0)
    mine = {e.id for voice in score.staves[0].voices for e in voice.events}
    assert sorted(editor.chosen) == sorted(e.id for e in _in_bar(window, 1) if e.id in mine)
    assert editor.bars.scope == 0


def test_a_bar_selection_duplicates_with_ctrl_d_and_delete_removes_it(window):
    editor = window._staff_editor
    bars_before = len(window._document.score.bars)
    second = _pitches_of_bar(window, 1)
    editor.tool("bar all")
    window._view.note_pressed.emit(_in_bar(window, 1)[0].id, 0)
    editor.command("duplicate")  # Ctrl+D on a bar's selection duplicates the whole bar
    window._reread_now()
    assert len(window._document.score.bars) == bars_before + 1
    assert _pitches_of_bar(window, 2) == second, "the copy sounds as the bar, on both staves"
    assert editor.armed == "bar all", "placing never disarms"
    window._view.note_pressed.emit(_in_bar(window, 2)[0].id, 0)
    editor.command("rest")  # Delete on a bar's selection takes the bar out
    window._reread_now()
    assert len(window._document.score.bars) == bars_before
    assert _pitches_of_bar(window, 1) == second
    window._editor.undo()
    window._reread_now()
    assert len(window._document.score.bars) == bars_before + 1, "one Undo for one bar tool"


def test_a_plain_selection_still_duplicates_notes_not_bars(window):
    editor = window._staff_editor
    before = window._document.text
    editor._choose([_in_bar(window, 1)[0].id])
    assert editor.bars.scope is None, "a plain click is not a bar's selection"
    editor.command("duplicate")
    window._reread_now()
    assert window._document.text != before, "the note is duplicated"


def test_without_a_bar_in_the_selection_the_bar_commands_say_what_to_do(window):
    editor = window._staff_editor
    editor._choose([])
    before = window._document.text
    editor.bars.act("duplicate")
    assert window._document.text == before
    assert "Click a bar" in window._bar.message


def test_a_chosen_bar_gets_an_empty_bar_before_it_and_moves(window):
    editor = window._staff_editor
    bars_before = len(window._document.score.bars)
    second = _pitches_of_bar(window, 1)
    editor.tool("bar all")
    window._view.note_pressed.emit(_in_bar(window, 1)[0].id, 0)
    editor.command("bar insert")
    assert len(window._document.score.bars) == bars_before + 1
    assert set(_pitches_of_bar(window, 1)) == {"r"}
    assert _pitches_of_bar(window, 2) == second
    editor.command("bar right")  # the empty bar changes places with the one after it
    assert _pitches_of_bar(window, 1) == second
    assert set(_pitches_of_bar(window, 2)) == {"r"}
    assert editor.chosen == [e.id for e in _in_bar(window, 2)], "the moved bar stays chosen"
    editor.command("bar delete")
    assert len(window._document.score.bars) == bars_before


def test_on_one_staff_a_new_bar_moves_that_staff_alone(window):
    editor = window._staff_editor
    bars_before = len(window._document.score.bars)
    lower = {e.id for v in window._document.score.staves[1].voices for e in v.events}
    low_second = sorted(
        n.pitch.name() for e in _in_bar(window, 1) if e.id in lower for n in e.notes
    )
    editor.tool("bar one")
    window._view.note_pressed.emit(_in_bar(window, 1)[0].id, 0)
    editor.command("bar insert")
    assert len(window._document.score.bars) == bars_before + 1
    lower = {e.id for v in window._document.score.staves[1].voices for e in v.events}
    kept = sorted(n.pitch.name() for e in _in_bar(window, 1) if e.id in lower for n in e.notes)
    assert kept == low_second, "the other staff's music stays where it was"
