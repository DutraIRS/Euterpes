"""What the layout keeps or holds back to be fast leaves nothing behind, and is done once."""

import contextlib
import gc
from fractions import Fraction

import pytest

from euterpes.core.engraving import (
    LayoutOptions,
    analysis,
    beam_quanting,
    beams,
    groundwork_kept,
    layout,
    layout_score,
)
from euterpes.core.engraving.beam_quanting import BeamedStem
from euterpes.core.lilypond import parse
from euterpes.core.page_scale import fit_page_layout

MUSIC = r"{ \clef treble c'8[ e' g' e'] \clef bass c8[ e g e] | c'1 }"


def test_staff_positions_are_kept_only_while_a_layout_runs():
    score = parse(MUSIC).score
    staff = score.staves[0]
    events = staff.voices[0].events
    outside = [analysis.positions(event, staff) for event in events]
    with analysis.positions_kept():
        first = [analysis.positions(event, staff) for event in events]
        first[0].append(99)  # a caller's own list: changing it changes nothing kept
        again = [analysis.positions(event, staff) for event in events]
    assert again == outside
    assert analysis._found.get() is None
    layout_score(score, LayoutOptions(width=60.0))
    assert analysis._found.get() is None


HAIRPINS = r"{ " + r"c'4\< d' e' f'\! | g'4\> f' e' d'\! | " * 12 + "}"


def test_each_hairpin_is_closed_once_however_many_lines_the_music_takes(monkeypatch):
    score = parse(HAIRPINS).score
    closed = []
    close = analysis._hairpin_close

    def counted(item, ending):
        closed.append(item.event.id)
        return close(item, ending)

    monkeypatch.setattr(analysis, "_hairpin_close", counted)
    layout = layout_score(score, LayoutOptions(width=60.0))
    assert len(layout.systems) > 2
    begun = [event.id for event in score.events() if event.hairpin_start]
    assert len(begun) == 24
    assert closed == begun  # once each for the score, not once more for every line drawn


def test_a_hairpin_closes_in_its_own_voice_or_else_in_another_of_its_staff():
    music = r"""
    \new Staff << { c''4\< d'' e'' f''\! | c''4\> d''\! e''2\< } \\ { c'2\> c'2 | c'1 } >>
    """
    found = analysis.analyse(parse(music).score)
    pairs = found.hairpins()
    assert found.hairpins() is pairs  # found once
    quarter = Fraction(1, 4)
    spans = [(start.number, start.event.onset, end.event.onset) for start, end in pairs]
    assert spans == [
        (1, 0 * quarter, 3 * quarter),
        (1, 4 * quarter, 5 * quarter),  # the one begun on the last note never closes
        (2, 0 * quarter, 4 * quarter),
    ]
    upper = [item for item in found.placed if item.number == 1]
    lower = [item for item in found.placed if item.number == 2]
    close = analysis._hairpin_close
    assert close(lower[0], [upper[3], lower[2]]) is lower[2]  # its own voice's, though later
    assert close(lower[0], [upper[3], upper[5]]) is upper[3]  # none of its own: the first
    assert close(upper[6], [upper[3], upper[5]]) is None


def test_a_beam_finds_the_places_of_each_end_once_and_asks_its_stems_of_few(monkeypatch):
    heads = (-4, -3, -2, -1)
    stems = [BeamedStem(1.3 * index, (head, head), 2, True) for index, head in enumerate(heads)]
    asked = {"places": 0, "stems": 0}
    places, stems_cost = beam_quanting._places, beam_quanting._stems_cost

    def counted_places(*given):
        asked["places"] += 1
        return places(*given)

    def counted_stems(*given):
        asked["stems"] += 1
        return stems_cost(*given)

    monkeypatch.setattr(beam_quanting, "_places", counted_places)
    monkeypatch.setattr(beam_quanting, "_stems_cost", counted_stems)
    beam_quanting.beam_positions(stems, 3.9, 0.48, 0.1)
    assert asked["places"] == 2  # not those of the right end again for every place of the left
    # Of the 16 x 16 pairs of places, those dearer already for their slant and where they lie
    # are not asked what the stems would add.
    assert 0 < asked["stems"] < 16 * 16 // 2


def test_the_cycle_search_is_back_after_a_layout_even_one_that_fails():
    score = parse(MUSIC).score
    assert gc.isenabled()
    layout_score(score, LayoutOptions(width=60.0))
    assert gc.isenabled()
    with contextlib.suppress(AttributeError):
        layout_score(score, None)  # type: ignore[arg-type]
    assert gc.isenabled()
    gc.disable()
    try:
        layout_score(score, LayoutOptions(width=60.0))
        assert not gc.isenabled()  # left as the caller had it
    finally:
        gc.enable()


@pytest.fixture
def groundwork(monkeypatch):
    """The names of what is worked out before the lines are, one for each time it is."""
    done = []

    def counted(name, work):
        def run(*given):
            done.append(name)
            return work(*given)

        return run

    for name in ("analyse", "bar_rooms"):
        monkeypatch.setattr(layout, name, counted(name, getattr(layout, name)))
    return done


OWN_BARS = r"\euterpes-bars "
"""A file that says where its bar lines stand, and so where its lines end."""


@pytest.mark.parametrize("own", ["", OWN_BARS + '"150 300" '])
def test_the_groundwork_is_done_once_for_all_the_layouts_of_a_page_fitting(groundwork, own):
    bars = "c''8[ e'' g'' e''] c''2 | " * 2
    music = rf"\new PianoStaff << \new Staff {{ {own}{bars} }} \new Staff {{ {bars} }} >>"
    score = parse(music).score
    assert bool(score.system_places) == bool(own)
    scales = []

    def options(scale):
        return LayoutOptions(width=100.0 / scale, title=False, reflows=True)

    def layout_at(scale):
        scales.append(scale)
        return layout_score(score, options(scale))

    scale, fitted = fit_page_layout(1.75, 24.0, 4.0, layout_at)
    assert len(scales) > 1
    assert groundwork == ["analyse", "bar_rooms"]  # not once more for every size of staff
    assert layout._groundworks.get() is None  # and nothing of it is left
    assert fitted == layout_score(score, options(scale))  # which is what one made alone gives


def test_a_line_drawn_again_as_it_was_asks_for_none_of_its_beams(monkeypatch):
    score = parse(MUSIC).score
    placed = []
    place = beams.beam_positions

    def counted(*given):
        placed.append(given)
        return place(*given)

    monkeypatch.setattr(beams, "beam_positions", counted)
    with groundwork_kept():
        first = layout_score(score, LayoutOptions(width=60.0))
        asked = len(placed)
        assert layout_score(score, LayoutOptions(width=60.0)) == first
    assert 0 < asked == len(placed)
