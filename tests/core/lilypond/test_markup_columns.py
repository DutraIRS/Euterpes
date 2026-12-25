r"""A ``\\column`` outside the music: its lines, and what is asked of them all."""

import pytest

from euterpes.core.lilypond import parse


def _paragraph(markup):
    (paragraph,) = parse(f"\\markup {markup}\n\\score {{ {{ c'1 }} }}").score.paragraphs
    return paragraph


@pytest.mark.parametrize(
    "column", ["\\column { %s }", "{ \\column { %s } }", "{ \\bold \\column { %s } }"]
)
def test_a_column_is_read_line_by_line_in_braces_of_its_own_too(column):
    paragraph = _paragraph(column % '"one two" "three"')
    assert paragraph.text == "one two\nthree"
    assert {bold for _italic, bold in paragraph.line_styles} == {"bold" in column}


def test_what_is_asked_of_a_column_is_asked_of_each_of_its_lines():
    paragraph = _paragraph('\\italic \\column { "one" \\bold "two" }')
    assert paragraph.line_styles == ((True, False), (True, True))


def test_a_column_with_words_beside_it_is_no_column_of_lines():
    assert "\n" not in _paragraph('{ \\column { "one" "two" } "beside" }').text
