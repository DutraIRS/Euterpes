"""Words typed above a note are kept as typed, and a tremolo between notes loses nothing."""

from __future__ import annotations

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import EditError, set_text_mark, toggle_text_mark
from euterpes.core.lilypond.syntax import Severity
from euterpes.core.lilypond.twin_edits import span_twin

PLAIN = "{ c'4 d' e' f' }"


def _marked(text: str, words: str) -> str:
    document = parse(text)
    first = next(iter(document.score.events()))
    return set_text_mark(document, first.id, words).apply(text)


def _shown(text: str) -> list[str]:
    document = parse(text)
    assert not [d for d in document.diagnostics if d.severity is Severity.ERROR]
    return [mark.text for mark in next(iter(document.score.events())).texts]


@pytest.mark.parametrize(
    "words",
    ["F#m7", "C#", "Bb/F#", "#t", "$x", "{x}", "a\\b", "100%", 'say "hi"', "}", "{", "dolce"],
)
def test_words_are_shown_as_typed_and_can_be_changed_and_taken_away(words):
    marked = _marked(PLAIN, words)
    assert _shown(marked) == [words]
    assert _shown(_marked(marked, "Am7")) == ["Am7"]
    again = toggle_text_mark(parse(marked), 0, words)
    assert again.apply(marked) == PLAIN


def test_plain_words_are_written_bare_and_markup_is_left_to_work():
    assert _marked(PLAIN, "Am7") == "{ c'4-\\markup { Am7 } d' e' f' }"
    assert _marked(PLAIN, "\\italic dolce") == "{ c'4-\\markup { \\italic dolce } d' e' f' }"


@pytest.mark.parametrize(
    "written",
    ['-\\markup \\italic "dolce"', "-\\markup dolce", "-\\markup \\with-color #red D.C."],
)
def test_words_written_without_braces_are_changed_without_touching_later_music(written):
    before = "{ c'4" + written + " d' \\repeat volta 2 { e' f' } }"
    assert _marked(before, "").endswith(" d' \\repeat volta 2 { e' f' } }")
    assert _marked(before, "") == "{ c'4 d' \\repeat volta 2 { e' f' } }"
    changed = _marked(before, "rit.")
    assert changed.endswith("{ rit. } d' \\repeat volta 2 { e' f' } }")
    assert _shown(changed) == ["rit."]


@pytest.mark.parametrize(
    "music", ["c'4( e')", "c'8[ e']", "c'8 [ e' ]", "c'4 ( e' )", "c'4\\p e'-.", "<c' e'>4 g'"]
)
def test_a_tremolo_takes_notes_with_their_slurs_beams_and_marks(music):
    first = "{ " + music + " g'2 }"
    assert "\\repeat tremolo" in _tremolo(first)


def _tremolo(text: str) -> str:
    document = parse(text)
    ids = [event.id for event in document.score.events()][:2]
    return span_twin(document, ids).apply(text)


@pytest.mark.parametrize(
    "between", ["\\clef bass", "\\key g \\major", "\\tempo 4 = 90", '\\bar "||"', "|"]
)
def test_a_tremolo_over_something_written_between_the_notes_is_refused(between):
    with pytest.raises(EditError):
        _tremolo("{ c'4 " + between + " e' g'2 }")


def test_a_tremolo_across_a_repeat_brace_is_refused():
    with pytest.raises(EditError):
        _tremolo("{ \\repeat volta 2 { c'4 } e'4 g'2 }")


def test_a_comment_between_the_notes_of_a_tremolo_is_kept():
    made = _tremolo("{ c'4 % the first\n  e'4 g'2 }")
    assert "% the first\n" in made
    assert "\\repeat tremolo 4 { c'16 e' }" in made
    assert [e.tremolo_pair for e in parse(made).score.events()] == [1, 2, 0]
