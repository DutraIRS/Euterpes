"""The sheet a page was set on: where its margins end, by what is drawn."""

import pytest

from euterpes.core.importers.partwise import MarginLine, Margins, Sheet
from euterpes.core.reading.page import Box, Page, Stroke, Word
from euterpes.core.reading.sheet import sheet_of, standing_on_words
from euterpes.core.reading.staves import find_systems


def _word(text, left, right, bottom):
    return Word(text, Box(left, bottom - 2.7, right, bottom), 11.0, "C059-Roman")


def _sheet(*words, left=30.0, right=190.0, tops=(80, 110)):
    staves = tuple(
        Stroke("ML", ((left, top + n * 1.75), (right, top + n * 1.75)), width=0.18)
        for top in tops
        for n in range(5)
    )
    page = Page(0, 210, 297, (), words, strokes=staves)
    return sheet_of([(page, find_systems(page))])


TITLE = _word("Song", 95, 115, 20)


def test_the_staves_reach_the_margins_where_a_centred_line_has_their_middle():
    middle = _word("Song", 100, 120, 20)
    assert _sheet(middle, _word("Free music for all", 20, 190, 280)).margins[2:] == (30, 20)


def test_indented_lines_leave_the_margins_to_the_words():
    """The title's middle is the page's, and the footer's; the staff's is further right."""
    assert _sheet(TITLE, _word("Free music for all", 20, 190, 280)).margins[2:] == (20, 20)
    assert _sheet(TITLE, _word("Free", 24, 30, 280)).margins[2:] == (30, 20), "not their middle"


@pytest.mark.parametrize(
    ("place", "margin"),
    [("", 12.0), ("top-right", 12.0), ("bottom-right", 9.0)],
)
def test_the_bottom_margin_ends_where_the_letters_of_the_footer_do(place, margin):
    """A frame around them, drawn lower, is no part of it; a page's number may stand lower."""
    sheet = Sheet(210.0, 297.0, 1.75, (10.0, 9.0, 20.0, 20.0))
    lines = (
        MarginLine("foot", "over", "left", base=280),
        MarginLine("foot", "one", "left", base=285),
    )
    head = MarginLine("head", "one", "left", base=290)
    found = standing_on_words(sheet, Margins((*lines, head), 1, place))
    assert found.margins == pytest.approx((10.0, margin, 20.0, 20.0), abs=0.01)
    assert standing_on_words(sheet, Margins(())) == sheet
