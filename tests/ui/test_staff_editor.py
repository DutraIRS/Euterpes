"""Editing on the staff in the real window: keys, drags, the palette, clicks on the staff."""

from fractions import Fraction

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtTest import QTest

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
    shown.toggle_edit_state()  # these tests edit the score: Edit state, not Read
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
    shown.toggle_edit_state()
    first = _events(shown)[0]
    shown._view.staff_dragged.emit(first.id, 1, 0)
    qt.processEvents()
    upper = [e for v in shown._document.score.staves[0].voices for e in v.events]
    lower = [e for v in shown._document.score.staves[1].voices for e in v.events]
    assert upper[0].notes == () and upper[0].duration.length == Fraction(1, 4)
    assert [e.notes[0].pitch.name() for e in upper if e.notes] == ["D4"]  # only the drag moves
    assert [e.notes[0].pitch.name() for e in lower if e.notes] == ["C4"]
    assert len(shown._document.score.staves) == 2
    shown._session.set_text(shown._session._saved)
    shown.close()


def test_palette_symbols_arm_and_apply_where_clicked(window):
    """A palette symbol arms; clicks on notes apply it, one Undo each (ADR 9 §3 amended)."""
    window._palette.chosen.emit("mark staccato")
    assert window._palette.armed() == "mark staccato"
    _click_event(window, 0)
    assert _events(window)[0].articulations == ("staccato",)
    assert window._palette.armed() == "mark staccato"  # placing never disarms
    window._staff_editor.command("cancel")
    _select(window, 0)
    window._staff_editor.command("sharp")
    assert _names(window)[0] == "C#4"
    window._staff_editor.command("value 3")
    assert _events(window)[0].length == Fraction(1, 8)
    assert _events(window)[1].kind.value == "rest"  # the rest that keeps the bar full
    assert window._palette.value == 3


def test_a_symbol_dropped_on_a_note_acts_on_that_note(window):
    third = _events(window)[2]
    window._view.symbol_dropped.emit("dynamic mf", third.id, 0, None)
    assert _events(window)[2].dynamic == "mf"


def test_a_click_on_the_staff_writes_the_armed_value_into_a_rest(window):
    window._palette.chosen.emit("value 2")  # the quarter-note tool is armed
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


def test_a_mark_asked_for_with_nothing_chosen_arms_its_tool(window):
    editor = window._staff_editor
    editor.selected = None
    editor.command("dot")
    assert editor.armed == "dot"
    assert "Dot" in editor.situation


def test_an_edit_that_cannot_be_made_says_why(window):
    window._staff_editor.selected = None
    window._staff_editor.command("up")
    assert window._bar.message


def test_keys_map_to_commands():
    none = Qt.KeyboardModifier.NoModifier
    control = Qt.KeyboardModifier.ControlModifier
    assert key_command(Qt.Key.Key_Up, none, "") == "up"
    assert key_command(Qt.Key.Key_Up, control, "") == "octave up"
    assert key_command(Qt.Key.Key_3, none, "3") == "value 2"
    assert key_command(Qt.Key.Key_E, none, "e") == "toggle edit"  # E switches Read and Edit (ED1)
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


def test_a_point_tool_swept_across_notes_marks_the_bunch_in_one_undo(window):
    """An armed point tool dragged across notes marks them all, one Undo (ADR 9 §4)."""
    window._palette.chosen.emit("mark staccato")
    events = _events(window)
    window._view.rectangle_selected.emit([events[0].id, events[1].id, events[2].id], False)
    assert [e.articulations for e in _events(window)[:3]] == [("staccato",)] * 3
    assert not window._staff_editor.chosen  # the selection is never consulted (L4)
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


def test_a_resting_pointer_never_writes_on_a_staff_click(window):
    place = Place(system=0, staff=0, position=Fraction(0), step=0)
    window._view.place_clicked.emit(place)
    assert _names(window)[:4] == ["C4", "D4", "E4", "r"]  # nothing written


def test_an_armed_value_writes_on_a_staff_click(window):
    window._palette.chosen.emit("value 2")  # quarter notes armed
    place = Place(system=0, staff=0, position=Fraction(0), step=2)
    window._view.place_clicked.emit(place)
    assert _names(window)[0] != "C4"  # a new note was written


