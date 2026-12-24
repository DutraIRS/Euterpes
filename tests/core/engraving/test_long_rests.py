r"""Rests of several bars printed as one with their number (``\compressMMRests``).

The numbers are LilyPond 2.26's, measured from its PDF in staff spaces.
"""

from fractions import Fraction
from itertools import pairwise

import pytest

from euterpes.core.engraving import Glyph, LayoutOptions, Line, layout_score
from euterpes.core.engraving.options import Spacing
from euterpes.core.engraving.primitives import Polygon
from euterpes.core.lilypond import parse
from euterpes.core.timing import Timeline


def _score(music: str, extra: str = ""):
    return parse(f'\\version "2.24.0"\n{{ {music} }}\n{extra}').score


def _joined(music: str) -> tuple[tuple[int, int], ...]:
    return _score(music).joined


def _items(music: str, kind: type, **options):
    layout = layout_score(_score(music), LayoutOptions(width=200, title=False, **options))
    return [item for system in layout.systems for item in system.items if isinstance(item, kind)]


def _named(music: str) -> list[str]:
    return [glyph.name for glyph in _items(music, Glyph) if glyph.event_id is not None]


def _bar_lines(music: str) -> list[float]:
    lines = [i for i in _items(music, Line) if i.event_id is None and i.x1 == i.x2]
    return sorted({line.x1 for line in lines})


@pytest.mark.parametrize(
    ("music", "runs"),
    [
        ("\\compressMMRests { c'1 R1*8 d'1 R1*2 }", ((1, 8), (10, 2))),
        ("\\compressEmptyMeasures c'1 R1*8 d'1 \\expandEmptyMeasures R1*2", ((1, 8),)),
        ("\\set Score.skipBars = ##t R1*3 \\set Score.skipBars = ##f R1*3", ((0, 3),)),
        ("c'1 R1*8", ()),  # nothing asks for it
        ("\\compressMMRests { R1 R1 R1 }", ()),  # three rests, each of its bar
        ("\\compressEmptyMeasures R1*2 R1*3", ((0, 2), (2, 3))),
        ("\\compressMMRests { \\time 3/4 R2.*4 \\time 2/4 R2*3 }", ((0, 4), (4, 3))),
        ("\\compressMMRests R1*4 \\compressMMRests { c'1 }", ((0, 4),)),
        ("\\compressEmptyMeasures c'\\breve d'1", ((0, 2),)),  # as LilyPond has it
        ("<< { \\compressEmptyMeasures R1*2 } \\\\ { c'\\breve } >>", ((0, 2),)),
    ],
)
def test_which_rests_print_as_one(music, runs):
    assert _joined(music) == runs


def test_spacers_beside_a_joined_rest_change_nothing():
    music = r"{ \time 3/4 c''2. \compressMMRests R2.*3 c''2. }"
    beside = rf"<< {music} \\ {{ s2. s1*2 s4 s2. }} >>"
    assert _joined(beside) == ((1, 3),)
    assert _bar_lines(beside) == _bar_lines(music)


def test_anything_that_begins_in_another_staff_ends_a_joined_rest():
    r"""``\compressMMRests`` joins what begins with its rest, ``skipBars`` the rest after too."""
    staves = "<< \\new Staff { %s R1*8 } \\new Staff { R1*3 R1*5 } >>"
    assert _joined(staves % "\\compressEmptyMeasures") == ((0, 3), (3, 5))
    one = "<< \\new Staff { \\compressMMRests R1*8 } \\new Staff { R1*3 R1*5 } >>"
    assert _joined(one) == ((0, 3),)
    notes = "<< \\new Staff { \\compressEmptyMeasures R1*8 } \\new Staff { R1*3 c'1 R1*4 } >>"
    assert _joined(notes) == ((0, 3), (4, 4))


def test_a_layout_block_may_ask_for_it():
    for asked in ("\\compressEmptyMeasures", "skipBars = ##t"):
        text = f"\\score {{ {{ R1*4 }} \\layout {{ \\context {{ \\Score {asked} }} }} }}"
        assert parse(f'\\version "2.24.0"\n{text}\n').score.joined == ((0, 4),)


def test_the_old_signs_stand_for_eight_four_two_and_one():
    signs = _named("\\compressMMRests { R1*7 }")
    assert signs == ["restLonga", "restDoubleWhole", "restWhole", "timeSig7"]
    assert _named("\\compressMMRests { R1*10 }") == [
        *("restLonga", "restLonga", "restDoubleWhole"),
        *("timeSig1", "timeSig0"),
    ]


