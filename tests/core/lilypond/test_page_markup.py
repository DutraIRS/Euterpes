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