def test_a_click_on_the_bare_staff_moves_the_cursor_in_read_but_never_in_edit(window):
    window._palette.set_value(None)
    window.toggle_edit_state()  # back to Read: a click sets where Play starts (ADR 9 §1)
    window._view.place_clicked.emit(Place(system=0, staff=0, position=Fraction(1, 4), step=0))
    assert window._view._cursor == Fraction(1, 4)
    window.toggle_edit_state()  # Edit: the cursor does not get in the way of editing
    window._view.place_clicked.emit(Place(system=0, staff=0, position=Fraction(1, 2), step=0))
    assert window._view._cursor == Fraction(1, 4)


# Real clicks through the view ----------------------------------------------------------------


def _click(shown, point):
    QTest.mouseClick(
        shown._view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point.toPoint()
    )


def _click_event(shown, index):
    event = _events(shown)[index]
    _click(shown, shown._view.event_rect(event.id).center())
    return event


def test_an_armed_symbol_applies_to_each_note_clicked_and_stays_armed(window):
    editor = window._staff_editor
    editor._choose([])
    window._palette.chosen.emit("mark staccato")
    assert window._palette.armed() == "mark staccato"
    _click_event(window, 1)
    assert _events(window)[1].articulations == ("staccato",)
    assert _events(window)[0].articulations == ()
    assert window._palette.armed() == "mark staccato"  # placing never disarms (ADR 9 §3)
    window._staff_editor.command("cancel")
    assert editor.armed is None


def test_escape_or_the_same_symbol_again_lets_an_armed_symbol_go(window):
    editor = window._staff_editor
    editor._choose([])
    window._palette.chosen.emit("mark accent")
    window._view.setFocus()
    QTest.keyClick(window._view, Qt.Key.Key_Escape)
    assert editor.armed is None
    window._palette.chosen.emit("mark accent")
    window._palette.chosen.emit("mark accent")
    assert editor.armed is None
    _click_event(window, 1)
    assert _events(window)[1].articulations == ()


def test_a_real_click_writes_the_chosen_value_into_a_rest(window):
    window._palette.chosen.emit("value 2")
    window._staff_editor._choose([])
    view = window._view
    rest = _events(window)[3]
    system = view.layout.systems[0]
    middle = system.staff_tops[0] + 2  # the middle line: B4
    stop = next(s for s in system.stops if s.position == rest.onset)
    _click(window, view.view_point(stop.x, middle))
    assert _names(window)[:5] == ["C4", "D4", "E4", "B4", "F4"]


def test_a_longer_value_fills_the_rest_and_says_so(window):
    window._palette.chosen.emit("value 0")  # a whole note
    window._staff_editor._choose([])
    rest = _events(window)[3]
    window._view.place_clicked.emit(Place(0, 0, rest.onset, 0))
    assert _names(window)[3] == "B4"
    assert _events(window)[3].length == Fraction(1, 4)
    assert window._bar.message


def test_a_click_beside_a_head_or_on_its_stem_selects_the_note(window):
    view = window._view
    second = _events(window)[1]
    rect = view.event_rect(second.id)
    _click(window, rect.center() + QPointF(rect.width() / 2 + 0.5 * view.zoom, 0))
    assert window._staff_editor.selected[0] == second.id
    window._staff_editor._choose([])
    box, _event = next(stem for stem in view.layout.stems if stem[1] == _events(window)[2].id)
    _click(window, view.view_point((box.left + box.right) / 2, (box.top + box.bottom) / 2))
    assert window._staff_editor.selected[0] == _events(window)[2].id


def test_the_arrow_keys_walk_through_voices_that_start_and_stop(qt):
    text = r"\relative c'' { \time 4/4 c4 d << { e f } \\ { c, d } >> | g'4 a b c }"
    shown = MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    try:
        _select(shown, 0)
        onsets = [Fraction(0)]
        for _ in range(10):
            shown._staff_editor.command("next")
            onsets.append(shown._staff_editor._event(shown._staff_editor.selected[0]).onset)
        assert onsets == sorted(onsets)
        assert onsets[-1] == Fraction(7, 4), "the selection stopped before the end"
        for _ in range(10):
            shown._staff_editor.command("previous")
        assert shown._staff_editor._event(shown._staff_editor.selected[0]).onset == 0
    finally:
        shown._session.set_text(shown._session._saved)
        shown.close()


