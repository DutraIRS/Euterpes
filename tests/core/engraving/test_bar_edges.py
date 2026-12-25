r"""Bar lines where ``\euterpes-bars`` puts them (ADR 12): a line laid out as its edition was."""

from itertools import pairwise

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.analysis import BARLINE_WIDTHS, Analysis, analyse
from euterpes.core.engraving.planning import BAR_PADDING, SQUEEZED_COLUMN, Plan, Planner
from euterpes.core.lilypond import Document, parse
from euterpes.core.lilypond.extensions import BARS, PLACES, block_text
from euterpes.core.model import Barline

BLOCK = block_text([BARS, PLACES])
BAR = "c''4 d'' e'' f'' | "
WIDTH = 200.0


def _document(music: str, warned: bool = False) -> Document:
    document = parse(f'\\version "2.24.0"\n{BLOCK}\n{{ {music} }}\n')
    problems = [d.severity.name for d in document.diagnostics if d.severity.name != "INFO"]
    assert problems == (["WARNING"] if warned else [])
    return document


def _plans(music: str, width: float = WIDTH, warned: bool = False) -> tuple[Analysis, list[Plan]]:
    analysis = analyse(_document(music, warned).score)
    return analysis, Planner(analysis, LayoutOptions(width=width), None).plans()


def _lines(music: str, width: float = WIDTH, reflows: bool = False) -> list[list[int]]:
    options = LayoutOptions(width=width, title=False, reflows=reflows)
    layout = layout_score(_document(music).score, options, None)
    return [list(system.bars) for system in layout.systems]


def _centres(places: str, width: float = WIDTH) -> list[list[float]]:
    """Where the notes of two bars stand, bar by bar, with these places given."""
    commands = rf'\euterpes-bars "40 90" \euterpes-places "{places}" '
    analysis, (plan,) = _plans(commands + BAR * 2, width)
    return [[plan.centres[c.onset] for c in analysis.columns[index]] for index in plan.bars]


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


def test_bar_lines_begin_where_the_file_puts_them():
    analysis, plans = _plans(r'\euterpes-bars "40 90 150" ' + BAR * 3 + r"\break " + BAR * 2)
    first, second = plans
    assert first.bars == [0, 1, 2]
    assert {index: round(x, 6) for index, x in first.barlines.items()} == {0: 40, 1: 90, 2: 150}
    assert first.right == pytest.approx(150 + BARLINE_WIDTHS[Barline.NORMAL])
    assert first.final_x == pytest.approx(150)
    assert _collisions(analysis, first) == []
    assert first.bar_starts[1] == pytest.approx(40 + BARLINE_WIDTHS[Barline.NORMAL])
    # inside a bar the columns keep their proportions: equal notes, equal steps
    centres = [first.centres[column.onset] for column in analysis.columns[1]]
    steps = [two - one for one, two in pairwise(centres)]
    assert steps == pytest.approx([steps[0]] * 3)
    assert 40 < centres[0] < centres[-1] < 90
    assert second.barlines[4] == pytest.approx(second.right - BARLINE_WIDTHS[Barline.NORMAL])


def test_the_first_bar_begins_after_the_clef_key_and_time():
    analysis, (plan,) = _plans(
        r'\clef treble \key d \major \time 4/4 \euterpes-bars "40 90" ' + BAR * 2
    )
    assert plan.prefix > 5.0
    assert plan.bar_starts[0] == pytest.approx(plan.prefix)
    first = analysis.columns[0][0]
    assert plan.centres[first.onset] == pytest.approx(plan.prefix + BAR_PADDING + first.lead)
    assert plan.barlines == pytest.approx({0: 40.0, 1: 90.0})


def test_a_count_that_is_not_the_lines_bars_is_left_unused():
    unused = r'\euterpes-bars "40 90" ' + BAR * 3 + r"\break " + BAR
    _analysis, plans = _plans(unused, warned=True)  # the reader says so, the engraver goes on
    _analysis, control = _plans(BAR * 3 + r"\break " + BAR)
    assert plans[0].barlines == pytest.approx(control[0].barlines)
    assert plans[0].right == pytest.approx(WIDTH)


def test_edges_past_the_room_are_scaled_into_it():
    _analysis, (plan,) = _plans(r'\euterpes-bars "100 200 300" ' + BAR * 3)
    assert plan.right == pytest.approx(WIDTH)
    assert plan.barlines[0] / plan.barlines[2] == pytest.approx(1 / 3)
    assert plan.barlines[1] / plan.barlines[2] == pytest.approx(2 / 3)


