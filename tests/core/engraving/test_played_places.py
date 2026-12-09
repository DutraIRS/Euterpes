"""Where played notes are drawn, remembered between frames."""

from fractions import Fraction

from euterpes.core.engraving import LayoutOptions, layout_score, played
from euterpes.core.lilypond import parse

QUARTER = Fraction(1, 4)


def _score():
    return parse("<< \\new Staff { c''4 d'' e'' f'' | g''1 } \\new Staff { \\clef bass c1 | c } >>")


def test_a_remembered_place_is_the_place_worked_out_afresh(monkeypatch):
    score = _score().score
    layout = layout_score(score, LayoutOptions(width=90))
    places = played.PlayedPlaces()
    worked = []
    afresh = played.played_place
    monkeypatch.setattr(
        played, "played_place", lambda *given: (worked.append(1), afresh(*given))[1]
    )
    for _frame in range(5):
        for number, pitch in enumerate((72, 48, 62)):
            start = number * QUARTER
            kept = places.place(layout, score.staves, pitch, start, start + QUARTER, held=False)
            assert kept == afresh(layout, score.staves, pitch, start, start + QUARTER)
    assert len(worked) == 3, "each finished note is placed once"

    # A held key's end moves, so it is placed each time; a new layout and other staves too.
    places.place(layout, score.staves, 72, QUARTER, 2 * QUARTER, held=True)
    places.place(layout, score.staves, 72, QUARTER, 3 * QUARTER, held=True)
    assert len(worked) == 5
    narrower = layout_score(score, LayoutOptions(width=60))
    places.place(narrower, score.staves, 72, Fraction(0), QUARTER, held=False)
    places.place(narrower, score.staves[1:], 72, Fraction(0), QUARTER, held=False)
    assert len(worked) == 7
