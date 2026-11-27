"""Click-to-selection, Tab stepping and Delete's effect, straight from the ADR 9 §2 table."""

from fractions import Fraction

from euterpes.core.editing.selection import (
    DELETE_NOTE_TO_REST,
    DELETE_NOTHING,
    DELETE_ON_REST,
    DELETE_REMOVES_BAR,
    DELETE_REMOVES_MARK,
    DeleteKind,
    HitData,
    RestSpec,
    click_to_selection,
    delete_effect,
    tab_step,
)
from euterpes.core.selection import Selection, SelectionKind
from tests.builders import melody, score, staff

TWO_BARS = "C4:1/4 D4:1/4 E4:1/4 F4:1/4 G4:1/4 A4:1/4 B4:1/4 C5:1/4"


def test_click_on_a_note_head_selects_that_note():
    """A click on a note head selects that note (ADR 9 §2, row 1)."""
    one = score(staff(melody("C4:1/4 D4:1/4 E4:1/2")))
    chosen = click_to_selection(HitData(event_id=1), one)
    assert chosen.kind is SelectionKind.NOTE
    assert chosen.event_ids == (1,)


def test_click_on_empty_bar_space_selects_the_bar():
    """A click on the empty space inside a bar selects the whole bar, tinted (§2, row 2)."""
    two = score(staff(melody(TWO_BARS)))
    chosen = click_to_selection(HitData(bar_index=1), two)
    assert chosen.kind is SelectionKind.BAR
    assert chosen.bar_index == 1


def test_click_on_a_mark_selects_the_item():
    """A click on a mark, text or chord symbol selects that item (ADR 9 §2, row 3)."""
    two = score(staff(melody(TWO_BARS)))
    chosen = click_to_selection(HitData(mark_name="dolce"), two)
    assert chosen.kind is SelectionKind.MARK
    assert chosen.mark_name == "dolce"


def test_click_on_nothing_selects_nothing():
    """A click on nothing selects nothing (ADR 9 §2, row 4)."""
    two = score(staff(melody(TWO_BARS)))
    chosen = click_to_selection(HitData(), two)
    assert chosen.is_empty


def test_a_stale_hit_selects_nothing():
    """A hit naming an event or bar the score has not selects nothing."""
    two = score(staff(melody(TWO_BARS)))
    assert click_to_selection(HitData(event_id=99), two).is_empty
    assert click_to_selection(HitData(bar_index=9), two).is_empty


def test_delete_on_a_note_leaves_a_rest_of_the_same_length():
    """Delete on a note overwrites it with a rest of the same length (ADR 9 §2, §5)."""
    two = score(staff(melody("C4:1/4 D4:1/2 E4:1/4")))
    chosen = click_to_selection(HitData(event_id=1), two)
    plan = delete_effect(chosen, two)
    assert plan.kind is DeleteKind.NOTE_TO_REST
    assert plan.reason_id == DELETE_NOTE_TO_REST
    assert plan.event_ids == (1,)
    assert plan.rests == (RestSpec(Fraction(1, 4), Fraction(1, 2)),)
    assert plan.undo_units == 1


def test_delete_on_a_shift_extended_range_rests_every_note():
    """Shift extends to a range; Delete rests each note of it (ADR 9 §2, §5)."""
    two = score(staff(melody("C4:1/4 D4:1/4 E4:1/4 F4:1/4")))
    chosen = Selection(kind=SelectionKind.NOTE, event_ids=(1, 2))
    plan = delete_effect(chosen, two)
    assert plan.kind is DeleteKind.NOTE_TO_REST
    assert len(plan.rests) == 2
    assert [rest.length for rest in plan.rests] == [Fraction(1, 4), Fraction(1, 4)]


def test_delete_on_a_bar_removes_it_in_every_staff():
    """Delete on a bar removes it in every staff and closes the gap (ADR 9 §2, §6)."""
    two = score(staff(melody(TWO_BARS)), staff(melody("C3:1/4 E3:1/4 G3:1/2 s:1/4 C3:1/4")))
    chosen = click_to_selection(HitData(bar_index=0), two)
    plan = delete_effect(chosen, two)
    assert plan.kind is DeleteKind.REMOVE_BAR
    assert plan.reason_id == DELETE_REMOVES_BAR
    assert plan.bar_index == 0
    assert plan.every_staff
    assert plan.undo_units == 1


def test_delete_on_a_mark_removes_it():
    """Delete on a mark, text or chord symbol removes it (ADR 9 §2, row 3)."""
    chosen = click_to_selection(HitData(mark_name="Am7"), score(staff(melody(TWO_BARS))))
    plan = delete_effect(chosen, score(staff(melody(TWO_BARS))))
    assert plan.kind is DeleteKind.REMOVE_MARK
    assert plan.reason_id == DELETE_REMOVES_MARK
    assert plan.mark_name == "Am7"
    assert plan.undo_units == 1


def test_delete_on_nothing_does_nothing():
    """With nothing selected Delete does nothing (ADR 9 §2, row 4)."""
    plan = delete_effect(Selection(), score(staff(melody(TWO_BARS))))
    assert plan.kind is DeleteKind.NONE
    assert plan.reason_id == DELETE_NOTHING
    assert plan.undo_units == 0


def test_delete_on_a_rest_does_nothing():
    """Delete on a rest does nothing (ADR 9 §5)."""
    two = score(staff(melody("C4:1/4 r:1/2 E4:1/4")))
    chosen = Selection(kind=SelectionKind.NOTE, event_ids=(1,))
    plan = delete_effect(chosen, two)
    assert plan.kind is DeleteKind.NONE
    assert plan.reason_id == DELETE_ON_REST
    assert not plan.rests


def test_tab_moves_to_the_next_note_and_back():
    """Tab moves to the next note, Shift+Tab to the previous (ADR 9 §2)."""
    two = score(staff(melody("C4:1/4 D4:1/4 E4:1/4")))
    first = Selection(kind=SelectionKind.NOTE, event_ids=(0,))
    assert tab_step(first, two).event_ids == (1,)
    second = Selection(kind=SelectionKind.NOTE, event_ids=(1,))
    assert tab_step(second, two, back=True).event_ids == (0,)


def test_tab_from_nothing_takes_an_end_and_clamps():
    """From nothing Tab takes the first note, Shift+Tab the last; ends clamp (ADR 9 §2)."""
    two = score(staff(melody("C4:1/4 D4:1/4 E4:1/4")))
    assert tab_step(Selection(), two).event_ids == (0,)
    assert tab_step(Selection(), two, back=True).event_ids == (2,)
    last = Selection(kind=SelectionKind.NOTE, event_ids=(2,))
    assert tab_step(last, two).event_ids == (2,)
    first = Selection(kind=SelectionKind.NOTE, event_ids=(0,))
    assert tab_step(first, two, back=True).event_ids == (0,)


def test_tab_skips_grace_notes_and_rests():
    """Grace notes take no step of their own; Tab steps between notes (ADR 9 §2)."""
    from dataclasses import replace

    plain = score(staff(melody("C4:1/4 D4:1/4 E4:1/4")))
    graced = replace(
        plain,
        staves=(
            replace(
                plain.staves[0],
                voices=(
                    replace(
                        plain.staves[0].voices[0],
                        events=(
                            replace(plain.staves[0].voices[0].events[0], grace=True),
                            *plain.staves[0].voices[0].events[1:],
                        ),
                    ),
                ),
            ),
        ),
    )
    first = click_to_selection(HitData(event_id=1), graced)
    assert first.event_ids == (1,)
    assert tab_step(first, graced, back=True).event_ids == (1,)