@pytest.mark.parametrize(
    ("end", "warns"),
    [(195.5, True), (199.5, False), (150.0, True)],
)
@pytest.mark.parametrize("change", [r"\key a \major", r"\time 2/4"])
def test_a_line_that_leaves_no_room_for_a_warning_has_none(end, warns, change):
    """The page does not say there what the next line changes to: its bar lines stay in place."""
    music = rf'\euterpes-bars "80 {end}" {BAR * 2} \break {change} ' + "c''2"
    _analysis, plans = _plans(music)
    first = plans[0]
    assert bool(first.warning) == warns
    assert first.barlines[1] == pytest.approx(end)
    drawn = layout_score(_document(music).score, LayoutOptions(width=WIDTH, title=False), None)
    names = [getattr(item, "name", "") for item in drawn.systems[0].items]
    signs = {"accidentalSharp", "timeSig2", "timeSig4"} & {
        name
        for item, name in zip(drawn.systems[0].items, names, strict=True)
        if getattr(item, "x", 0) > end
    }
    assert bool(signs) == warns


def test_a_line_laid_out_by_hand_with_its_bar_lines_is_never_wrapped():
    by_hand = r'\euterpes-bars "15 23 31 39 47 55" ' + BAR * 6 + r"\break " + BAR
    assert len(_lines(BAR * 6 + r"\break " + BAR, width=60.0)) > 2  # too much for one line
    assert _lines(by_hand, width=60.0) == [[0, 1, 2, 3, 4, 5], [6]]
    analysis, plans = _plans(by_hand, width=60.0)
    assert plans[0].barlines[5] == pytest.approx(55.0)
    assert _collisions(analysis, plans[0]) == []


def test_a_closing_chord_stands_in_the_middle_of_its_bar():
    closing = "} <c'' e'' g''>1 \\bar \"|.\""
    analysis, (plan,) = _plans(r'\euterpes-bars "40 80 100" \repeat volta 2 { ' + BAR * 2 + closing)
    assert analysis.score.bars[1].barline is Barline.REPEAT_END
    assert plan.barlines == pytest.approx({0: 40.0, 1: 80.0, 2: 100.0})
    chord = analysis.columns[2][0]
    assert plan.centres[chord.onset] == pytest.approx((plan.bar_starts[2] + 100.0) / 2)
    assert plan.right == pytest.approx(100.0 + BARLINE_WIDTHS[Barline.FINAL])


def test_a_bar_narrower_than_its_notes_is_packed_no_tighter_than_a_lone_bar():
    analysis, (plan,) = _plans(r'\euterpes-bars "6 60" ' + BAR * 2)
    assert plan.barlines[0] == pytest.approx(6.0)
    centres = [plan.centres[column.onset] for column in analysis.columns[0]]
    assert all(two > one for one, two in pairwise(centres))
    assert "bar line 0" in _collisions(analysis, plan)  # the notes run over it: the file's call
    for one, two in pairwise(analysis.columns[0]):  # packed, and no tighter than allowed
        step = plan.centres[two.onset] - plan.centres[one.onset]
        assert step == pytest.approx(min(one.tail + two.lead, SQUEEZED_COLUMN))


def test_the_notes_of_a_bar_stand_where_the_file_puts_them():
    natural = _centres("")
    given = _centres("9 14 30.5 36 | 50 55 60 88")
    assert given == [[9.0, 14.0, 30.5, 36.0], [50.0, 55.0, 60.0, 88.0]]
    assert _centres(" | 50 55 60 88") == [natural[0], given[1]]
    # A bar given other than its moments, or places outside it, is spaced as if none were.
    for bad in ("9 14 30.5 | ", "9 14 30.5 41 | ", " | 39 55 60 88"):
        assert _centres(bad) == natural, bad
    assert _centres("9 14 30.5 36") == natural, "two bars, and one is told of"
    # On paper too narrow for the line they are drawn together with the bar lines.
    narrow = _centres("9 14 30.5 36 | 50 55 60 88", width=60.0)
    ratio = narrow[0][0] / 9.0
    assert 0.6 < ratio < 0.7
    assert narrow == [pytest.approx([x * ratio for x in bar]) for bar in given]


def test_a_page_far_narrower_than_the_file_s_own_is_set_afresh():
    """On a phone's strip, lines measured for paper would shrink until their notes met."""
    music = (r'\autoBreaksOff \euterpes-bars "40 80 120 160" ' + BAR * 4 + r"\break ") * 2
    own = [[0, 1, 2, 3], [4, 5, 6, 7]]
    assert _lines(music, 200, reflows=True) == own
    assert _lines(music, 130, reflows=True) == own  # scaled a little: still its own
    assert _lines(music, 45) == own  # on its own paper a file is followed, whatever it asks
    narrow = _lines(music, 45, reflows=True)
    assert [bar for line in narrow for bar in line] == list(range(8))
    assert max(map(len, narrow)) < 4
    plain = _document(BAR * 8).score
    strip = layout_score(plain, LayoutOptions(width=45, title=False), None)
    assert narrow == [list(system.bars) for system in strip.systems]
