"""Fingerings stand where LilyPond puts them.

The numbers are LilyPond 2.26.0's own, printed by the probe
``tests/fixtures/lilypond/fingerings.ly`` (see its head): a digit's bottom or top in staff spaces
above the middle line, one bar a case, in the order of the tables here. Where the fonts differ
the test allows for it: Bravura's beams are 0.02 thicker than LilyPond's and Euterpes' staff
lines 0.03, so a digit standing off one of them stands up to 0.015 further; Emmentaler's heads
are 0.045 taller than Bravura's.
"""

from itertools import pairwise

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score, metrics
from euterpes.core.engraving.primitives import Glyph, Primitive
from euterpes.core.lilypond import parse


def _drawn(music: str) -> tuple[float, list[Primitive]]:
    """The middle line of the staff, and everything drawn for ``music``."""
    document = parse(rf"\new Staff {{ \time 4/4 {music} }}")
    assert not [d for d in document.diagnostics if d.severity.name != "INFO"]
    layout = layout_score(document.score, LayoutOptions(width=120.0, title=False), None)
    system = layout.systems[0]
    return system.staff_tops[0] + 2.0, list(system.items)


def _digits(items: list[Primitive]) -> list[Glyph]:
    return [i for i in items if isinstance(i, Glyph) and i.name.startswith("fingering")]


def _bottom(glyph: Glyph, middle: float) -> float:
    """A glyph's lower edge, in staff spaces above the middle line, as LilyPond counts."""
    return middle - (glyph.y + metrics.box(glyph.name).bottom * glyph.scale)


def _top(glyph: Glyph, middle: float) -> float:
    return middle - (glyph.y + metrics.box(glyph.name).top * glyph.scale)


def _ink_left(glyph: Glyph) -> float:
    return glyph.x + metrics.box(glyph.name).left * glyph.scale


def _ink_right(glyph: Glyph) -> float:
    return glyph.x + metrics.box(glyph.name).right * glyph.scale


def _centre_y(glyph: Glyph) -> float:
    box = metrics.box(glyph.name)
    return glyph.y + (box.top + box.bottom) / 2 * glyph.scale


@pytest.mark.parametrize(
    ("music", "edge", "expected"),
    [
        # Half a space past the staff's outer line, however far the stem goes: it is no support
        (r"\stemUp g'4-5", "bottom", 2.55),
        (r"\stemUp e''4-5", "bottom", 2.55),  # the stem reaches 4.33: the digit crosses it
        (r"\stemDown g'4_5", "top", -2.55),
        (r"\stemDown c''4_5", "top", -2.55),
        # An up stem's flag hangs right of the stem, clear of the digit over the head
        (r"\stemUp g'8-5", "bottom", 2.55),
        (r"\stemUp e''8-5", "bottom", 2.55),
        # Half a space past the far edge of the beam
        (r"\stemUp g'16[-5 g'-5 g'-5 g'-5]", "bottom", 2.74),
        (r"\stemUp e''16[-5 e''-5 e''-5 e''-5]", "bottom", 4.93),
        (r"\stemDown c''16[_5 c''_5 c''_5 c''_5]", "top", -3.55),
        (r"\stemDown g'16[_5 g'_5 g'_5 g'_5]", "top", -4.55),
    ],
)
def test_a_fingering_stands_where_lilypond_puts_it(music, edge, expected):
    middle, items = _drawn(music)
    digits = _digits(items)
    assert digits
    measure = _bottom if edge == "bottom" else _top
    for digit in digits:
        assert measure(digit, middle) == pytest.approx(expected, abs=0.02)


@pytest.mark.parametrize(
    "music",
    [r"\stemDown g'8_5", r"\stemDown c''8_5", r"\stemDown g'16_5", r"\stemDown c''32_5"],
)
def test_a_fingering_under_a_flag_keeps_half_a_space_from_its_ink(music):
    """A down stem's flag curls back over the digit.

    LilyPond's digits stand half a space under the hook of its own font where it curls over
    them (their tops at -4.111, -2.986, -4.282 and -3.780); Bravura's hook reaches lower, so
    the digit keeps half a space from all of the flag's ink instead.
    """
    middle, items = _drawn(music)
    (flag,) = [i for i in items if isinstance(i, Glyph) and i.name.startswith("flag")]
    (digit,) = _digits(items)
    assert _top(digit, middle) == pytest.approx(_bottom(flag, middle) - 0.5, abs=0.01)


@pytest.mark.parametrize(
    ("music", "edge", "expected"),
    [
        (r"\stemDown a''4-5", "bottom", 4.045),  # half a space over the head's ink
        (r"\stemUp d'4_5", "top", -3.545),
    ],
)
def test_a_fingering_stands_half_a_space_off_the_head(music, edge, expected):
    middle, items = _drawn(music)
    measure = _bottom if edge == "bottom" else _top
    assert [measure(d, middle) for d in _digits(items)] == [pytest.approx(expected, abs=0.06)]


