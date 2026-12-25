"""How a file says its lyrics are set, from ``lyric-font`` and ``default-y`` to ``\\override``."""

from fractions import Fraction
from xml.etree import ElementTree

import pytest

from euterpes.core.importers import partwise
from euterpes.core.importers.lyric_looks import sung_under
from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.model import LyricLook
from euterpes.core.pitch import Pitch

SPACE = 1.75
PLAIN = 2.2 * SPACE * 72 / 25.4
"""LilyPond's size of plain words beside such staves, in points."""


def _read(lines, verses=1, sheet=True):
    sung = tuple((verse, "la", "single", False) for verse in range(1, verses + 1))
    note = partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),), lyrics=sung)
    bars = [partwise.Bar({"1": [note]}, time=(4, 4, ""), width=60.0) for _ in range(2)]
    bars[0].place = partwise.LinePlace(0.0, 60.0, None, ())
    part = partwise.Part(name="", staves=1, bars=bars)
    paper = partwise.Sheet(210.0, 297.0, SPACE, (10.0, 10.0, 20.0, 20.0)) if sheet else None
    dress = partwise.Dress(lyrics=lines)
    return read_musicxml(partwise.to_musicxml([part], {}, paper, dress)).lyric_look


@pytest.mark.parametrize(
    ("lines", "look"),
    [
        (partwise.LyricLines(PLAIN * 2 ** (1 / 6), under=(7.4,)), LyricLook()),
        (
            partwise.LyricLines(PLAIN * 2 ** (-1 / 6), italic=True, under=(8.5,)),
            LyricLook(-1.0, italic=True, under=6.5),
        ),
        (partwise.LyricLines(PLAIN * 2 ** (1 / 6), bold=True), LyricLook(bold=True)),
    ],
)
def test_syllables_look_as_the_page_prints_them(lines, look):
    assert _read(lines) == look


def test_the_verses_are_as_far_apart_as_the_page_has_them():
    size = PLAIN * 2 ** (1 / 6)
    assert _read(partwise.LyricLines(size, under=(7.5, 10.2)), 2) == LyricLook()
    uneven = partwise.LyricLines(size, under=(7.5, 10.3, 13.6, 16.9))
    assert _read(uneven, 4) == LyricLook(apart=3.3)


def test_a_file_that_says_nothing_of_its_lyrics_has_lilyponds():
    assert _read(None) == LyricLook()
    assert _read(partwise.LyricLines(9.0, under=(8.5,)), sheet=False) == LyricLook(under=6.5)


def test_a_verse_over_its_staff_says_nothing_of_those_under_it():
    assert _read(partwise.LyricLines(PLAIN * 2 ** (1 / 6), under=(-3.0,))) == LyricLook()
    assert _read(partwise.LyricLines(PLAIN * 2 ** (1 / 6), under=(9.0, 6.0)), 2) == LyricLook()


def test_a_verse_stands_where_the_most_of_its_syllables_do():
    note = partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),), lyrics=((1, "la", "single", False),))
    part = partwise.Part(bars=[partwise.Bar({"1": [note]}, time=(4, 4, "")) for _ in range(3)])
    root = ElementTree.fromstring(partwise.to_musicxml([part], {}))
    for lyric, height in zip(root.iter("lyric"), ("-120", "-85", "-85"), strict=True):
        lyric.set("default-y", height)
    assert read_musicxml(ElementTree.tostring(root)).lyric_look == LyricLook(under=6.5)


def test_a_line_of_words_out_of_its_place_says_how_far():
    """A verse has one height; the lines that low notes push down are told beside it."""
    said = ((1, "la", "single", False), (2, "lo", "single", False))
    heights = (7.5, 8.7, None, 7.52)
    notes = [
        partwise.Sounding(Fraction(1), (Pitch(0, 0, 4),), lyrics=said, sung_under=under)
        for under in heights
    ]
    part = partwise.Part(bars=[partwise.Bar({"1": [note]}, time=(4, 4, "")) for note in notes])
    dress = partwise.Dress(lyrics=partwise.LyricLines(11.0, under=(7.5, 10.5)))
    root = ElementTree.fromstring(partwise.to_musicxml([part], {}, None, dress))
    assert [(each.get("default-y"), each.get("relative-y")) for each in root.iter("lyric")] == [
        ("-75.0", None),
        ("-105.0", None),
        ("-75.0", "-12.0"),
        ("-105.0", "-12.0"),
        ("-75.0", None),
        ("-105.0", None),
        ("-75.0", None),
        ("-105.0", None),
    ]
    assert [sung_under(note) for note in root.iter("note")] == pytest.approx([5.5, 6.7, 5.5, 5.5])
    assert sung_under(ElementTree.fromstring("<note><lyric/></note>")) is None
    assert (
        sung_under(ElementTree.fromstring('<note><lyric number="2" default-y="-9"/></note>'))
        is None
    )
