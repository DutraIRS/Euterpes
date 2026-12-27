"""Where played notes are drawn, remembered between frames, and the bars of the written ones."""

from fractions import Fraction

from euterpes.core.engraving import LayoutOptions, layout_score, played
from euterpes.core.lilypond import parse

QUARTER = Fraction(1, 4)


def _score():
    return parse("<< \\new Staff { c''4 d'' e'' f'' | g''1 } \\new Staff { \\clef bass c1 | c } >>")


def _bars(text):
    """The duration bars of a text's notes, in the order of time, and its layout."""
    score = parse(text).score
    layout = layout_score(score, LayoutOptions(width=90))
    events = {event.id: event for event in score.events()}
    bars = played.note_bars(layout, events)
    return sorted(bars, key=lambda bar: (events[bar.event_id].onset, bar.box.top)), layout


def test_a_duration_bar_ends_where_the_bar_of_the_next_note_begins():
    (first, second, third), _layout = _bars("{ c''4 d'' e''2 }")
    assert first.left == first.box.left
    assert first.right == second.left
    assert second.right == third.left


def test_a_duration_bar_before_a_rest_stops_short_of_the_rest():
    (note,), layout = _bars("{ c''2 r2 }")
    assert note.right == layout.cursor(Fraction(1, 2)).x - played.COLUMN_GAP


def test_the_duration_bars_of_a_chord_all_begin_at_its_left_edge():
    bars, _layout = _bars("{ <c'' d'' g''>2 e''2 }")
    chord, after = bars[:3], bars[3]
    assert len({bar.box.left for bar in chord}) == 2  # the second beside its neighbour
    assert {bar.left for bar in chord} == {min(bar.box.left for bar in chord)}
    assert {bar.right for bar in chord} == {after.left}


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
