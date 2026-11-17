"""Edits of the score worked out as edits of its text."""

from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.editing import TextEdit, bar_rests, insert_staff, staff_text
from euterpes.core.model import Clef
from euterpes.paths import resource_path

FLUTE = staff_text("Flute", Clef.TREBLE, parse(r"{ \time 3/4 c'2. }").score)


def _clean(text):
    return [d.text() for d in parse(text).diagnostics if d.severity is not Severity.INFO]


def test_a_text_edit_replaces_a_stretch_of_text():
    assert TextEdit(2, 4, "xy").apply("abcdef") == "abxyef"
    assert TextEdit(3, 3, "-").apply("abcdef") == "abc-def"


def test_bar_rests_follow_the_bars_of_the_score():
    score = parse(r"{ \partial 4 g'4 | \time 3/4 c''2. | d''2. | \time 2/4 e''2 }").score
    assert bar_rests(score) == "R4 R2.*2 R2"


def test_a_staff_is_added_beside_a_piano_not_inside_its_brace():
    text = resource_path("scores", "welcome.ly").read_text(encoding="utf-8")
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
