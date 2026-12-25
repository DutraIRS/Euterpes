"""A bar's notes put into voices: beams that leave a staff, a bar or a line, and unprinted time."""

from dataclasses import replace
from fractions import Fraction

import pytest

from euterpes.core.importers import partwise
from euterpes.core.pitch import Pitch
from euterpes.core.reading import build, marks
from euterpes.core.reading.notes import Chord, Found, Head
from euterpes.core.reading.page import Box, Glyph, Word
from euterpes.core.reading.staves import Staff, System

EIGHTH = Fraction(1, 8)


def _chord(x, value, stem=1, group=-1, staff=0, **more):
    glyph = Glyph("noteheads.s2", Box(x, 44.0, x + 2.3, 46.0), x, 45.0, 20.0, "Emmentaler-20")
    return Chord(x, staff, (Head(glyph, 0),), None, value, 0, stem, group=group, **more)


def _system(staves=1):
    lines = [tuple(40.0 + 20 * n + 1.75 * k for k in range(5)) for n in range(staves)]
    return System(tuple(Staff(each, 10.0, 180.0) for each in lines), ())


def _word(text, left, right, size=12.0):
    return Word(text, Box(left, 60.0, right, 63.0), size, "Serif")


@pytest.mark.parametrize(("after", "inside"), [("Ped.", True), ("3", False)])
def test_a_number_that_letters_follow_counts_no_notes(after, inside):
    number, other = _word("2", 50.0, 51.5), _word(after, 52.5, 60.0)
    assert build._in_a_text(number, [number, other]) is inside


def test_a_number_far_from_the_letters_stands_by_itself():
    number, other = _word("3", 50.0, 51.5), _word("dolce", 70.0, 80.0)
    assert not build._in_a_text(number, [number, other])


def _bar(*groups):
    note = partwise.Sounding(EIGHTH, (Pitch(0, 0, 4),))
    sounds = [replace(note, group=group) for group in groups]
    return partwise.Bar(voices={"1": sounds})


def _marks(*bars):
    return [sound.beam for bar in bars for sound in bar.voices["1"]]


def test_a_beam_is_marked_over_a_rest_and_over_a_bar_line():
    first, second = _bar(-1, 3, -1), _bar(3, -1)
    build._mark_beams(build._State(), [first, second], Found((), (), ()))
    assert _marks(first, second) == ["", "begin", "", "end", ""]


def test_a_beam_cut_by_the_end_of_a_line_is_one_beam():
    state = build._State()
    first, second = _bar(-1, 7), _bar(1, 1, -1)
    build._mark_beams(state, [first], Found((), (), (), to_next=frozenset({7})))
    build._mark_beams(state, [second], Found((), (), (), from_before=frozenset({1})))
    assert _marks(first, second) == ["", "begin", "", "end", ""]


def test_a_hairpin_ends_at_the_note_of_the_voice_it_began_in():
    chords = (_chord(20.0, 2), _chord(40.0, 2, stem=-1), _chord(40.0, 2))
    found = Found(chords, (), ())
    assert marks._of_the_same_voice(found, 0, 1) == 2
    assert marks._of_the_same_voice(Found(chords[:2], (), ()), 0, 1) == 1


def test_a_beam_over_a_bar_line_stays_in_its_voice_though_a_note_stands_above_it():
    first, second = _bar(2, 5), _bar(-1, -1)
    second.voices["2"] = [replace(sound, group=5) for sound in second.voices["1"]]
    build._mark_beams(build._State(), [first, second], Found((), (), ()))
    assert [sound.beam for sound in second.voices["1"]] == ["", "end"]
    assert [sound.group for sound in second.voices["2"]] == [-1, -1]


def test_a_beam_over_the_end_of_a_line_stays_in_its_voice_too():
    state = build._State()
    first, second = _bar(7), _bar(-1)
    second.voices["2"] = [replace(second.voices["1"][0], group=0)]
    build._mark_beams(state, [first], Found((), (), (), to_next=frozenset({7})))
    build._mark_beams(state, [second], Found((), (), (), from_before=frozenset({0})))
    assert _marks(first, second) == ["begin", "end"]
