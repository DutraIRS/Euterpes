r"""Where the file itself sets what stands on the staff, and the voices of ``<< … \\ … >>``."""

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.model import EventKind


def _events(music: str):
    return list(parse(f'\\version "2.24.0"\n{{ {music} }}\n').score.events())


def _stems(music: str) -> list[tuple[int, int]]:
    """The pitch of each note of a score and the direction its stem was asked for."""
    return [(event.notes[0].pitch.midi, event.stem) for event in _events(music) if event.notes]


@pytest.mark.parametrize(
    ("written", "ends"),
    [
        ("\\once \\override Beam.positions = #'(3 . 4)", (3.0, 4.0)),
        ("\\once \\override Beam #'positions = #'( -1.5 . 2 )", (-1.5, 2.0)),
        ("\\once \\override Voice.Beam.positions = #'(-.5 . 4.)", (-0.5, 4.0)),
    ],
)
def test_the_ends_of_a_beam_are_read_for_the_next_note_only(written, ends):
    events = _events(f"{written} c'8 d' e' f'")
    assert [event.place("Beam.positions") for event in events] == [ends, (), (), ()]


def test_a_place_without_once_holds_until_it_is_reverted():
    events = _events("\\override Rest.staff-position = #-2 r4 r \\revert Rest.staff-position r r")
    assert [event.place("Rest.staff-position") for event in events] == [(-2.0,), (-2.0,), (), ()]


def test_a_place_with_too_few_numbers_is_no_place():
    parsed = parse("\\version \"2.24.0\"\n{ \\override Beam.positions = #3 c'8 d' e'4 r2 }\n")
    assert not any(event.places for event in parsed.score.events())
    assert parsed.diagnostics  # kept as written, and said so


def test_a_rest_set_at_a_pitch_keeps_it():
    note, rest, plain = _events("c'4 g'4\\rest r2")
    assert rest.kind is EventKind.REST and rest.rest_pitch.midi == 67
    assert note.rest_pitch is None and plain.rest_pitch is None


def test_each_passage_of_two_voices_begins_with_voices_of_its_own():
    r"""LilyPond makes the two voices anew each time: what is set in one ends with it."""
    placed = (
        "<< { \\override Rest.staff-position = #6 r1 } \\\\ { c'1 } >> << { r1 } \\\\ { c'1 } >>"
    )
    places = [e.place("Rest.staff-position") for e in _events(placed) if e.kind is EventKind.REST]
    assert places == [(6.0,), ()]
    passage = "<< { \\stemDown b'2 b' } \\\\ { c'1 } >>"
    after = "<< { b'1 } \\\\ { c'1 } >>"
    assert _stems(f"{passage} {after}")[:3] == [(71, -1), (71, -1), (71, 0)]
    assert _stems(f"{passage} g'1 {after}")[1:4].count((71, 0)) == 1


def test_a_passage_within_a_side_goes_on_with_that_sides_settings_but_not_its_stems():
    r"""The inner upper voice is the outer one, set as ``\voiceOne`` anew."""
    side = "\\stemDown \\override Rest.staff-position = #6 b'4 r << { a'4 r } \\\\ { e'2 } >>"
    inner = f"<< {{ {side} }} \\\\ {{ c'1 }} >>"
    assert dict(_stems(inner))[69] == 0
    places = [e.place("Rest.staff-position") for e in _events(inner) if e.kind is EventKind.REST]
    assert places == [(6.0,), (6.0,)]


@pytest.mark.parametrize(
    ("written", "stem", "free", "slur"),
    [
        ("\\stemDown \\slurDown \\voiceOne", 0, False, 1),
        ("\\stemUp \\slurUp \\voiceTwo", 0, False, -1),
        ("\\voiceThree", 0, False, 1),
        ("\\voiceFour", 0, False, -1),
        ("\\voiceOne \\stemDown \\slurDown", -1, False, -1),
        ("\\voiceOne \\stemDown \\slurDown \\oneVoice", 0, False, 0),
        ("\\voiceOne \\stemNeutral \\slurNeutral", 0, True, 0),
        ("\\voiceOne \\stemNeutral \\voiceTwo", 0, False, -1),
    ],
)
def test_the_last_command_about_sides_is_the_one_that_holds(written, stem, free, slur):
    first, _last = _events(f"{written} c''2( d'')")
    assert (first.stem, first.stem_free, first.slur_side) == (stem, free, slur)


def _tempos(music: str) -> list[tuple[str, float]]:
    return [(mark.text, mark.size) for mark in parse(f"{{ {music} }}").score.tempos]


def test_how_large_tempo_marks_are_is_read_for_the_next_or_until_it_is_reverted():
    size = r"\override Score.MetronomeMark.font-size"
    tempos = r'\tempo "A" c1 \tempo "B" c1'
    assert _tempos(rf"\once {size} = #2 {tempos}") == [("A", 2), ("B", 0)]
    assert _tempos(rf"{size} = #-1.5 {tempos}") == [("A", -1.5), ("B", -1.5)]
    after = r'\revert Score.MetronomeMark.font-size \tempo "C" c1'
    assert _tempos(rf"{size} = #2 {tempos} {after}") == [("A", 2), ("B", 2), ("C", 0)]


def test_words_of_a_tempo_set_larger_are_so_where_they_are_all_of_it():
    assert _tempos(r'\tempo \markup \fontsize #3 "Lento" c1') == [("Lento", 3)]
    assert _tempos(r'\tempo \markup \fontsize #3 "Lento" 4 = 40 c1') == [("Lento", 0)], (
        "LilyPond's note and number are not larger with them"
    )
