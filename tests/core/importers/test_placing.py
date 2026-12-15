"""Y-offsets fitted so that each line's staff stands where a file's layout asks."""

from dataclasses import replace
from fractions import Fraction

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.importers.placing import DEFAULT_WIDTH, fit_system_places, line_width
from euterpes.core.lilypond import parse
from euterpes.core.model import SystemPlace


def _score():
    score = parse(r"{ \time 2/4 c''4 d'' | e'' f'' | \break g''4 a'' | b'' c''' }").score
    places = (SystemPlace(Fraction(0), None, (), ()), SystemPlace(Fraction(1), 7.0, (), ()))
    return replace(score, system_places=places)


def test_a_lines_y_offset_is_its_staffs_place_less_what_its_ink_reaches_over_the_staff():
    score = _score()
    fitted = fit_system_places(score, {Fraction(0): 30.0})
    layout = layout_score(fitted, LayoutOptions(width=DEFAULT_WIDTH))
    reach = layout.systems[0].staff_tops[0] - layout.systems[0].top
    assert 0 < reach < 6
    assert fitted.system_places[0].y_offset == round(30 - reach, 2)
    assert fitted.system_places[1].y_offset == 7.0, "a line not placed keeps its own"
    assert fit_system_places(score, {}) is score


def test_the_room_for_a_line_is_the_sheet_less_its_margins_in_staff_spaces():
    score = replace(
        _score(),
        paper_mm=(210.0, 297.0),
        margins_mm=(10.0, 10.0, 20.0, 20.0, False),
        staff_size=20.0,  # a space is 5 points: 1.7639 mm
    )
    assert round(line_width(score), 1) == 96.7
    assert line_width(_score()) == DEFAULT_WIDTH
