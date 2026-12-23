"""Triplets shown by beams of three alone, with no figure."""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction
from types import SimpleNamespace
from typing import Any

from euterpes.omr_threes import with_triplets_beamed


class _Symbol:
    """As much of homr's symbol as the rule asks for."""

    position = "upper"

    def __init__(self, rhythm: str) -> None:
        self.rhythm = rhythm

    def get_duration(self) -> Any:
        return SimpleNamespace(fraction=Fraction(1, int(self.rhythm.split("_")[1])))

    def remove_tuplet(self) -> _Symbol:
        return self


Bar = list[tuple[str, int]]
"""A bar as beams: the value of the notes under each, and how many it joins; 0 is unknown."""


def _read(
    *bars: Bar,
    metre: str = "timeSignature/4",
    last: Sequence[tuple[int, int] | None] = (),
) -> list[list[str]]:
    """The values left of the bars; ``last`` says how the last one's beams were seen instead."""
    voice, beams, ends = [_Symbol(metre)], {}, []
    for bar in bars:
        for value, joined in bar:
            notes = [_Symbol(value) for _ in range(joined or 3)]
            voice += notes
            if joined:
                beams.update((id(note), (at, joined)) for at, note in enumerate(notes))
        voice.append(_Symbol("barline"))
        ends.append(len(voice))
    for note, seen in zip(voice[-1 - len(last) : -1], last, strict=True):
        beams.pop(id(note), None)
        beams |= {id(note): seen} if seen else {}
    left = with_triplets_beamed(voice, [[symbol] for symbol in voice], beams)
    starts = [1, *ends]
    return [
        [symbol.rhythm for symbol in left[start : end - 1]]
        for start, end in zip(starts, ends, strict=False)
    ]


THREES: Bar = [("note_8", 3)] * 4
"""Twelve quavers, beamed in threes: a bar of common time."""
UNSEEN: Bar = [("note_8", 0)] * 4
WORN: Bar = [("note_8", 3), ("note_8", 2), ("note_8", 1), ("note_8", 3), ("note_8", 3)]
FOURS: Bar = [("note_8", 4)] * 2


def test_quavers_beamed_in_threes_that_overfill_common_time_are_triplets():
    assert _read(THREES, THREES, THREES) == [["note_12"] * 12] * 3


def test_chords_beamed_in_threes_are_triplets_as_single_notes_are():
    chords: list[list[_Symbol]] = [[_Symbol("timeSignature/4")]]
    beams = {}
    for _bar in range(3):
        bar = [[_Symbol("note_8"), _Symbol("note_8")] for _ in range(12)]
        beams.update((id(chord[0]), (at % 3, 3)) for at, chord in enumerate(bar))
        chords += [*bar, [_Symbol("barline")]]
    left = with_triplets_beamed([note for chord in chords for note in chord], chords, beams)
    assert [each.rhythm for each in left[1:]] == ([*["note_12"] * 24, "barline"]) * 3


def test_a_lone_bar_of_threes_is_of_triplets_where_that_makes_it_as_long_as_the_bars_around():
    plain: Bar = [("note_4", 1)] * 4
    longer: Bar = [("note_4", 1)] * 5
    assert _read(plain, plain, THREES, plain)[2] == ["note_12"] * 12
    assert _read(plain, THREES, plain)[1] == ["note_8"] * 12  # too few to tell
    assert _read(longer, longer, THREES, longer)[2] == ["note_8"] * 12


def test_a_bar_too_long_is_not_of_triplets_with_no_other_that_plainly_is():
    plain: Bar = [("note_4", 1)] * 4
    long: Bar = [*[("note_4", 1)] * 3, ("note_16", 6)]
    as_read = [*["note_4"] * 3, *["note_16"] * 6]
    assert _read(plain, plain, long, plain, metre="timeSignature/8")[2] == as_read
    assert _read(plain, plain, [*long[:3], *[("note_16", 0)] * 2], plain, THREES)[2] == as_read


def test_a_bar_whose_beams_are_worn_or_not_found_goes_with_the_bars_around_it():
    assert _read(THREES, THREES, THREES, WORN, UNSEEN) == [["note_12"] * 12] * 5


def test_quavers_beamed_in_threes_stay_where_the_metre_counts_quavers():
    assert _read(*[THREES] * 4, metre="timeSignature/8") == [["note_8"] * 12] * 4


def test_quavers_beamed_in_fours_stay():
    assert _read(THREES, THREES, THREES, FOURS)[3] == ["note_8"] * 8


def test_a_beam_that_goes_from_one_three_into_the_next_says_they_are_none():
    pairs: Bar = [("note_8", 2)] * 6
    assert _read(THREES, THREES, THREES, pairs)[3] == ["note_8"] * 12


def test_one_note_taken_for_the_one_beside_it_does_not_part_a_bar_from_its_neighbours():
    """The ninth note's head was given to the tenth, whose beam then seems to run across."""
    seen = [(0, 3), (1, 3), (2, 3), (0, 3), (1, 3), (2, 3), (0, 3), (1, 3), None]
    seen += [(2, 3), (0, 2), (1, 2)]
    assert _read(*[THREES] * 4, last=seen) == [["note_12"] * 12] * 4


def test_two_threes_in_a_bar_of_three_crotchets_are_left_as_they_are():
    """They may be a hemiola: nothing says the bar is not three crotchets."""
    hemiola: Bar = [("note_8", 3)] * 2
    assert _read(*[hemiola] * 4) == [["note_8"] * 6] * 4


def test_threes_as_long_as_the_bars_without_them_are_plain():
    crotchets: Bar = [("note_4", 1)] * 6
    assert _read(crotchets, crotchets, THREES, THREES, THREES)[2:] == [["note_8"] * 12] * 3
