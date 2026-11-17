"""Editing on the staff in the real window: keys, drags, the palette, clicks on the staff."""

from fractions import Fraction

import pytest
from PySide6.QtCore import Qt

from euterpes.core.engraving import Place
from euterpes.services.player import Player
from euterpes.services.session import Session
from euterpes.ui.main_window import MainWindow
from euterpes.ui.score_view import key_command, load_music_font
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
    yield shown
    shown._session.set_text(shown._session._saved)
    shown.close()


def _events(shown):
    return list(shown._document.score.events())


def _names(shown):
    return ["+".join(n.pitch.name() for n in e.notes) if e.notes else "r" for e in _events(shown)]


def _select(shown, index):
    event = _events(shown)[index]
    shown._view.note_pressed.emit(event.id, 0 if event.notes else -1)
    return event


def test_arrow_keys_move_the_selected_note_and_undo_takes_it_back(window):
    _select(window, 1)
    window._staff_editor.command("up")
    assert _names(window)[:3] == ["C4", "E4", "E4"]
    window._staff_editor.command("octave up")
    assert _names(window)[1] == "E5"
    assert _names(window)[2] == "E4"  # the next note kept its octave
    assert window.staff_edit_count == 2
    window._editor.undo()
    window._reread_now()
    assert _names(window)[1] == "E4"


def test_dragging_a_note_moves_it_by_the_steps_dragged(window):
    first = _events(window)[0]
    window._view.note_dragged.emit(first.id, 0, 4)
    assert _names(window)[0] == "G4"
    assert _names(window)[1] == "D4"


def test_palette_symbols_apply_to_the_selection(window):
    _select(window, 0)
    window._palette.chosen.emit("mark staccato")
    assert _events(window)[0].articulations == ("staccato",)
    window._palette.chosen.emit("sharp")
    assert _names(window)[0] == "C#4"
    window._palette.chosen.emit("value 3")
    assert _events(window)[0].length == Fraction(1, 8)
    assert _events(window)[1].kind.value == "rest"  # the rest that keeps the bar full
    assert window._palette.value == 3


def test_a_symbol_dropped_on_a_note_acts_on_that_note(window):
    third = _events(window)[2]
    window._view.symbol_dropped.emit("dynamic mf", third.id, 0, None)
    assert _events(window)[2].dynamic == "mf"


def test_a_click_on_the_staff_writes_the_chosen_value_into_a_rest(window):
    window._palette.set_value(2)
    rest = _events(window)[3]
    window._view.place_clicked.emit(Place(0, 0, rest.onset, 0))  # the middle line: B4
    assert _names(window)[3] == "B4"
    assert _names(window)[4] == "F4"


def test_letters_write_notes_after_the_selection(window):
    _select(window, 2)
    window._staff_editor.command("add g")
    names = _names(window)
    assert names[3] == "G4"  # written after the E it follows, nearest to it
    assert names[4] == "r"  # the rest after the E is still there
    assert names.count("F4") == 1


def test_an_edit_that_cannot_be_made_says_why(window):
    window._staff_editor.selected = None
    window._staff_editor.command("dot")
    assert window._bar.message


def test_keys_map_to_commands():
    none = Qt.KeyboardModifier.NoModifier
    control = Qt.KeyboardModifier.ControlModifier
    assert key_command(Qt.Key.Key_Up, none, "") == "up"
    assert key_command(Qt.Key.Key_Up, control, "") == "octave up"
    assert key_command(Qt.Key.Key_3, none, "3") == "value 2"
    assert key_command(Qt.Key.Key_E, none, "e") == "add e"
    assert key_command(Qt.Key.Key_Delete, none, "") == "rest"
    assert key_command(Qt.Key.Key_S, control, "s") is None
