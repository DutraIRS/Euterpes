"""Read and Edit states as data: no read gesture may produce a change plan (ADR 9 §1-3)."""

from euterpes.core.editing.states import (
    HINT_ARM,
    HINT_READ,
    HINT_SELECTION_COMMANDS,
    NEEDS_SELECTION,
    READ_ONLY,
    Gesture,
    active_keys,
    gesture_plan,
    hint_id,
    is_pointer,
    selection_commands_enabled,
)
from euterpes.core.selection import ScoreState, Selection, SelectionKind
from tests.builders import melody, score, staff

EVERY_GESTURE = list(Gesture)

EDIT_KEYS = {
    Gesture.SPACE,
    Gesture.TOGGLE_EDIT,
    Gesture.TAB,
    Gesture.SHIFT_TAB,
    Gesture.ESCAPE,
    Gesture.DELETE,
    Gesture.INSERT_BAR,
    Gesture.DUPLICATE_BAR,
    Gesture.MOVE_BAR_LEFT,
    Gesture.MOVE_BAR_RIGHT,
}


def test_read_click_sets_playback_start_and_changes_nothing():
    """A click in Read places the playback start and changes nothing (ADR 9 §1)."""
    plan = gesture_plan(ScoreState.READ, Gesture.CLICK)
    assert plan.allowed
    assert plan.sets_playback_start
    assert not plan.changes_score


def test_no_read_gesture_changes_the_score():
    """No gesture in Read may produce a change plan (ADR 9 §1)."""
    for gesture in EVERY_GESTURE:
        plan = gesture_plan(ScoreState.READ, gesture)
        assert not plan.changes_score, gesture


def test_read_refuses_edit_gestures_with_a_reason_id():
    """Edit-only gestures in Read are refused with the read-only reason id (ADR 9 §1)."""
    for gesture in (Gesture.DELETE, Gesture.TAB, Gesture.INSERT_BAR, Gesture.STAMP_CLICK):
        plan = gesture_plan(ScoreState.READ, gesture)
        assert not plan.allowed
        assert plan.reason_id == READ_ONLY


def test_drag_in_read_selects_a_loop():
    """Dragging across bars in Read selects a loop, changing nothing (ADR 9 §1)."""
    plan = gesture_plan(ScoreState.READ, Gesture.DRAG)
    assert plan.allowed
    assert plan.selects_loop
    assert not plan.changes_score
    assert not plan.new_selection


def test_space_and_e_are_the_only_keys_read_answers():
    """Read answers Space and E alone; Edit answers every key (ADR 9 §1-2)."""
    assert active_keys(ScoreState.READ) == {Gesture.SPACE, Gesture.TOGGLE_EDIT}
    assert active_keys(ScoreState.EDIT) == EDIT_KEYS


def test_edit_click_selects_and_the_start_never_moves():
    """In Edit a click selects; the playback cursor never moves (ADR 9 §1, amended)."""
    plan = gesture_plan(ScoreState.EDIT, Gesture.CLICK)
    assert plan.allowed
    assert plan.new_selection
    assert not plan.sets_playback_start
    assert not plan.changes_score


def test_no_edit_gesture_moves_the_playback_start():
    """The start is placed in Read alone, so it is never in the way of editing (ADR 9 §1)."""
    for gesture in EVERY_GESTURE:
        plan = gesture_plan(ScoreState.EDIT, gesture)
        assert not plan.sets_playback_start, gesture


def test_shift_click_extends_and_tab_steps():
    """Shift extends to a range; Tab and Shift+Tab step through notes (ADR 9 §2)."""
    assert gesture_plan(ScoreState.EDIT, Gesture.SHIFT_CLICK).extends_selection
    forward = gesture_plan(ScoreState.EDIT, Gesture.TAB)
    backward = gesture_plan(ScoreState.EDIT, Gesture.SHIFT_TAB)
    assert forward.new_selection and not forward.extends_selection
    assert backward.new_selection and not backward.extends_selection


def test_escape_clears_the_selection():
    """Esc clears the selection (ADR 9 §2)."""
    plan = gesture_plan(ScoreState.EDIT, Gesture.ESCAPE)
    assert plan.allowed
    assert plan.clears_selection


def test_stamp_click_in_edit_places_and_is_refused_in_read():
    """An armed stamp places in Edit and is refused in Read (ADR 9 §4)."""
    assert gesture_plan(ScoreState.EDIT, Gesture.STAMP_CLICK).changes_score
    assert not gesture_plan(ScoreState.READ, Gesture.STAMP_CLICK).allowed


def test_change_keys_with_no_selection_ask_for_one():
    """Delete with nothing selected is refused with 'Select notes first' (ADR 9 §3)."""
    selection = Selection()
    plan = gesture_plan(ScoreState.EDIT, Gesture.DELETE, selection)
    assert not plan.allowed
    assert plan.reason_id == NEEDS_SELECTION
    assert not plan.changes_score


def test_change_keys_act_when_something_is_selected():
    """With a selection, Delete and the bar keys are Change commands that act (ADR 9 §3)."""
    bar = Selection(kind=SelectionKind.BAR, bar_index=3)
    for gesture in (
        Gesture.DELETE,
        Gesture.INSERT_BAR,
        Gesture.DUPLICATE_BAR,
        Gesture.MOVE_BAR_LEFT,
        Gesture.MOVE_BAR_RIGHT,
    ):
        plan = gesture_plan(ScoreState.EDIT, gesture, bar)
        assert plan.allowed
        assert plan.changes_score


def test_selection_commands_greyed_without_a_selection():
    """Copy, Paste, Delete and Transpose are offered exactly when Edit holds a selection."""
    nothing = Selection()
    note = Selection(kind=SelectionKind.NOTE, event_ids=(1,))
    assert not selection_commands_enabled(ScoreState.EDIT, nothing)
    assert not selection_commands_enabled(ScoreState.READ, note)
    assert selection_commands_enabled(ScoreState.EDIT, note)


def test_hint_line_follows_state_and_selection():
    """The hint line says which rule applies now, as an id (ADR 9 §3, amended)."""
    note = Selection(kind=SelectionKind.NOTE, event_ids=(1,))
    assert hint_id(ScoreState.READ, note) == HINT_READ
    assert hint_id(ScoreState.EDIT) == HINT_ARM
    assert hint_id(ScoreState.EDIT, note) == HINT_SELECTION_COMMANDS


def test_pointer_gestures_are_told_from_keys():
    """The four pointer gestures are known apart from the keys, for drawing."""
    assert is_pointer(Gesture.CLICK)
    assert is_pointer(Gesture.DRAG)
    assert not is_pointer(Gesture.DELETE)


def test_two_staff_score_gets_the_same_plans():
    """The plans do not depend on the score's shape: two staves decide the same (ADR 11)."""
    score(staff(melody("C4:1/4 D4:1/4 E4:1/4 F4:1/4")), staff(melody("C3:1/2 r:1/2")))
    for gesture in EVERY_GESTURE:
        read_plan = gesture_plan(ScoreState.READ, gesture)
        assert not read_plan.changes_score, gesture
    assert gesture_plan(ScoreState.EDIT, Gesture.DELETE, None).reason_id == NEEDS_SELECTION
