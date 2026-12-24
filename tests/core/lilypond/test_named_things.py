r"""What a name can be given, and what LilyPond's functions take: none of it is lost music.

Every expected note and its time is what LilyPond 2.26 plays for the same file.
"""

from fractions import Fraction
from itertools import pairwise

import pytest

from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.document import book
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline


def played(text):
    """The notes of the file's first score: when each begins, in quarters, and its number."""
    score = parse(text).score
    return [(note.start, note.pitch) for note in performance(score, Timeline(score))]


def in_quarters(*pitches):
    return list(enumerate(pitches))


def problems(text):
    return [d.text() for d in parse(text).diagnostics if d.severity is not Severity.INFO]


FOUR = in_quarters(60, 62, 64, 65)


@pytest.mark.parametrize(
    "value",
    [
        r'\once \override TextSpanner.bound-details.left.text = "rit."',
        r"\override TextSpanner.color = #red",
        r"\once \set fontSize = 2",
        r"\unset fontSize",
        r"\revert Stem.color",
        r"\once \omit Stem",
        r"\tweak color #red \p",
        r"-\tweak color #red -.",
        r"\staccato",
        r'^\markup { "a" }',
        r"\stemUp",
        r'\tempo "Adagio" 4 = 60',
        r"\shape #'((0 . 0) (0 . 1) (0 . 1) (0 . 0)) Slur",
    ],
)
def test_a_name_given_a_setting_or_a_mark_makes_no_score_of_its_own(value):
    text = f"x = {value}\n" r"\score { \new Staff { c'4 d' e' f' } }"
    assert played(text) == FOUR
    assert len(book(text)) == 1
    assert problems(text) == []


@pytest.mark.parametrize(
    "value",
    [
        "5",
        "-5",
        "5.5",
        r"-5.5\mm",
        r"2 * 3\cm - 1",
        "3/4",
        "Piano",
        '"Piano"',
        "##t",
        "#'(1 2 3)",
        "$(ly:make-pitch 0 0 0)",
        r'\markup { \bold "c4" }',
        r"\lyricmode { a b c d }",
        r"\layout { indent = 0\mm }",
        r'\header { title = "t" }',
        r'\with { instrumentName = "V" }',
        r"\score { \new Staff { g'4 a' } }",
    ],
)
def test_a_name_given_no_music_costs_none(value):
    text = f"x = {value}\n" r"\score { \new Staff { c'4 d' e' f' } }"
    assert played(text) == FOUR
    assert len(book(text)) == 1
    assert problems(text) == []


def test_a_note_given_to_a_name_keeps_what_is_said_of_it():
    text = r"x = \tweak color #red c'4 \new Staff { \x d' e' f' }"
    assert played(text) == FOUR


def test_a_name_given_another_thing_stands_for_that_alone():
    assert played(r"x = \p x = { d'4 e' } { c'4 \x f' }") == FOUR
    marked = parse(r"x = { c'4 } x = \p { c'4\x }").score
    assert [event.dynamic for event in marked.events()] == ["p"]


def test_a_mark_with_a_look_of_its_own_is_kept_in_a_name_as_the_mark():
    marked = parse(r"x = \tweak color #red -. { c'4\x d' }")
    assert [event.articulations for event in marked.score.events()] == [("staccato",), ()]
    assert problems(marked.text) == []


def test_what_follows_a_command_not_known_is_part_of_the_value_not_a_score():
    text = r"""x = \someFunction "a" { g'4 a' } \score { \new Staff { c'4 d' e' f' } }"""
    assert played(text) == FOUR
    assert len(book(text)) == 1


def test_a_setting_outside_every_score_makes_none():
    assert played(r"\stemUp \new Staff { c'4 d' e' f' }") == FOUR


@pytest.mark.parametrize(
    ("given", "called"),
    [
        ("my-tune", r"\my-tune"),
        ('"my-tune"', r"\my-tune"),
        ('"my-tune"', r'\"my-tune"'),
        ('"tune 1"', r'\"tune 1"'),
        ("violin.first", r"\violin.first"),
        ("violin.1", r"\violin.1"),
    ],
)
def test_a_name_may_have_parts_or_be_in_quotes(given, called):
    text = f"{given} = {{ c'4 d' }}\n" r"\new Staff { " + called + " e' f' }"
    assert played(text) == FOUR
    assert problems(text) == []


def test_two_names_with_one_first_part_are_two():
    text = r"v.first = { c'4 d' } v.second = { e' f' } { \v.first \v.second }"
    assert played(text) == FOUR


@pytest.mark.parametrize(
    ("block", "score"),
    [
        (r"\score { \new Staff { c'4 d' e' f' } }", r"\x"),
        (r"\layout { \context { \Score \omit BarNumber } }", r"\score { { c'4 d' e' f' } \x }"),
        (r'\header { title = "Named" }', r"\x { c'4 d' e' f' }"),
        (r'\with { instrumentName = "Viola" }', r"\new Staff \with \x { c'4 d' e' f' }"),
    ],
    ids=["score", "layout", "header", "with"],
)
def test_a_block_given_to_a_name_is_read_where_the_name_is_written(block, score):
    text = f"x = {block}\n{score}"
    assert played(text) == FOUR
    assert problems(text) == []


