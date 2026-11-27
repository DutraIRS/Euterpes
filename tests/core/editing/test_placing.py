"""Placement legality, overwrite rules and paste fit, from ADR 9 §4-5."""

from dataclasses import replace
from fractions import Fraction

from euterpes.core.editing.placing import (
    INSERT_BARS_FIRST,
    OUTSIDE_SCORE,
    PAST_BAR_END,
    PASTE_EMPTY,
    UNKNOWN_STAFF,
    UNKNOWN_VOICE,
    ZERO_LENGTH,
    Paste,
    PlacementTarget,
    StampKind,
    may_place,
    overwrite_plan,
    paste_fit,
)
from euterpes.core.model import EventKind
from tests.builders import melody, score, staff

BAR = "C4:1/4 D4:1/4 E4:1/4 F4:1/4"
TWO_BARS = f"{BAR} G4:1/4 A4:1/4 B4:1/4 C5:1/4"


def one_bar():
    """A 4/4 score of one staff, one bar of four crotchets."""
    return score(staff(melody(BAR)), time=(4, 4))


def plan_at(start, length, events=None):
    """The overwrite plan for placing an item at ``start`` over the bar."""
    return overwrite_plan(
        events if events is not None else list(one_bar().staves[0].voices[0].events),
        Fraction(start),
        Fraction(length),
    )


def test_a_stamp_may_take_a_slot_inside_a_bar():
    """A stamp may land on any slot of a bar, over notes included (ADR 9 §4-5)."""
    target = PlacementTarget(Fraction(1, 4), 0)
    assert may_place(StampKind.NOTE, target, one_bar()).ok
    assert may_place(StampKind.CHORD_SYMBOL, target, one_bar()).ok


def test_a_stamp_may_not_land_outside_the_piece():
    """A place outside any bar is refused with a 'not here' reason (ADR 9 §4)."""
    past = PlacementTarget(Fraction(5), 0)
    assert may_place(StampKind.NOTE, past, one_bar()).reason_id == OUTSIDE_SCORE
    assert not may_place(StampKind.NOTE, past, one_bar()).ok


def test_a_stamp_may_not_name_an_unknown_staff_or_voice():
    """A staff or voice the score has not is refused (ADR 9 §4)."""
    two = score(staff(melody(BAR)), staff(melody("C3:1/2 E3:1/2")))
    assert may_place(StampKind.NOTE, PlacementTarget(Fraction(0), 5), two).reason_id == (
        UNKNOWN_STAFF
    )
    ghost = PlacementTarget(Fraction(0), 0, voice_number=2)
    assert may_place(StampKind.NOTE, ghost, two).reason_id == UNKNOWN_VOICE


def test_a_placed_note_covers_its_time():
    """What the placed note covers is replaced (ADR 9 §5)."""
    plan = plan_at(Fraction(1, 4), Fraction(1, 2))
    assert plan.removes == (1, 2)  # D and E are covered exactly
    assert plan.window_length == Fraction(1, 2)


def test_the_uncovered_part_of_a_note_becomes_a_rest():
    """The part of a covered note the placed item does not cover becomes a rest (§5)."""
    events = list(one_bar().staves[0].voices[0].events)
    plan = plan_at(Fraction(3, 4), Fraction(1, 8), events)
    assert plan.removes == (3,)  # F runs 3/4 to 1; the placed quaver covers its head
    assert [(rest.onset, rest.length) for rest in plan.rests] == [(Fraction(7, 8), Fraction(1, 8))]


def test_a_note_longer_than_the_space_left_is_refused():
    """A note longer than the space left in its bar is refused, with the reason (§5)."""
    plan = plan_at(Fraction(1, 4), Fraction(1))
    assert plan.reason_id == PAST_BAR_END
    assert plan_at(Fraction(0), Fraction(2)).reason_id == PAST_BAR_END


