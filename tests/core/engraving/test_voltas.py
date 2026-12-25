r"""The brackets over the endings of a repeat, and the tempo and marks over them.

Where they stand is LilyPond 2.26's, measured from its PDF in staff spaces.
"""

import math
from dataclasses import replace

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, Line, Text, layout_score, metrics
from euterpes.core.engraving.arcs import along
from euterpes.core.engraving.canvas import ink_box
from euterpes.core.engraving.primitives import Anchor, Curve, Polygon
from euterpes.core.engraving.skyline import Skyline
from euterpes.core.lilypond import parse

LOW = "c'4 c' c' c'"
FLOOR = 3.13  # how far over the staff's top line a bracket's line is, with nothing under it


def _systems(first: str = LOW, second: str = LOW, before: str = LOW, after: str = "c'1 ", more=""):
    music = (
        f"\\repeat volta 2 {{ {before} }} \\alternative {{ {{ {first} }} {{ {second} }} }} {after}"
    )
    read = parse(f'\\version "2.24.0"\n{{ {more} {music} }}')
    assert not [d for d in read.diagnostics if d.severity.value == "error"]
    return layout_score(read.score, LayoutOptions(width=200, title=False)).systems


class _Drawn:
    """The brackets of a line of music, in staff spaces over its top line."""

    def __init__(self, system) -> None:
        top = system.staff_tops[0]
        lines = [i for i in system.items if isinstance(i, Line)]
        over = [line for line in lines if line.y1 < top - 1 and line.width == 0.16]
        self.lines = sorted((i.x1, i.x2, top - i.y1) for i in over if i.x2 - i.x1 > 5)
        self.hooks = sorted((i.x1, top - i.y1, top - i.y2) for i in over if i.x1 == i.x2)
        self.bars = sorted(
            (i.x1 - i.width / 2, i.x1 + i.width / 2)
            for i in lines
            if i.x1 == i.x2 and i.y1 == top and i.y2 == top + 4
        )
        self.figures = sorted(
            (box[0], i.name.removeprefix("timeSig"), top - box[3], top - box[2])
            for i in system.items
            if isinstance(i, Glyph) and i.name.startswith("timeSig") and i.scale < 0.9
            if (box := ink_box(i))
        )


def test_the_brackets_stand_over_the_staff_on_the_strokes_of_the_bar_lines():
    (system,) = _systems()
    drawn = _Drawn(system)
    before, thin, thick, after, *_ = drawn.bars
    (one, two) = drawn.lines
    assert one == pytest.approx((before[1] - 0.16, thin[0] + 0.16, FLOOR))
    assert two == pytest.approx((thick[1] - 0.16, after[0] + 0.16, FLOOR))
    # Both begin with an upright; only the one before the repeat sign is closed.
    assert [hook[0] for hook in drawn.hooks] == pytest.approx(
        [before[1] - 0.08, thin[0] + 0.08, thick[1] - 0.08]
    )
    assert {(round(up, 2), round(foot, 2)) for _x, up, foot in drawn.hooks} == {(3.21, 1.05)}


def test_the_figures_stand_in_the_corner_as_large_as_lilyponds():
    drawn = _Drawn(_systems()[0])
    assert [name for _x, name, _foot, _top in drawn.figures] == ["1", "2"]
    for (x, _name, foot, top), (left, _right, y) in zip(drawn.figures, drawn.lines, strict=True):
        assert (x - left, y - top, y - foot) == pytest.approx((1.0, 0.5, 1.77), abs=0.01)


@pytest.mark.parametrize(
    ("first", "over"),
    [
        ("c'''4 c' c' c'", 4.78),  # a high note under the figure
        ("c'4 c' c''' c'", FLOOR),  # and one with room under the line
        ("g''4 g'' g'' g''", 3.28),
    ],
)
def test_they_rise_together_over_the_highest_note_under_them(first, over):
    drawn = _Drawn(_systems(first)[0])
    assert [y for _left, _right, y in drawn.lines] == pytest.approx([over, over], abs=0.06)


def test_they_clear_a_slur_by_its_arch():
    (system,) = _systems("c'4 g'''( f''' g''')")
    top = system.staff_tops[0]
    (slur,) = (i for i in system.items if isinstance(i, Curve))
    arch = top - min(y for _x, y in along(slur, 200)) + slur.thickness / 2
    (left, right, over), _second = _Drawn(system).lines
    assert left < slur.start[0] < slur.end[0] < right
    # The closing upright stands beside the slur, so only the line has to clear it.
    assert over - 0.08 == pytest.approx(arch + 0.46, abs=0.02)


