"""Tests for core selection model and description (ADR 9 §1-3, §8)."""

from euterpes.core.selection import (
    ScoreState,
    Selection,
    SelectionKind,
    describe_selection,
)
from tests.builders import melody, score, staff


def test_empty_selection_description():
    empty = Selection()
    s = score(staff(melody("C4:1/4 D4:1/4")))
    desc, action = describe_selection(empty, s)
    assert desc == ""
    assert action == ""


def test_note_selection_description():
    single = Selection(kind=SelectionKind.NOTE, event_ids=(1,))
    s = score(staff(melody("C4:1/4 D4:1/4")))
    desc, action = describe_selection(single, s)
    assert desc == "1 note selected"
    assert action == "Delete replaces with a rest"

    many = Selection(kind=SelectionKind.NOTE, event_ids=(1, 2, 3))
    desc, action = describe_selection(many, s)
    assert desc == "3 notes selected"
    assert action == "Delete replaces with rests"


def test_bar_selection_description():
    s = score(staff(melody("C4:1/4 D4:1/4 E4:1/4 F4:1/4 G4:1/4 A4:1/4 B4:1/4 C5:1/4")))
    bar_sel = Selection(kind=SelectionKind.BAR, bar_index=1)
    desc, action = describe_selection(bar_sel, s)
    assert "Bar 2 of 2 selected" in desc
    assert action == "Delete removes the bar"


def test_score_state_values():
    assert ScoreState.READ.value == "read"
    assert ScoreState.EDIT.value == "edit"
