"""Chords sorted into voices that fill their bar."""

from dataclasses import replace
from fractions import Fraction

from euterpes.core.importers.partwise import Unprinted
from euterpes.core.reading.notes import Chord, Head
from euterpes.core.reading.page import Box, Glyph, Word
from euterpes.core.reading.rhythm import (
    UNNUMBERED,
    borrowed,
    by_stems,
    dealt,
    interlocked,
    numbered,
    short_bar,
    unnumbered,
    voice_stems,
    voices,
)

MIDDLE = 40.0


def _chord(x, value, stem=1, dots=0, rest=False, y=45.0, group=-1):
    box = Box(x, y - 0.9, x + 2.3, y + 0.9)
    glyph = Glyph("rests.2" if rest else "noteheads.s2", box, x, y, 20.0, "Emmentaler-20")
    if rest:
        return Chord(x, 0, (), glyph, value, dots, 0)
    return Chord(x, 0, (Head(glyph, 0),), None, value, dots, stem, group=group)


def test_chords_that_fill_the_bar_are_one_voice():
    chords = [_chord(30, 2), _chord(10, 2), _chord(20, 2), _chord(40, 2)]
    found = voices(chords, Fraction(1), MIDDLE)
    assert found is not None and len(found) == 1
    assert [chord.x for chord in found[0]] == [10, 20, 30, 40]


def test_no_chords_no_voices():
    assert voices([], Fraction(1), MIDDLE) == []


def test_a_whole_rest_alone_fills_any_bar():
    rest = _chord(10, 0, rest=True)
    assert voices([rest], Fraction(3, 4), MIDDLE) == [[rest]]


def test_stems_up_and_down_are_two_voices():
    up = [_chord(10, 1, 1), _chord(30, 1, 1)]
    down = [_chord(x, 2, -1) for x in (10, 20, 30, 40)]
    found = voices([*down, *up], Fraction(1), MIDDLE)
    assert found is not None and len(found) == 2
    assert found[0] == up and found[1] == down


def test_a_rest_goes_to_the_voice_that_has_room_for_it():
    up = [_chord(10, 2, 1), _chord(30, 1, 1)]
    down = [_chord(x, 2, -1) for x in (5, 15, 25, 35)]
    rest = _chord(20, 2, rest=True, y=35.0)
    found = voices([*up, *down, rest], Fraction(1), MIDDLE)
    assert found is not None and rest in found[0]
    assert all(sum(chord.length for chord in group) == 1 for group in found)


def test_a_rest_below_the_middle_goes_to_the_lower_voice():
    up = [_chord(10, 1, 1), _chord(50, 1, 1)]
    down = [_chord(x, 2, -1) for x in (10, 20, 40)]
    rest = _chord(30, 2, rest=True, y=48.0)
    found = voices([*up, *down, rest], Fraction(1), MIDDLE)
    assert found is not None and rest in found[1]


def test_chords_that_cannot_fill_the_bar_are_unsolved():
    chords = [_chord(10, 2), _chord(20, 2), _chord(30, 2)]
    assert voices(chords, Fraction(1), MIDDLE) is None


def test_a_bar_shorter_on_every_staff_is_a_short_bar():
    quarter = [_chord(10, 2)]
    assert short_bar([quarter, quarter], Fraction(1)) == Fraction(1, 4)
    assert short_bar([quarter, [_chord(10, 1)]], Fraction(1)) is None
    assert short_bar([quarter, []], Fraction(1)) == Fraction(1, 4)


def _three(at):
    return Word("3", Box(at - 1, 30, at + 1, 33), 8.7, "CenturySchL-Ital", False, True)


def _total(chords):
    return sum((chord.length for chord in chords), Fraction(0))


def test_a_number_makes_its_three_notes_a_triplet():
    chords = [_chord(10, 2), _chord(30, 3), _chord(35, 3), _chord(40, 3)]
    made = numbered(chords, [_three(36)], 1.75)
    assert [chord.ratio for chord in made] == [None, (3, 2), (3, 2), (3, 2)]
    assert [chord.opens for chord in made] == [False, True, False, False]
    assert [chord.closes for chord in made] == [False, False, False, True]
    assert _total(made) == Fraction(1, 2)


def test_a_number_over_a_quarter_and_an_eighth_is_a_triplet_too():
    made = numbered([_chord(30, 2), _chord(38, 3)], [_three(35.15)], 1.75)
    assert [chord.ratio for chord in made] == [(3, 2), (3, 2)]
    assert _total(made) == Fraction(1, 4)


def test_a_number_with_no_fitting_run_changes_nothing():
    made = numbered([_chord(10, 2), _chord(20, 2)], [_three(11)], 1.75)
    assert all(chord.ratio is None for chord in made)


