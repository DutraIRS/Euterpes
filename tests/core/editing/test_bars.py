"""Bar create, update and delete plans and their application, on two staves (ADR 9 §6)."""

from dataclasses import replace
from fractions import Fraction

from euterpes.core.editing.bars import (
    BAD_INDEX,
    BAD_STAFF,
    CANNOT_MOVE,
    LENGTH_MISMATCH,
    NO_BARS,
    BarOp,
    apply_bar_plan,
    clear_bar,
    delete_bar,
    duplicate_bar,
    insert_bar,
    move_bar,
    reorder_bar,
)
from euterpes.core.model import EventKind, Score
from tests.builders import melody, score, staff

TOP = "C4:1/4 D4:1/4 E4:1/4 F4:1/4 G4:1/4 A4:1/4 B4:1/4 C5:1/4"
BOTTOM = "C3:1/4 E3:1/4 G3:1/4 B3:1/4 D3:1/4 F3:1/4 A3:1/4 C4:1/4"


def two_staves() -> Score:
    """A two-staff score, two 4/4 bars, four crotchets a bar on each staff."""
    return score(staff(melody(TOP)), staff(melody(BOTTOM)), time=(4, 4))


def steps(got: Score, staff_index: int, bar_index: int) -> list[int]:
    """The pitch steps (C is 0, D is 2) of one bar of one staff, in onset order."""
    bar = got.bars[bar_index]
    events = [e for e in got.staves[staff_index].voices[0].events if bar.start <= e.onset < bar.end]
    return [n.pitch.step for e in events for n in e.notes]


def test_insert_adds_an_empty_bar_in_every_staff():
    """The barline's ⊕ inserts an empty bar in every staff, as one Undo (ADR 9 §6)."""
    plan = insert_bar(two_staves(), 1)
    assert plan.op is BarOp.INSERT
    assert plan.bar_index == 1
    assert plan.every_staff
    assert plan.undo_units == 1


def test_inserting_leaves_the_other_staves_content_alone():
    """After an insert the other staff keeps its pitches, moved with its bar (ADR 9 §6)."""
    before = two_staves()
    got = apply_bar_plan(insert_bar(before, 1), before)
    assert len(got.bars) == 3
    assert steps(got, 0, 0) == [0, 1, 2, 3]
    assert steps(got, 1, 0) == [0, 2, 4, 6]  # the other staff, untouched
    assert steps(got, 0, 2) == [4, 5, 6, 0]  # the old bar 1, now bar 2
    assert steps(got, 1, 2) == [1, 3, 5, 0]
    assert [b.length for b in got.bars] == [Fraction(1)] * 3


def test_insert_at_the_end_appends_a_full_bar():
    """A ⊕ after the last bar adds one at the end, every bar keeping its length (§6)."""
    before = two_staves()
    got = apply_bar_plan(insert_bar(before, None), before)
    assert len(got.bars) == 3
    assert got.bars[2].length == Fraction(1)
    assert got.bars[2].start == Fraction(2)
    assert steps(got, 0, 1) == [4, 5, 6, 0]  # nothing moved
    assert steps(got, 1, 1) == [1, 3, 5, 0]


def test_delete_removes_the_bar_from_every_staff_and_closes_the_gap():
    """Delete takes the bar from both staves; the remaining bar keeps its content (§6)."""
    before = two_staves()
    plan = delete_bar(before, 0)
    assert plan.op is BarOp.DELETE
    assert plan.every_staff
    assert plan.undo_units == 1
    got = apply_bar_plan(plan, before)
    assert len(got.bars) == 1
    assert got.bars[0].length == Fraction(1)
    assert steps(got, 0, 0) == [4, 5, 6, 0]  # bar 1 closed up to bar 0
    assert steps(got, 1, 0) == [1, 3, 5, 0]


def test_duplicate_copies_the_bar_in_every_staff():
    """Ctrl+D gives both staves the bar twice, as one Undo (ADR 9 §6)."""
    before = two_staves()
    plan = duplicate_bar(before, 0)
    assert plan.op is BarOp.DUPLICATE
    assert plan.target_index == 1
    assert plan.undo_units == 1
    got = apply_bar_plan(plan, before)
    assert len(got.bars) == 3
    assert steps(got, 0, 0) == steps(got, 0, 1) == [0, 1, 2, 3]
    assert steps(got, 1, 0) == steps(got, 1, 1) == [0, 2, 4, 6]
    assert steps(got, 0, 2) == [4, 5, 6, 0]  # the rest moved over whole
    assert [b.length for b in got.bars] == [Fraction(1)] * 3
    # the copy's events are fresh events, not the same ids twice
    ids = [e.id for e in got.staves[0].voices[0].events]
    assert len(ids) == len(set(ids))


