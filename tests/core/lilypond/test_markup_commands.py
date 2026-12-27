r"""Markup commands a file makes for itself, and those whose effect is not drawn."""

from __future__ import annotations

from pathlib import Path

import pytest

from euterpes.cli_tools import problems as _problems
from euterpes.core.lilypond import Severity, parse


def _marks(text: str):
    document = parse(text)
    assert not [d for d in document.diagnostics if d.severity is not Severity.INFO]
    return [mark for event in document.score.events() for mark in event.texts]


def test_a_markup_command_defined_with_etc_sets_its_argument():
    (mark,) = _marks(
        r"""\markup bolditalic = \markup \bold \italic \etc
        { c''4^\markup \bolditalic "macro" }"""
    )
    assert (mark.text, mark.bold, mark.italic) == ("macro", True, True)


def test_the_definition_is_not_taken_for_words_under_the_music():
    document = parse(r"""\markup red = \markup \with-color #red \etc  { c''1 }""")
    assert document.score.paragraphs == ()
    assert not [d for d in document.diagnostics if d.severity is Severity.ERROR]


def test_commands_of_ones_own_may_call_each_other_and_carry_words():
    marks = _marks(
        r"""\markup loud = \markup \bold \fontsize #2 \etc
        \markup louder = \markup \loud \with-color #red \etc
        \markup tempoI = \markup \italic "Tempo I"
        { c''4^\markup \louder "forte" d''^\markup \tempoI }"""
    )
    forte, tempo = marks
    assert (forte.text, forte.bold, forte.size, forte.colour) == ("forte", True, 2.0, "#ff0000")
    assert (tempo.text, tempo.italic) == ("Tempo I", True)


def test_a_markup_function_kept_in_a_variable_is_read_the_same_way():
    (mark,) = _marks(r"""boxed = \markup \box \etc  { c''4^\markup \boxed "A" }""")
    assert (mark.text, mark.boxed) == ("A", True)


def test_a_command_that_calls_itself_is_read_only_so_deep():
    (mark,) = _marks(r"""\markup again = \markup \again \etc  { c''4^\markup \again "x" }""")
    assert mark.text == "x"


def test_a_definition_used_in_the_words_under_the_music():
    document = parse(
        r"""\markup headline = \markup \bold \fontsize #3 \etc
        { c''1 }
        \markup \headline "Coda" """
    )
    (paragraph,) = document.score.paragraphs
    assert (paragraph.text, paragraph.bold, paragraph.size) == ("Coda", True, 3.0)


def _left_out(text: str) -> list[str]:
    return [p["message"] for p in _problems(parse(text), left_out=True)]


def test_check_lists_markup_commands_whose_effect_is_not_drawn():
    found = _left_out(
        r"""{ c''4^\markup \raise #1 "ascending" d''^\markup { a \hspace #2 b }
        e''^\markup \bold \fontsize #2 "drawn" }"""
    )
    assert any("\\raise" in message for message in found)
    assert any("\\hspace" in message for message in found)
    assert not any("\\bold" in message or "\\fontsize" in message for message in found)


def test_check_lists_a_markup_command_made_in_scheme_once_and_not_ones_own():
    text = r"""#(define-markup-command (shout layout props text) (markup?)
       (interpret-markup layout props (markup #:bold text)))
    \markup quiet = \markup \italic \etc
    { c''4^\markup \shout "a" d''^\markup \shout "b" e''^\markup \quiet "c" }"""
    found = _left_out(text)
    assert sum("\\shout" in message for message in found) == 2  # each call, where it stands
    assert not any("\\quiet" in message for message in found)
    assert not _problems(parse(text))  # notes only: the check still passes


def test_the_gaps_score_reads_without_errors(tmp_path: Path):
    score = tmp_path / "gaps.ly"
    score.write_text(
        r"""\markup bolditalic = \markup \bold \italic \etc
        { c''4^\markup \bolditalic "macro" }""",
        encoding="utf-8",
    )
    document = parse(score.read_text(encoding="utf-8"))
    assert [d for d in document.diagnostics if d.severity is Severity.ERROR] == []


def test_a_markup_of_space_alone_ends_before_what_follows():
    document = parse(
        r"""\markup \vspace #2.55
        right = \relative c' { c4 d e f }
        \score { \right }"""
    )
    notes = [n.pitch.name() for e in document.score.events() for n in e.notes]
    assert notes == ["C4", "D4", "E4", "F4"]
    assert not any("right" in paragraph.text for paragraph in document.score.paragraphs)


@pytest.mark.parametrize(
    ("written", "sign"),
    [
        (r"\note {4} #1", "\u2669"),
        (r"\note { 4. } #UP", "\u2669."),
        (r'\note #"2" #1', "\U0001d157\U0001d165"),
        (r"\note {\breve} #UP", "\U0001d15c"),
        (r"\note-by-number #3 #1 #UP", "\u266a."),
        (r"\note-by-number #2 #99999999 #UP", "\u2669"),
    ],
)
def test_the_note_of_a_metronome_mark_in_a_markup_keeps_its_value(written, sign):
    """And what follows the markup is read: LilyPond writes that duration in braces of its own."""
    document = parse(f"{{ c''4^\\markup {{ {written} = 60 }} d''2. }}")
    notes = [note.pitch.name() for event in document.score.events() for note in event.notes]
    assert notes == ["C5", "D5"]
    (mark,) = document.score.staves[0].voices[0].events[0].texts
    assert mark.text == f"{sign} = 60"
