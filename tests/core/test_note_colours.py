"""Colour keys for reading music: sharps and flats, note names."""

from euterpes.core.lilypond import parse
from euterpes.core.note_colours import KEYS, event_keys, note_keys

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


def _events(text, accidentals=True, names=False):
    score = parse(text).score
    found = event_keys(score, accidentals, names)
    return [found.get(event.id) for event in score.events()]


def test_a_whole_event_is_coloured_only_when_its_notes_agree():
    # The single sharp is coloured whole; the chord of a sharp and a natural shares its stem
    # with a plainer note, so only its head and sign are coloured.
    assert _events("\\fixed c' { cis4 <cis e> <cis fis> c }") == ["sharp", None, "sharp", None]


def test_an_event_of_naturals_keeps_no_key_in_the_accidentals_mode():
    assert _events("\\fixed c' { c4 e }") == [None, None]
