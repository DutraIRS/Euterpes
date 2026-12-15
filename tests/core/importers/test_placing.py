"""Y-offsets fitted so that each line's staff stands where a file's layout asks."""

from dataclasses import replace
from fractions import Fraction

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.importers import placing
from euterpes.core.importers.placing import DEFAULT_WIDTH, fit_system_places, line_width
from euterpes.core.importers.writing import write_score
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


def test_the_fit_measures_the_score_as_its_file_is_read_back():
    """A placed file sets its words at LilyPond's size, larger than a free score's.

    A second voice is spelt only in the bars that have one, so the other bars' stems fall as
    the pitches say. The file written from the fitted score, read back and engraved, has its
    staff where the layout asked, to the hundredth of a space.
    """
    source = r"""\score { \new Staff << { \time 2/4 g''4^"descending" g''-5 | g''4-4 g'' }
      \\ { s2 | c'4 c' } >> }"""
    score = replace(parse(source).score, system_places=(SystemPlace(Fraction(0), None, (), ()),))
    fitted = fit_system_places(score, {Fraction(0): 30.0})
    back = parse(write_score(fitted)).score
    (line,) = layout_score(back, LayoutOptions(width=DEFAULT_WIDTH)).systems
    assert line.staff_tops[0] - line.page_top() == pytest.approx(30.0, abs=0.01)
    free = layout_score(score, LayoutOptions(width=DEFAULT_WIDTH)).systems[0]
    assert free.staff_tops[0] - free.top != pytest.approx(line.staff_tops[0] - line.top, abs=0.1), (
        "the score as read reaches otherwise than its file does"
    )


def test_a_beam_across_the_staves_does_not_count_for_the_fitted_offset(monkeypatch):
    """The engraver stands such a line by the ink that counts, so the fit measures that ink.

    The score is measured as it is here: the writer does not yet spell a beam across the
    staves, so the file read back would have none.
    """
    monkeypatch.setattr(placing, "_as_written", lambda score, _tops: score)
    source = r"""\score { \new PianoStaff << \new Staff = "upper" { \clef treble \stemUp
      g''8[-5 \change Staff = "lower" c'-1 \change Staff = "upper" g''-5
      \change Staff = "lower" c'-1] \change Staff = "upper" }
      \new Staff = "lower" { \clef bass s2 } >> }"""
    score = replace(parse(source).score, system_places=(SystemPlace(Fraction(0), None, (), ()),))
    fitted = fit_system_places(score, {Fraction(0): 30.0})
    (line,) = layout_score(fitted, LayoutOptions(width=DEFAULT_WIDTH)).systems
    assert line.skyline is not None and line.top < line.skyline[0]
    assert line.staff_tops[0] - line.page_top() == pytest.approx(30.0, abs=0.01)


def test_the_room_for_a_line_is_the_sheet_less_its_margins_in_staff_spaces():
    score = replace(
        _score(),
        paper_mm=(210.0, 297.0),
        margins_mm=(10.0, 10.0, 20.0, 20.0, False),
        staff_size=20.0,  # a space is 5 points: 1.7639 mm
    )
    assert round(line_width(score), 1) == 96.7
    assert line_width(_score()) == DEFAULT_WIDTH
