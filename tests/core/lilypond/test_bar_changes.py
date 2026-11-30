"""Empty bars written in, staff by staff, with every other note where it was (ADR 9 §6)."""

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.bar_edits import clear_bars, delete_staff_bars, insert_bar
from euterpes.core.lilypond.note_edits import EditError

PIANO = (
    r"\new PianoStaff << \new Staff \relative c' { c4 d e f | g1 | a1 } "
    r"\new Staff { \clef bass c1 | d1 | e1 } >>"
)


def _staves(text):
    return [
        ["+".join(n.pitch.name() for n in e.notes) or "r" for v in staff.voices for e in v.events]
        for staff in parse(text).score.staves
    ]


@pytest.mark.parametrize(
    ("index", "upper", "lower"),
    [
        (0, ["r", "C4", "D4", "E4", "F4", "G4", "A4"], ["r", "C3", "D3", "E3"]),
        (2, ["C4", "D4", "E4", "F4", "G4", "r", "A4"], ["C3", "D3", "r", "E3"]),
        (3, ["C4", "D4", "E4", "F4", "G4", "A4", "r"], ["C3", "D3", "E3", "r"]),
    ],
)
def test_an_empty_bar_goes_into_every_staff(index, upper, lower):
    done = insert_bar(parse(PIANO), index).apply(PIANO)
    assert _staves(done) == [upper, lower]


def test_an_empty_bar_on_one_staff_leaves_silence_at_the_end_of_the_other():
    done = insert_bar(parse(PIANO), 1, 0).apply(PIANO)
    assert _staves(done) == [
        ["C4", "D4", "E4", "F4", "r", "G4", "A4"],
        ["C3", "D3", "E3", "r"],
    ]


def test_a_bar_taken_from_one_staff_is_made_up_with_silence():
    done = delete_staff_bars(parse(PIANO), 1, 1, 0).apply(PIANO)
    assert _staves(done) == [["C4", "D4", "E4", "F4", "A4", "r"], ["C3", "D3", "E3"]]


def test_a_cleared_bar_holds_a_rest_and_the_pickup_takes_no_bar_before_it():
    done = clear_bars(parse(PIANO), 1, 1).apply(PIANO)
    assert _staves(done) == [["C4", "D4", "E4", "F4", "r", "A4"], ["C3", "r", "E3"]]
    pickup = r"{ \partial 4 c'4 | d'1 }"
    with pytest.raises(EditError):
        insert_bar(parse(pickup), 0)
    after = insert_bar(parse(r"{ \repeat volta 2 { c'1 | d'1 } e'1 }"), 2)
    assert "} | R1 |" in after.apply(r"{ \repeat volta 2 { c'1 | d'1 } e'1 }"), (
        "outside the repeat that ends there"
    )
