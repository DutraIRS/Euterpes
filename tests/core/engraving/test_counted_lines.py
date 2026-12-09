"""Lines counted out by the caller: a score set with another's line breaks (dictation's answer
under its melody), however full a line then is."""

from euterpes.core.engraving import LayoutOptions
from euterpes.core.engraving.analysis import analyse
from euterpes.core.engraving.planning import Plan, Planner
from euterpes.core.lilypond import parse
from euterpes.core.timing import Timeline

BUSY = r"\fixed c' { \time 2/4 " + " ".join(["c16 d e f g f e d"] * 6) + " }"
WIDTH = 45.0  # two of the bars to a line, three if packed tighter


def _plans(**options) -> list[Plan]:
    score = parse(BUSY).score
    planner = Planner(analyse(score), LayoutOptions(**options), Timeline(score).written_seconds)
    return planner.plans()


def _bars(plans: list[Plan]) -> list[list[int]]:
    return [plan.bars for plan in plans]


def test_lines_take_the_bars_counted_out_packed_into_the_width():
    natural = _bars(_plans(width=WIDTH))
    assert natural == [[0, 1], [2, 3], [4, 5]], "the bars are too busy for three to a line"
    counted = _plans(width=WIDTH, lines=(3, 3))
    assert _bars(counted) == [[0, 1, 2], [3, 4, 5]]
    assert all(plan.right <= WIDTH + 0.01 for plan in counted), "packed tighter, not cut off"


def test_bars_after_the_lines_counted_are_set_as_usual():
    rest = _bars(_plans(width=WIDTH))
    counted = _bars(_plans(width=WIDTH, lines=(2,)))
    assert counted[0] == [0, 1]
    assert sum(len(line) for line in counted) == 6
    assert all(len(line) <= max(len(natural) for natural in rest) for line in counted[1:])


def test_counts_past_the_last_bar_or_of_none_change_nothing_else():
    assert _bars(_plans(width=WIDTH, lines=(0, 10))) == [[0, 1, 2, 3, 4, 5]]
    assert _bars(_plans(width=WIDTH, lines=())) == _bars(_plans(width=WIDTH))