def test_beamed_threes_without_a_number_are_triplets_when_only_that_fills_the_bar():
    chords = [_chord(10 + 5 * n, 3, group=n // 3) for n in range(6)]
    found = unnumbered(chords, Fraction(1, 2), MIDDLE)
    assert found is not None and all(chord.ratio == (3, 2) for chord in found)
    assert len(voices(found, Fraction(1, 2), MIDDLE) or []) == 1


def test_another_staffs_number_makes_the_beamed_three_under_it_a_triplet():
    """A figure through several staves is numbered once: a beamed three under it is a triplet."""
    chords = [_chord(10 + 5 * n, 3, group=n // 3) for n in range(6)]
    made = borrowed(chords, [_three(15)])
    assert [chord.ratio for chord in made] == [(3, 2)] * 3 + [None] * 3
    assert borrowed(chords, [_three(80)]) == chords


def test_a_number_of_another_size_does_not_make_a_beamed_three_a_tuplet():
    chords = [_chord(10 + 5 * n, 3, group=n // 3) for n in range(6)]
    assert borrowed(chords, [Word("5", Box(14, 30, 16, 33), 8.7, "f", False, True)]) == chords


def test_beamed_threes_that_already_fill_the_bar_stay_plain():
    chords = [_chord(10 + 5 * n, 3, group=n // 3) for n in range(6)]
    assert unnumbered(chords, Fraction(3, 4), MIDDLE) is None


def test_a_rest_and_two_beamed_notes_of_one_value_are_a_triplet_when_only_that_fills_the_bar():
    """A tuplet may open with a rest, which no beam joins to the notes after it."""
    chords = [
        _chord(10, 3, rest=True),
        _chord(15, 3, group=0),
        _chord(20, 3, group=0),
        _chord(30, 2),
    ]
    found = unnumbered(chords, Fraction(1, 2), MIDDLE)
    assert found is not None
    assert [chord.ratio for chord in found] == [(3, 2)] * 3 + [None]
    assert unnumbered(chords, Fraction(5, 8), MIDDLE) is None


def test_five_under_a_beam_are_a_quintuplet():
    chords = [_chord(10 + 5 * n, 3, group=n // 5) for n in range(10)]
    found = unnumbered(chords, Fraction(1), MIDDLE)
    assert found is not None and all(chord.ratio == (5, 4) for chord in found)


def test_fives_and_sevens_go_unmarked_only_where_the_piece_numbers_such_a_tuplet():
    """A run of thirty-seconds may fill a bar as sevens; only a printed 7 says it is one."""
    chords = [_chord(10 + 5 * n, 3, group=n // 7) for n in range(14)]
    assert unnumbered(chords, Fraction(1), MIDDLE, UNNUMBERED) is None
    assert unnumbered(chords, Fraction(1), MIDDLE, UNNUMBERED | {7}) is not None


def test_a_voice_that_stops_short_is_kept_only_when_asked_and_another_fills_the_bar():
    up = [_chord(10, 1, 1), _chord(30, 1, 1)]
    down = [_chord(10, 3, -1)]
    assert voices([*up, *down], Fraction(1), MIDDLE) is None
    found = voices([*up, *down], Fraction(1), MIDDLE, loose=True)
    assert found is not None and sorted(len(group) for group in found) == [1, 2]


def test_no_voice_filling_the_bar_leaves_it_unsolved_even_when_loose():
    short = [_chord(10, 2, 1), _chord(20, 2, 1)]
    assert voices(short, Fraction(1), MIDDLE, loose=True) is None


def test_voices_that_all_stop_short_make_one_line_when_together_they_fill_the_bar():
    up = [_chord(10, 2, 1), _chord(30, 2, 1)]
    down = [_chord(10, 2, -1), _chord(50, 2, -1)]
    assert voices([*up, *down], Fraction(3, 4), MIDDLE, loose=True) is None
    found = voices([*up, *down], Fraction(3, 4), MIDDLE, loose=True, space=2.0)
    assert found is not None and len(found) == 2


def test_three_voices_on_one_staff_are_dealt_by_the_times_the_columns_give():
    top = [_chord(10, 2, 1, y=30.0), _chord(30, 2, 1, y=30.0)]
    middle = [_chord(10, 3, 1, y=40.0), _chord(20, 3, 1, y=40.0), _chord(30, 2, 1, y=40.0)]
    bottom = [_chord(10, 1, -1, y=50.0)]
    gaps: dict[int, list[Fraction]] = {}
    found = dealt([*top, *middle, *bottom], Fraction(1, 2), 2.0, gaps)
    assert found is not None
    assert [len(group) for group in found] == [2, 3, 1]


def test_a_voice_dealt_short_gets_its_closing_rest_as_a_gap():
    one = [_chord(10, 2, 1), _chord(30, 2, 1)]
    two = [_chord(10, 2, -1)]
    gaps: dict[int, list[Fraction]] = {}
    found = dealt([*one, *two], Fraction(1, 2), 2.0, gaps)
    assert found is not None
    assert gaps == {1: [Fraction(0), Fraction(1, 4)]}


def test_a_pickup_of_two_voices_is_as_long_as_each_voice():
    upper = [_chord(10, 3, 1), _chord(20, 3, 1)]
    lower = [_chord(10, 2, -1)]
    assert short_bar([[*upper, *lower]], Fraction(1), 2.0) == Fraction(1, 4)


def test_three_beamed_sixteenths_before_an_eighth_in_one_beam_are_a_triplet_of_no_figure():
    """A bar adds up: sixteenths in threes and an eighth under one beam fill it as triplets."""
    chords = []
    for beam in range(4):
        chords += [_chord(10 + 20 * beam + 4 * n, 4, group=beam) for n in range(3)]
        chords.append(_chord(10 + 20 * beam + 12, 3, group=beam))
    found = unnumbered(chords, Fraction(1), MIDDLE)
    assert found is not None
    triplets = [chord for chord in found if chord.ratio is not None]
    assert len(triplets) == 12 and all(chord.ratio == (3, 2) for chord in triplets)
    assert all(isinstance(chord.ratio, Unprinted) for chord in triplets)


def test_a_figure_printed_in_the_bar_is_shown_by_the_first_group_of_its_size():
    chords = [_chord(10 + 5 * n, 3, group=n // 3) for n in range(6)]
    chords[0] = replace(chords[0], figure=3)
    found = unnumbered(chords, Fraction(1, 2), MIDDLE)
    assert found is not None
    assert not isinstance(found[0].ratio, Unprinted)
    assert isinstance(found[3].ratio, Unprinted)


def test_equal_notes_that_overfill_the_bar_by_a_ratio_are_all_in_that_tuplet():
    """Ten eighths in a bar of 4/4 are ten fifths of a half note, whatever the beams."""
    sizes = frozenset({3, 5, 6})
    chords = [_chord(10 + 4 * n, 3, group=(0 if n < 3 else 1 if n < 8 else 2)) for n in range(10)]
    found = unnumbered(chords, Fraction(1), MIDDLE, sizes)
    assert found is not None
    assert all(chord.ratio == (5, 4) for chord in found)
    assert sum((chord.length for chord in found), Fraction(0)) == 1


def test_a_two_note_tremolo_sounds_for_half_of_what_each_note_shows():
    chord = _chord(10, 1)
    assert chord.length == Fraction(1, 2)
    assert replace(chord, pair=1).length == Fraction(1, 4)


def test_a_note_inside_a_beam_that_passes_it_by_is_another_voices():
    """The two voices take turns and sound like one line, but a beam skips no note of its own."""
    outer = [_chord(10, 3, 1, group=0), _chord(30, 3, 1, group=0)]
    inner = [_chord(20, 3, -1, group=1), _chord(25, 3, -1, group=1)]
    line = sorted([*outer, *inner], key=lambda chord: chord.x)
    assert interlocked(line) == [outer, inner]
    assert interlocked([*outer, _chord(40, 2)]) is None


def test_the_notes_of_one_beam_are_one_voice_whichever_way_their_stems_go():
    beam = [_chord(10, 3, 1, group=0), _chord(20, 3, -1, group=0), _chord(30, 3, -1, group=0)]
    above = [_chord(10, 2, -1), _chord(30, 2, -1)]
    assert voice_stems([*beam, *above]) == [1, 1, 1, -1, -1]
    assert voice_stems(beam) == [-1, -1, -1]


def test_two_stems_in_one_place_are_two_voices_though_their_sum_fills_the_bar():
    pairs = [_chord(10, 3, 1), _chord(10, 3, -1), _chord(20, 3, 1), _chord(20, 3, -1)]
    assert voices(pairs, Fraction(1, 2), MIDDLE) is None
    found = voices(pairs, Fraction(1, 4), MIDDLE)
    assert found is not None
    assert [[chord.stem for chord in voice] for voice in found] == [[1, 1], [-1, -1]]


def test_a_bar_that_does_not_add_up_is_split_by_its_stems_and_its_beams():
    beam = [_chord(10, 3, 1, group=0), _chord(20, 3, 1, group=0), _chord(30, 3, 1, group=0)]
    held = [_chord(13, 2, 1)]  # a third voice, moved aside for want of room
    low = [_chord(10, 1, -1)]
    line = sorted([*beam, *held, *low], key=lambda chord: chord.x)
    assert by_stems(line, 1.75) == [held, beam, low]
    assert by_stems([*beam, *held], 1.75) is None


def test_a_beam_is_dealt_to_one_voice():
    """Two voices of equal notes could swap at each column; their beams say which is which."""
    upper = [_chord(10, 3, 1, y=30.0, group=0), _chord(20, 3, 1, y=48.0, group=0)]
    lower = [_chord(10, 3, 1, y=50.0, group=1), _chord(20, 3, 1, y=32.0, group=1)]
    found = dealt([*upper, *lower], Fraction(1, 4), 2.0, {})
    assert found is not None
    assert [{chord.group for chord in voice} for voice in found] in ([{0}, {1}], [{1}, {0}])
