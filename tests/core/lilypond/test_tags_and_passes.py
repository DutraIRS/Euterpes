r"""Music with tags, repeats written out, and endings that say which passes are theirs.

Every expected note and its time is what LilyPond 2.26 plays for the same file.
"""

import pytest

from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.bar_edits import delete_bars
from euterpes.core.lilypond.editing import staff_nodes
from euterpes.core.lilypond.lexer import significant, tokenize
from euterpes.core.lilypond.parser import parse_tokens
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline


def written(text):
    """The numbers of the notes on the page, in the order they stand in."""
    return [note.pitch.midi for event in parse(text).score.events() for note in event.notes]


def played(text):
    score = parse(text).score
    return [note.pitch for note in performance(score, Timeline(score))]


def problems(text):
    return [d.text() for d in parse(text).diagnostics if d.severity is not Severity.INFO]


TAGGED = r"m = { c'4 \tag #'a { d' } \tag #'b { e' } \tag #'c { a' } f' } "


@pytest.mark.parametrize(
    ("music", "pitches"),
    [
        (r"\m", [60, 62, 64, 69, 65]),
        (r"\keepWithTag #'a \m", [60, 62, 65]),
        (r"\keepWithTag a \m", [60, 62, 65]),
        (r"\keepWithTag #'(a b) \m", [60, 62, 64, 65]),
        (r"\keepWithTag a,b \m", [60, 62, 64, 65]),
        (r"\keepWithTag #'() \m", [60, 62, 64, 69, 65]),
        (r"\removeWithTag #'a \m", [60, 64, 69, 65]),
        (r"\removeWithTag #'(a c) \m", [60, 64, 65]),
        (r"\keepWithTag #'(a b) \removeWithTag #'b \m", [60, 62, 65]),
        (r"\pushToTag #'a g' \m", [60, 67, 62, 64, 69, 65]),
        (r"\appendToTag #'a g' \m", [60, 62, 67, 64, 69, 65]),
        (r"\removeWithTag #'c \appendToTag #'(a b) g' \m", [60, 62, 67, 64, 67, 65]),
    ],
)
def test_tags_choose_the_music_a_score_has(music, pitches):
    text = TAGGED + "{ " + music + " }"
    assert written(text) == pitches
    assert problems(text) == []


@pytest.mark.parametrize(
    ("command", "signs"),
    [
        (r"\pushToTag #'a ->", [(), ("accent",), ("accent",), ()]),
        (r"\appendToTag #'a -.", [(), ("staccato",), (), ()]),  # lost on a chord, as in 2.26
    ],
)
def test_a_sign_alone_goes_on_the_note_that_has_the_tag(command, signs):
    text = rf"{{ {command} {{ c'4 \tag #'a d' \tag #'a <e' g'> f' }} }}"
    assert [event.articulations for event in parse(text).score.events()] == signs
    assert problems(text) == []


def test_a_piece_with_two_tags_is_kept_by_either():
    text = r"{ \keepWithTag #'a { c'4 \tag #'(a b) d' \tag #'(b c) e' \tag #'c a' f' } }"
    assert written(text) == [60, 62, 65]


@pytest.mark.parametrize(
    ("kept", "pitches"), [("a", [60, 62, 69, 65]), ("c", [60, 62, 64, 69, 65])]
)
def test_to_keep_a_tag_leaves_the_tags_of_other_groups(kept, pitches):
    text = r"\tagGroup #'(a b) " + TAGGED + rf"{{ \keepWithTag #'{kept} \m }}"
    assert written(text) == pitches


def test_a_piece_left_out_of_a_relative_is_still_what_the_next_note_is_measured_from():
    inside = r"m = \relative c' { c4 \tag #'a { g' e' } d } { \removeWithTag #'a \m }"
    outside = r"m = { c4 \tag #'a { g' e' } d } \relative c' { \removeWithTag #'a \m }"
    assert written(inside) == [60, 74]
    assert written(outside) == [60, 62]


def test_a_staff_left_out_is_no_staff_of_the_score_nor_of_its_edits():
    text = r"""\removeWithTag #'x << \new Staff { c'4 } \tag #'x \new Staff { e'4 }
        \new Staff { g'4 } >>"""
    assert len(parse(text).score.staves) == 2
    assert [text[places[0].span.start :][:19] for places in staff_nodes(text)] == [
        r"\new Staff { c'4 } ",
        r"\new Staff { g'4 } ",
    ]


