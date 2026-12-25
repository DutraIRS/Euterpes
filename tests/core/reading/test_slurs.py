"""Slurs written between two notes of one voice."""

from dataclasses import replace
from fractions import Fraction

from euterpes.core.importers.partwise import Bar, Sounding
from euterpes.core.model import Pitch
from euterpes.core.reading.curves import Joins
from euterpes.core.reading.slurs import Slurs


def _bars(*bars):
    """Bars of quarter notes: for each, the numbers of the chords of each voice (0 a rest)."""
    made = []
    for voices in bars:
        bar = Bar()
        for name, chords in voices.items():
            bar.voices[name] = [
                Sounding(Fraction(1, 4), (Pitch(0, 0, 4),) if n else (), chord=n) for n in chords
            ]
        made.append(bar)
    return made


def _joins(slurs, loose=(), ties=()):
    """What the curves of a line join: its slurs, the ends of curves from before, its ties."""
    return Joins(frozenset(ties), tuple(slurs), {}, tuple(loose))


def _marked(bars):
    """The chords that slurs begin and end at."""
    sounds = [s for bar in bars for voice in bar.voices.values() for s in voice]
    return (
        [s.chord for s in sounds for _ in range(s.slur_starts)],
        [s.chord for s in sounds for _ in range(s.slur_stops)],
    )


def test_a_slur_is_marked_on_the_chords_it_joins():
    slurs, bars = Slurs(), _bars({"1": [1, 2, 3]})
    slurs.add_line(_joins([(0, 2)]), 3)
    slurs.write(bars)
    assert _marked(bars) == ([1], [3])


def test_the_halves_of_a_slur_cut_by_a_line_are_put_together():
    slurs, bars = Slurs(), _bars({"1": [1, 2], "2": [3, 4]}, {"1": [5, 6], "2": [7, 8]})
    bars[1].new_line = True
    slurs.add_line(_joins([(1, None), (3, None)]), 4)
    slurs.add_line(_joins([(None, 3), (None, 1)]), 4)
    slurs.write(bars)
    assert _marked(bars) == ([2, 4], [6, 8])


def test_a_tie_to_the_first_chord_of_a_line_comes_from_nowhere_when_nothing_was_open_before():
    """A second ending begins the line: its chord is tied to what stood before the first."""
    for joins, signs in ((_joins([]), ("repeat-tie",)), (_joins([], ties=[(1, 0)]), ())):
        slurs, bars = Slurs(), _bars({"1": [1, 2]}, {"1": [3, 4]})
        bars[1].new_line = True
        slurs.add_line(joins, 2)
        slurs.add_line(_joins([], loose=[0]), 2)
        slurs.write(bars)
        assert [sound.marks for sound in bars[1].voices["1"]] == [signs, ()]


def test_the_halves_of_a_slur_are_on_lines_one_after_the_other():
    """One left at a line's end with no second half is not that of a slur two lines on."""
    slurs, bars = Slurs(), _bars({"1": [1, 2]}, {"1": [3, 4]}, {"1": [5, 6]})
    for bar in bars[1:]:
        bar.new_line = True
    slurs.add_line(_joins([(0, None)]), 2)
    slurs.add_line(_joins([]), 2)
    slurs.add_line(_joins([(None, 1)]), 2)
    slurs.write(bars)
    assert _marked(bars) == ([1], [2])


def test_a_slur_may_go_over_a_whole_line():
    slurs, bars = Slurs(), _bars({"1": [1, 2]}, {"1": [3, 4]}, {"1": [5, 6]})
    slurs.add_line(_joins([(1, None)]), 2)
    slurs.add_line(_joins([(None, None)]), 2)
    slurs.add_line(_joins([(None, 0)]), 2)
    slurs.write(bars)
    assert _marked(bars) == ([2], [5])


def test_a_slur_to_another_voice_ends_at_the_note_played_with_it_in_its_own():
    # LilyPond joins two notes of one voice only.
    slurs, bars = Slurs(), _bars({"1": [1, 2]}, {"1": [3, 4], "2": [5, 6]})
    slurs.add_line(_joins([(0, 4)]), 6)
    slurs.write(bars)
    assert _marked(bars) == ([1], [3])