def test_move_swaps_content_and_keeps_the_bars_where_they_are():
    """Alt+Right swaps the bar with its neighbour; lengths never change (ADR 9 §6)."""
    before = two_staves()
    plan = move_bar(before, 0, 1)
    assert plan.op is BarOp.MOVE
    assert plan.shift == 1
    assert plan.target_index == 1
    assert plan.undo_units == 1
    got = apply_bar_plan(plan, before)
    assert [b.length for b in got.bars] == [Fraction(1)] * 2
    assert steps(got, 0, 0) == [4, 5, 6, 0]  # bar 1's content came here
    assert steps(got, 0, 1) == [0, 1, 2, 3]  # bar 0's content went there
    assert steps(got, 1, 0) == [1, 3, 5, 0]  # the other staff moved with it
    assert steps(got, 1, 1) == [0, 2, 4, 6]


def test_move_off_the_ends_is_refused():
    """Alt+Left on the first bar and Alt+Right on the last are refused (ADR 9 §6)."""
    two = two_staves()
    assert move_bar(two, 0, -1).reason_id == CANNOT_MOVE
    assert move_bar(two, 1, 1).reason_id == CANNOT_MOVE


def test_move_between_bars_of_different_lengths_is_refused():
    """Two bars not of the same length cannot swap content."""
    mixed = score(staff(melody("C4:1/4 D4:1/4 E4:1/4 F4:1/4 G4:1/2 A4:1/2")), time=(4, 4))
    from euterpes.core.bars import build_bars
    from euterpes.core.model import TimeChange, TimeSignature

    times = (*mixed.times, TimeChange(Fraction(1), TimeSignature(3, 4)))
    with_time_change = replace(mixed, times=times, bars=build_bars(times, Fraction(7, 4)))
    assert with_time_change.bars[0].length != with_time_change.bars[1].length
    assert move_bar(with_time_change, 0, 1).reason_id == LENGTH_MISMATCH


def test_clear_makes_rests_and_keeps_every_other_bar():
    """Clear bar makes rests in both staves; the next bar keeps its notes (ADR 9 §6)."""
    before = two_staves()
    plan = clear_bar(before, 0)
    assert plan.op is BarOp.CLEAR
    assert plan.undo_units == 1
    got = apply_bar_plan(plan, before)
    bar = got.bars[0]
    for staff_index in (0, 1):
        inside = [
            e for e in got.staves[staff_index].voices[0].events if bar.start <= e.onset < bar.end
        ]
        assert len(inside) == 1
        assert inside[0].kind is EventKind.REST
        assert inside[0].onset == Fraction(0)
        assert inside[0].length == Fraction(1)  # the bar's length never changes
    assert steps(got, 0, 1) == [4, 5, 6, 0]  # the other bar keeps its notes
    assert steps(got, 1, 1) == [1, 3, 5, 0]
    assert [b.length for b in got.bars] == [Fraction(1)] * 2


def test_bad_indexes_and_empty_scores_are_refused():
    """Every operation refuses an empty score and an index out of range (ADR 9 §6)."""
    empty = score(staff(melody("")))
    for operate in (insert_bar, duplicate_bar, delete_bar, clear_bar):
        assert operate(empty, 0).reason_id == NO_BARS
    assert insert_bar(empty, None).reason_id == NO_BARS
    two = two_staves()
    for index in (-1, 2, 9):
        assert duplicate_bar(two, index).reason_id == BAD_INDEX
        assert delete_bar(two, index).reason_id == BAD_INDEX
        assert clear_bar(two, index).reason_id == BAD_INDEX
        assert insert_bar(two, index).reason_id == BAD_INDEX


def test_apply_keeps_the_original_score_untouched():
    """Applying a plan gives a new score; the old one is unchanged (pure, ADR 11)."""
    before = two_staves()
    apply_bar_plan(delete_bar(before, 0), before)
    assert len(before.bars) == 2
    assert steps(before, 0, 0) == [0, 1, 2, 3]


def onsets(got: Score, staff_index: int) -> list[Fraction]:
    """The onsets of one staff's events, in order."""
    return [e.onset for e in got.staves[staff_index].voices[0].events]


# The Bars, this staff tool: a scoped operation moves that staff only (ADR 9 §6 amended).


def test_a_scoped_insert_moves_only_that_staff_and_silence_fills():
    """A this-staff insert shifts that staff's later events; the other keeps its onsets."""
    before = two_staves()
    other_onsets = onsets(before, 1)
    plan = insert_bar(before, 1, staff=0)
    assert plan.op is BarOp.INSERT
    assert not plan.every_staff
    assert plan.staff == 0
    assert plan.undo_units == 1
    got = apply_bar_plan(plan, before)
    assert len(got.bars) == 3
    assert steps(got, 0, 0) == [0, 1, 2, 3]  # before the insert, as it was
    assert steps(got, 0, 1) == []  # the new bar is empty for that staff
    assert steps(got, 0, 2) == [4, 5, 6, 0]  # its old bar 1 moved over it
    assert onsets(got, 1) == other_onsets  # the other staff: every onset unchanged
    assert steps(got, 1, 1) == [1, 3, 5, 0]  # its music stays at its own times


def test_a_scoped_delete_closes_the_gap_in_that_staff_only():
    """A this-staff delete closes that staff's gap; the other keeps its music where it was."""
    before = two_staves()
    other_onsets = onsets(before, 1)
    plan = delete_bar(before, 0, staff=0)
    assert not plan.every_staff
    got = apply_bar_plan(plan, before)
    assert steps(got, 0, 0) == [4, 5, 6, 0]  # that staff's later music closed the gap
    assert onsets(got, 1) == other_onsets  # the other staff keeps its onsets


