"""The dots after notes and rests: their spaces and their column, as LilyPond 2.26 sets them."""

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, layout_score, metrics
from euterpes.core.engraving.dots import dot_places
from euterpes.core.lilypond import parse

_PLACE = (
    r"\once \override Score.NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30)) "
)
_DOT = metrics.box("augmentationDot")


def _drawn(music, near=True):
    """The heads and rests, and the dots, of a line: each from left to right as (x, y)."""
    source = r"\new Staff { \time 4/4 " + (_PLACE if near else "") + music + " }"
    line = layout_score(parse(source).score, LayoutOptions(width=200.0)).systems[0]
    top = line.staff_tops[0]
    glyphs = [item for item in line.items if isinstance(item, Glyph) and item.event_id is not None]
    heads = sorted(
        (item.x + metrics.box(item.name).right, round(item.y - top, 2))
        for item in glyphs
        if item.name.startswith(("notehead", "rest"))
    )
    dots = sorted(
        (item.x + _DOT.left, round(item.y - top, 2))
        for item in glyphs
        if item.name == "augmentationDot"
    )
    return heads, dots


@pytest.mark.parametrize(
    ("heads", "places"),
    [
        ([-1], [-1]),  # in a space already
        ([-2], [-1]),  # off its line, upward
        ([-6, -4, -2], [-5, -3, -1]),
        ([-4, -3], [-5, -3]),  # e' f': the lower one gives way
        ([-4, -2, -1], [-5, -3, -1]),
        ([-3, -2, -1, 0], [-5, -3, -1, 1]),
        ([1, 2, 3], [-1, 1, 3]),  # c'' d'' e''
        ([-2, 0, 3], [-1, 1, 3]),
    ],
)
def test_the_dots_of_a_chord_have_a_space_each(heads, places):
    assert sorted(dot_places([(head, False) for head in heads])) == places


@pytest.mark.parametrize(
    ("upper", "lower", "places"),
    [
        ([2], [-4, -2], [-5, -3, 3]),
        ([2], [-3, -2], [-3, -1, 3]),
        ([-2, 0], [-6, -4], [-7, -5, -1, 1]),
        ([-1, 0], [-3, -2], [-5, -3, -1, 1]),
    ],
)
def test_the_dots_of_a_lower_voice_leave_their_lines_downward(upper, lower, places):
    heads = [(head, False) for head in upper] + [(head, True) for head in lower]
    assert sorted(dot_places(heads)) == places


def test_the_places_are_given_in_the_order_of_the_heads():
    assert dot_places([(-1, False), (-4, False), (-2, False)]) == [-1, -5, -3]


def test_dots_stand_as_far_apart_as_lilyponds_where_a_file_places_its_lines():
    heads, dots = _drawn("b'2.. r8")
    assert [x - heads[0][0] for x, _y in dots] == pytest.approx([0.475, 1.375])
    heads, dots = _drawn("b'2.. r8", near=False)
    assert [x - heads[0][0] for x, _y in dots] == pytest.approx([0.3, 0.8])


def test_a_dot_beside_a_flag_stands_past_it():
    """The flag of g' comes down to its dot; the dot of a' is in the space under the flag."""
    heads, dots = _drawn("g'8. r16 a'8. r16 b'4 r4")
    assert dots[0][0] - heads[0][0] == pytest.approx(0.89 + 0.475 - 0.12, abs=0.01)
    assert dots[1][0] - heads[2][0] == pytest.approx(0.475)
    heads, dots = _drawn("a'16. r32 r8 g'8.[ a'16] r2")
    assert dots[0][0] - heads[0][0] > 1.2, "a flag of two hangs lower"
    assert dots[-1][0] - heads[3][0] == pytest.approx(0.475), "a beam has no flag"


def test_the_dots_of_all_voices_stand_in_one_column():
    heads, dots = _drawn(r"<< { r4. d''8 } \\ { g'4. g'8 } >> r2")
    (rest, _), (head, _) = heads[:2]
    assert dots[0][0] == dots[1][0] == pytest.approx(max(rest, head) + 0.475)


def test_a_head_two_voices_share_has_one_dot():
    _heads, dots = _drawn(r"<< { g'4. a'8 } \\ { g'4. f'8 } >> r2")
    assert [y for _x, y in dots] == [2.5]


def test_a_dot_stands_past_a_head_on_the_far_side_only_at_its_height():
    """The far head of e' f' is by the dots; that of another voice, high over them, is not."""
    heads, dots = _drawn("<e' f'>4. r8 r2")
    assert dots[0][0] - max(x for x, _y in heads[:2]) == pytest.approx(0.475)
    heads, dots = _drawn(r"<< { <g' a'>4 g' } \\ { c'4. c'8 } >> r2")
    low = min(x for x, y in heads if y == 5.0)
    assert dots == [(pytest.approx(low + 0.475), 5.5)]


def test_the_dot_of_a_lower_voice_leaves_its_line_downward():
    _heads, dots = _drawn(r"<< { b'4. b'8 } \\ { e'4. e'8 } >> r2")
    assert sorted(y for _x, y in dots) == [1.5, 4.5]


def test_a_finger_right_of_a_dotted_head_stands_past_its_dots():
    source = r"{ \time 4/4 \set fingeringOrientations = #'(right) <g'-2>2.. r8 }"
    line = layout_score(parse(source).score, LayoutOptions(width=60)).systems[0]
    glyphs = {i.name: i.x for i in line.items if isinstance(i, Glyph)}
    assert glyphs["fingering2"] > glyphs["augmentationDot"] + _DOT.width