def test_a_tag_after_a_note_is_the_next_notes_and_not_a_mark():
    text = r"{ \removeWithTag #'a { c'4 \tag #'a d' e'-\tag #'a \f f'-\tag #'b \p } }"
    assert written(text) == [60, 64, 65]
    assert [event.dynamic for event in parse(text).score.events()] == ["", "", "p"]


def test_what_a_name_stands_for_is_chosen_from_once_however_often_it_is_used():
    text = r"m = { c'4 \tag #'a d' } { \removeWithTag #'a { \m \m } }"
    music = parse_tokens(significant(tokenize(text))).music
    first, second = music.items[0].body.items
    assert first is second
    assert len(first.items) == 1


@pytest.mark.parametrize(
    ("bar", "left"),
    [
        (0, r"{ \keepWithTag #'a { \tag #'b a'1 d'1 } \unfoldRepeats { e'1 } }"),
        (1, r"{ \keepWithTag #'a { c'1 \tag #'b a'1 } \unfoldRepeats { e'1 } }"),
    ],
)
def test_a_bar_of_music_chosen_by_its_tags_is_deleted_and_nothing_else_is_touched(bar, left):
    text = r"{ \keepWithTag #'a { c'1 \tag #'b a'1 d'1 } \unfoldRepeats { e'1 } }"
    assert delete_bars(parse(text), bar, bar).apply(text) == left


REPEATED = r"m = { \repeat volta 2 { c'4 d' } \alternative { { e' } { f' } } g' } "


def test_repeats_kept_in_a_name_are_written_out():
    text = REPEATED + r"\unfoldRepeats \m"
    assert written(text) == [60, 62, 64, 60, 62, 65, 67] == played(text)
    assert written(REPEATED + r"{ \m }") == [60, 62, 64, 65, 67]
    old = r"m = \repeat volta 2 { c'4 d' } \unfoldrepeats \m"
    assert written(old) == [60, 62, 60, 62]


def test_only_the_repeats_of_the_kinds_named_are_written_out():
    music = r"{ \repeat tremolo 4 { c'16 e' } \repeat volta 2 { g'4 } }"
    assert written(rf"\unfoldRepeats volta {music}") == [60, 64, 67, 67]
    assert written(rf"\unfoldRepeats #'(tremolo) {music}") == [60, 64] * 4 + [67]
    assert written(rf"\unfoldRepeats volta,tremolo {music}") == [60, 64] * 4 + [67, 67]
    assert written(rf"\unfoldRepeats {music}") == [60, 64] * 4 + [67, 67]


@pytest.mark.parametrize(
    ("music", "plain", "unfolded"),
    [
        (r"c'4 \volta 1 { d' } \volta 2 { e' f' }", [60, 62, 64, 65], [60, 62, 60, 64, 65]),
        (r"c'4 \unfolded { d' } e'", [60, 64], [60, 62, 64] * 2),
        (r"c'4 \volta #'() { d' } e'", [60, 62, 64], [60, 64] * 2),
    ],
)
def test_music_for_some_passes_is_only_in_those_that_are_written_out(music, plain, unfolded):
    assert written(rf"{{ \repeat volta 2 {{ {music} }} }}") == plain
    assert written(rf"\unfoldRepeats {{ \repeat volta 2 {{ {music} }} }}") == unfolded


def test_music_left_out_of_a_repeat_still_moves_the_octave_of_the_next_note():
    text = r"\relative c' { \repeat volta 2 { c4 \unfolded { g' e' } d } }"
    assert written(text) == [60, 74]


@pytest.mark.parametrize(
    "music",
    [
        r"\repeat volta 4 { c'4 } \alternative { \volta 1,3 { d' } \volta 2,4 { e' } } f'",
        r"\repeat volta 4 { c'4 \alternative { \volta 1,3 { d' } \volta 2,4 { e' } } } f'",
    ],
    ids=["after", "inside"],
)
def test_endings_are_played_and_labelled_for_the_passes_they_name(music):
    order = [60, 62, 60, 64, 60, 62, 60, 64, 65]
    assert played(f"{{ {music} }}") == order
    assert written(rf"\unfoldRepeats {{ {music} }}") == order
    score = parse(f"{{ {music} }}").score
    assert [volta.label for volta in score.voltas] == ["1., 3.", "2., 4."]


def test_endings_that_leave_a_pass_out_are_counted_as_usual():
    text = r"""{ \repeat volta 3 { c'4 } \alternative { \volta 1 { d' } \volta 3 { e' } } }"""
    assert played(text) == [60, 62, 60, 62, 60, 64]