def test_the_thick_bar_fills_seven_tenths_of_its_bar():
    music = "\\compressMMRests { c'1 R1*24 d'1 }"
    left, right = _bar_lines(music)[:2]
    ends = [x for block in _items(music, Polygon) for x, _y in block.points]
    assert max(ends) - min(ends) - 0.26 == pytest.approx(0.7 * (right - left - 0.16), abs=0.05)
    assert (max(ends) + min(ends)) / 2 == pytest.approx((left + right) / 2, abs=0.01)
    assert [name for name in _named(music) if name.startswith("timeSig")] == [
        "timeSig2",
        "timeSig4",
    ]


def test_the_file_says_from_how_many_bars_on_the_thick_bar_is_used():
    limit = "\\override MultiMeasureRest.expand-limit = #1"
    assert _items(f"{limit} \\compressMMRests R1*2", Polygon)
    assert not _items("\\compressMMRests R1*2", Polygon)


def test_a_bar_grows_by_two_spaces_when_its_rest_is_twice_as_long():
    limit = "\\override MultiMeasureRest.expand-limit = #1"
    lines = _bar_lines(f"{limit} \\compressMMRests {{ c'1 R1*4 R1*8 R1*16 c'1 }}")
    four, eight, sixteen = (b - a for a, b in pairwise(lines[:4]))
    assert eight - four == pytest.approx(2.0, abs=0.01)
    assert sixteen - eight == pytest.approx(2.0, abs=0.01)


def test_two_voices_that_rest_together_print_one_number():
    music = "<< { \\compressEmptyMeasures R1*8 } \\\\ { R1*8 } >>"
    names = _named(music)
    assert names.count("timeSig8") == 1 and names.count("restLonga") == 4


def test_the_rest_stands_in_the_middle_of_what_the_signs_of_its_bar_leave():
    music = "\\compressEmptyMeasures c'1 \\time 2/4 R2*4 c'2"
    (rest,) = (glyph for glyph in _items(music, Glyph) if glyph.name == "restLonga")
    left, right = _bar_lines(music)[:2]
    time = max(g.x for g in _items(music, Glyph) if g.name == "timeSig4" and g.event_id is None)
    assert rest.x + 0.25 > (left + right) / 2 + 0.5
    assert time < rest.x


def test_the_score_keeps_every_bar_and_the_line_says_which_it_holds():
    score = _score("\\compressEmptyMeasures c'1 R1*8 d'1")
    assert len(score.bars) == 10
    (system,) = layout_score(score, LayoutOptions(width=90)).systems
    assert system.bars == tuple(range(10))
    # The cursor goes evenly through the long rest.
    xs = [x for _index, _line, x in layout_score(score, LayoutOptions(width=90)).barlines([9])]
    assert xs[0] > 20
    stops = {stop.position: stop.x for stop in system.stops}
    assert Fraction(1) in stops and Fraction(9) in stops and Fraction(4) not in stops


def test_at_constant_speed_and_on_one_line_every_bar_is_drawn():
    """Joined, a rest of eight bars would pass at another speed than the music around it."""
    score = _score("\\compressEmptyMeasures c'1 R1*8 d'1")
    seconds = Timeline(score).written_seconds
    speed = LayoutOptions(width=400, title=False, spacing=Spacing.CONSTANT_SPEED)
    for layout in (
        layout_score(score, speed, seconds),
        layout_score(score, LayoutOptions(width=400, title=False, single_line=True)),
    ):
        names = [i.name for s in layout.systems for i in s.items if isinstance(i, Glyph)]
        assert names.count("restWhole") == 8 and "timeSig8" not in names


def test_bar_lines_measured_on_a_page_count_a_joined_rest_as_one_bar():
    block = '\\version "2.24.0"\neuterpes-bars = #(define-void-function (arg) (string?) #t)\n'
    music = "\\compressEmptyMeasures \\euterpes-bars \"14 40 60\" c'1 R1*8 d'1"
    score = parse(f"{block}{{ {music} }}\n").score
    (system,) = layout_score(score, LayoutOptions(width=90, title=False)).systems
    found = [i.x1 - system.left for i in system.items if isinstance(i, Line) and i.x1 == i.x2]
    assert sorted({round(x, 1) for x in found if x > 1})[:3] == pytest.approx([14, 40, 60], abs=0.2)
