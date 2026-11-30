"""Edits of the score worked out as edits of its text."""

from fractions import Fraction

from euterpes.core.instruments import by_name
from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.editing import (
    TextEdit,
    _indented,
    bar_rests,
    insert_staff,
    move_staff,
    remove_staff,
    staff_text,
)
from euterpes.core.lilypond.instrument_edits import rename_staff
from euterpes.core.model import Clef, GroupKind
from tests.builders import MINUET

FLUTE = staff_text(by_name("Flute"), parse(r"{ \time 3/4 c'2. }").score)


def _clean(text):
    return [d.text() for d in parse(text).diagnostics if d.severity is not Severity.INFO]


def test_a_text_edit_replaces_a_stretch_of_text():
    assert TextEdit(2, 4, "xy").apply("abcdef") == "abxyef"
    assert TextEdit(3, 3, "-").apply("abcdef") == "abc-def"


def test_bar_rests_follow_the_bars_of_the_score():
    score = parse(r"{ \partial 4 g'4 | \time 3/4 c''2. | d''2. | \time 2/4 e''2 }").score
    assert bar_rests(score) == "R4 R2.*2 R2"


def test_a_staff_is_added_beside_a_piano_not_inside_its_brace():
    text = MINUET.read_text(encoding="utf-8")
    edited = insert_staff(text, FLUTE).apply(text)
    score = parse(edited).score
    assert _clean(edited) == []
    assert len(score.staves) == 3
    assert [group.staves for group in score.groups] == [(0, 1)]


def test_a_staff_joins_the_list_of_staves_of_a_score():
    text = r"""<<
  \new Staff { c'1 }
  \new Staff { \clef bass c1 }
>>
"""
    edit = insert_staff(text, FLUTE)
    edited = edit.apply(text)
    assert len(parse(edited).score.staves) == 3
    assert edited.endswith(">>\n")
    assert edited[edit.focus :].startswith(r"\new Staff \with")


def test_bare_music_is_wrapped_so_the_staff_stands_beside_it():
    text = r"""\relative c' { c4 d e f }
"""
    edited = insert_staff(text, FLUTE).apply(text)
    assert edited.startswith("<<")
    assert len(parse(edited).score.staves) == 2
    assert _clean(edited) == []


def test_a_staff_joins_a_staff_group():
    text = r"""\new StaffGroup <<
  \new Staff { c'1 }
>>
"""
    score = parse(insert_staff(text, FLUTE).apply(text)).score
    assert [group.staves for group in score.groups] == [(0, 1)]


def test_a_file_without_music_gets_the_staff_as_its_music():
    edited = insert_staff(r'\version "2.26.0"', FLUTE).apply(r'\version "2.26.0"')
    assert len(parse(edited).score.staves) == 1


TWO_STAVES = r"""<<
  \new Staff \with { instrumentName = "Flute" } { c'1 }
  \new Staff { \clef bass c1 }
>>
"""


def test_a_staff_is_taken_out_and_the_rest_keeps_playing():
    edit = remove_staff(TWO_STAVES, 0, 2)
    edited = edit.apply(TWO_STAVES)
    assert _clean(edited) == []
    assert "Flute" not in edited
    score = parse(edited).score
    assert len(score.staves) == 1
    assert score.staves[0].clef_at(Fraction(0)) is Clef.BASS


def test_the_last_staff_is_never_taken_out():
    assert remove_staff(TWO_STAVES, 0, 1) is None
    assert remove_staff(r"{ c'1 }", 0, 1) is None
    assert remove_staff(TWO_STAVES, 5, 2) is None


def test_a_staff_moves_past_its_neighbour():
    edit = move_staff(TWO_STAVES, 0, 1, 2)
    edited = edit.apply(TWO_STAVES)
    assert _clean(edited) == []
    assert edited.index("clef bass") < edited.index("Flute")
    score = parse(edited).score
    assert len(score.staves) == 2
    assert score.staves[0].clef_at(Fraction(0)) is Clef.BASS
    edit = move_staff(edited, 1, -1, 2)
    assert edit.apply(edited) == TWO_STAVES


def test_a_staff_at_the_edge_cannot_move_further():
    assert move_staff(TWO_STAVES, 0, -1, 2) is None
    assert move_staff(TWO_STAVES, 1, 1, 2) is None


def test_a_staff_written_in_several_places_is_left_where_it_is():
    text = r"""<<
  \new Staff = "violin" { c'1 }
  \new Staff { c'1 }
  \context Staff = "violin" { c'1 }
>>
"""
    assert move_staff(text, 0, 1, 2) is None


def test_a_staff_is_named_and_renamed():
    edit = rename_staff(TWO_STAVES, 1, 2, "Cello")
    edited = edit.apply(TWO_STAVES)
    assert _clean(edited) == []
    assert 'instrumentName = "Cello"' in edited
    edit = rename_staff(edited, 0, 2, 'The "first" flute')
    renamed = edit.apply(edited)
    assert r'instrumentName = "The \"first\" flute"' in renamed
    assert _clean(renamed) == []
    assert rename_staff(TWO_STAVES, 5, 2, "Gone") is None


def test_a_grand_instrument_gets_a_brace_of_treble_over_bass():
    score = parse(r"{ \time 4/4 c'1 }").score
    text = staff_text(by_name("Piano"), score)
    assert text.startswith(r"\new PianoStaff <<")
    assert 'instrumentName = "Piano"' in text
    wrapped = f"<<\n{_indented(text, '  ')}\n>>\n"
    parsed = parse(wrapped)
    assert _clean(wrapped) == []
    staves = parsed.score.staves
    assert len(staves) == 2
    assert staves[0].clef_at(Fraction(0)) == Clef.TREBLE
    assert staves[1].clef_at(Fraction(0)) == Clef.BASS
    assert [(group.kind, group.staves) for group in parsed.score.groups] == [
        (GroupKind.BRACE, (0, 1))
    ]
    assert staves[0].instrument == "Piano" and staves[1].instrument == ""
