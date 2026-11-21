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


TWO_STAFF_SCORE = r"<< \new Staff { c'4 d'4 } \new Staff { \clef bass r2 } >>"


def test_dragging_a_note_onto_the_other_staff_moves_it_there(qt):
    shown = MainWindow(
        Session(TWO_STAFF_SCORE), Player(FakeClock(10.0), RecordingSynth()), load_music_font()
    )
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    first = _events(shown)[0]
    shown._view.staff_dragged.emit(first.id, 1)
    qt.processEvents()
    upper = [e for v in shown._document.score.staves[0].voices for e in v.events]
    lower = [e for v in shown._document.score.staves[1].voices for e in v.events]
    assert upper[0].notes == () and upper[0].duration.length == Fraction(1, 4)
    assert [e.notes[0].pitch.name() for e in upper if e.notes] == ["D4"]  # only the drag moves
    assert [e.notes[0].pitch.name() for e in lower if e.notes] == ["C4"]
    assert len(shown._document.score.staves) == 2
    shown._session.set_text(shown._session._saved)
    shown.close()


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


def _choose(shown, *indexes):
    events = _events(shown)
    shown._staff_editor._choose([events[i].id for i in indexes])


def test_a_rectangle_selects_what_it_touches_and_shift_click_adds_and_removes(window):
    events = _events(window)
    window._view.rectangle_selected.emit([events[0].id, events[1].id], False)
    assert len(window._staff_editor.chosen) == 2
    window._view.note_toggled.emit(events[2].id)
    assert len(window._staff_editor.chosen) == 3
    window._view.note_toggled.emit(events[0].id)
    assert window._staff_editor.chosen == [events[1].id, events[2].id]
    window._view.command.emit("select all")
    assert len(window._staff_editor.chosen) == len(window._view.layout.boxes)


def test_a_selection_moves_and_is_still_selected_and_undo_takes_it_back_in_one_step(window):
    _choose(window, 0, 1, 2)
    window._staff_editor.command("up")
    assert _names(window)[:3] == ["D4", "E4", "F4"]
    assert len(window._staff_editor.chosen) == 3
    window._editor.undo()
    window._reread_now()
    assert _names(window)[:3] == ["C4", "D4", "E4"]


def test_marks_go_on_every_selected_note_in_one_undo_step(window):
    _choose(window, 0, 1, 2)
    window._palette.chosen.emit("mark staccato")
    assert [e.articulations for e in _events(window)[:3]] == [("staccato",)] * 3
    window._editor.undo()
    window._reread_now()
    assert not any(e.articulations for e in _events(window))


def test_copy_paste_duplicate_cut_and_transpose(window):
    _choose(window, 0, 1)
    window._staff_editor.command("duplicate")
    assert _names(window)[:5] == ["C4", "D4", "C4", "D4", "E4"]
    _choose(window, 0, 1)
    window._staff_editor.command("cut")
    assert _names(window)[:2] == ["r", "r"]
    _choose(window, 2)
    window._staff_editor.command("paste")
    assert len(window._staff_editor.clips) == 2
    from euterpes.core.pitch import Interval

    window._staff_editor.transpose(Interval(1, 2), whole=True)
    assert _names(window)[2] == "D4"  # the first pasted C, a tone higher


def test_a_sixteen_bar_melody_is_entered_from_the_keyboard_alone(window):
    window._editor.setPlainText(r"\relative c' { \time 4/4 c1 }")
    window._reread_now()
    _select(window, 0)
    window._staff_editor.command("value 2")  # quarter notes
    notes = "defgabc" * 9  # 63 notes after the first bar: 16 bars of four quarters, with the c1
    for letter in notes[:60]:
        window._view.command.emit(f"add {letter}")
    score = window._document.score
    assert len(score.bars) >= 15
    assert [e.notes[0].pitch.step for e in score.events() if e.notes][1:6] == [1, 2, 3, 4, 5]


def test_select_mode_stops_a_click_on_the_staff_from_writing(window):
    window._palette.chosen.emit("value 2")  # quarter notes armed
    window._palette.mode_chosen.emit("select")
    place = Place(system=0, staff=0, position=Fraction(0), step=0)
    window._view.place_clicked.emit(place)
    assert _names(window)[:4] == ["C4", "D4", "E4", "r"]  # nothing written


def test_write_mode_lets_a_click_on_the_staff_write(window):
    window._palette.chosen.emit("value 2")  # quarter notes armed
    window._palette.mode_chosen.emit("write")
    place = Place(system=0, staff=0, position=Fraction(0), step=2)
    window._view.place_clicked.emit(place)
    assert _names(window)[0] != "C4"  # a new note was written


def test_a_click_on_the_bare_staff_without_a_value_moves_the_cursor(window):
    window._palette.set_value(None)
    place = Place(system=0, staff=0, position=Fraction(1, 4), step=0)
    window._view.place_clicked.emit(place)
    assert window._view._cursor == Fraction(1, 4)