def test_a_click_into_the_lower_voice_s_rest_writes_in_the_lower_voice(qt):
    text = r"\relative c'' { \time 4/4 << { c2 d } \\ { a,4 r g r } >> }"
    shown = MainWindow(Session(text), Player(FakeClock(10.0), RecordingSynth()), load_music_font())
    shown.resize(1200, 800)
    shown.show()
    qt.processEvents()
    shown.toggle_edit_state()
    try:
        shown._palette.chosen.emit("value 2")
        shown._staff_editor._choose([])
        shown._view.place_clicked.emit(Place(0, 0, Fraction(1, 4), -4))  # E4, under the middle
        upper, lower = (voice.events for voice in shown._document.score.staves[0].voices)
        assert [e.notes[0].pitch.name() if e.notes else "r" for e in lower] == [
            "A3",
            "E4",
            "G3",
            "r",
        ]
        assert [e.notes[0].pitch.name() for e in upper] == ["C5", "D5"]
    finally:
        shown._session.set_text(shown._session._saved)
        shown.close()


def test_while_practicing_keys_play_the_piano_and_the_score_does_not_change(window):
    played = []
    window._keyboard.note.connect(lambda pitch, velocity: played.append((pitch, velocity)))
    before = window._session.text
    window._staff_editor.locked = True
    window._view.key_sink = window._keyboard
    _select(window, 1)
    window._view.setFocus()
    QTest.keyClick(window._view, Qt.Key.Key_D, Qt.KeyboardModifier.NoModifier)
    window._view.note_dragged.emit(_events(window)[1].id, 0, 3)
    assert window._session.text == before
    assert played, "the piano did not get the key"
    assert window._bar.message


def test_a_letter_key_without_text_still_writes():
    none = Qt.KeyboardModifier.NoModifier
    assert key_command(int(Qt.Key.Key_G), none, "") == "add g"
    assert key_command(int(Qt.Key.Key_3), none, "") == "value 2"
    assert key_command(int(Qt.Key.Key_Escape), none, "") == "cancel"


def test_double_accidentals_reminders_and_rests_from_the_palette(window):
    _select(window, 0)
    window._staff_editor.command("double sharp")
    assert _names(window)[0] == "C##4"
    window._staff_editor.command("double flat")
    assert _names(window)[0] == "Cbb4"
    window._staff_editor.command("natural")
    assert _names(window)[0] == "C4"
    window._staff_editor.command("natural")  # again: a reminder natural is printed
    assert _events(window)[0].notes[0].forced_accidental
    window._staff_editor.command("courtesy")
    assert _events(window)[0].notes[0].cautionary
    window._staff_editor.command("rest 3")
    assert [e.kind.value for e in _events(window)[:2]] == ["rest", "rest"]
    assert _events(window)[0].length == Fraction(1, 8)


def test_every_rest_value_is_on_the_palette():
    from euterpes.ui.palette import GROUPS

    rests = next(g for g in GROUPS if g.caption == "Rests")
    assert [s.command for s in rests][1:] == [f"rest {n}" for n in range(6)]


def _choose_all(shown, *indexes):
    events = _events(shown)
    shown._staff_editor._choose([events[i].id for i in indexes])
    shown._staff_editor.selected = (events[indexes[0]].id, 0)


def test_a_repeat_is_armed_then_takes_its_first_and_last_note_and_undoes_in_one_step(window):
    editor = window._staff_editor
    window._palette.chosen.emit("repeat")
    assert editor.armed == "repeat", "the repeat arms, as a span tool does"
    assert window._session.text == MELODY, "nothing changes until the notes are clicked"
    events = _events(window)
    window._view.note_pressed.emit(events[0].id, 0)
    assert editor.anchor == events[0].id
    assert "Now click the last note" in editor.situation
    window._view.note_pressed.emit(events[3].id, 0)
    assert editor.anchor is None and editor.armed == "repeat", "it stays armed"
    assert "first note of the passage" in editor.situation  # and is ready for the next
    assert r"\repeat volta 2 { c4 d e r }" in window._session.text
    order = window._document.score.play_order
    assert sum(s.end - s.start for s in order) == Fraction(3)  # the first bar twice
    window._editor.undo()
    window._reread_now()
    assert window._session.text == MELODY


