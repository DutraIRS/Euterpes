"""Scores made from another: one staff of it, or its staves with only rests."""

import pytest

from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse
from euterpes.core.model import EventKind, GroupKind, StaffGroup
from euterpes.core.parts import extract_part, rests_like

from ..builders import melody, score, staff


def test_extract_part_keeps_only_the_chosen_staff_renumbered_to_zero():
    top = staff(melody("C4:1/4 D4:1/4 E4:1/4 F4:1/4"), number=0, name="Flute")
    bottom = staff(melody("C3:1/4 D3:1/4 E3:1/4 F3:1/4"), number=1, name="Cello")
    whole = score(top, bottom, tempo=100)

    part = extract_part(whole, 1)

    assert len(part.staves) == 1
    assert part.staves[0].number == 0
    assert part.staves[0].name == "Cello"


def test_extract_part_keeps_the_timing_of_the_whole_piece():
    top = staff(melody("C4:1/4 D4:1/4 E4:1/4 F4:1/4"), number=0)
    bottom = staff(melody("C3:1/4 D3:1/4 E3:1/4 F3:1/4"), number=1)
    whole = score(top, bottom, tempo=100, time=(3, 4))

    part = extract_part(whole, 0)

    assert part.tempos == whole.tempos
    assert part.times == whole.times
    assert part.bars == whole.bars


def test_extract_part_drops_any_staff_grouping():
    top = staff(melody("C4:1/4"), number=0)
    bottom = staff(melody("C3:1/4"), number=1)
    whole = score(top, bottom, groups=(StaffGroup(GroupKind.BRACE, (0, 1)),))

    part = extract_part(whole, 0)

    assert part.groups == ()


ENSEMBLE = r"""\version "2.26.0"
\header { title = "Trio" }
\score { <<
  \new Staff \with {
    instrumentName = "Clarinet" shortInstrumentName = "Cl." midiInstrument = "clarinet"
  } {
    \time 5/4 \key d \major \transposition bes \clef treble \partial 4 a'4 |
    c''1 e''4 | \clef bass c1 e4
  }
  \new PianoStaff <<
    \new Staff \with { \RemoveEmptyStaves } {
      \key c \major e''4 | e''1 e''4 | \key g \major R1*5/4
    }
    \new Staff { \clef bass c4 | c1 c4 | c1 c4 }
  >>
>> \layout { \context { \Staff \RemoveAllEmptyStaves } } }
"""


def test_a_score_like_another_has_its_players_and_nothing_to_play():
    whole = parse(ENSEMBLE).score
    text = write_score(rests_like(whole, 4))
    new = parse(text).score

    def players(of):
        return [
            (
                s.instrument,
                s.short_instrument,
                s.program,
                s.sounding,
                s.clefs[0].clef,
                s.keys[0].key,
            )
            for s in of.staves
        ]

    assert players(new) == players(whole)
    assert new.groups == whole.groups
    assert [bar.length for bar in new.bars] == [whole.times[0].time.bar_length] * 4
    assert {event.kind for event in new.events()} == {EventKind.MEASURE_REST}
    assert all(len(s.clefs) == len(s.keys) == 1 for s in new.staves)
    assert not any(s.remove_empty or s.remove_first for s in new.staves), "all would be hidden"
    assert new.title == "" and "Trio" not in text


def test_extract_part_raises_for_a_staff_that_is_not_there():
    whole = score(staff(melody("C4:1/4"), number=0))
    with pytest.raises(ValueError):
        extract_part(whole, 5)
