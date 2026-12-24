"""Rests of several bars drawn as one."""

from itertools import pairwise

import pytest

from euterpes.core.importers.musicxml import read_musicxml
from euterpes.core.model import EventKind
from euterpes.core.reading.build import read_score
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word

SPACE, SIZE = 1.75, 20.0
TOP = 40.0
MIDDLE = TOP + 2 * SPACE
FIGURES = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _block(left, top, right, bottom):
    corners = ((left, top), (right, top), (right, bottom), (left, bottom), (left, top))
    return Stroke("MLLLL", corners, filled=True)


def _glyph(name, x, y, width, height):
    box = Box(x, y - height / 2, x + width, y + height / 2)
    return Glyph(name, box, x, y, SIZE, "Emmentaler-20")


def _whole(x):
    return _glyph("noteheads.s0", x, MIDDLE, 2.3, 1.9)


def _number(text, middle, bottom=TOP - 1.2):
    """A number in the music's figures over the staff, its middle at a place."""
    left = middle - 1.1 * len(text)
    return [
        Glyph(
            FIGURES[int(n)],
            Box(left + 2.2 * k, bottom - 3.4, left + 2.2 * k + 2.0, bottom),
            left + 2.2 * k,
            bottom,
            SIZE,
            "Emmentaler-20",
        )
        for k, n in enumerate(text)
    ]


def _bar_of_rest(left, right, height=0.9, y=MIDDLE):
    return _block(left, y - height / 2, right, y + height / 2)


def _read(glyphs, strokes=(), words=(), ends=(60, 100, 140)):
    """The bars of a line in 4/4, each by what it holds."""
    lines = [_line(20, TOP + n * SPACE, ends[-1], TOP + n * SPACE) for n in range(5)]
    bars = [_line(x, TOP, x, TOP + 4 * SPACE, 0.3) for x in ends]
    opening = [
        _glyph("clefs.G", 21, TOP + 3 * SPACE, 4.4, 12.0),
        _glyph("four", 27, TOP + SPACE, 2.8, 3.4),
        _glyph("four", 27, TOP + 3 * SPACE, 2.8, 3.4),
    ]
    page = Page(0, 210, 297, (*opening, *glyphs), tuple(words), strokes=(*lines, *bars, *strokes))
    score = read_musicxml(read_score([page])[0])
    kinds = {event.onset: event.kind for event in score.events()}
    return ["note" if kinds.get(b.start) is EventKind.NOTE else "rest" for b in score.bars], score


def test_a_thick_bar_with_a_number_is_that_many_bars_of_rest():
    bars, score = _read([_whole(40), _whole(120), *_number("12", 80)], [_bar_of_rest(63, 97)])
    assert bars == ["note", *["rest"] * 12, "note"]
    rests = [event for event in score.events() if event.kind is EventKind.MEASURE_REST]
    assert len(rests) == 12
    assert score.joined == ((1, 12),)
    assert rests[0].place("MultiMeasureRest.expand-limit") == (1.0,)


def test_the_thick_bar_may_be_one_thick_line():
    """As LilyPond 2.26 draws it."""
    bar = _line(63, MIDDLE, 97, MIDDLE, width=0.9)
    assert _read([_whole(40), _whole(120), *_number("12", 80)], [bar])[0].count("rest") == 12


def test_the_number_may_be_set_as_words():
    number = Word("3", Box(79, TOP - 4, 81, TOP - 1), 12, "Plantin", bold=True, italic=False)
    bars, _ = _read([_whole(40), _whole(120)], [_bar_of_rest(63, 97)], [number])
    assert bars == ["note", "rest", "rest", "rest", "note"]


def test_a_line_may_begin_with_such_a_rest():
    bars, _ = _read([_whole(80), _whole(120), *_number("4", 45)], [_bar_of_rest(33, 57)])
    assert bars == [*["rest"] * 4, "note", "note"]


def test_a_whole_line_may_be_such_rests():
    figures = [*_number("4", 45), *_number("8", 80), *_number("2", 120)]
    rests = [_bar_of_rest(33, 57), _bar_of_rest(63, 97), _bar_of_rest(103, 137)]
    assert _read(figures, rests)[0] == ["rest"] * 14


def test_the_old_rests_of_a_few_bars_add_up_to_their_number():
    old = [
        _glyph("rests.M2", 75, MIDDLE, 1.0, 3.5),
        _glyph("rests.M1", 78, MIDDLE - SPACE / 2, 1.0, 1.75),
        _glyph("rests.0", 81, MIDDLE - 0.6 * SPACE, 2.0, 0.9),
    ]
    middle = (75 + 83) / 2
    bars, score = _read([_whole(40), _whole(120), *old, *_number("7", middle)])
    assert bars == ["note", *["rest"] * 7, "note"]
    assert score.joined == ((1, 7),)
    assert not any(event.place("MultiMeasureRest.expand-limit") for event in score.events())
    bars, _ = _read([_whole(40), _whole(120), *old, *_number("5", middle)])
    assert len(bars) == 3  # the figure is something else


@pytest.mark.parametrize(("sign", "count"), [("rests.M1", 2), ("rests.M2", 4), ("rests.M3", 8)])
def test_one_old_rest_alone_in_its_bar_is_as_many_bars_as_it_stands_for(sign, count):
    old = _glyph(sign, 79, MIDDLE, 2.0, 3.5)
    solo = Word("Solo", Box(77, 52, 83, 55), 10, "Plantin", bold=False, italic=True)
    bars, score = _read([_whole(40), _whole(120), old, *_number(str(count), 80)], words=[solo])
    assert bars == ["note", *["rest"] * count, "note"]
    assert score.joined == ((1, count),)
    said = [event.onset for event in score.events() for text in event.texts]
    assert said == [score.bars[1].start]


@pytest.mark.parametrize(
    ("number", "rest"),
    [
        (_number("4", 80), []),  # a figure over an empty bar
        (_number("4", 66), [_bar_of_rest(63, 97)]),  # not over the middle of the sign
        (_number("4", 80, TOP - 12), [_bar_of_rest(63, 97)]),  # far over the staff
        ([], [_bar_of_rest(63, 97)]),
        (_number("4", 80), [_bar_of_rest(63, 97, y=MIDDLE - SPACE)]),  # a beam, or a cut
        (_number("4", 80), [_bar_of_rest(63, 97, height=0.2)]),  # a line and no bar
    ],
)
def test_nothing_else_is_a_rest_of_several_bars(number, rest):
    bars, _ = _read([_whole(40), _whole(120), *number], rest)
    assert len(bars) == 3


def test_the_bars_of_a_rest_print_as_one_as_wide_as_on_the_page():
    """The line has as many bar lines as the page shows."""
    _bars, score = _read([_whole(40), _whole(120), *_number("4", 80)], [_bar_of_rest(63, 97)])
    (place,) = score.system_places
    widths = [right - left for left, right in pairwise(place.bar_edges)]
    assert score.joined == ((1, 4),)
    assert widths == pytest.approx([40 / SPACE] * 2, abs=0.05)


def test_a_clef_at_the_end_of_a_bar_to_write_in_is_of_the_next_bar():
    clef = _glyph("clefs.F_change", 94, TOP + SPACE, 3.5, 5.0)
    _, score = _read([clef])
    assert [change.position for change in score.staves[0].clefs] == [0, score.bars[2].start]
