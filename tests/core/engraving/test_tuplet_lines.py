r"""The figures and brackets of tuplets in a file that places its lines, held against LilyPond 2.26.

The numbers are read from PDFs engraved by it, in staff spaces over the middle line: the middle
of each figure, and the two ends of each bracket.
"""

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score, metrics
from euterpes.core.engraving.primitives import Glyph, Line
from euterpes.core.lilypond import parse

PLACED = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30)) "
)
NEAR = 0.055


def _line(music, placed=PLACED):
    score = parse(rf"\new Staff {{ \time 4/4 {placed} {music} }}").score
    return layout_score(score, LayoutOptions(width=400.0, title=False)).systems[0]


def _figures(line):
    """The middle of each figure's first digit, from the left."""
    middle = line.staff_tops[0] + 2
    found = []
    for item in line.items:
        if isinstance(item, Glyph) and item.name.startswith("tuplet"):
            box = metrics.box(item.name)
            found.append((item.x, middle - item.y - (box.top + box.bottom) / 2 * item.scale))
    return [height for _x, height in sorted(found)]


def _hooks(line):
    """Where the bracket's lines end: how far across, and how high, from the left."""
    middle = line.staff_tops[0] + 2
    return sorted(
        (item.x1, middle - item.y1)
        for item in line.items
        if isinstance(item, Line) and item.x1 == item.x2 and abs(item.y2 - item.y1) == TALL
    )


TALL = pytest.approx(0.7)


@pytest.mark.parametrize(
    ("music", "ends"),
    [
        ("e'4 f' g'", (3.44, 3.66)),
        ("g'4 b e'", (3.61, 3.39)),  # the staff's edge counts, not the shorter stems
        ("b4 g' e'", (3.6, 3.6)),
        ("c''4 d'' e''", (-4.13, -3.37)),
        ("e''4 g'' c''", (-3.39, -4.14)),
        ("e'4 d'' g'", (3.43, 3.64)),  # past the head of a stem that goes the other way
        ("g''4 c'' e'", (-3.99, -4.25)),
        ("c'4 g' e''", (3.6, 3.6)),
        ("g'4 a' b'", (4.1, 4.1)),  # the last stem is down: level, as the music goes up
        ("g''4 r8 e'", (-3.48, -3.75)),
        ("r8 f' g'", (3.4, 3.4)),
        ("g'8 r e'", (3.63, 3.39)),
        ("g'8 a' r", (3.49, 3.62)),  # by the notes, the rest left out
        ("e''8 r c''", (-3.39, -4.17)),
        ("r8 d'' r", (-3.63, -3.63)),
        ("r4 r r", (3.4, 3.4)),
        ("g'4 \\tuplet 3/2 { a'8 b' a' } g'4", (5.88, 5.88)),  # past the figure inside it
        ("\\tuplet 3/2 { e'8 f' g' } g'4 g'", (4.53, 4.73)),
        ("e''4 \\tuplet 5/4 { d''16 d'' d'' d'' d'' } d''4", (-4.95, -5.15)),
    ],
)
def test_a_bracket_goes_as_the_notes_do(music, ends):
    found = [height for _x, height in _hooks(_line(rf"\tuplet 3/2 {{ {music} }} r2"))]
    assert found == pytest.approx(ends, abs=NEAR)


@pytest.mark.parametrize(
    ("music", "height"),
    [
        ("e'8 f' g'", 2.85),
        ("c''8 d'' e''", -3.84),
        ("g'8 g' g'", 3.34),
        ("e'8 e' e'", 2.5),  # level inside the staff: in a space of it
        ("b8 b b", 1.5),
        ("g''8 g'' g''", -2.5),
        ("b''8 b'' b''", -1.5),
        ("a''8 b'' c'''", -1.44),
        ("g'8[ r a']", 3.44),
    ],
)
def test_a_figure_alone_stands_past_its_beam(music, height):
    line = _line(rf"\tuplet 3/2 {{ {music} }} r2.")
    assert _figures(line) == [pytest.approx(height, abs=0.1)]
    assert _hooks(line) == []


def test_a_beam_that_goes_on_past_the_tuplet_leaves_it_its_bracket():
    line = _line(r"\tuplet 3/2 8 { e'16 f' g' g' f' e' } r4 r2")
    assert len(_hooks(line)) == 4


def test_the_figure_of_a_beam_between_notes_is_across_from_the_middle_stem():
    low, high = (
        _line(r"\tuplet 3/2 { c'8 c''' c' } r2."),
        _line(r"\tuplet 3/2 { c'''8 c' c''' } r2."),
    )
    assert -1.8 < _figures(low)[0] < 0 < _figures(high)[0] < 2.2


@pytest.mark.parametrize("side", [r"\tupletUp", r"\tupletDown"])
def test_a_side_asked_for_wins(side):
    line = _line(side + r" \tuplet 3/2 { c'8 c''' c' } \tuplet 3/2 { e''4 g'' c'' } r4")
    heights = _figures(line)
    assert all((height > 0) == (side == r"\tupletUp") for height in heights)


def test_a_bracket_keeps_off_the_signs_at_its_notes():
    line = _line(r"\tuplet 3/2 { e'4 f'^> g' } r2")
    accent = next(item for item in line.items if getattr(item, "name", "").startswith("artic"))
    box = metrics.box(accent.name)
    top = line.staff_tops[0] + 2 - (accent.y + box.top)
    (x1, y1), (x2, y2) = _hooks(line)
    across = accent.x + (box.left + box.right) / 2
    there = y1 + (y2 - y1) * (across - x1) / (x2 - x1)
    assert there - top == pytest.approx(1.1, abs=0.02)
    assert (y2 - y1) == pytest.approx(0.22, abs=0.02)  # as steep as without it


