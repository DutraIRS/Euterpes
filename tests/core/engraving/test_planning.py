"""Constant-speed spacing (B9): dense bars widen their line instead of crushing their notes."""

from fractions import Fraction
from itertools import pairwise
from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, Spacing
from euterpes.core.engraving.analysis import Analysis, analyse
from euterpes.core.engraving.planning import BARLINE_WIDTHS, Plan, Planner
from euterpes.core.lilypond import parse
from euterpes.core.timing import Timeline
from euterpes.paths import resource_path
from tests.builders import simple_score

PIECES = (
    "seikilos-epitaph",
    "beethoven-piano-sonata-no-1-i-allegro",
    "chopin-nocturne-op-9-no-2",
    "rachmaninoff-prelude-op-3-no-2",
)
WIDTH = 120.0


def _plans(score, width: float = WIDTH) -> tuple[Analysis, list[Plan]]:
    analysis = analyse(score)
    options = LayoutOptions(width=width, spacing=Spacing.CONSTANT_SPEED)
    return analysis, Planner(analysis, options, Timeline(score).written_seconds).plans()


def _collisions(analysis: Analysis, plan: Plan) -> list[str]:
    """Neighbouring columns that touch, and bar lines over a head, along one line."""
    found = []
    columns = [column for index in plan.bars for column in analysis.columns[index]]
    for one, two in pairwise(columns):
        if plan.centres[two.onset] - plan.centres[one.onset] < one.tail + two.lead - 1e-9:
            found.append(f"columns at {one.onset} and {two.onset}")
    for index, following in pairwise(plan.bars):
        last, first = analysis.columns[index][-1], analysis.columns[following][0]
        line = plan.barlines[index]
        end = line + BARLINE_WIDTHS[analysis.score.bars[index].barline]
        before = line < plan.centres[last.onset] + last.tail
        if before or end > plan.centres[first.onset] - first.lead:
            found.append(f"bar line {index}")
    return found


@pytest.fixture(scope="module", params=PIECES)
def piece(request):
    path = Path(resource_path("library_seed")) / request.param / f"{request.param}.ly"
    return _plans(parse(path.read_text(encoding="utf-8")).score)


def test_nothing_overlaps_at_constant_speed(piece):
    analysis, plans = piece
    for plan in plans:
        if len(plan.bars) > 1:  # a lone bar too dense for any line is squeezed: tested below
            assert _collisions(analysis, plan) == []


def test_every_line_fits_its_width(piece):
    _analysis, plans = piece
    for plan in plans:
        assert plan.right <= WIDTH + 1e-6


def test_a_name_wider_than_the_line_leaves_each_bar_a_line():
    score = parse(
        r"""\new Staff \with { instrumentName = "A very long name for an instrument indeed" }
        { c'4 d' e' f' | g'1 }"""
    ).score
    _analysis, plans = _plans(score, width=20.0)  # no room left beside the name
    assert [plan.bars for plan in plans] == [[0], [1]]


def test_a_dense_bar_widens_its_line_instead_of_crushing():
    score = simple_score(" ".join(["C4:1/16", "E4:1/16"] * 8) + " C4:1")
    analysis, plans = _plans(score)
    assert len(plans) == 1
    assert _collisions(analysis, plans[0]) == []
    dense, sparse = (plans[0].barlines[index] - plans[0].bar_starts[index] for index in (0, 1))
    assert dense == pytest.approx(sparse, rel=0.2)  # one speed along the line: same time, same room


def test_bars_go_to_a_new_line_when_their_need_does_not_fit():
    score = simple_score(" ".join(["C4:1/16"] * 16) + " " + " ".join(["D4:1/16"] * 16))
    _analysis, plans = _plans(score, width=40)
    assert [plan.bars for plan in plans] == [[0], [1]]


def test_a_closing_chord_after_a_repeat_stands_in_the_middle_of_a_wide_bar():
    """Hanon's edition: the last chord after the repeat, centred in a bar of about 9 spaces."""
    text = r"""{ \repeat volta 2 { c'8 d' e' f' g' a' g' f' | e' d' c' d' e' f' e' d' | }
      c'1 \bar "|." }"""

    def plan_of(written: str) -> tuple[Plan, Fraction]:
        score = parse(written).score
        (plan,) = Planner(analyse(score), LayoutOptions(width=200.0), None).plans()
        return plan, score.bars[2].start  # one line, the last: set as it is, not stretched

    plan, chord = plan_of(text)
    start, end = plan.bar_starts[2], plan.barlines[2]
    assert end - start == pytest.approx(9.0)
    assert plan.centres[chord] == pytest.approx((start + end) / 2)
    other, chord = plan_of(text.replace(r"\repeat volta 2 ", ""))
    middle = (other.bar_starts[2] + other.barlines[2]) / 2
    assert other.centres[chord] < middle - 1.0  # no repeat before it: set as any bar is


def test_a_lone_bar_denser_than_any_line_is_squeezed_onto_the_page():
    score = simple_score(" ".join(["C4:1/16"] * 16))
    _analysis, plans = _plans(score, width=20)
    assert plans[0].right <= 20 + 1e-6
