"""Tests for core selection model (ADR 9 §1-3, §8)."""

from euterpes.core.selection import ScoreState, Selection, SelectionKind


def test_an_empty_selection_is_empty():
    assert Selection().is_empty
    assert Selection(kind=SelectionKind.NOTE).is_empty
    assert not Selection(kind=SelectionKind.NOTE, event_ids=(1,)).is_empty


def test_score_state_values():
    assert ScoreState.READ.value == "read"
    assert ScoreState.EDIT.value == "edit"
