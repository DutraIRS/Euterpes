r"""The lines of a page's header or footer, read from its markup."""

import pytest

from euterpes.core.lilypond import parse


def _score(footer):
    return parse(rf"\paper {{ oddFooterMarkup = \markup {footer} }} \score {{ {{ c'1 }} }}").score


def _lines(footer):
    return [(line.text, line.side, line.beside) for line in _score(footer).footer]


@pytest.mark.parametrize(
    ("footer", "lines"),
    [
        (r'\fill-line { "a" "b" "c" }', [("a", "left", 0), ("b", "center", 1), ("c", "right", 1)]),
        (r'\fill-line { \line { "a" "b" } }', [("a b", "center", 0)]),
        (
            r'\fill-line { \line { "a" "b" } \line { "c" } "d" }',
            [("a b", "left", 0), ("c", "center", 1), ("d", "right", 1)],
        ),
        (r'\fill-line { "" \line { "c" } }', [("c", "right", 0)]),
        (
            r'\fill-line { \combine \line { "a" } \line { "b" } "" "c" }',
            [("a", "left", 0), ("b", "left", 1), ("c", "right", 1)],
        ),
        (
            r'\fill-line { \combine \combine \line { "a" } \line { "b" } \line { "c" }'
            r' \line { "d" } }',
            [("a", "left", 0), ("b", "left", 1), ("c", "left", 1), ("d", "right", 1)],
        ),
        (
            r'\fill-line { \combine \line { "a" } \combine \line { "b" } \line { "c" }'
            r' \line { "d" } }',
            [("a", "left", 0), ("b", "left", 1), ("c", "left", 1), ("d", "right", 1)],
        ),
    ],
)
def test_the_items_of_a_row_stand_across_the_page(footer, lines):
    assert _lines(footer) == [(text, side, bool(beside)) for text, side, beside in lines]


def test_each_item_keeps_its_own_size_style_and_indent():
    footer = (
        r'\fill-line { \combine \line { \hspace #3 \fontsize #-1 \bold "a" }'
        r' \line { \hspace #12.5 \fontsize #2 \italic "b" } \line { "c" } "" }'
    )
    assert [(line.indent, line.size, line.style) for line in _score(footer).footer] == [
        (3, -1, "bold"),
        (12.5, 2, "italic"),
        (0, 0, ""),
    ]


def test_rows_of_items_stand_as_far_apart_as_their_column_says():
    row = r'\fill-line { \line { "a" } \line { "b" } }'
    footer = _score(rf"\override #'(baseline-skip . 2) \column {{ {row} {row} {row} }}").footer
    assert [(line.gap, line.beside) for line in footer] == [
        (0, False),
        (0, True),
        (2, False),
        (0, True),
        (2, False),
        (0, True),
    ]


@pytest.mark.parametrize(
    ("header", "place"),
    [
        (r'\fill-line { \line { "a" } NUMBER "" }', "top-center"),
        (r'\fill-line { \line { "a" } NUMBER }', "top-right"),
        (r'\fill-line { "" \line { "- " NUMBER " -" } }', "top-right"),
        (r"\line { NUMBER }", "top-center"),
    ],
)
def test_the_page_number_is_found_beside_items_of_several_words(header, place):
    header = header.replace("NUMBER", r"\fromproperty #'page:page-number-string")
    text = rf"\paper {{ oddHeaderMarkup = \markup {header} }} \score {{ {{ c'1 }} }}"
    assert parse(text).score.page_number_place == place


def _runs(footer):
    (line,) = _score(footer).footer
    return line.text, [
        (run.text, run.size, run.style, run.gap, run.word_space) for run in line.runs
    ]


def test_a_line_of_pieces_keeps_how_each_is_set():
    line = r'\concat { \fontsize #-1 "from " \fontsize #-3 "www." \bold "Name" "s" }'
    said = [("from ", -1, "", 0, 0), ("www.", -3, "", 0, 0), ("Name", 0, "bold", 0, 0)]
    for footer in (line, rf'\fill-line {{ "" {line} "" }}', rf"\column {{ {line} }}"):
        assert _runs(footer) == ("from www.Names", [*said, ("s", 0, "", 0, 0)])


