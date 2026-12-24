r"""Dynamics and hairpins as LilyPond sets them, in a file that places its own lines.

The numbers are LilyPond 2.26's, read from its PDF of the same music in staff spaces: how far
right of the nearest note's middle the ink of a dynamic has its own, or a hairpin its ends, and
how far under the staff's top line the letters stand or the hairpin's middle is.
"""

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, Line, layout_score, metrics
from euterpes.core.engraving.dynamic_lines import half_height, ink_middle
from euterpes.core.engraving.primitives import Text
from euterpes.core.lilypond import parse

LETTERS = {"Forte": "f", "Piano": "p", "MF": "mf", "FF": "ff", "Sforzato": "sfz"}
AT = r"\once \override DynamicLineSpanner.Y-offset = #"


def _system(music, width=200.0):
    place = r"NonMusicalPaperColumn.line-break-system-details = #'((Y-offset . 30))"
    text = f"\\new Staff {{ \\time 4/4 \\once \\override Score.{place} {music} }}"
    return layout_score(parse(text).score, LayoutOptions(width=width)).systems


def _middle(glyph):
    box = metrics.box(glyph.name)
    return glyph.x + (box.left + box.right) / 2


def _notes(system):
    names = ("notehead", "rest")
    return [
        _middle(item)
        for item in system.items
        if isinstance(item, Glyph) and item.name.startswith(names)
    ]


def _beside(system, x):
    return min((x - note for note in _notes(system)), key=abs)


def _dynamics(system):
    """Each dynamic: its letters, how far beside its note it is and how low its line."""
    signs = [
        item for item in system.items if isinstance(item, Glyph) and item.name.startswith("dynamic")
    ]
    return [
        (
            LETTERS[sign.name.removeprefix("dynamic")],
            _beside(system, _middle(sign)),
            sign.y - system.staff_tops[0],
        )
        for sign in sorted(signs, key=lambda sign: sign.x)
    ]


def _hairpins(system):
    """Each hairpin: its left, its right, how low its middle is and how wide it opens."""
    sloped = [item for item in system.items if isinstance(item, Line) and item.y1 != item.y2]
    sloped = sorted((s for s in sloped if s.x1 != s.x2), key=lambda s: (s.x1, s.y1 + s.y2))
    return [
        (
            upper.x1,
            upper.x2,
            (upper.y1 + upper.y2 + lower.y1 + lower.y2) / 4 - system.staff_tops[0],
            (abs(lower.y1 - upper.y1), abs(lower.y2 - upper.y2)),
        )
        for upper, lower in zip(sloped[::2], sloped[1::2], strict=True)
    ]


@pytest.mark.parametrize(
    ("music", "found"),
    [
        (r"c''4\f c''\p c''\mf r", [("f", 0.04, 6.55), ("p", -0.28, 6.72), ("mf", 0.16, 6.80)]),
        (
            r"g4\f a\p b\mf c'\ff",
            [("f", 0, 9.52), ("p", -0.28, 8.31), ("mf", 0.16, 7.84), ("ff", 0, 8)],
        ),
        (r"e'8[\p c' g f'] c''4\f r4", [("p", -0.28, 6.31), ("f", 0.04, 6.55)]),
        (r"g'4(\f f' g')\p g'", [("f", 0.04, 7.09), ("p", -0.28, 6.19)]),
        (r"a'4(\p e') r2", [("p", -0.28, 6.16)]),
        (r"e''4( d'')^\mf r2", [("mf", 0.16, -1.47)]),
        (r"g'4-.\p g'-.\f g'2-_\f", [("p", -0.28, 6.28), ("f", 0.04, 6.75), ("f", 0.04, 7.70)]),
        (r"<< { e''4\f a' g' f'\p } \\ { c'4 a c' e } >>", [("f", 0, 7.88), ("p", -0.28, 11.58)]),
        (
            r"g'4^\f g'^\p c'''^\f c'''^\p",
            [("f", 0.04, -1.34), ("p", -0.28, -1.23), ("f", 0.04, -3.83), ("p", -0.28, -3.73)],
        ),
        (r"r4\f r2\p r4\mf", [("f", 0.07, 6.55), ("p", -0.28, 5.82), ("mf", 0.19, 6.55)]),
        (r"g'4-\tweak extra-offset #'(-0.65 . 0.5)\f g' g' g'", [("f", -0.61, 6.05)]),
    ],
    ids=[
        "stems",
        "ledgers",
        "beam",
        "slur",
        "steep slur",
        "slur over",
        "scripts",
        "voices",
        "above",
        "rests",
        "moved",
    ],
)
def test_a_dynamic_stands_where_lilypond_has_it(music, found):
    (system,) = _system(music)
    assert [name for name, *_place in _dynamics(system)] == [name for name, *_place in found]
    for (_name, right, down), (_text, theirs, under) in zip(_dynamics(system), found, strict=True):
        assert (right, down) == (
            pytest.approx(theirs, abs=0.07),
            pytest.approx(under, abs=0.13),
        ), "Bravura's letters are not quite Feta's"


def test_a_tempo_over_a_moved_dynamic_stays():
    """``extra-offset`` moves the letters once all has its place, as LilyPond says of it."""
    marked = r"""\tempo "Lento" c'''4^{}\f c''' c''' c'''"""
    kept, moved = (
        _system(marked.replace("{}", move))[0]
        for move in ("", r"\tweak extra-offset #'(0 . -1.5) ")
    )
    assert moved.staff_tops == kept.staff_tops and moved.tempos == kept.tempos
    ((_f, _right, before),), ((_f, _right, after),) = _dynamics(kept), _dynamics(moved)
    assert after - before == pytest.approx(1.5)