def test_the_repeat_tools_say_how_they_work_and_no_hint_shows_a_bare_command():
    from euterpes.core.symbols import GROUPS
    from euterpes.ui import staff_tools

    assert "first note of the passage, then its last" in staff_tools.hint("repeat")
    assert "first ending" in staff_tools.hint("endings")
    assert "first ending" in staff_tools.second_click("endings")
    assert staff_tools.hint("barline ||").startswith("Double bar line")
    assert "Segno" in staff_tools.hint("mark segno")
    for group in GROUPS:
        for symbol in group:
            assert f"Armed: {symbol.command} —" not in staff_tools.hint(symbol.command)


def test_two_endings_over_one_bar_are_refused_without_changing_the_score(window):
    window._palette.chosen.emit("endings")
    events = _events(window)
    window._view.note_pressed.emit(events[0].id, 0)
    window._view.note_pressed.emit(events[3].id, 0)  # one bar: no first ending to make
    assert window._session.text == MELODY


def test_coda_segno_and_da_capo_go_on_a_note(window):
    _select(window, 0)
    window._staff_editor.command("mark coda")
    assert "coda" in _events(window)[0].articulations
    window._staff_editor.command(r"text \italic { D.C. al Fine }")
    marks = _events(window)[0].texts
    assert [(m.text, m.italic) for m in marks] == [("D.C. al Fine", True)]


def test_the_pedal_group_presses_changes_and_lifts_the_pedal(window):
    _select(window, 0)
    window._staff_editor.command("pedal down")
    assert _events(window)[0].pedal == ("down",)
    window._staff_editor.command("pedal change")
    assert _events(window)[0].pedal == ("up", "down")
    window._staff_editor.command("pedal change")
    assert _events(window)[0].pedal == ()


def test_the_tempo_group_marks_the_tempo_at_a_note(window):
    _select(window, 1)
    window._staff_editor.command("tempo 132 Allegro")
    mark = window._document.score.tempos[-1]
    assert (mark.text, mark.per_minute, mark.position) == ("Allegro", 132, Fraction(1, 4))
    window._staff_editor.command("tempo - Adagio")
    marks = [m for m in window._document.score.tempos if m.position == Fraction(1, 4)]
    assert [(m.text, m.per_minute) for m in marks] == [("Adagio", None)]
    window._editor.undo()
    window._reread_now()
    assert window._document.score.tempos[-1].text == "Allegro"


def test_rit_and_the_expressions_are_italic_words_at_the_note(window):
    _select(window, 2)
    window._staff_editor.command(r"text \italic { rit. }")
    _select(window, 0)
    window._staff_editor.command(r"text \italic { dolce }")
    marks = {e.texts[0].text: e.texts[0].italic for e in _events(window) if e.texts}
    assert marks == {"rit.": True, "dolce": True}


def test_the_tempo_dialog_suggests_a_speed_for_the_word(qt):
    from euterpes.ui.tempo_dialog import TempoDialog

    dialog = TempoDialog()
    dialog.word.setCurrentText("Andante")
    assert dialog.command() == "tempo 80 Andante"
    dialog.with_number.setChecked(False)
    assert dialog.command() == "tempo - Andante"
    dialog.word.setCurrentText("")
    dialog.with_number.setChecked(True)
    assert dialog.command() == "tempo 80"


def test_a_key_change_goes_to_the_start_of_the_bar_and_one_undo_takes_it_back(window):
    event = _events(window)[2]
    window._palette.chosen.emit("key d \\major")
    assert window._staff_editor.armed == "key d \\major"
    window._view.note_pressed.emit(event.id, 0)
    window._reread_now()
    staff = window._document.score.staves[0]
    bar = window._document.score.bar_at(event.onset)
    assert any(change.position == bar.start and change.key.fifths == 2 for change in staff.keys)
    window._editor.undo()
    window._reread_now()
    assert not any(change.key.fifths == 2 for change in window._document.score.staves[0].keys)


