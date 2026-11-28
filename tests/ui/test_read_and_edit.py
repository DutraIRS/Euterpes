"""UI tests for ED1: Read and Edit states, selection, and start tracking (ADR 9 §1-3)."""

import pytest

from euterpes.core.selection import ScoreState
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import load_music_font
from tests.fakes import FakeClock, RecordingSynth

MELODY = r"\relative c' { \time 4/4 c4 d e f | g2 r2 }"


@pytest.fixture
def window(qt):
    shown = MainWindow(
        Session(MELODY), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def test_piece_opens_in_read_state(window):
    """A piece opens in Read state by default (ED1, ADR 9 §1)."""
    assert window._staff_editor.state is ScoreState.READ
    assert window.score_state is ScoreState.READ


def test_no_gesture_in_read_changes_the_text(window, qt):
    """No gesture in Read changes the text: clicks, drags, keys (ED1)."""
    original_text = window._document.text
    first_event = next(iter(window._document.score.events()))

    # 1. Click on note
    window._view.note_clicked.emit(first_event.id)
    qt.processEvents()
    assert window._document.text == original_text

    # 2. Drag note
    window._view.note_dragged.emit(first_event.id, 0, 4)
    qt.processEvents()
    assert window._document.text == original_text

    # 3. Staff dragged
    window._view.staff_dragged.emit(first_event.id, 1, 0)
    qt.processEvents()
    assert window._document.text == original_text

    # 4. Keys: up/down/delete
    window._view.command.emit("up")
    qt.processEvents()
    assert window._document.text == original_text

    window._view.command.emit("rest")
    qt.processEvents()
    assert window._document.text == original_text


def test_e_toggles_edit_state(window, qt):
    """'E' key toggles between Read and Edit states, always visible (ED1)."""
    assert window.score_state is ScoreState.READ
    window.toggle_edit_state()
    assert window.score_state is ScoreState.EDIT
    assert window._staff_editor.state is ScoreState.EDIT

    window.toggle_edit_state()
    assert window.score_state is ScoreState.READ
    assert window._staff_editor.state is ScoreState.READ


def test_click_in_read_moves_start_marker(window, qt):
    """Click on note or empty bar in Read moves start marker and Space plays from it."""
    second_event = list(window._document.score.events())[1]  # onset = 1/4
    window._view.note_clicked.emit(second_event.id)
    qt.processEvents()

    assert window._player.written_position() == second_event.onset


def test_the_edit_tool_shows_and_switches_the_state(window, qt):
    """The Mouse section's edit tool switches Read/Edit, and E moves it (ED1, ADR 9 §1)."""
    edit = window._palette.tool_buttons["edit"]
    view = window._palette.tool_buttons["view"]
    assert edit is not None and edit.isCheckable()
    assert not edit.isChecked()
    assert view.isChecked()  # the window starts in Read
    edit.click()
    qt.processEvents()
    assert window.score_state is ScoreState.EDIT
    assert edit.isChecked()
    assert not view.isChecked()
    window._view.command.emit("toggle edit")  # the E key: the tool buttons follow
    qt.processEvents()
    assert window.score_state is ScoreState.READ
    assert not edit.isChecked()
    assert view.isChecked()


def test_a_change_attempt_in_read_says_to_press_e(window, qt):
    """An edit attempted in Read is refused and says how editing is switched on (ED1)."""
    window._staff_editor.command("delete")  # a selection command, not an arming tool
    qt.processEvents()
    assert window._staff_editor.armed is None
    assert "E" in window._bar.message
