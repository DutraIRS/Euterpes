"""The least room after a note, read off NATURAL_FLOOR."""

from fractions import Fraction

from euterpes.core.engraving import analysis


def test_a_floor_table_whose_keys_do_not_rise_has_no_slope_to_divide_by(monkeypatch):
    monkeypatch.setattr(
        analysis,
        "NATURAL_FLOOR",
        ((Fraction(1, 8), 2.0), (Fraction(1, 4), 3.0), (Fraction(1, 4), 3.5)),
    )
    assert analysis._floor(Fraction(1, 2)) == 3.5
    assert analysis._floor(Fraction(1, 4)) == 3.5


def test_the_floor_runs_straight_between_the_lengths_of_the_table():
    low, high = analysis.NATURAL_FLOOR[2], analysis.NATURAL_FLOOR[3]
    middle = (low[0] + high[0]) / 2
    assert abs(analysis._floor(middle) - (low[1] + high[1]) / 2) < 1e-9