def test_rehearsal_marks_take_the_next_letter_in_a_box(window):
    _select(window, 0)
    window._staff_editor.command("rehearsal")
    window._reread_now()
    _select(window, 4)
    window._staff_editor.command("rehearsal")
    window._reread_now()
    marks = [mark for e in _events(window) for mark in e.texts if mark.boxed]
    assert [mark.text for mark in marks] == ["A", "B"]
    window._editor.undo()
    window._reread_now()
    assert [m.text for e in _events(window) for m in e.texts if m.boxed] == ["A"]


def test_legato_armed_two_clicks_write_one_slur(window):
    shown = window
    shown._staff_editor.tool("legato")
    assert shown._staff_editor.armed == "legato"
    events = _events(shown)
    shown._view.note_pressed.emit(events[0].id, 0)
    assert shown._staff_editor.anchor == events[0].id
    shown._view.note_pressed.emit(events[4].id, 0)
    assert shown._staff_editor.anchor is None
    assert shown._session.text == r"\relative c' { \time 4/4 c4( d e r | f2) r2 }"
    shown._editor.undo()
    shown._reread_now()  # the app re-reads 300 ms after the change; do it now
    assert shown._session.text == MELODY


def test_legato_armed_drag_writes_one_slur(window):
    shown = window
    shown._staff_editor.tool("legato")
    ids = [event.id for event in _events(shown)[:4]]
    shown._view.rectangle_selected.emit(ids, False)
    assert shown._session.text.count("(") == 1 and shown._session.text.count(")") == 1
    shown._editor.undo()
    shown._reread_now()
    assert shown._session.text == MELODY


def test_legato_esc_clears_the_anchor(window):
    shown = window
    events = _events(shown)
    shown._staff_editor.tool("legato")
    shown._view.note_pressed.emit(events[0].id, 0)
    shown._staff_editor.command("cancel")
    assert shown._staff_editor.anchor is None and shown._staff_editor.armed is None
    shown._staff_editor.tool("legato")
    shown._view.note_pressed.emit(events[1].id, 0)
    shown._view.note_pressed.emit(events[2].id, 0)
    assert shown._session.text == r"\relative c' { \time 4/4 c4 d( e) r | f2 r2 }"


def test_a_mark_dropped_on_a_note_marks_it_and_arms_the_tool(window):
    shown = window
    shown.toggle_edit_state()  # to Read: the drop must pass into Edit, as a click does
    events = _events(shown)
    shown._view.symbol_dropped.emit("mark staccato", events[0].id, 0, None)
    assert shown._staff_editor.armed == "mark staccato"
    assert shown._staff_editor.state.name == "EDIT"
    assert shown._session.text != MELODY


def test_the_same_rehearsal_mark_or_emoji_again_takes_it_away(window):
    window._staff_editor.tool("rehearsal")
    window._view.note_pressed.emit(_events(window)[0].id, 0)
    assert [m.text for m in _events(window)[0].texts] == ["A"]
    window._view.note_pressed.emit(_events(window)[0].id, 0)
    assert not _events(window)[0].texts
    window._staff_editor.tool("text \U0001f3b5")
    window._view.note_pressed.emit(_events(window)[1].id, 0)
    assert [m.text for m in _events(window)[1].texts] == ["\U0001f3b5"]
    assert window._view.pointer_miniature(1.0) is not None, "the emoji rides at the pointer"
    window._view.note_pressed.emit(_events(window)[1].id, 0)
    assert not _events(window)[1].texts


def test_the_lyrics_button_arms_even_with_a_note_selected(window):
    _select(window, 0)
    window.tool_button("lyrics").click()
    assert window._staff_editor.armed == "lyrics"
    assert not window._lyrics.active
    window._view.note_pressed.emit(_events(window)[1].id, 0)
    assert window._lyrics.active
    window._lyrics.stop()


def test_a_key_dropped_on_a_bar_changes_the_key_there(window):
    event = _events(window)[4]
    staff_place = window._view.layout.place_at(*_centre(window, event.id))
    window._view.symbol_dropped.emit("key d \\major", -1, -1, staff_place)
    window._reread_now()
    assert any(c.key.fifths == 2 for c in window._document.score.staves[0].keys)