def test_endings_with_music_between_them_have_heights_of_their_own():
    (system,) = _systems(after="\\repeat volta 2 { c'1 } \\alternative { { c''''1 } { c'1 } }")
    first, second, third, fourth = (y for _left, _right, y in _Drawn(system).lines)
    assert first == second == pytest.approx(FLOOR)
    assert third == fourth > FLOOR + 2


def test_an_ending_cut_by_a_line_goes_on_without_an_upright():
    one, two = map(_Drawn, _systems(f"{LOW} \\break {LOW}"))
    assert len(one.hooks) == 1  # no upright where the line ends
    assert one.lines[0][1] == pytest.approx(one.bars[-1][1])
    assert [name for _x, name, *_ in two.figures] == ["2"]
    assert two.lines[0][0] < two.hooks[0][0] - 5  # its first upright closes it


@pytest.mark.parametrize(("key", "signs"), [("", 0), ("\\key aes \\major", 4), ("\\time 3/4", 0)])
def test_one_that_begins_a_line_begins_after_the_signs(key, signs):
    broken = f"{LOW} \\break" if "3/4" not in key else "c'2. \\break"
    second = "c'2." if "3/4" in key else LOW
    line = _systems(second, second, before=broken, after=second, more=key)[1]
    opening = [
        ink_box(i)[1]
        for i in line.items
        if isinstance(i, Glyph) and i.name.startswith(("gClef", "accidentalFlat"))
    ]
    assert len(opening) == signs + 1
    assert _Drawn(line).lines[0][0] == pytest.approx(max(opening) + 0.32)


def test_one_that_begins_a_line_with_a_new_time_begins_after_it():
    line = _systems("\\time 3/4 c'2.", LOW, before=f"{LOW} \\break")[1]
    time = [
        ink_box(i)[1]
        for i in line.items
        if isinstance(i, Glyph) and i.name.startswith("timeSig") and i.scale > 0.9
    ]
    assert _Drawn(line).lines[0][0] == pytest.approx(max(time) + 0.32)


def test_one_that_goes_on_begins_further_from_the_signs():
    line = _systems(f"{LOW} \\break {LOW}")[1]
    clef = next(ink_box(i)[1] for i in line.items if isinstance(i, Glyph) and "Clef" in i.name)
    assert _Drawn(line).lines[0][0] == pytest.approx(clef + 0.84)


def test_one_that_ends_the_piece_is_closed_on_its_last_stroke():
    (system,) = _systems(after='\\bar "|."')
    drawn = _Drawn(system)
    assert len(drawn.hooks) == 4
    assert drawn.lines[1][1] == pytest.approx(drawn.bars[-1][1])


@pytest.mark.parametrize(
    ("passes", "figures", "dashes"),
    [
        ("1,2", "12", 0),
        ("1,2,3", "13", 1),
        ("1,3", "13", 0),
        ("1,2,3,5", "135", 1),
        ("11", "11", 0),
    ],
)
def test_the_passes_are_named_as_lilypond_names_them(passes, figures, dashes):
    read = parse("{ \\repeat volta 2 { c'1 } \\alternative { { c'1 } { c'1 } } c'1 }").score
    volta = replace(read.voltas[0], label=", ".join(f"{n}." for n in passes.split(",")))
    (system,) = layout_score(
        replace(read, voltas=(volta,)), LayoutOptions(width=200, title=False)
    ).systems
    top = system.staff_tops[0]
    assert "".join(name for _x, name, *_ in _Drawn(system).figures) == figures
    dash = [i for i in system.items if isinstance(i, Line) and i.width == 0.17 and i.y1 < top]
    assert len(dash) == dashes


def test_other_words_of_an_ending_are_words():
    read = parse("{ \\repeat volta 2 { c'1 } \\alternative { { c'1 } { c'1 } } c'1 }").score
    voltas = (replace(read.voltas[0], label="Fine 2"), read.voltas[1])
    options = LayoutOptions(width=200, title=False)
    (system,) = layout_score(replace(read, voltas=voltas), options).systems
    assert [i.text for i in system.items if isinstance(i, Text)] == ["Fine 2"]