def test_a_slur_to_another_voice_begins_in_that_one_when_its_own_has_no_note_there():
    slurs, bars = Slurs(), _bars({"1": [1, 2, 0], "2": [3, 4, 5]})
    slurs.add_line(_joins([(0, 4)]), 5)
    slurs.write(bars)
    assert _marked(bars) == ([3], [5])


def test_a_slur_whose_end_is_not_found_reaches_the_end_of_its_line():
    slurs, bars = Slurs(), _bars({"1": [1, 2]}, {"1": [3, 4]})
    bars[1].new_line = True
    slurs.add_line(_joins([(0, None)]), 2)
    slurs.add_line(_joins([]), 2)
    slurs.write(bars)
    assert _marked(bars) == ([1], [2])


def test_a_slur_that_crosses_the_staves_stays_in_its_bar():
    # The upper voice, where it ends, has a note nearer to its start, but in the bar before.
    slurs, bars = Slurs(), _bars({"1": [1, 2]}, {"1": [0, 0, 0, 5], "3": [3, 4, 0, 0]})
    slurs.add_line(_joins([(2, 4)]), 5)
    slurs.write(bars)
    assert _marked(bars) == ([3], [4])


def test_a_slur_that_must_leave_its_bar_begins_where_it_is_seen_to_begin():
    # Neither voice has another note in the slur's bar: its end is moved, not its start.
    slurs, bars = Slurs(), _bars({"1": [1], "3": [2]}, {"1": [0, 4], "3": [3, 0]}, {"3": [0, 5]})
    slurs.add_line(_joins([(2, 3)]), 5)
    slurs.write(bars)
    assert _marked(bars) == ([3], [5])


def test_a_slur_on_notes_that_a_sign_repeats_is_on_each_of_them():
    slurs, bars = Slurs(), _bars({"1": [1, 2, 1, 2]})
    slurs.add_line(_joins([(0, 1)]), 2)
    slurs.write(bars)
    assert _marked(bars) == ([1, 1], [2, 2])


def test_a_level_curve_from_the_line_before_ends_the_slur_that_was_left_open():
    """It looks like the rest of a tie, but no tie went over the line's end."""
    slurs, bars = Slurs(), _bars({"1": [1, 2]}, {"1": [3, 4]})
    bars[1].new_line = True
    slurs.add_line(_joins([(0, None)]), 2)
    slurs.add_line(_joins([], loose=[0]), 2)
    slurs.write(bars)
    assert _marked(bars) == ([1], [3])
    assert not any(sound.marks for sound in bars[1].voices["1"])


def test_a_level_curve_from_the_line_before_is_the_rest_of_the_tie_that_went_out():
    slurs, bars = Slurs(), _bars({"1": [1, 2]}, {"1": [3, 4]})
    bars[1].new_line = True
    slurs.add_line(_joins([(0, None)], ties=[(1, 0)]), 2)
    slurs.add_line(_joins([], loose=[0]), 2)
    slurs.write(bars)
    assert _marked(bars) == ([1], [2])


def _sided(bars):
    """The side of the slurs that begin at each chord that begins one."""
    sounds = [s for bar in bars for voice in bar.voices.values() for s in voice]
    return {s.chord: s.slur_side for s in sounds if s.slur_starts}


def test_a_slur_begins_on_its_side():
    slurs, bars = Slurs(), _bars({"1": [1, 2, 3, 4]})
    slurs.add_line(replace(_joins([(0, 1), (2, 3)]), sides=(1, -1)), 4)
    slurs.write(bars)
    assert _sided(bars) == {1: 1, 3: -1}


def test_two_slurs_from_a_chord_on_two_sides_have_none():
    slurs, bars = Slurs(), _bars({"1": [1, 2, 3]})
    slurs.add_line(replace(_joins([(0, 1), (0, 2)]), sides=(1, -1)), 3)
    slurs.write(bars)
    assert _sided(bars) == {1: 0}


def test_a_slur_cut_by_a_line_has_the_side_of_its_first_half():
    slurs, bars = Slurs(), _bars({"1": [1, 2]}, {"1": [3, 4]})
    bars[1].new_line = True
    slurs.add_line(replace(_joins([(1, None)]), sides=(-1,)), 2)
    slurs.add_line(replace(_joins([(None, 1)]), sides=(1,)), 2)
    slurs.write(bars)
    assert _sided(bars) == {2: -1}
