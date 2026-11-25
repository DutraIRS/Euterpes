"""Colour keys for reading music: sharps and flats, note names."""

from euterpes.core.lilypond import parse
from euterpes.core.note_colours import KEYS, note_keys

TEXT = "\\fixed c' { c4 cis bes <d f> e }"


def _keys(accidentals, names):
    score = parse(TEXT).score
    found = note_keys(score, accidentals, names)
    return [
        found.get((event.id, index))
        for event in score.events()
        for index in range(len(event.notes))
    ]


def test_nothing_is_coloured_unless_asked():
    assert set(_keys(False, False)) == {None}


def test_sharps_and_flats_get_their_own_keys_and_naturals_none():
    assert _keys(True, False) == [None, "sharp", "flat", None, None, None]


def test_every_note_takes_the_key_of_its_name_whatever_its_accidental():
    assert _keys(False, True) == [
        "name:C",
        "name:C",
        "name:B",
        "name:D",
        "name:F",
        "name:E",
    ]


def test_with_both_an_altered_note_takes_its_accidentals_colour():
    assert _keys(True, True) == ["name:C", "sharp", "flat", "name:D", "name:F", "name:E"]
    assert set(_keys(True, True)) <= set(KEYS)