def _centre(shown, event_id):
    found = shown._view._to_layout(shown._view.event_rect(event_id).center())
    assert found is not None
    return found


def test_the_second_voice_tool_gives_the_clicked_bar_two_voices(window):
    editor = window._staff_editor
    editor.tool("voice")
    editor._pressed(next(iter(window._document.score.events())).id, 0)
    text = window._session.text
    assert "<<" in text and "\\\\" in text


# The selection and the text --------------------------------------------------------------------


def _change(window, offset, text):
    """Change the text elsewhere than on the staff, as Undo does: it is not read at once."""
    cursor = QTextCursor(window._editor.document())
    cursor.setPosition(offset)
    cursor.insertText(text)


def test_an_edit_right_after_undo_works_on_the_text_as_it_is(window):
    _select(window, 0)
    window._staff_editor.command("value 4")  # a sixteenth, and a rest for what is left
    window._staff_editor.command("disarm")
    longer = window._editor.toPlainText()
    _select(window, 2)  # the d
    window.undo()
    assert window._editor.toPlainText() == MELODY and window._document.text == longer  # unread
    window._staff_editor.command("rest")
    assert window._editor.toPlainText() == MELODY.replace("c4 d e", "c4 r e")


def test_a_key_right_after_a_change_of_the_text_acts_on_the_note_chosen(window):
    _select(window, 2)
    _change(window, MELODY.index("c4 d"), "c16 c c c c4 ")
    QTest.keyClick(window._view, Qt.Key.Key_Up)
    assert window._editor.toPlainText() == MELODY.replace("c4 d e", "c16 c c c c4 c4 d f")


def test_the_selection_stays_on_its_note_when_the_text_changes_before_it(window):
    _select(window, 1)
    _change(window, MELODY.index("d e"), "b8 b ")
    window._reread_now()
    chosen = window._staff_editor.selected
    assert chosen == (3, 0) and _names(window)[3] == "D4"
    assert window._view._selected == {3}


def test_the_bars_chosen_stay_the_same_music_when_a_bar_comes_before_them(window):
    window._staff_editor.tool("bar all")
    _select(window, 4)
    assert window._staff_editor.bars.chosen() == (1, 1)
    _change(window, MELODY.index("c4 d"), "g1 | ")
    window._reread_now()
    assert window._staff_editor.bars.chosen() == (2, 2)
    window._staff_editor.command("rest")  # Delete, with bars chosen, takes them out
    assert _names(window) == ["G3", "C4", "D4", "E4", "r"]


def test_a_note_chosen_in_one_score_is_not_chosen_in_the_next(window, tmp_path):
    _select(window, 1)
    window._staff_editor.tool("slur")
    window._staff_editor._pressed(0, 0)  # the slur waits for its second note
    path = tmp_path / "other.ly"
    path.write_text("{ g'1 a' b' c'' }", encoding="utf-8")
    window.files.open_path(path)
    assert window._staff_editor.selected is None and window._staff_editor.anchor is None
    window._staff_editor.command("disarm")
    window._staff_editor.command("rest")
    assert window._editor.toPlainText() == "{ g'1 a' b' c'' }"


def test_a_command_never_changes_a_note_that_is_no_longer_highlighted(window):
    _select(window, 0)
    window._editor.setFocus()
    cursor = window._editor.textCursor()
    cursor.setPosition(MELODY.index("f2"))  # a click in the text, at another note
    window._editor.setTextCursor(cursor)
    assert window._view._selected == {4} and window._staff_editor.chosen == []
    window._staff_editor.command("cut")
    assert window._editor.toPlainText() == MELODY


def test_the_dictations_answer_keeps_its_note_through_undo_and_not_to_a_new_melody(window):
    page = window.dictation_page
    page.begin()  # as when it is first shown
    first = next(iter(page._answer_document().score.events()))
    page.writer._pressed(first.id, 0)
    page.writer.command("value 4")
    page.undo()
    assert page.writer.selected is not None
    page.new_melody()
    assert page.writer.selected is None
