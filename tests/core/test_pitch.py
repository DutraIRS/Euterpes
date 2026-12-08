"""Spelled pitches, intervals and key signatures."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from euterpes.core.pitch import C_MAJOR, Interval, Key, Pitch

pitches = st.builds(Pitch, st.integers(0, 6), st.integers(-1, 1), st.integers(0, 8))


def test_middle_c_is_midi_60_and_a4_is_69():
    assert Pitch.parse("C4").midi == 60
    assert Pitch.parse("A4").midi == 69


def test_sharps_and_flats_share_midi_numbers_but_not_spelling():
    c_sharp, d_flat = Pitch.parse("C#4"), Pitch.parse("Db4")
    assert c_sharp.midi == d_flat.midi == 61
    assert c_sharp != d_flat
    assert c_sharp.diatonic + 1 == d_flat.diatonic


def test_b_sharp_and_c_flat_cross_the_octave_boundary():
    assert Pitch.parse("B#3").midi == Pitch.parse("C4").midi
    assert Pitch.parse("Cb4").midi == Pitch.parse("B3").midi


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("C4", Pitch(0, 0, 4)),
        ("f#3", Pitch(3, 1, 3)),
        ("Bb5", Pitch(6, -1, 5)),
        ("F##2", Pitch(3, 2, 2)),
        ("Ebb4", Pitch(2, -2, 4)),
        ("C-1", Pitch(0, 0, -1)),
    ],
)
def test_parse_reads_scientific_names(name, expected):
    assert Pitch.parse(name) == expected


@pytest.mark.parametrize("name", ["", "H4", "C", "C#", "Cx4", "4", "C4.5", "C###4"])
def test_parse_refuses_what_is_not_a_pitch_name(name):
    with pytest.raises(ValueError, match="not a pitch name"):
        Pitch.parse(name)


@given(pitches)
def test_name_and_parse_are_inverse(pitch):
    assert Pitch.parse(pitch.name()) == pitch


@given(st.integers(-20, 80), st.integers(-2, 2))
def test_from_diatonic_is_the_inverse_of_diatonic(diatonic, alter):
    pitch = Pitch.from_diatonic(diatonic, alter)
    assert pitch.diatonic == diatonic
    assert pitch.alter == alter


def test_a_pitch_refuses_impossible_steps_and_alterations():
    with pytest.raises(ValueError, match="step"):
        Pitch(7, 0, 4)
    with pytest.raises(ValueError, match="alter"):
        Pitch(0, 3, 4)


def test_transposing_keeps_the_spelling_the_interval_implies():
    major_third = Interval(2, 4)
    assert Pitch.parse("C4").transposed(major_third) == Pitch.parse("E4")
    assert Pitch.parse("E4").transposed(major_third) == Pitch.parse("G#4")
    assert Pitch.parse("Ab3").transposed(major_third) == Pitch.parse("C4")


def test_transposing_down_crosses_octaves():
    fifth_down = -Interval(4, 7)
    assert Pitch.parse("C4").transposed(fifth_down) == Pitch.parse("F3")


def test_transposing_refuses_a_triple_sharp():
    augmented_unison = Interval(0, 1)
    with pytest.raises(ValueError, match="alter"):
        Pitch.parse("F##4").transposed(augmented_unison)


@given(pitches, pitches)
def test_the_interval_between_two_pitches_takes_one_to_the_other(start, end):
    interval = Interval.between(start, end)
    assert start.transposed(interval) == end
    assert end.transposed(-interval) == start


@pytest.mark.parametrize(
    ("tonic", "mode", "fifths"),
    [
        ("C4", "major", 0),
        ("G4", "major", 1),
        ("F4", "major", -1),
        ("A4", "minor", 0),
        ("E4", "minor", 1),
        ("D4", "minor", -1),
        ("Bb3", "major", -2),
        ("F#4", "major", 6),
        ("C#4", "minor", 4),
        ("D4", "dorian", 0),
        ("G4", "mixolydian", 0),
        ("F4", "lydian", 0),
        ("E4", "phrygian", 0),
        ("B3", "locrian", 0),
    ],
)
def test_a_key_is_found_from_its_tonic_and_mode(tonic, mode, fifths):
    assert Key.from_tonic(Pitch.parse(tonic), mode).fifths == fifths


def test_an_unknown_mode_is_refused():
    with pytest.raises(ValueError, match="unknown mode"):
        Key.from_tonic(Pitch.parse("C4"), "blues")


def test_a_key_signature_alters_the_right_steps_in_the_written_order():
    d_major, e_flat_major = Key(2), Key(-3)
    assert d_major.altered_steps() == (3, 0)  # F, C
    assert e_flat_major.altered_steps() == (6, 2, 5)  # B, E, A
    assert [d_major.alteration(step) for step in range(7)] == [1, 0, 0, 1, 0, 0, 0]
    assert [e_flat_major.alteration(step) for step in range(7)] == [0, 0, -1, 0, 0, -1, -1]


def test_c_major_alters_nothing():
    assert C_MAJOR.altered_steps() == ()
    assert all(C_MAJOR.alteration(step) == 0 for step in range(7))


def test_a_key_past_seven_sharps_doubles_its_first_accidentals():
    g_sharp_major = Key(8)
    assert g_sharp_major.alteration(3) == 2  # F double sharp
    assert g_sharp_major.alteration(0) == 1
    assert len(g_sharp_major.altered_steps()) == 7


def test_a_signature_of_millions_of_accidentals_is_counted_at_once():
    """A file can ask for any number; the count is worked out, not walked through."""
    for fifths in range(-21, 22):
        key = Key(fifths)
        order = (3, 0, 4, 1, 5, 2, 6) if fifths > 0 else (6, 2, 5, 1, 4, 0, 3)
        walked = [sum(order[i % 7] == step for i in range(abs(fifths))) for step in range(7)]
        sign = 1 if fifths > 0 else -1
        assert [key.alteration(step) for step in range(7)] == [sign * n for n in walked]
    assert Key(999_999_999).alteration(3) == 142_857_143
    assert Key(-999_999_999).alteration(6) == -142_857_143