def test_a_scoped_duplicate_copies_that_staff_only():
    """A this-staff Ctrl+D gives one staff the bar twice; the other keeps its onsets."""
    before = two_staves()
    got = apply_bar_plan(duplicate_bar(before, 0, staff=1), before)
    assert len(got.bars) == 3
    assert steps(got, 1, 0) == steps(got, 1, 1) == [0, 2, 4, 6]  # that staff, twice
    assert steps(got, 1, 2) == [1, 3, 5, 0]
    assert onsets(got, 0) == onsets(before, 0)  # the other staff: every onset unchanged
    assert steps(got, 0, 2) == []  # silence fills where it has no music


def test_a_scoped_move_swaps_that_staff_only():
    """A this-staff Alt+Right swaps that staff's bars; the other keeps its content."""
    before = two_staves()
    got = apply_bar_plan(move_bar(before, 0, 1, staff=0), before)
    assert steps(got, 0, 0) == [4, 5, 6, 0]
    assert steps(got, 0, 1) == [0, 1, 2, 3]
    assert steps(got, 1, 0) == [0, 2, 4, 6]  # the other staff: content where it was
    assert steps(got, 1, 1) == [1, 3, 5, 0]
    assert [e.onset for e in got.staves[1].voices[0].events] == onsets(before, 1)


def test_a_scoped_clear_makes_rests_in_that_staff_only():
    """Clear bar in one staff makes its rests; the other staff keeps its notes."""
    before = two_staves()
    got = apply_bar_plan(clear_bar(before, 0, staff=1), before)
    bar = got.bars[0]
    inside = [
        e for e in got.staves[1].voices[0].events if bar.start <= e.onset < bar.end
    ]
    assert len(inside) == 1
    assert inside[0].kind is EventKind.REST
    assert steps(got, 0, 0) == [0, 1, 2, 3]  # the other staff keeps its notes
    assert steps(got, 0, 1) == [4, 5, 6, 0]


def test_a_staff_out_of_range_is_refused():
    """Every operation refuses a staff the score has not (ADR 9 §6)."""
    two = two_staves()
    for index in (-1, 2):
        assert insert_bar(two, 0, staff=index).reason_id == BAD_STAFF
        assert duplicate_bar(two, 0, staff=index).reason_id == BAD_STAFF
        assert move_bar(two, 0, 1, staff=index).reason_id == BAD_STAFF
        assert delete_bar(two, 0, staff=index).reason_id == BAD_STAFF
        assert clear_bar(two, 0, staff=index).reason_id == BAD_STAFF
        assert reorder_bar(two, 0, 1, staff=index).reason_id == BAD_STAFF


def test_reorder_swaps_two_bars_wherever_the_drag_lands():
    """The armed drag reorders a bar to the drop position, near or far (ADR 9 §6)."""
    before = two_staves()
    plan = reorder_bar(before, 0, 1)
    assert plan.op is BarOp.MOVE
    assert plan.bar_index == 0
    assert plan.target_index == 1
    assert plan.every_staff
    assert plan.undo_units == 1
    got = apply_bar_plan(plan, before)
    assert steps(got, 0, 0) == [4, 5, 6, 0]
    assert steps(got, 0, 1) == [0, 1, 2, 3]
    assert [b.length for b in got.bars] == [Fraction(1)] * 2


def test_a_reorder_refuses_the_ends_the_bar_itself_and_unequal_lengths():
    """A drag off the score, onto the bar itself, or across lengths is refused (ADR 9 §6)."""
    two = two_staves()
    assert reorder_bar(two, 0, -1).reason_id == BAD_INDEX
    assert reorder_bar(two, 0, 2).reason_id == BAD_INDEX
    assert reorder_bar(two, 1, 1).reason_id == CANNOT_MOVE
    assert reorder_bar(two, 0, 0).reason_id == CANNOT_MOVE
    mixed = score(staff(melody("C4:1/4 D4:1/4 E4:1/4 F4:1/4 G4:1/2 A4:1/2")), time=(4, 4))
    from euterpes.core.bars import build_bars
    from euterpes.core.model import TimeChange, TimeSignature

    times = (*mixed.times, TimeChange(Fraction(1), TimeSignature(3, 4)))
    with_time_change = replace(mixed, times=times, bars=build_bars(times, Fraction(7, 4)))
    assert reorder_bar(with_time_change, 0, 1).reason_id == LENGTH_MISMATCH


def test_a_scoped_reorder_touches_one_staff_only():
    """A drag with the this-staff tool swaps that staff's bars; the other keeps its music."""
    before = two_staves()
    got = apply_bar_plan(reorder_bar(before, 0, 1, staff=1), before)
    assert steps(got, 1, 0) == [1, 3, 5, 0]
    assert steps(got, 1, 1) == [0, 2, 4, 6]
    assert steps(got, 0, 0) == [0, 1, 2, 3]  # the other staff keeps its content
    assert steps(got, 0, 1) == [4, 5, 6, 0]
