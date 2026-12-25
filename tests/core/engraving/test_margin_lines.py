r"""The lines of a page's header or footer, as LilyPond sets them under one another.

The numbers are LilyPond 2.26's, read from its PDF in staff spaces over the lowest letters.
"""

import pytest

from euterpes.core.engraving.margin_lines import set_lines, with_number
from euterpes.core.lilypond import parse
from euterpes.core.model import FooterLine

SKIPS = r"""
  \if \on-first-page \fill-line { "" "Public Domain" "" }
  \if \on-last-page \override #'(baseline-skip . 2.2) \column {
    \fill-line { "" \fontsize #-1 "Sheet music from here, free" "" }
    \override #'(baseline-skip . 4.5) \column {
      \fill-line { "" \fontsize #-2 "Typeset by some one" "" }
      \fill-line { "left" \fontsize #-3 \italic "last row" "right" }
    }
  }
"""
PADDED = r"""
  \if \on-first-page \fill-line { "" "Public Domain" "" }
  \if \on-last-page \pad-markup #2 \override #'(baseline-skip . 2.2) \column {
    \fill-line { "" \fontsize #-1 "Sheet music from here" "" }
    \fill-line { "" \fontsize #-2 "Typeset by" "" }
  }
"""


def _footer(column):
    markup = "oddFooterMarkup = \\markup \\column {" + column + "}"
    return parse("\\paper { " + markup + " } { c'1 }").score.footer


def _over_the_margin(lines):
    found = set_lines(lines)
    return {text.text: round(found.foot - text.y, 2) for text in found.texts}


@pytest.mark.parametrize(
    ("column", "expected"),
    [
        (
            SKIPS,
            {
                "Public Domain": 10.08,
                "Sheet music from here, free": 7.09,
                "Typeset by some one": 4.92,
                "left": 0.42,
                "last row": 0.42,
                "right": 0.42,
            },
        ),
        (  # the padding is under the lines too, and over them
            PADDED,
            {"Public Domain": 7.98, "Sheet music from here": 4.52, "Typeset by": 2.35},
        ),
    ],
)
def test_the_lines_of_a_footer_stand_as_far_apart_as_lilypond_sets_them(column, expected):
    assert _over_the_margin(_footer(column)) == pytest.approx(expected, abs=0.07)


def test_lines_with_large_letters_stand_apart_enough_for_them():
    small, large = FooterLine("Abg"), FooterLine("Abg", size=6.0)
    near = set_lines([small, small]).texts[1].y
    assert near == 3.0
    assert set_lines([small, large]).texts[1].y == pytest.approx(3.7, abs=0.05)


def test_each_line_begins_at_its_side_of_the_page():
    lines = [FooterLine("in", indent=4.0), FooterLine("mid", "center"), FooterLine("end", "right")]
    texts = set_lines(lines, 10.0, 90.0).texts
    assert [(text.x, text.anchor.value) for text in texts] == [
        (14.0, "left"),
        (50.0, "centre"),
        (90.0, "right"),
    ]


def test_a_pages_number_stands_beside_the_last_line_with_room_at_its_side():
    lines = [FooterLine("one"), FooterLine("two", "right")]
    assert [(line.text, line.beside) for line in with_number(lines, "7", "right")] == [
        ("one", False),
        ("7", True),
        ("two", False),
    ]
    assert [(line.text, line.beside) for line in with_number(lines[1:], "7", "right")] == [
        ("two", False),
        ("7", False),
    ]