def test_a_zero_length_stamp_is_refused():
    """A stamp cannot take an item that lasts no time."""
    assert plan_at(Fraction(0), Fraction(0)).reason_id == ZERO_LENGTH


def test_the_bars_length_never_changes():
    """Window plus rests exactly covers what was removed: the bar keeps its length (§5)."""
    events = list(one_bar().staves[0].voices[0].events)
    plan = plan_at(Fraction(3, 8), Fraction(1, 4), events)
    covered = sum(e.length for e in events if e.id in plan.removes)
    assert plan.replaced_length() == covered


def test_marks_fixed_to_a_deleted_note_go_with_it():
    """Marks, texts and lyrics on a covered note are named in the plan (ADR 9 §5)."""
    plain = one_bar()
    voiced = replace(
        plain.staves[0].voices[0],
        events=(
            replace(plain.staves[0].voices[0].events[0], articulations=("staccato",)),
            replace(plain.staves[0].voices[0].events[1], lyrics=()),
            plain.staves[0].voices[0].events[2],
            replace(plain.staves[0].voices[0].events[3], dynamic="p"),
        ),
    )
    marked = replace(plain, staves=(replace(plain.staves[0], voices=(voiced,)),))
    plan = plan_at(Fraction(1, 4), Fraction(1, 2), list(marked.staves[0].voices[0].events))
    assert plan.removes == (1, 2)
    assert plan.marks_removed == ()  # D and E carry nothing
    plan = plan_at(Fraction(3, 4), Fraction(1, 4), list(marked.staves[0].voices[0].events))
    assert plan.removes == (3,)
    assert plan.marks_removed == (3,)  # the p goes with F
    plan = plan_at(Fraction(0), Fraction(1, 4), list(marked.staves[0].voices[0].events))
    assert plan.marks_removed == (0,)  # the staccato goes with C


def test_paste_that_fits_is_accepted():
    """A paste that overwrites inside the piece fits (ADR 9 §5)."""
    two = score(staff(melody(TWO_BARS)), time=(4, 4))
    assert paste_fit(Paste(Fraction(1, 2)), Fraction(1, 4), two).ok
    assert paste_fit(Paste(Fraction(7, 4)), Fraction(1, 4), two).ok  # exactly the room left


def test_paste_that_does_not_fit_names_the_bars_to_insert():
    """A refused paste carries the *Insert N bars first* count (ADR 9 §5)."""
    two = score(staff(melody(TWO_BARS)), time=(4, 4))
    verdict = paste_fit(Paste(Fraction(1, 2)), Fraction(7, 4), two)
    assert not verdict.ok
    assert verdict.reason_id == INSERT_BARS_FIRST
    assert verdict.insert_bars == 1  # a quarter over the end: one 4/4 bar makes room
    assert paste_fit(Paste(Fraction(4)), Fraction(7, 4), two).insert_bars == 4


def test_an_empty_paste_is_refused():
    """Nothing in the clipboard is refused, with its own reason."""
    two = score(staff(melody(TWO_BARS)), time=(4, 4))
    verdict = paste_fit(Paste(Fraction(0)), Fraction(0), two)
    assert not verdict.ok
    assert verdict.reason_id == PASTE_EMPTY


def test_paste_outside_the_piece_is_refused():
    """A selection start outside any bar cannot take a paste."""
    two = score(staff(melody(TWO_BARS)), time=(4, 4))
    assert not paste_fit(Paste(Fraction(1)), Fraction(9), two).ok


def test_measure_rests_and_skips_are_overwritten_like_notes():
    """A skip covered by a placed note is replaced and rest-filled like any event (§5)."""
    filled = score(staff(melody("C4:1/2 s:1/4 F4:1/4")), time=(4, 4))
    events = [e for e in filled.staves[0].voices[0].events if e.kind is EventKind.SKIP]
    plan = plan_at(Fraction(1, 2), Fraction(1, 4), events)
    assert plan.removes == (events[0].id,)
    assert plan.rests == ()
