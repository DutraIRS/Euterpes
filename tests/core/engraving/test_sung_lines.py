r"""Syllables in a file that places its lines, held against LilyPond 2.26.

The numbers are read from PDFs engraved by it, in staff spaces: where hyphens and the lines of
held syllables begin and end, and that a syllable held over notes begins at the left of its own.
"""

from types import SimpleNamespace

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score, metrics
from euterpes.core.engraving.primitives import Anchor, Glyph, Line, Text
from euterpes.core.engraving.sung_lines import SungLines, _Set
from euterpes.core.lilypond import parse

PLACED = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30)) "
)
WIDE = 4.0
"""How wide each syllable is taken to be."""


def _lines(music, words, placed=PLACED, width=91.0):
    text = (
        rf"<< \new Staff {{ \new Voice = v {{ \time 4/4 {placed} {music} }} }} "
        rf"\new Lyrics \lyricsto v {{ {words} }} >>"
    )
    options = LayoutOptions(width=width, title=False, text_width=lambda _words, _size: WIDE)
    return layout_score(parse(text).score, options).systems


def _syllables(line):
    under = line.staff_tops[0] + 6
    return {item.text: item for item in line.items if isinstance(item, Text) and item.y > under}


def _heads(line):
    """Where each head of a line begins and ends."""
    found = []
    for item in line.items:
        if isinstance(item, Glyph) and item.name.startswith("notehead"):
            box = metrics.box(item.name)
            found.append((item.x + box.left, item.x + box.right))
    return sorted(found)


def _rules(line, width):
    """The level lines so thick under a line of music, from the left: hyphens or held lines."""
    under = line.staff_tops[0] + 6
    return sorted(
        (item.x1, item.x2)
        for item in line.items
        if isinstance(item, Line) and item.y1 == item.y2 > under and item.width == width
    )


@pytest.mark.parametrize(
    ("music", "words"),
    [
        ("g'2( a') g'1", "one two"),
        ("g'2 ~ g' g'1", "one two"),
        (r"g'2\melisma a'\melismaEnd g'1", "one two"),
        (r"\autoBeamOff g'8[ a'] r4 r2 g'1", "one two"),
        ("g'2 a' g'1", "one _ two"),
        ("g'2 r4 a' g'1", "one _ two"),
    ],
)
def test_a_syllable_held_over_notes_begins_at_the_left_of_its_own(music, words):
    (line,) = _lines(music, words)
    heads, said = _heads(line), _syllables(line)
    assert (said["one"].x, said["one"].anchor) == (pytest.approx(heads[0][0]), Anchor.LEFT)
    assert said["two"].x == pytest.approx(sum(heads[-1]) / 2 - WIDE / 2), "in its note's middle"


def test_a_line_of_words_that_ends_before_its_notes_holds_nothing():
    (line,) = _lines("g'2 a' g'1", "one")
    assert _syllables(line)["one"].x == pytest.approx(sum(_heads(line)[0]) / 2 - WIDE / 2)


def test_a_file_that_leaves_its_lines_to_the_program_has_syllables_in_the_middle():
    (line,) = _lines("g'2( a') g'1", "one two", placed="")
    assert _syllables(line)["one"].anchor is Anchor.CENTRE


@pytest.mark.parametrize(
    ("room", "hyphens"),
    [
        (0.4, []),
        (0.51, [(0.07, 0.44)]),
        (3.42, [(1.38, 2.04)]),
        (13.95, [(6.64, 7.3)]),
        (20.06, [(4.7, 5.36), (14.7, 15.36)]),
        (26.93, [(3.13, 3.79), (13.13, 13.79), (23.13, 23.79)]),
    ],
)
def test_hyphens_are_centred_and_more_where_there_is_room(room, hyphens):
    drawn = []
    canvas = SimpleNamespace(analysis=SimpleNamespace(sung=lambda _staff: []), add=drawn.append)
    before, after = _Set(None, -WIDE, 0.0), _Set(None, room, room + WIDE)
    SungLines(canvas, None)._hyphens(before, after, 7.0)
    assert [value for line in drawn for value in (line.x1, line.x2)] == pytest.approx(
        [value for each in hyphens for value in each], abs=0.02
    )
    assert all((line.y1, line.y2) == (7.0, 7.0) for line in drawn)


def test_the_line_of_a_held_syllable_ends_with_its_last_note():
    (line,) = _lines("g'1( | a' | b') | g'1", "one __ two")
    ((left, right),) = _rules(line, 0.08)
    assert left == pytest.approx(_syllables(line)["one"].x + WIDE + 0.1)
    assert right == pytest.approx(_heads(line)[2][1])


def test_it_ends_at_the_next_syllable_where_that_is_nearer():
    (line,) = _lines("g'2 g'2 g'1", "one __ two three")
    ((_left, right),) = _rules(line, 0.08)
    assert right == pytest.approx(_syllables(line)["two"].x - 0.1)


BROKEN = r"g'1( | a' | \break b' | c'') | g'1"


def test_a_held_line_goes_on_in_the_next_line_of_music():
    first, second = _lines(BROKEN, "one __ two")
    ((_left, end),) = _rules(first, 0.08)
    assert end == pytest.approx(first.right, abs=0.25)
    ((left, right),) = _rules(second, 0.08)
    heads = _heads(second)
    assert (left, right) == pytest.approx((heads[0][0], heads[1][1]), abs=0.11)


def test_hyphens_go_on_in_the_next_line_only_where_the_syllable_is_held_there():
    first, second = _lines(BROKEN, "one -- two")
    assert _rules(first, 0.13) and _rules(second, 0.13)
    held = _syllables(second)["two"].x
    signs = _rules(second, 0.13)
    before = signs[0][0] + signs[-1][1] - held
    assert 3.0 < before < 4.5, "they are centred between the clef and the next syllable"
    first, second = _lines(r"g'1 | g'1 | \break g'1", "one -- two -- three")
    assert len(_rules(first, 0.13)) > 1 and not _rules(second, 0.13)


def test_syllables_keep_clear_of_low_notes():
    (high,), (low,) = _lines("g'1", "one"), _lines("g1", "one")
    assert _syllables(low)["one"].y - low.staff_tops[0] > (
        _syllables(high)["one"].y - high.staff_tops[0] + 1.0
    )


def test_a_held_syllable_takes_its_room_after_its_note():
    """What stands before the note of a wide syllable may come as near as it does to others."""
    held, alone = (
        _heads(_lines(f"g'4 g'4{slur} a'4{end} r4", "a two" + skip, width=400.0)[0])
        for slur, end, skip in (("(", ")", ""), ("", "", " a"))
    )
    assert held[1][0] - held[0][0] < alone[1][0] - alone[0][0]
    assert held[2][0] - held[1][0] > alone[2][0] - alone[1][0]