def test_a_chords_fingerings_above_stack_half_a_space_apart_the_lowest_notes_nearest():
    middle, items = _drawn(r"<c'^5 e'^3 g'^1>4")
    nearest_first = sorted(_digits(items), key=lambda d: _bottom(d, middle))
    assert [d.name for d in nearest_first] == ["fingering5", "fingering3", "fingering1"]
    assert _bottom(nearest_first[0], middle) == pytest.approx(2.55, abs=0.02)
    for lower, upper in pairwise(nearest_first):
        assert _bottom(upper, middle) - _top(lower, middle) == pytest.approx(0.5, abs=0.01)


def test_a_chords_fingerings_below_stack_the_highest_notes_nearest():
    middle, items = _drawn(r"<c'_5 e'_3 g'_1>4")
    nearest_first = sorted(_digits(items), key=lambda d: -_top(d, middle))
    assert [d.name for d in nearest_first] == ["fingering1", "fingering3", "fingering5"]
    assert _top(nearest_first[0], middle) == pytest.approx(-4.045, abs=0.06)  # under the head
    for upper, lower in pairwise(nearest_first):
        assert _bottom(upper, middle) - _top(lower, middle) == pytest.approx(0.5, abs=0.01)


def test_a_fingering_keeps_half_a_space_from_the_staccato_before_it():
    middle, items = _drawn(r"\stemUp g4-._5")
    (dot,) = [i for i in items if isinstance(i, Glyph) and i.name == "articStaccatoBelow"]
    (digit,) = _digits(items)
    assert _top(digit, middle) == pytest.approx(_bottom(dot, middle) - 0.5, abs=0.01)


def test_fingers_left_of_a_chord_stand_clear_of_its_accidentals():
    """As LilyPond 2.26's probe: the column keeps 0.3 from the sharps' ink, each digit level
    with its own head, and the chord's digits share one left ink edge."""
    _middle, items = _drawn(r"\set fingeringOrientations = #'(left) <cis''-1 cis'''-4>4")
    digits = sorted(_digits(items), key=_ink_left)
    sharps = [g for g in items if isinstance(g, Glyph) and g.name == "accidentalSharp"]
    heads = sorted(
        (g for g in items if isinstance(g, Glyph) and g.name == "noteheadBlack"), key=_centre_y
    )
    assert [d.name for d in digits] == ["fingering1", "fingering4"]
    assert len(sharps) == len(heads) == 2
    leftmost = min(_ink_left(sharp) for sharp in sharps)
    assert max(_ink_right(d) for d in digits) == pytest.approx(leftmost - 0.3, abs=0.02)
    assert _ink_left(digits[0]) == pytest.approx(_ink_left(digits[1]), abs=0.01)
    for digit, head in zip(sorted(digits, key=_centre_y), heads, strict=True):
        assert _centre_y(digit) == pytest.approx(_centre_y(head), abs=0.02)


def test_fingers_set_right_of_a_chord_stand_past_its_heads():
    """As LilyPond 2.26's probe: one column 0.3 past the heads' ink, each digit level with its
    own note — not one over the chord and one under it."""
    _middle, items = _drawn(r"\set fingeringOrientations = #'(right) <bes-1 bes'-4>4")
    digits = sorted(_digits(items), key=_centre_y)  # y grows down: the higher note first
    heads = sorted(
        (g for g in items if isinstance(g, Glyph) and g.name == "noteheadBlack"), key=_centre_y
    )
    assert [d.name for d in digits] == ["fingering4", "fingering1"]
    assert len(heads) == 2
    for digit, head in zip(digits, heads, strict=True):
        assert _ink_left(digit) == pytest.approx(_ink_right(head) + 0.3, abs=0.02)
        assert _centre_y(digit) == pytest.approx(_centre_y(head), abs=0.02)
    assert _ink_left(digits[0]) == pytest.approx(_ink_left(digits[1]), abs=0.01)


def test_fingers_set_right_of_a_chord_keep_clear_of_a_sharp_on_its_left():
    """A sharp before the heads does not move the digits past them."""
    _middle, items = _drawn(r"\set fingeringOrientations = #'(right) <cis''-1 cis'''-4>4")
    digits = sorted(_digits(items), key=_centre_y)
    heads = sorted(
        (g for g in items if isinstance(g, Glyph) and g.name == "noteheadBlack"), key=_centre_y
    )
    assert len(digits) == len(heads) == 2
    for digit, head in zip(digits, heads, strict=True):
        assert _ink_left(digit) == pytest.approx(_ink_right(head) + 0.3, abs=0.02)