def test_a_named_with_block_and_a_named_header_say_what_they_would_in_place():
    named = parse(r"""x = \with { instrumentName = "Viola" } h = \header { title = "Named" }
        \h \new Staff \with { \x } { c'4 }""")
    assert dict(named.score.header)["title"] == "Named"
    assert named.score.staves[0].instrument == "Viola"


def test_a_named_block_may_be_among_others_in_a_block():
    named = parse(r"""x = \with { instrumentName = "V" } y = \with { \x shortInstrumentName = "W" }
        t = \header { title = "T" } l = \layout { indent = 7\mm }
        \header { composer = "C" \t }
        \score { \new Staff \with { fontSize = 1 \y } { c'4 } \layout { \l } }""")
    assert dict(named.score.header) == {"title": "T", "composer": "C"}
    assert (named.score.staves[0].instrument, named.score.staves[0].short_instrument) == ("V", "W")
    assert named.score.indents_mm[0] == pytest.approx(7)
    assert named.diagnostics == ()


def test_names_that_double_and_double_end():
    names = [f"x{letter}" for letter in "abcdefghijklmnopqrstuvwxyz"]
    doubled = [rf"{name} = \with {{ \{last} \{last} }}" for last, name in pairwise(names)]
    first = r'xa = \with { instrumentName = "V" }'
    text = "\n".join([first, *doubled, r"\new Staff \with \xz { c'4 d' e' f' }"])
    assert played(text) == FOUR
    assert parse(text).score.staves[0].instrument == ""  # none is written out any more


def test_a_block_that_holds_its_own_name_ends():
    assert book(r"x = \score { \x } \x { c'4 d' e' f' }")


@pytest.mark.parametrize(
    "music",
    [
        r"c'4 \footnote #'(1 . 2) \markup { c4 } Stem d' e' f'",
        r"""c'4 \footnote "*" #'(1 . 2) "words" d' e' f'""",
        r"""c'4 \footnote "*" #'(1 . 2) "words" Stem d' e' f'""",
        r"""c'4 d'\footnote "*" #'(1 . 2) "words" -. e' f'""",
        r"c'4 \parenthesize d' e' f'",
        r"c'4 d' \tweak color #red e' f'",
        r"c'4 \offset positions #'(1 . 1) Beam d' e' f'",
        r"c'4 \shape #'((0 . 0) (0 . 1) (0 . 1) (0 . 0)) Slur d'( e') f'",
        r"c'4 d'\bendAfter #-4 e' f'",
        r"c'4 d'\bendAfter -4 e' f'",
        r"""c'4 d'-\finger "5-4" e' f'""",
        r"c'4 \once { d' } e' f'",
        r"c'4 \single \omit Stem d' e' f'",
        r"c'4 \magnifyMusic 0.63 { d' e' } f'",
        r"c'4 \crossStaff { d' e' } f'",
        r"c'4 \undo \omit Staff.TimeSignature d' e' f'",
        r"c'4 \applyContext #(lambda (x) x) d' e' f'",
        r"c'4 \void { g' a' } d' e' f'",
        r"c'4 \label #'here d' e' f'",
        r"\autochange { c'4 d' e' f' }",
        r"\autoChange d' { c'4 d' e' f' }",
        r"c'4 \overrideTimeSignatureSettings 4/4 1/4 1,1,1,1 #'() d' e' f'",
        r"c'4 \set Timing.beatStructure = 1,1,2 d' e' f'",
    ],
)
def test_a_function_not_followed_takes_what_it_takes_and_leaves_the_notes(music):
    text = r"\new Staff { " + music + " }"
    assert played(text) == FOUR
    assert problems(text) == []


def test_the_second_note_of_a_pitched_trill_is_not_a_note_of_the_music():
    score = parse(r"{ \pitchedTrill c'2\startTrillSpan d' e'2\stopTrillSpan }").score
    heads = [(event.length, note.pitch.midi) for event in score.events() for note in event.notes]
    assert heads == [(Fraction(1, 2), 60), (Fraction(1, 2), 64)]


def test_a_function_inside_a_chord_leaves_every_note_of_it():
    text = r"{ <c' \parenthesize e' \tweak color #red g'>4 <\single \omit NoteHead c' e'>4 }"
    assert played(text) == [(0, n) for n in (60, 64, 67)] + [(1, n) for n in (60, 64)]
    assert problems(text) == []


def test_undo_turns_a_setting_round():
    rests = parse(r"{ \omit Rest r4 \undo \omit Rest r4 c'2 }").score.events()
    assert [event.hidden for event in rests] == [True, False, False]


def test_a_finger_may_be_any_words():
    score = parse(r"""{ c'4-\finger "5-4" d'\finger "2" }""").score
    first, second = score.events()
    assert [text.text for text in first.texts] == ["5-4"]
    assert [note.finger for note in second.notes] == [2]


def test_what_a_function_after_a_note_is_about_may_be_a_mark_of_the_note():
    score = parse(r"""{ c'4\footnote "*" #'(1 . 2) "words" -. d'\parenthesize -> e' }""").score
    assert [event.articulations for event in score.events()] == [("staccato",), ("accent",), ()]


def test_music_kept_in_a_name_after_a_function_is_not_taken_for_a_mark():
    assert played(r"x = { d'4 e' } { c'4 \parenthesize \x f' }") == FOUR