def test_a_bracket_begins_and_ends_a_little_past_its_notes():
    for music, first, last in (
        (r"\tuplet 3/2 { e'4 f' g' } r2", "stem", "head"),
        (r"\tuplet 3/2 { c''4 d'' e'' } r2", "head", "stem"),
        (r"\tupletUp \tuplet 3/2 { c''4 d'' e'' } r2", "head", "head"),
    ):
        line = _line(music)
        heads = sorted(
            (item.x + box.left, item.x + box.right)
            for item in line.items
            if isinstance(item, Glyph) and item.name.startswith("notehead")
            for box in [metrics.box(item.name)]
        )
        stem = metrics.default("stemThickness")
        (left, _), (right, _) = _hooks(line)
        begins = heads[0][0] if first == "head" else heads[0][1] - stem
        ends = heads[-1][1] if last == "head" else heads[-1][0] + stem
        assert (left, right) == pytest.approx((begins - 0.2, ends + 0.2), abs=0.02)


def test_the_line_leaves_room_for_the_figure():
    line = _line(r"\tuplet 12/8 { g'8 g' g' g' g' g' g' g' g' r r g' } r4")
    (left, height), (right, _) = _hooks(line)
    level = sorted(
        (item.x1, item.x2)
        for item in line.items
        if isinstance(item, Line) and item.width == 0.16 and item.x2 > item.x1
    )
    assert level[0][0] == left and level[1][1] == right
    digits = [item for item in line.items if getattr(item, "name", "").startswith("tuplet")]
    assert [item.name for item in digits] == ["tuplet1", "tuplet2"]
    assert 0.3 < digits[0].x - level[0][1] < 0.6 < level[1][0] - digits[1].x
    assert height == pytest.approx(3.63, abs=NEAR)


def test_without_its_figure_the_line_is_whole():
    line = _line(r"\omit TupletNumber \tuplet 3/2 { e'4 f' g' } r2")
    (left, _), (right, _) = _hooks(line)
    level = [item for item in line.items if isinstance(item, Line) and item.width == 0.16]
    assert [(item.x1, item.x2) for item in level if item.x2 > item.x1] == [(left, right)]
    assert _figures(line) == []


def test_without_its_bracket_the_figure_stands_where_it_would():
    line = _line(r"\omit TupletBracket \tuplet 3/2 { e'4 f' g' } r2")
    assert _figures(line) == [pytest.approx(3.55, abs=NEAR)] and _hooks(line) == []


@pytest.mark.parametrize(
    ("music", "over"),
    [
        (r"\tuplet 3/2 { c''4 e'8 }", True),
        (r"\tuplet 3/2 { g''4 a'8 }", False),
        (r"\tuplet 3/2 { c''4 a'8 }", True),
        (r"\tuplet 6/4 { g'8 a' b' c'' d'' e'' }", False),
        (r"\tuplet 6/4 { c''8 d'' e'' g' a' g' }", True),
        (r"\tuplet 5/4 { c''4 e' g' d'' b'' }", False),
        (r"\tuplet 7/4 { c''4 e' g' d'' b'' r e' }", True),
    ],
)
def test_it_goes_to_the_side_of_most_stems_or_where_they_reach_less(music, over):
    assert (_figures(_line(music))[0] > 0) == over


def test_a_steep_bracket_rises_less_than_the_notes():
    line = _line(r"\tupletUp \tuplet 3/2 { c''4 g'' g''' } \tuplet 3/2 { g'''4 g'' c'' }")
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = _hooks(line)
    assert (y2 - y1) / (x2 - x1) == pytest.approx(0.405, abs=0.015)
    assert (y4 - y3) / (x4 - x3) == pytest.approx(-0.388, abs=0.015)


def test_across_from_its_beam_a_figure_stands_by_the_heads():
    line = _line(r"\tupletUp \tuplet 3/2 { c''8 d'' e'' } r2.")
    assert _figures(line) == [pytest.approx(3.4, abs=0.1)] and _hooks(line) == []


def _across(music):
    """A line of a piano whose music goes from one staff to the other."""
    music = music.replace("^", r'\change Staff = "u" ').replace("_", r'\change Staff = "l" ')
    score = parse(
        rf'\new PianoStaff << \new Staff = "u" {{ {PLACED} s1 }} '
        rf'\new Staff = "l" {{ \clef bass {music} }} >>'
    ).score
    return layout_score(score, LayoutOptions(width=400.0, title=False)).systems[0]


def test_a_tuplet_on_two_staves_has_one_figure_and_one_bracket():
    line = _across(r"\tupletUp \tuplet 3/2 { c4 ^ c' e' } _ r2")
    heads = [item.x for item in line.items if getattr(item, "name", "").startswith("notehead")]
    assert _figures(line) == [pytest.approx(3.4, abs=0.1)]
    (left, _), (right, _) = _hooks(line)
    assert left < min(heads) + 1.2 and right > max(heads)


def test_a_figure_at_a_beam_from_staff_to_staff_is_past_the_beam():
    (height,) = _figures(_across(r"\tuplet 3/2 { c8 e ^ e' } _ r2."))
    line = _across(r"\tuplet 3/2 { c8 e ^ e' } _ r2.")
    beam = [y for item in line.items if type(item).__name__ == "Polygon" for _x, y in item.points]
    assert height == pytest.approx(line.staff_tops[0] + 2 - min(beam) + 1.1, abs=0.1)


def test_a_file_that_places_no_lines_keeps_the_programs_own_drawing():
    line = _line(r"\tuplet 3/2 { e'4 f' g' } r2", placed="")
    figure = next(item for item in line.items if getattr(item, "name", "") == "tuplet3")
    assert figure.scale == 1.0 and _hooks(line) == []
