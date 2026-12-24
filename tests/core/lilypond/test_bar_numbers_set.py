r"""``\set Score.currentBarNumber``: read, written back and printed as LilyPond 2.26 counts."""

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, Text, layout_score
from euterpes.core.exporters.musicxml import write_musicxml
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.importers.writing import write_score
from euterpes.core.lilypond import parse


def _numbers(score):
    return [bar.number for bar in score.bars]


@pytest.mark.parametrize(
    ("music", "expected"),
    [
        (r"c'2 c' | \set Score.currentBarNumber = #10 c'2 c' | c'1", [1, 10, 11]),
        (r"c'2 c' | \set Timing.currentBarNumber = 10 c'2 c' | c'1", [1, 10, 11]),
        (r"c'2 c' | c'2 \set Score.currentBarNumber = #10 c' | c'1", [1, 2, 11]),
        (r"\set Score.currentBarNumber = #5 \partial 4 c'4 | c'1 | c'1", [0, 5, 6]),
        (r"<< { c'1 | c'1 } { s1 | \set Score.currentBarNumber = #9 s1 } >> c'1", [1, 9, 10]),
    ],
)
def test_the_bars_count_on_from_the_number_set(music, expected):
    read = parse(f"{{ {music} }}")
    assert not read.diagnostics
    assert _numbers(read.score) == expected
    assert _numbers(parse(write_score(read.score)).score) == expected
    assert _numbers(read_musicxml(write_musicxml(read.score).encode())) == expected


def test_a_count_as_usual_sets_no_number():
    score = parse(r"{ \partial 4 c'4 | c'1 | \compressMMRests R1*3 | c'1 }").score
    assert "currentBarNumber" not in write_score(score)
    assert ' text="' not in write_musicxml(score)


def test_a_bar_that_a_line_break_cuts_keeps_its_number_through_a_file():
    score = parse(r"""{ c'1 | cis'2 \bar ".|:" \break cis' | cis'1 }""").score
    assert _numbers(score) == [1, 2, 2, 3]
    text = write_score(score)
    assert "currentBarNumber" not in text and _numbers(parse(text).score) == [1, 2, 2, 3]
    xml = write_musicxml(score)
    assert xml.count('implicit="yes"') == 1 and ' text="' not in xml
    assert _numbers(read_musicxml(xml.encode())) == [1, 2, 3], "no line breaks are written there"


def test_a_sharp_holds_for_the_rest_of_a_bar_that_a_line_break_cuts():
    score = parse(r"""{ c'1 | cis'2 \bar ".|:" \break cis' | cis'1 }""").score
    names = [
        item.name
        for system in layout_score(score, LayoutOptions(width=60.0)).systems
        for item in system.items
        if isinstance(item, Glyph) and item.name.startswith("accidental")
    ]
    assert len(names) == 2, "one in each bar"


def _over_the_lines(music):
    score = parse(f"{{ {music} }}").score
    texts = (
        item
        for system in layout_score(score, LayoutOptions(width=60.0)).systems
        for item in system.items
        if isinstance(item, Text) and item.text.isdigit()
    )
    return [text.text for text in texts]


def test_the_line_shows_the_number_set():
    music = r"c'1 | c'1 | \break \set Score.currentBarNumber = #20 c'1 | c'1 | \break c'1"
    assert _over_the_lines(music) == ["20", "22"]


def test_a_line_after_a_cadenza_that_filled_a_bar_has_no_number_of_its_own():
    music = r"""c'1 | \cadenzaOn c'4 d' e' f' g' \cadenzaOff \bar "|" \break c'1 | \break c'1"""
    assert _over_the_lines(music) == ["3"]