class TestTempo:
    """A tempo stands outside the brackets, and a rehearsal mark outside the tempo."""

    @staticmethod
    def _over(system, words: str) -> float:
        text = next(i for i in system.items if isinstance(i, Text) and i.text == words)
        return system.staff_tops[0] - text.y

    def test_its_letters_end_a_little_over_the_staff(self):
        (system,) = _systems(before=f'\\tempo "Meno" {LOW}')
        assert self._over(system, "Meno") == pytest.approx(0.85)
        (system,) = _systems(before=f'\\tempo "Allegro" {LOW}')
        assert self._over(system, "Allegro") == pytest.approx(1.33, abs=0.01)  # the g hangs

    def test_it_stands_over_a_bracket_and_a_mark_over_it(self):
        (system,) = _systems(f'\\tempo "Meno" \\mark "B" {LOW}')
        assert self._over(system, "Meno") == pytest.approx(FLOOR + 0.08 + 0.46)
        assert self._over(system, "B") > self._over(system, "Meno") + 1.5

    def test_it_stands_over_a_slur(self):
        (system,) = _systems(before="\\tempo \"Meno\" c'''4( d''' e''' c''')")
        (slur,) = (i for i in system.items if isinstance(i, Curve))
        word = next(i for i in system.items if isinstance(i, Text) and i.text == "Meno")
        under = [y for x, y in along(slur, 200) if word.x < x < word.x + 4.6]
        assert word.y == pytest.approx(min(under) - 0.46, abs=0.2)

    def test_two_that_would_meet_stand_one_over_the_other(self):
        (system,) = _systems(before="\\tempo \"Allegro molto\" c'4 \\tempo \"Meno\" c' c' c'")
        assert self._over(system, "Meno") > self._over(system, "Allegro molto") + 1.5


class TestSkyline:
    """The highest ink over a stretch of a line."""

    @staticmethod
    def _of(*items) -> Skyline:
        return Skyline(items, lambda text, size, bold: size * len(text) * (2 if bold else 1))

    def test_nothing_is_infinitely_low(self):
        assert self._of().edge(0, 100) == math.inf

    def test_a_slope_is_as_high_as_it_is_there(self):
        beam = Polygon(((0.0, 0.0), (20.0, -10.0), (20.0, -9.5), (0.0, 0.5)))
        assert self._of(beam).edge(1.0, 2.0) == pytest.approx(-1.0, abs=0.3)
        assert self._of(beam).edge(19.0, 30.0) == pytest.approx(-10.0)

    def test_words_reach_from_where_they_are_held(self):
        left = self._of(Text(10.0, 0.0, "abc", 1.0))
        right = self._of(Text(10.0, 0.0, "abc", 1.0, Anchor.RIGHT))
        middle = self._of(Text(10.0, 0.0, "abc", 1.0, Anchor.CENTRE))
        for sky, inside, beside in ((left, 12.5, 9.5), (right, 7.5, 10.5), (middle, 11.0, 12.0)):
            assert sky.edge(inside, inside + 0.1) == pytest.approx(-0.72)
            assert sky.edge(beside, beside + 0.1) == math.inf

    def test_the_feet_of_the_ink_are_found_too(self):
        items = (
            Glyph(5.0, 2.0, "noteheadBlack"),
            Line(10.0, -3.0, 20.0, 1.0, 0.2),
            Line(30.0, 1.0, 30.0, 4.0, 0.2),
            Text(40.0, 0.0, "gg", 1.0),
        )
        feet = Skyline(items, lambda text, size, bold: size * len(text), down=True)
        assert feet.edge(5.2, 5.4) == 2.0 + metrics.box("noteheadBlack").bottom
        assert feet.edge(19.6, 25.0) == pytest.approx(1.1)
        assert feet.edge(10.0, 10.1) == pytest.approx(-2.7, abs=0.11), "its lower side is there"
        assert feet.edge(29.95, 30.0) == 4.0
        assert feet.edge(41.0, 41.5) == pytest.approx(0.22)
        assert feet.edge(50, 60) == -math.inf
        feet.add_edge((50.0, 51.0, 7.0))
        assert feet.edge(50, 60) == 7.0

    def test_long_ink_is_found_everywhere_along_it(self):
        rule = self._of(Line(0.0, -3.0, 90.0, -3.0, 0.2))
        assert [rule.edge(x, x + 1) for x in (0.5, 40.0, 88.0)] == pytest.approx([-3.1] * 3)

    def test_a_sign_is_as_high_as_its_ink(self):
        head = self._of(Glyph(5.0, 2.0, "noteheadBlack"))
        assert head.edge(5.2, 5.4) == 2.0 + metrics.box("noteheadBlack").top
