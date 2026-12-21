"""Chords sorted into voices that fill their bar."""

from fractions import Fraction

from euterpes.core.reading.notes import Chord, Head
from euterpes.core.reading.page import Box, Glyph
from euterpes.core.reading.rhythm import short_bar, voices

MIDDLE = 40.0


def _chord(x, value, stem=1, dots=0, rest=False, y=45.0):
    box = Box(x, y - 0.9, x + 2.3, y + 0.9)
    glyph = Glyph("rests.2" if rest else "noteheads.s2", box, x, y, 20.0, "Emmentaler-20")
    if rest:
        return Chord(x, 0, (), glyph, value, dots, 0)
    return Chord(x, 0, (Head(glyph, 0),), None, value, dots, stem)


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
