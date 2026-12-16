"""Beams run and stems end where LilyPond puts them.

The fixtures in ``tests/fixtures/lilypond`` are LilyPond 2.26.0's own answers: ``beams.ly``
and ``stems.ly`` are probes whose callbacks print every beam's positions and every stem's end,
and the JSON files hold what they printed. To make them again, run ``lilypond beams.ly`` and
``lilypond stems.ly`` and parse their standard output (one line per beam or stem).
"""

import json
from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.beam_quanting import (
    BeamedStem,
    beam_positions,
    beam_translation,
    natural_up,
    unbeamed_stem_end,
)
from euterpes.core.engraving.beams import BEAM_THICKNESS, QUANT_BEAM, QUANT_LINE
from euterpes.core.engraving.primitives import Line, Polygon
from euterpes.core.lilypond import parse

FIXTURES = Path(__file__).parents[2] / "fixtures" / "lilypond"
BEAMS = json.loads((FIXTURES / "beams.json").read_text(encoding="utf-8"))
STEMS = json.loads((FIXTURES / "stems.json").read_text(encoding="utf-8"))
LILYPOND_THICKNESS, LILYPOND_LINE = 0.48, 0.1


@pytest.mark.parametrize("row", BEAMS, ids=[row["label"] for row in BEAMS])
def test_every_probe_beam_lies_where_lilypond_puts_it(row):
    stems = [
        BeamedStem(x, (position, position), row["beams"], row["up"])
        for x, position in zip(row["xs"], row["positions"], strict=True)
    ]
    left, right = beam_positions(stems, row["span"], LILYPOND_THICKNESS, LILYPOND_LINE)
    assert left == pytest.approx(row["left"], abs=0.006)
    assert right == pytest.approx(row["right"], abs=0.006)


@pytest.mark.parametrize(
    "row", STEMS, ids=[f"{r['position']}_{'up' if r['up'] else 'down'}_{r['flags']}" for r in STEMS]
)
def test_every_probe_stem_ends_where_lilypond_ends_it(row):
    end = unbeamed_stem_end((row["position"], row["position"]), row["up"], row["flags"])
    assert end == pytest.approx(row["end"], abs=0.006)


def test_the_natural_direction_is_down_from_above_the_middle_line():
    assert natural_up((-6, -6)) is True
    assert natural_up((2, 2)) is False
    assert natural_up((0, 0)) is None
    assert natural_up((-3, 3)) is None  # a chord balanced on the middle line
    assert natural_up((-1, 4)) is False


def test_up_to_three_beams_fill_two_spaces_and_four_or_more_spread_over_three():
    assert beam_translation(3, 0.48, 0.1) == pytest.approx(0.81)
    assert beam_translation(4, 0.48, 0.1) == pytest.approx((3 + 0.1 - 0.48) / 3)


# Through the engraver ---------------------------------------------------------------------------


def _drawn(music: str):
    document = parse(rf"\new Staff {{ \time 2/4 {music} }}")
    assert not [d for d in document.diagnostics if d.severity.name != "INFO"]
    layout = layout_score(document.score, LayoutOptions(width=120.0, title=False), None)
    system = layout.systems[0]
    middle = system.staff_tops[0] + 2.0
    stems = [  # the vertical lines that belong to a note: not the bar line
        i for i in system.items if isinstance(i, Line) and i.x1 == i.x2 and i.event_id is not None
    ]
    beams = [i for i in system.items if isinstance(i, Polygon)]
    return middle, stems, beams


def _beam_centre(beams: list[Polygon], stems: list[Line], middle: float) -> float:
    """The centre of the outermost beam, in spaces above the middle line, as LilyPond counts."""
    up = stems[0].y2 < stems[0].y1
    ys = sorted({y for beam in beams for _x, y in beam.points})
    outer = ys[0] if up else ys[-1]
    inner = outer + BEAM_THICKNESS if up else outer - BEAM_THICKNESS
    return middle - (outer + inner) / 2


@pytest.mark.parametrize(
    ("music", "position"),
    [
        (r"\stemUp c'8[ c' c' c']", 0.0),  # straddling the middle line
        (r"\stemUp d'8[ d' d' d']", 0.81),  # hanging from the line above
        (r"\stemUp c''8[ c'' c'' c'']", 2.81),  # the wrong way: shortened
        (r"\stemUp e''8[ e'' e'' e'']", 3.81),  # not shorter than the least allowed
        (r"\stemDown c'8[ c' c' c']", -5.5),
        (r"\stemDown g''16[ g'' g'' g'' g'' g'' g'' g'']", -0.81),
        (r"\stemDown a''16[ a'' a'' a'' a'' a'' a'' a'']", 0.0),  # never past the middle line
        (r"\stemUp c'16[ e' f' g' a' g' f' e']", 1.81),  # an arch is level
    ],
)
def test_a_level_beam_is_drawn_at_lilyponds_position(music, position):
    middle, stems, beams = _drawn(music)
    assert _beam_centre(beams, stems, middle) == pytest.approx(position, abs=0.02)


def test_the_stems_stop_at_the_centre_of_the_outermost_beam():
    middle, stems, beams = _drawn(r"\stemUp d'8[ d' d' d']")
    centre = middle - _beam_centre(beams, stems, middle)
    assert len(stems) == 4
    assert all(stem.y2 == pytest.approx(centre, abs=1e-9) for stem in stems)


def test_a_rising_run_slopes_with_its_notes_and_a_falling_one_against():
    _middle, stems, beams = _drawn(r"\stemUp c'16[ d' e' f' g' a' b' c'']")
    tops = [min(y for _x, y in beam.points) for beam in beams]
    assert min(tops) < max(tops)  # not level
    assert stems[0].y2 > stems[-1].y2  # the beam climbs with the notes


def test_inner_beams_hang_one_translation_further_in():
    _middle, _stems, beams = _drawn(r"\stemUp c'16[ c' c' c' c' c' c' c']")
    tops = sorted({min(y for _x, y in beam.points) for beam in beams})
    assert len(tops) == 2
    assert tops[1] - tops[0] == pytest.approx(beam_translation(2, QUANT_BEAM, QUANT_LINE))
    assert tops[1] - tops[0] == pytest.approx(0.81)  # LilyPond's, with its own thicknesses


@pytest.mark.parametrize(
    ("music", "end"),
    [
        ("c'4", 1.0),  # 3.5 spaces up from c'
        ("b'4", -6.667),  # a middle-line note's stem is a little shorter
        (r"\stemUp f''4", 9.333),  # forced the wrong way: shortened, the more the higher
        (r"\stemUp b''4", 12.0),  # until a whole space is taken off
        ("c'32", 2.5),  # a longer stem for three flags
        ("c'''4", 0.0),  # a stem that would not reach the middle line is lengthened to it
    ],
)
def test_an_unbeamed_stem_is_as_long_as_lilypond_makes_it(music, end):
    middle, stems, _beams = _drawn(music)
    assert len(stems) == 1
    assert (middle - stems[0].y2) * 2 == pytest.approx(end, abs=0.01)
