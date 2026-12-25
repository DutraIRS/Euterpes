"""Where rests stand on their staff. The places are those LilyPond 2.26 set them at."""

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.primitives import Glyph
from euterpes.core.engraving.rests import place_given
from euterpes.core.lilypond import parse

RESTS = "r1 r2 r4 r8 r16 r32"
WAY = "\\cadenzaOn"


def _places(music: str) -> list[int]:
    """The places of the rests of a score's first line, in half spaces above the middle line."""
    score = parse(f'\\version "2.24.0"\n{{ {music} }}\n').score
    system = layout_score(score, LayoutOptions(width=200.0, title=False)).systems[0]
    middle = system.staff_tops[0] + 2
    rests = [i for i in system.items if isinstance(i, Glyph) and i.name.startswith("rest")]
    return [round(2 * (middle - rest.y)) for rest in sorted(rests, key=lambda rest: rest.x)]


def _with_each_value(note: str) -> str:
    return " ".join(f"{note}{value}" for value in (1, 2, 4, 8, 16, 32))


@pytest.mark.parametrize(
    ("voice", "places"),
    [
        ("\\oneVoice", [2, 0, 0, 0, 0, 0]),
        ("\\voiceOne", [4, 4, 4, 4, 4, 4]),
        ("\\voiceTwo", [-4, -4, -4, -4, -4, -4]),
        ("\\voiceThree", [4, 4, 4, 4, 4, 4]),
    ],
)
def test_a_rest_with_nothing_in_its_way_stands_on_its_voices_side(voice, places):
    assert _places(f"{WAY} {voice} {RESTS}") == places


@pytest.mark.parametrize(
    ("note", "places"),
    [
        ("g'", [4, 4, 4, 4, 6, 6]),
        ("b'", [4, 4, 6, 6, 7, 7]),
        ("d''", [6, 6, 8, 7, 9, 9]),
        ("f''", [8, 7, 10, 9, 11, 11]),
        ("a''", [10, 9, 12, 11, 13, 13]),
    ],
)
def test_the_rests_of_the_upper_voice_stand_clear_of_the_notes_that_begin_with_them(note, places):
    assert _places(f"{WAY} << {{ {RESTS} }} \\\\ {{ {_with_each_value(note)} }} >>") == places


@pytest.mark.parametrize(
    ("note", "places"),
    [
        ("d''", [-4, -4, -4, -4, -4, -6]),
        ("g'", [-6, -6, -8, -7, -7, -9]),
        ("c'", [-9, -10, -12, -11, -11, -13]),
    ],
)
def test_the_rests_of_the_lower_voice_stand_clear_under_the_notes(note, places):
    assert _places(f"{WAY} << {{ {_with_each_value(note)} }} \\\\ {{ {RESTS} }} >>") == places


def test_a_stem_that_reaches_toward_a_rest_is_in_its_way():
    assert _places("<< { r4 r2. } \\\\ { \\stemUp g'4 g'2. } >>") == [9, 7]


def test_a_note_that_begins_later_is_in_no_rests_way():
    assert _places("<< { r2 a''2 } \\\\ { c'4 a''4 c'2 } >>") == [4]


def test_a_stem_direction_turns_only_the_rests_of_a_voice_with_no_side():
    assert _places("<< { \\stemDown r4 r4 r2 } \\\\ { b'4 b' b'2 } >>") == [6, 6, 4]
    assert _places("<< { \\oneVoice \\stemUp r4 r4 r2 } \\\\ { b'4 b' b'2 } >>") == [6, 6, 4]


def test_the_rest_of_a_whole_bar_gives_way_to_no_note():
    assert _places("<< R1 \\\\ { a''1 } >>") == [4]
    assert _places("<< { c'1 } \\\\ R1 >>") == [-4]


def test_a_rest_set_at_a_pitch_stands_at_its_height():
    assert _places("f''1\\rest f''4\\rest c'4\\rest c'2\\rest") == [6, 4, -6, -6]
    assert _places("<< { a''4 a'' a''2 } \\\\ { b'4\\rest d'4\\rest r2 } >>") == [0, -5, -4]
    assert _places("\\clef bass d4\\rest e4\\rest r2") == [0, 1, 0]


def test_a_rest_stands_at_the_place_an_override_gives():
    override = "\\override Rest.staff-position = #4"
    assert _places(f"{override} r1 r2 \\revert Rest.staff-position r2") == [6, 4, 0]
    assert _places("\\once \\override Rest #'staff-position = #-3 r4 r4 r2") == [-3, 0, 0]
    assert _places("\\override MultiMeasureRest.staff-position = #-4 R1") == [-2]


def test_a_grace_note_beside_a_rest_is_not_in_its_way():
    """It stands before the notes that begin with the rest."""
    assert _places("<< { r2 c''2 } \\\\ { \\grace f''8 c'2 c' } >>") == [4]


@pytest.mark.parametrize(
    ("top", "log", "place"), [(1.0, 0, 0), (2.5, 0, 3), (0.624, 1, 0), (1.584, 2, 0), (4.124, 1, 7)]
)
def test_the_place_a_rest_was_set_at_is_told_by_the_top_of_its_ink(top, log, place):
    """A whole rest hangs from the line over the place it is set at."""
    assert place_given(top, log) == place
