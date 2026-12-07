"""A pickup is not left alone on the first line, nor spread across it."""

from itertools import pairwise
from pathlib import Path

from euterpes.core.engraving import LayoutOptions
from euterpes.core.engraving.analysis import analyse
from euterpes.core.engraving.planning import Plan, Planner
from euterpes.core.lilypond import parse
from euterpes.paths import resource_path

DENSE = r"""\relative c' {
  \time 4/4
  \partial 4 g4 |
  c16 d e f g a b c d e f g a b c d |
  c1 |
}"""


def _planner(width: float) -> tuple[Planner, list[Plan]]:
    analysis = analyse(parse(DENSE).score)
    planner = Planner(analysis, LayoutOptions(width=width), None)
    return planner, planner.plans()


def _widths() -> tuple[float, float, float]:
    """The pickup alone, and the pickup with the first bar at its natural and its least room."""
    planner, _ = _planner(1000.0)
    alone = Plan([0], planner._prefix(0), True)
    together = Plan([0, 1], planner._prefix(0), True)
    return (
        planner._engraved_width(alone, 1.0),
        planner._engraved_width(together, 1.0),
        planner._engraved_width(together, 0.0),
    )


def test_a_pickup_keeps_the_next_bar_on_its_line_closer_together():
    _alone, natural, least = _widths()
    width = (natural + least) / 2  # too narrow for both as they are, wide enough closer
    planner, plans = _planner(width)
    first = plans[0]
    assert first.bars == [0, 1]
    assert first.right <= width + 1e-6
    columns = [column for index in first.bars for column in planner._analysis.columns[index]]
    for one, two in pairwise(columns):
        assert first.centres[two.onset] - first.centres[one.onset] >= one.tail + two.lead - 1e-9


def test_a_pickup_with_no_room_for_its_bar_stands_as_it_is():
    alone, _natural, least = _widths()
    width = least - 1.0  # not even at the least room
    assert width > 1.5 * alone
    _, plans = _planner(width)
    assert plans[0].bars == [0]
    assert plans[0].right < 0.8 * width  # not spread across the line


def test_the_nocturne_opens_with_its_pickup_and_first_bar_together_on_a_phone():
    name = "chopin-nocturne-op-9-no-2"
    text = (Path(resource_path("library_seed")) / name / f"{name}.ly").read_text(encoding="utf-8")
    analysis = analyse(parse(text).score)
    for width in range(40, 140, 10):  # a phone's line, upright or not, at every size offered
        plans = Planner(analysis, LayoutOptions(width=float(width)), None).plans()
        assert plans[0].bars != [0] or plans[0].right < 0.8 * width