@pytest.mark.parametrize(
    ("music", "line", "ends"),
    [
        (r"g'4\p\< a b' c''\f", 7.99, [(-1.27, 1.36)]),
        (r"g'4\p\< a' b'\f\> c''\p", 6.72, [(-1.27, 1.36), (-1.36, -0.36)]),
        (r"g'4^\p^\< g' g' c'''^\f", -3.83, [(-1.27, 1.36)]),
        (r"g'16\p\< g'16\! r8 r4 r2", 5.97, [(-0.77, 0.65)]),
    ],
)
def test_a_hairpin_stands_on_the_line_of_the_dynamics_at_its_ends(music, line, ends):
    (system,) = _system(music)
    assert [down for _name, _right, down in _dynamics(system)] == [
        pytest.approx(line, abs=0.13) for _each in _dynamics(system)
    ]
    found = _hairpins(system)
    middle = pytest.approx(_dynamics(system)[0][2] - 0.62, abs=0.05)
    assert [down for _left, _right, down, _open in found] == [middle] * len(ends)
    beside = [(_beside(system, left), _beside(system, right)) for left, right, *_ in found]
    assert beside == [pytest.approx(each, abs=0.08) for each in ends]


def test_a_dynamic_stands_clear_of_the_one_before_it():
    (system,) = _system(r"g'16\mf g'\sfz g'8 r4 r2")
    (alone,) = _system(r"g'16 g'\sfz g'8 r4 r2")
    first, second = (down for *_place, down in _dynamics(system))
    assert first == pytest.approx(6.55, abs=0.05)
    assert second > _dynamics(alone)[0][2] + 0.3


def test_two_hairpins_that_meet_at_a_note_leave_room_between_them():
    (system,) = _system(r"g'4\< g'\> g'\! g'")
    (left, right, down, opened), (next_left, next_right, _down, closing) = _hairpins(system)
    beside = [_beside(system, x) for x in (left, right, next_left, next_right)]
    assert beside == pytest.approx([-0.65, -0.33, 0.33, 0.65], abs=0.07)
    assert down == pytest.approx(5.37, abs=0.05)
    assert (opened, closing) == (pytest.approx((0, 4 / 3)), pytest.approx((4 / 3, 0)))


def test_a_hairpin_to_the_first_note_of_a_bar_ends_before_the_bar_line():
    (system,) = _system(r"g'1\p\< | c''1\f")
    ((_left, right, *_rest),) = _hairpins(system)
    bar = min(
        item.x1
        for item in system.items
        if isinstance(item, Line)
        and item.x1 == item.x2
        and item.event_id is None
        and item.x1 > right
    )
    assert bar - right == pytest.approx(0.9, abs=0.12), "one space from the line's right edge"


def test_a_hairpin_broken_between_two_lines_goes_on_as_wide():
    first, second = _system(r"\autoBreaksOff g'2 g'\< \break g'2 g'\!")
    ((_left, right, _down, opened),) = _hairpins(first)
    ((left, _right, _down, widening),) = _hairpins(second)
    assert opened == pytest.approx((0, 4 / 3 * 2 / 3), abs=0.01)
    assert widening == pytest.approx((4 / 3 * 1 / 3, 4 / 3), abs=0.01)
    assert right == pytest.approx(first.right, abs=0.1)
    assert left < _notes(second)[0]


def test_the_words_of_a_hairpin_stand_on_the_line_of_its_dynamics():
    (system,) = _system(r"g'4\p\cresc g' g' g'\f")
    (word,) = [item for item in system.items if isinstance(item, Text)]
    assert word.text == "cresc."
    lines = [down for _name, _right, down in _dynamics(system)]
    assert [word.y - system.staff_tops[0]] * 2 == pytest.approx(lines, abs=0.05)


@pytest.mark.parametrize(
    ("music", "lines"),
    [
        (f"{AT}-6 g'4\\f g'\\p g' g'", [8.6, 5.82]),
        (f"{AT}-7 g'4\\< g' {AT}-3 g'\\f g'", [9.6]),
        (f"{AT}-3 g4\\f g'\\p g' g'", [9.38, 5.82]),
        (f"{AT}6 g'4^\\f g' g' g'", [-3.4]),
    ],
    ids=["one", "the hairpin's", "as near as it can", "above"],
)
def test_a_line_of_dynamics_stands_where_the_file_says(music, lines):
    (system,) = _system(music)
    assert [down for *_place, down in _dynamics(system)] == pytest.approx(lines, abs=0.06)


def test_a_hairpin_alone_stands_where_the_file_says():
    (system,) = _system(f"{AT}-7 g'4\\< g' g' g'\\!")
    ((*_ends, down, _open),) = _hairpins(system)
    assert down == pytest.approx(9.0)


@pytest.mark.parametrize(
    ("dynamic", "middle", "over", "under"),
    [("f", 0.03, 1.28, 1.32), ("p", -0.28, 0.58, 1.22), ("mf", 0.15, 1.28, 1.32)],
)
def test_the_ink_of_a_dynamic_is_known(dynamic, middle, over, under):
    assert ink_middle(dynamic) == pytest.approx(middle, abs=0.01)
    assert half_height(dynamic, down=False) == pytest.approx(over, abs=0.01)
    assert half_height(dynamic, down=True) == pytest.approx(under, abs=0.01)


def test_only_the_part_of_a_dynamic_by_a_stem_counts():
    assert half_height("f", False, -0.65, -0.52) < 0 < half_height("f", False, 0.52, 0.65)