def test_pieces_set_alike_are_one_and_a_line_of_one_has_none():
    footer = r'\concat { "Sheet " "music" }'
    assert [(line.text, line.runs) for line in _score(footer).footer] == [("Sheet music", ())]
    footer = r'\line { \bold "Sheet" \bold "music" }'
    assert [(line.text, line.style, line.runs) for line in _score(footer).footer] == [
        ("Sheet music", "bold", ())
    ]


def test_the_words_of_a_line_have_each_their_own_look():
    assert _runs(r'\line { \bold "Sheet" "music" \italic "now" }') == (
        "Sheet music now",
        [("Sheet ", 0, "bold", 0, 0), ("music ", 0, "", 0, 0), ("now", 0, "italic", 0, 0)],
    )


def test_the_room_before_a_piece():
    """LilyPond 2.26 adds it to the word space of a line, which a \\concat has not."""
    assert _runs(r'\concat { "a" \hspace #0.3 "b" \hspace #1 "c" }') == (
        "a b c",
        [("a", 0, "", 0, 0), ("b", 0, "", 0.3, 0), ("c", 0, "", 1, 0)],
    )
    assert _runs(r'\line { "a" \hspace #1 "b" }')[1] == [("a", 0, "", 0, 0), ("b", 0, "", 1.6, 0)]
    assert _runs(r'\line { "a" \hspace #-0.5 "b" }')[1][1] == ("b", 0, "", 0.1, 0)
    assert _runs(r'\concat { "a" \hspace #1 \line { "b" "c" } }')[1] == [
        ("a", 0, "", 0, 0),
        ("b c", 0, "", 1, 0),
    ]


def test_the_word_space_of_a_line():
    """As LilyPond 2.26 has it: a size asked for after it makes it grow."""
    space = r"\override #'(word-space . 0.6)"
    assert _runs(rf"\fontsize #-3 {space} \line {{ This sheet music }}") == (
        "This sheet music",
        [("This sheet music", -3, "", 0, 0.6)],
    )
    ((_, size, _, _, room),) = _runs(rf"{space} \fontsize #-3 \line {{ This sheet music }}")[1]
    assert (size, round(room, 3)) == (-3, 0.424)


def test_words_without_quotes_are_words_of_the_line():
    footer = (
        r"\fill-line { \line { Sheet music, (2007) \bold http://a.org/b-c 4.0 } \italic { No. 3 } }"
    )
    assert [(line.text, line.style, line.side) for line in _score(footer).footer] == [
        ("Sheet music, (2007) http://a.org/b-c 4.0", "", "left"),
        ("No. 3", "italic", "right"),
    ]
    assert _lines(r"\line { \fontsize -2 Small \hspace 2 print }")[0][0] == "Small print"


def test_a_block_sets_all_its_lines():
    footer = (
        r'\fontsize #-2 \bold \column { "a" \fontsize #-1 \line { "b" } \fill-line { "c" "" } }'
    )
    assert [(line.text, line.size, line.style) for line in _score(footer).footer] == [
        ("a", -2, "bold"),
        ("b", -3, "bold"),
        ("c", -2, "bold"),
    ]


def test_what_stands_after_the_markup_is_no_part_of_it():
    text = r"\paper { oddFooterMarkup = \markup \line { Foot } top-margin = 10 } { c'1 }"
    assert [line.text for line in parse(text).score.footer] == ["Foot"]


def test_a_string_can_have_another_text_over_it():
    footer = r'\fill-line { \combine "a" \line { \hspace #9 "b" } \line { "c" } "" }'
    assert [(line.text, line.indent, line.side) for line in _score(footer).footer] == [
        ("a", 0, "left"),
        ("b", 9, "left"),
        ("c", 0, "center"),
    ]


@pytest.mark.parametrize("blank", [r'\column { " " }', r'\line { " " }', '" "'])
def test_a_page_head_of_nothing_but_a_space_prints_nothing(blank):
    text = rf"\paper {{ oddHeaderMarkup = \markup \fill-line {{ {blank} }} }} {{ c'1 }}"
    assert not "".join(line.text for line in parse(text).score.head).strip()
