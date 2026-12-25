r"""Lyrics with more in them than words: repeats, second lines, tuplets, settings.

Each syllable and the note it is sung on are what LilyPond 2.26 puts in the MIDI of the file.
"""

from itertools import pairwise

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.lyric_edits import set_syllable
from euterpes.core.lilypond.note_edits import EditError

EIGHT = r"\new Staff { c'4 d' e' f' g' a' b' c'' }"


def sung(text):
    """What is sung on each note, note by note, a slash between the lines."""
    events = [event for event in parse(text).score.events() if event.notes]
    return " ".join("/".join(each.text for each in event.lyrics) or "." for event in events)


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        (r"\repeat unfold 3 { a b } c d", "a b a b a b c d"),
        (r"\repeat unfold 2 { a b } \alternative { { c } { d } } e", "a b c a b d e ."),
        (r"\repeat unfold 3 { a } \alternative { { b } { c } } d", "a b a b a c d ."),
        (r"\repeat unfold 2 { a \repeat unfold 2 { b } } c", "a b b a b b c ."),
        (r"\repeat unfold 3 _ a \repeat unfold 2 { \skip 4 } b", ". . . a . . b ."),
        (r"\repeat unfold 4 \skip 1 a b", ". . . . a b . ."),
        (r"\repeat volta 2 { a b } \alternative { { c } { d } } e", "a b c d e . . ."),
        (r"\repeat volta 2 { a \alternative { { b } { c } } } d", "a b c d . . . ."),
        (r"\time 4/4 a b \bar \"|\" c \break d", "a b c d . . . ."),
        (r"\markup { \italic one } two \markup \bold three", "one two three . . . . ."),
        (r"a << { b c } \new Lyrics { x y } >> d", "a b/x c/y d . . . ."),
        (r"a << { b c } \new Lyrics { x y } >> d << e \new Lyrics z >> f", "a b/x c/y d e/z f . ."),
        (r"<< { a b } \new Lyrics = \"two\" \with { x = 1 } { x y z } >> c", "a/x b/y z c . . . ."),
        (r"<< \new Lyrics { a b } \new Lyrics { x y } >> c", "a/x b/y c . . . . ."),
        (r"a << \new Lyrics { x } { b } >> c", "a b/x c . . . . ."),
        (r"a b \new Lyrics { x } c", "a b x c . . . ."),
    ],
)
def test_the_words_go_to_the_notes_lilypond_gives_them(words, expected):
    words = words.replace(r"\"", '"')
    assert sung(EIGHT + r" \addlyrics { " + words + " }") == expected
    named = r"<< \new Voice = v { c'4 d' e' f' g' a' b' c'' } \new Lyrics \lyricsto v \words >>"
    assert sung(r"words = \lyricmode { " + words + " }\n" + named) == expected


def test_a_word_repeated_ends_at_the_brace():
    assert sung(EIGHT + r" \addlyrics {\repeat unfold 2 a}") == "a a . . . . . ."


def test_hyphens_and_lines_are_repeated_with_their_words():
    (line,) = parse(EIGHT + r" \addlyrics { \repeat unfold 2 { a -- b __ } }").score.lyrics
    found = [(each.text, each.hyphen, each.extender) for each in line.syllables if each]
    assert found == [("a", True, False), ("b", False, True)] * 2


SLURRED = r"\new Staff { c'4( d') e'( f') g'( a') b' c'' }"


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        (r"a b c d e", "a . b . c . d e"),
        (r"\set ignoreMelismata = ##t a -- b c d", "a b c d . . . ."),
        (r"a \set ignoreMelismata = ##t b c \unset ignoreMelismata d e", "a . b c d . e ."),
        (r"\set ignoreMelismata = ##t a b \set ignoreMelismata = ##f c d", "a b c . d . . ."),
        (r"\set stanza = \"1.\" a b", "a . b . . . . ."),
    ],
)
def test_a_line_may_give_the_notes_of_a_slur_words_of_their_own(words, expected):
    assert sung(SLURRED + r" \addlyrics { " + words.replace(r"\"", '"') + " }") == expected


@pytest.mark.parametrize(
    "notes",
    [
        r"c'8( \grace { d'16( e') } c'8) d' e' f'2",
        r"\autoBeamOff c'8[ \grace { d'16[ e'] } c'8] d' e' f'2",
    ],
)
def test_the_end_of_a_slur_or_a_beam_of_grace_notes_ends_what_a_syllable_is_held_over(notes):
    text = r"\new Staff { " + notes + r" } \addlyrics { a b c d e }"
    assert [each for each in sung(text).split() if each != "."] == ["a", "b", "c", "d", "e"]


def test_a_grace_note_without_a_slur_of_its_own_ends_nothing():
    text = r"\new Staff { c'8( \grace d'16 c'8) d' e' f'2 } \addlyrics { a b c d }"
    assert sung(text) == "a . . b c d"


def test_words_with_lengths_are_as_much_shorter_as_their_tuplet_says():
    music = r"\new Staff { \tuplet 3/2 4 { c'8 d' e' f' g' a' } b'4 c'' }"
    words = r"\new Lyrics \lyricmode { \tuplet 3/2 4 { a8 b c } \times 2/3 { d8 e f } g4 h }"
    assert sung(f"<< {music} {words} >>") == "a b c d e f g h"


def test_repeats_of_repeats_do_not_grow_past_all_bounds():
    words = r"\repeat unfold 1000 { " * 5 + "a" + " }" * 5
    (line,) = parse(EIGHT + r" \addlyrics { " + words + " }").score.lyrics
    assert [each.text for each in line.syllables if each] == ["a"] * 8


def test_names_of_names_do_not_grow_past_all_bounds():
    letters = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMN"
    names = [r"wa = \lyricmode { x }"]
    names += [f"w{b} = \\lyricmode {{ \\w{a} \\w{a} }}" for a, b in pairwise(letters)]
    assert sung("\n".join([*names, EIGHT, r"\addlyrics { \wN }"])) == " ".join("x" * 8)


def test_a_word_of_a_repeat_is_not_changed_for_one_of_its_notes():
    document = parse(EIGHT + r" \addlyrics { \repeat unfold 2 { a b } c }")
    first, *_rest, last = [event.id for event in document.score.events() if event.lyrics]
    with pytest.raises(EditError):
        set_syllable(document, first, "x")
    changed = set_syllable(document, last, "x").apply(document.text)
    assert changed == EIGHT + r" \addlyrics { \repeat unfold 2 { a b } x }"


def test_a_word_beside_others_is_changed_where_it_is_written():
    text = EIGHT + r" \addlyrics { a << { b c } \new Lyrics { x y } >> d }"
    document = parse(text)
    second = next(e.id for e in document.score.events() if e.lyrics and e.lyrics[0].text == "b")
    changed = set_syllable(document, second, "z", verse=1).apply(text)
    assert changed == text.replace("x y", "z y")
