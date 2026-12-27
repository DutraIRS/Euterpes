"""A bar timed by its columns: the grid, the ways to read a bar, and its voices."""

from dataclasses import replace
from fractions import Fraction

from euterpes.core.importers.partwise import Over, Under, Unprinted
from euterpes.core.reading.figures import (
    UNNUMBERED,
    Figure,
    Group,
    _dropped,
    figures_of,
    on_their_staves,
    over_bar_lines,
    readings,
)
from euterpes.core.reading.grid import CUT_BAR, STOPS, _Clock, agree, timed
from euterpes.core.reading.lanes import Placed, deal, in_tuplets, pieces, written
from euterpes.core.reading.notes import Chord, Head
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word
from euterpes.core.reading.timing import SURE, timed_bar

SPACE = 1.75
UP, DOWN = 1, -1


def _note(x, value, stem=UP, *, staff=0, dots=0, beam=-1, position=0):
    y = 40.0 + 20 * staff - position * SPACE / 2
    glyph = Glyph("noteheads.s2", Box(x, y - 0.9, x + 2.3, y + 0.9), x, y, 20.0, "Emmentaler-20")
    return Chord(x, staff, (Head(glyph, position),), None, value, dots, stem, group=beam)


def _glyph_at(x, y):
    return Glyph("rests.4", Box(x, y - 0.9, x + 2.3, y + 0.9), x, y, 20.0, "Emmentaler-20")


def _line(x1, y1, x2, y2):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=0.18)


def _rest(x, value, *, staff=0, dots=0):
    y = 40.0 + 20 * staff
    glyph = Glyph("rests.2", Box(x, y - 0.9, x + 2.3, y + 0.9), x, y, 20.0, "Emmentaler-20")
    return Chord(x, staff, (), glyph, value, dots, 0)


def _bar(chords, measure=Fraction(1), figures=(), sizes=UNNUMBERED):
    staves = [[] for _ in range(1 + max(chord.staff for chord in chords))]
    for number, chord in enumerate(chords):
        staves[chord.staff].append((number, chord))
    return timed_bar(staves, figures, frozenset(sizes), measure, SPACE)


def _onsets(bar):
    """When each chord begins, by its number, whichever voice it is in."""
    found = {}
    for staff in bar.staves:
        for lane in staff:
            now = Fraction(0)
            for (number, chord), gaps in zip(lane.entries, lane.gaps, strict=False):
                now += sum((gap.length for gap in gaps), Fraction(0))
                found[number] = now
                now += chord.length
    return found


# --- the grid -----------------------------------------------------------------------------


def test_a_voice_enters_so_as_to_end_with_another_with_all_it_has_up_to_a_whole_note():
    """In music without bar lines all that follows is no voice of the first note's."""
    chords = [_note(10 + 5 * n, 2) for n in range(12)]
    runs = _Clock(chords, [1] * 12, limit=12, whole=4, space=SPACE).runs
    assert 12 not in runs[0]
    assert [run[-1] for run in runs[-4:]] == [4, 3, 2, 1]


def test_notes_in_one_column_begin_together_over_all_the_staves():
    upper = [_note(10, 2), _note(30, 2)]
    lower = [_note(x, 3, staff=1) for x in (10, 20, 30, 40)]
    found = timed([*upper, *lower], Fraction(1, 2), SPACE)
    eighth = Fraction(1, 8)
    assert found is not None and found.cost == 0
    assert found.onsets == (0, 2 * eighth, 0, eighth, 2 * eighth, 3 * eighth)


def test_a_head_set_aside_by_a_second_belongs_to_its_column():
    found = timed(
        [_note(10, 1), _note(12.3, 2, DOWN, position=-1), _note(30, 2, DOWN)],
        Fraction(1, 2),
        SPACE,
    )
    assert found is not None and found.onsets == (0, 0, Fraction(1, 4))


def test_a_voice_with_no_rest_before_it_enters_so_that_it_ends_with_another():
    """A half note, then a voice that comes in on the last eighth with nothing to lead to it."""
    found = timed([_note(10, 1), _note(40, 3, DOWN)], Fraction(1, 2), SPACE)
    assert found is not None and found.onsets == (0, Fraction(3, 8))


def test_a_voice_that_nothing_leads_to_may_enter_with_more_than_its_last_note():
    """The chords of a waltz, on the second beat and the third over a bass that lasts the bar."""
    bass = _note(10, 1, DOWN, dots=1, position=-6)
    found = timed([bass, _note(25, 2), _note(40, 2)], Fraction(3, 4), SPACE)
    assert found is not None and found.onsets == (0, Fraction(1, 4), Fraction(1, 2))


def test_notes_that_touch_are_one_chord_moved_aside():
    """The piece ends as three voices strike together, two of them set beside the first."""
    notes = [
        _note(10, 2, DOWN, position=-1),
        _note(12.3, 2, position=4),
        _note(12.9, 2, DOWN, position=-12),
    ]
    found = timed(notes, Fraction(3, 4), SPACE, early=CUT_BAR)
    assert found is not None and found.onsets == (0, 0, 0)


def test_heads_a_second_apart_that_touch_begin_together_though_the_bar_is_short():
    """A bar of one beat that opens a piece in two: the lower note is moved off the upper."""
    notes = [_note(10, 2), _note(12.5, 2, DOWN, position=-1)]
    found = timed(notes, Fraction(1, 2), SPACE, early=CUT_BAR)
    assert found is not None and found.onsets == (0, 0)


def test_a_second_voice_may_enter_together_with_the_first():
    """Both come in after the first beat over a low note, no rest printed before them."""
    notes = [
        _note(10, 1, dots=1, position=-8),
        _note(14.7, 3, beam=0, position=5),
        _note(14.7, 2, DOWN, position=-3),
        _note(20, 3, beam=0, position=4),
        _note(25.4, 2, DOWN, position=-3),
        _note(25.4, 2, position=5),
    ]
    bar, beat = _bar(notes, Fraction(3, 4)), Fraction(1, 4)
    assert bar is not None
    assert _onsets(bar) == {0: 0, 1: beat, 2: beat, 3: 3 * beat / 2, 4: 2 * beat, 5: 2 * beat}


def test_a_second_under_a_stem_that_goes_down_stands_where_its_right_head_is():
    low, high = _note(11.7, 3, DOWN).heads[0], _note(14, 3, DOWN, position=1).heads[0]
    second = replace(_note(11.7, 3, DOWN), heads=(low, high))
    found = timed([_note(10, 3), _note(14, 3), second], Fraction(1, 4), SPACE)
    assert found is not None and found.onsets == (0, Fraction(1, 8), Fraction(1, 8))


def test_steps_equal_in_time_are_not_of_very_different_widths():
    """A pickup of three even quarters would not have its last two notes squeezed together."""
    bar = [_note(10, 1, DOWN), _note(10, 2), _note(21, 1, DOWN), _note(24.6, 2)]
    timed_so = timed_bar([list(enumerate(bar))], [], UNNUMBERED, Fraction(1), SPACE, early=CUT_BAR)
    assert timed_so is not None
    assert _onsets(timed_so) == {0: 0, 1: 0, 2: Fraction(1, 2), 3: Fraction(3, 4)}


def test_a_voice_is_not_broken_when_another_reading_keeps_it_whole():
    """Two quarters and two eighths: the second eighth follows the first, not the quarter."""
    notes = [_note(10, 2), _note(30, 2), _note(10, 3, DOWN), _note(20, 2, DOWN), _note(40, 3, DOWN)]
    found = timed(notes, Fraction(1, 2), SPACE)
    assert found is not None and found.cost == 0
    assert found.onsets[3:] == (Fraction(1, 8), Fraction(3, 8))


def test_the_wider_of_two_columns_is_the_longer_in_time():
    """Two halves below; above, a quarter, and another that enters a little after the second."""
    lower = [_note(10, 1, DOWN, position=-4), _note(21, 1, DOWN, position=-2)]
    upper = [_note(10, 2), _note(24.6, 2, position=4)]
    found = timed([*lower, *upper], Fraction(1), SPACE)
    assert found is not None
    assert found.onsets == (0, Fraction(1, 2), 0, Fraction(3, 4))


def test_one_rest_stands_for_two_voices_silent_together():
    """Two voices, a single rest between their notes: neither is broken there."""
    voices = [_note(x, 2, stem) for x in (10, 50) for stem in (UP, DOWN)]
    found = timed([*voices, _rest(30, 2)], Fraction(3, 4), SPACE)
    assert found is not None and found.cost < STOPS
    assert found.onsets == (0, 0, Fraction(1, 2), Fraction(1, 2), Fraction(1, 4))


def test_a_beam_goes_on_after_a_note_it_passes_by_and_that_note_is_another_voices():
    """Sixteenths crossed from string to string: the third has its own stem, the other way."""
    beam = [_note(x, 4, DOWN, beam=1) for x in (10, 20, 40)]
    alone = _note(30, 4, UP, position=4)
    found = timed([*beam, alone], Fraction(1, 4), SPACE)
    assert found is not None and found.cost < STOPS / 2
    assert found.onsets == (0, Fraction(1, 16), Fraction(3, 16), Fraction(1, 8))
    bar = _bar([*beam, alone], Fraction(1, 4))
    assert [[number for number, _ in lane.entries] for lane in bar.staves[0]] == [[3], [0, 1, 2]]


def test_notes_that_do_not_fit_the_bar_are_not_timed():
    assert timed([_note(10, 0), _note(30, 0)], Fraction(1, 2), SPACE) is None


def test_a_reading_dearer_than_the_best_one_known_is_not_looked_for():
    bar = [_note(10, 2)]
    assert timed(bar, Fraction(1), SPACE) is not None
    assert timed(bar, Fraction(1), SPACE, most=0.1) is None


def test_times_found_staff_by_staff_are_held_against_the_columns():
    one, two, three = _note(10, 2), _note(30, 2), _note(30, 2, staff=1)
    assert agree([(one, Fraction(0)), (two, Fraction(1, 4)), (three, Fraction(1, 4))], SPACE)
    assert not agree([(one, Fraction(0)), (two, Fraction(1, 4)), (three, Fraction(1, 2))], SPACE)
    assert not agree([(one, Fraction(0)), (two, Fraction(0))], SPACE)


# --- figures and dots ---------------------------------------------------------------------


def _claimed(chords, figures, measure=Fraction(1)):
    first = readings(chords, figures, frozenset(UNNUMBERED), SPACE, measure)
    return [(group.members, group.ratio) for reading in first for group in reading.groups]


def test_a_figure_at_the_middle_of_a_beam_makes_its_notes_a_tuplet():
    notes = [_note(x, 3, beam=0) for x in (10, 16, 22)]
    assert _claimed(notes, [Figure(3, 17.1, 30, 0)])[0] == ((0, 1, 2), (3, 2))


def test_a_rest_beside_a_beam_is_one_of_the_figures_notes():
    """A rest and five eighths under a 6: the figure is at the middle of the five."""
    notes = [_rest(4, 3), *(_note(x, 3, beam=0) for x in (10, 16, 22, 28, 34))]
    ways = _claimed(notes, [Figure(6, 23.1, 30, 0)], Fraction(9, 8))
    assert ((0, 1, 2, 3, 4, 5), (6, 9)) in ways


def test_a_rest_may_be_in_the_tuplet_of_a_beam_across_the_staves():
    """The rest is on the staff the beam begins on; the figure is by the beam's middle."""
    notes = [_rest(4, 3), _note(10, 3, beam=0), _note(16, 3, DOWN, beam=0, staff=1)]
    ways = _claimed(notes, [Figure(3, 14.1, 48, 1)], Fraction(1, 4))
    assert ((0, 1, 2), (3, 2)) in ways


def test_a_long_note_in_a_rests_column_is_not_one_of_the_brackets_notes():
    notes = [_rest(10, 3), _note(10, 1, dots=1), _note(30, 3)]
    figure = Figure(2, 20, 30, 0, bracket=(10.0, 32.0))
    assert _claimed(notes, [figure], Fraction(9, 8))[0] == ((0, 2), (2, 3))


def test_a_figure_under_a_beam_is_for_the_staff_of_the_beam():
    """The figure under the upper staff's beam stands nearer to the lower staff."""
    upper = [_note(x, 3, DOWN, beam=0) for x in (10, 16, 22)]
    figure = Figure(3, 17.1, 53, 1)
    assert on_their_staves([*upper, _note(10, 1, staff=1)], [figure], 2, SPACE)[0].staff == 0


def test_a_figure_hugging_a_beam_is_for_its_notes_however_far_their_heads_are():
    """The heads of the staff above stand nearer to the figure than those of the beam it is on."""
    upper = [replace(_note(x, 3, UP, beam=0), tip=32.0) for x in (10, 16, 22)]
    lower = [replace(_note(x, 3, UP, beam=1, staff=1), tip=48.0 + x / 10) for x in (10, 16, 22)]
    for y, staff in ((47.8, 1), (30.5, 0)):
        figure = Figure(3, 17.1, y, 0)
        assert on_their_staves([*upper, *lower], [figure], 2, SPACE)[0].staff == staff


def test_a_figure_is_for_a_beam_before_it_is_for_one_and_a_rest():
    """Fingers over the lower beam lift its figure right under the upper beam's three notes."""
    upper = [_note(x, 3, UP, beam=0) for x in (10, 18, 26)] + [_rest(34, 3)]
    lower = [_note(x, 3, UP, beam=1, staff=1) for x in (10, 15.5, 21, 26.5)]
    figure = Figure(4, 19.4, 48, 0)
    assert on_their_staves([*upper, *lower], [figure], 2, SPACE)[0].staff == 1
    assert on_their_staves([*upper, lower[0]], [figure], 2, SPACE)[0].staff == 0


def test_a_figure_much_nearer_to_a_beam_with_a_rest_is_for_them():
    """Two sextuplets, one over the other: the lower one begins with a rest."""
    upper = [_note(x, 3, UP, beam=0) for x in range(10, 40, 5)]
    lower = [_rest(10, 3, staff=1), *(_note(x, 3, UP, beam=1, staff=1) for x in range(15, 40, 5))]
    beam = [replace(note, tip=56.0) if note.group == 1 else note for note in lower]
    figure = Figure(6, 26, 55, 1)
    assert on_their_staves([*upper, *beam], [figure], 2, SPACE)[0].staff == 1


def test_a_large_tuplet_is_in_the_time_of_an_even_or_a_threefold_count():
    """A run of 22 in the time of 16, and in a metre of threes one of 11 in the time of 6."""
    for count, value, whole in ((22, 5, Fraction(1, 2)), (11, 4, Fraction(3, 8))):
        run = [_note(5 * x, value, beam=0) for x in range(count)]
        last = _note(5 * count + 8, 1 if value == 5 else 2, dots=int(value == 4))
        bar = _bar([*run, last], 2 * whole, [Figure(count, 2.5 * count - 1, 30, 0)])
        assert bar is not None
        lengths = {n: chord.length for lane in bar.staves[0] for n, chord in lane.entries}
        assert {lengths[n] for n in range(count)} == {whole / count}


def test_a_finger_and_a_figure_of_three_on_the_same_notes_are_no_tuplet_in_a_tuplet():
    notes = [_note(x, 3, beam=0) for x in (10, 15, 20)]
    figures = [Figure(3, 16, 30, 0), Figure(3, 16.2, 28, 0)]
    bar = _bar([*notes, _note(26, 2), _note(36, 1)], figures=figures)
    assert bar is not None
    chords = [chord for lane in bar.staves[0] for _, chord in lane.entries]
    assert [chord.ratio for chord in chords] == [(3, 2)] * 3 + [None] * 2
    assert all(chord.around is None for chord in chords)


def test_a_bracket_is_for_the_notes_its_hooks_turn_to():
    """Between two staves it may stand nearer the wrong one, whose notes may add up to it too."""
    upper = [_note(x, 2, DOWN) for x in (10, 16, 22)]
    lower = [_note(x, 2, staff=1) for x in (10, 16, 22)]
    ends = (_line(10, 52, 14, 52), _line(18, 52, 23, 52))
    word = Word("3", Box(15, 51, 17, 53), 8.0, "C059-Italic", italic=True)
    for hook, points, staff in ((50.9, -1, 0), (53.1, 1, 1)):
        hooks = (_line(10, 52, 10, hook), _line(23, 52, 23, hook))
        page = Page(0, 210, 297, strokes=(*ends, *hooks))
        figure = figures_of(page, {1: [word]}, SPACE)[0]
        assert (figure.bracket, figure.points) == ((10, 23), points)
        assert on_their_staves([*upper, *lower], [figure], 2, SPACE)[0].staff == staff


def test_a_bracket_spans_its_voices_own_rests():
    """Two voices rest at two heights, and the figure's voice rests only where it does not play."""
    notes = [_note(10, 4), _note(18, 4), _note(26, 4)]
    high = [replace(_rest(x, 4), rest=_glyph_at(x, 36.0)) for x in (14, 22)]
    low = [replace(_rest(x, value), rest=_glyph_at(x, 46.0)) for x, value in ((14, 4), (24, 3))]
    chords = sorted([*notes, *high, *low], key=lambda chord: (chord.x, chord.rest is not None))
    figure = Figure(5, 19.0, 30.0, 0, (10.0, 28.5), 1)
    ((members, _ratio),) = _claimed(chords, [figure])[:1]
    assert [chords[k].x for k in members] == [10, 14, 18, 22, 26]
    assert not any(chords[k].rest in [chord.rest for chord in low] for k in members)


def test_a_rest_far_from_a_beam_is_not_in_its_tuplet():
    beam = [_note(x, 4, beam=1) for x in (40, 44, 48, 52)]
    figure = Figure(5, 47.0, 30.0, 0)
    five = ((0, 1, 2, 3, 4), (5, 4))
    assert five not in _claimed([_rest(20, 4), *beam], [figure])
    assert five in _claimed([_rest(36, 4), *beam], [figure])
    held = _note(36.1, 1)  # it begins with the rest, and is no note between
    assert ((0, 2, 3, 4, 5), (5, 4)) in _claimed([_rest(36, 4), held, *beam], [figure])


def test_a_tuplet_over_a_bar_line_goes_on_with_its_figure_unprinted():
    notes = [_note(x, 3, beam=0) for x in (10, 16, 30)]
    made, left = over_bar_lines(notes, [Figure(3, 21.1, 30, 0)], [(0, 25), (25, 50)], SPACE)
    assert type(made[0].ratio) is Over, "the figure is over the notes"
    assert left == []
    assert [chord.ratio for chord in made] == [(3, 2)] * 3
    assert not isinstance(made[0].ratio, Unprinted) and isinstance(made[2].ratio, Unprinted)
    assert (made[0].opens, made[1].closes, made[2].opens, made[2].closes) == (True,) * 4


def test_a_figure_that_says_the_time_of_how_many_is_taken_at_its_word():
    """``3:4`` is three in the time of four, and never the number of a finger."""
    assert Figure(3, 0, 0, 0).times[0] == 2
    assert Figure(3, 0, 0, 0, time=4).times == (4,)
    notes = [_note(x, 3, beam=0) for x in (10, 16, 30)]
    made, _left = over_bar_lines(
        notes, [Figure(3, 21.1, 30, 0, time=4)], [(0, 25), (25, 50)], SPACE
    )
    assert [chord.ratio for chord in made] == [(3, 4)] * 3
    assert _dropped(3, 4) == _dropped(7, 0) > _dropped(3, 0)


def test_a_long_tuplet_may_be_a_note_short_of_what_it_stands_for():
    """Eleven sixteenths over half a bar of 12/8, whose six eighths the other hand plays."""
    assert [Figure(n, 0, 0, 0).times for n in (10, 11, 15)] == [(8, 6, 12), (8, 6, 12), (8, 12, 16)]
    assert Figure(17, 0, 0, 0).times == (16, 12)
    run = [_note(10 + 5 * n, 4, beam=0) for n in range(11)]
    under = [_note(10 + 9.2 * n, 3, staff=1, beam=1) for n in range(6)]
    bar = _bar([*run, *under], Fraction(3, 4), [Figure(11, 36, 30, 0)])
    assert bar is not None
    assert bar.staves[0][0].entries[0][1].ratio == (11, 12)


def test_a_figure_past_five_is_no_fingering():
    """A 3 at a beam may be a finger; a hand has no seventh, so that the bar must bear it out."""

    def set_aside(number):
        notes = [_note(10 + 6 * k, 3, beam=0) for k in range(number)]
        middle = (10 + notes[-1].x + 2.3) / 2
        ways = readings(notes, [Figure(number, middle, 30, 0)], frozenset(), SPACE, Fraction(1))
        assert ways[0].groups
        return min(way.doubt for way in ways if not way.groups)

    assert set_aside(3) < 1 < set_aside(7)


def test_two_heads_side_by_side_on_two_lines_share_the_space_between_for_a_dot():
    """The dot stands by the lower voice's half; the upper's dotted half beside it needs it."""
    upper = [_note(10, 1), _note(60, 2)]
    lower = [_note(12.3, 1, DOWN, dots=1, position=-2), _note(40, 2, DOWN, position=-2)]
    bar = _bar([*upper, *lower], Fraction(1))
    assert bar is not None and bar.cost <= SURE
    assert _onsets(bar) == {0: 0, 1: Fraction(3, 4), 2: 0, 3: Fraction(1, 2)}


def test_the_one_dot_after_two_heads_side_by_side_at_one_height_may_be_one_notes_alone():
    """There is room for one: the voice above is dotted, and that below has two notes more."""
    above = [_note(10, 3, dots=1, beam=0), _note(25, 4, beam=0), _note(30, 2)]
    under = [
        _note(12.4, 3, DOWN, dots=1, beam=1),
        _note(20, 4, DOWN, beam=1, position=-3),
        _note(25, 4, DOWN, beam=1, position=-4),
        _note(30, 2, DOWN, position=-3),
    ]
    bar = _bar([*above, *under], Fraction(1, 2))
    assert bar is not None
    voices = [[chord.length for _, chord in lane.entries] for lane in bar.staves[0]]
    eighth, short, quarter = Fraction(1, 8), Fraction(1, 16), Fraction(1, 4)
    assert voices == [[3 * short, short, quarter], [eighth, short, short, quarter]]


def test_a_dot_over_a_head_is_not_shared_with_the_head_beside_it_on_the_line_below():
    """The quarter ends inside the bar with no rest: its dot would stand in the space between."""
    upper = _note(12, 3, dots=1, beam=0, position=4)
    upper = replace(upper, heads=(replace(upper.heads[0], dot=1),))
    beam = [upper, _note(18, 4, beam=0, position=5), _note(22, 3, beam=0, position=6)]
    low = [_note(10, 2, DOWN, position=2), _note(12, 2, DOWN, dots=1, position=-5)]
    bar = _bar([*beam, *low], Fraction(3, 8))
    assert bar is not None
    lengths = {n: c.length for lane in bar.staves[0] for n, c in lane.entries}
    assert lengths[3] == Fraction(1, 4)


def test_a_quarter_among_the_notes_of_a_tuplet_is_played_in_its_time():
    """Six eighths in the time of nine, and quarters struck with the third and the fifth."""
    lower = [_note(x, 3, DOWN, beam=0) for x in (10, 16, 22, 28, 34, 40)]
    upper = [_note(10, 2), _note(22, 2), _note(34, 2)]
    bar = _bar([*lower, *upper], Fraction(9, 8), [Figure(6, 26.1, 50, 0)])
    assert bar is not None and bar.cost <= SURE
    assert _onsets(bar) == {
        **{k: k * Fraction(3, 16) for k in range(6)},
        6: 0,
        7: Fraction(3, 8),
        8: Fraction(3, 4),
    }


def test_two_beamed_notes_may_fill_a_dotted_beat_with_no_figure():
    upper = [_note(10, 3, beam=0), _note(22, 3, beam=0)]
    lower = [_note(x, 3, DOWN, staff=1, beam=1) for x in (10, 18, 26)]
    bar = _bar([*upper, *lower], Fraction(3, 8))
    assert bar is not None and _onsets(bar)[1] == Fraction(3, 16)


def test_beams_like_the_one_numbered_are_in_its_time():
    """Five sixteenths in the time of three, numbered; the next five are too, with no figure."""
    notes = [_note(10 + 6 * k, 4, beam=k // 5) for k in range(10)]
    ways = readings(notes, [Figure(5, 23.1, 30, 0)], frozenset(), SPACE, Fraction(3, 8))
    both = ((tuple(range(5)), (5, 3)), (tuple(range(5, 10)), (5, 3)))
    assert both in [tuple((each.members, each.ratio) for each in way.groups) for way in ways]


def test_four_beamed_notes_may_fill_two_dotted_beats_with_no_figure():
    notes = [_note(x, 3, beam=0) for x in (10, 22, 34, 46)]
    more = _note(10, 1, DOWN, dots=1)
    ways = _claimed([*notes, more], [], Fraction(3, 4))
    assert ((0, 1, 2, 3), (2, 3)) in ways


def test_a_bar_that_goes_on_in_tuplets_is_shortened_whole():
    """A piece in quintuplets numbers the first ones; its quarters are shortened too."""
    notes = [_note(10, 2), _note(22, 2), _note(34, 3)]
    way = readings(notes, [], frozenset({3, 5}), SPACE, Fraction(1, 2))[-1]
    assert [(group.members, group.ratio) for group in way.groups] == [((0, 1, 2), (5, 4))]
    assert way.last
    found = timed(way.chords, Fraction(1, 2), SPACE)
    assert found is not None and found.cost == 0


def test_a_dot_before_a_head_two_voices_share_goes_to_the_note_that_needs_it():
    """The dot was given to the sixteenth; the quarter beside it lasts too short without it."""
    upper = [_note(10, 4, dots=1, beam=0), *(_note(x, 4, beam=0) for x in (16, 22, 28, 34, 40))]
    lower = _note(10, 2, DOWN, position=-2)
    bar = _bar([*upper, lower], Fraction(3, 8))
    assert bar is not None and bar.cost <= SURE
    assert _onsets(bar)[5] == Fraction(5, 16)
    lengths = [chord.length for staff in bar.staves for lane in staff for _, chord in lane.entries]
    assert sorted(lengths) == [Fraction(1, 16)] * 6 + [Fraction(3, 8)]


def test_a_note_past_the_dots_that_begins_with_a_third_voice_is_in_a_column_of_its_own():
    dotted, after = _note(10, 1, dots=1), _note(14.4, 2, DOWN, position=-1)
    notes = [dotted, after, _note(14.4, 2, position=-5)]
    assert not any(
        way.chords[1].x == dotted.x for way in readings(notes, [], UNNUMBERED, SPACE, Fraction(1))
    )


def test_a_note_set_aside_past_the_dots_of_another_begins_with_it():
    dotted, aside = _note(10, 2, dots=1), _note(14.4, 2, DOWN, dots=1, position=-1)
    bar = _bar([dotted, aside, _note(40, 3), _note(40, 3, DOWN)], Fraction(1, 2))
    assert bar is not None and _onsets(bar) == {0: 0, 1: 0, 2: Fraction(3, 8), 3: Fraction(3, 8)}


# --- lanes --------------------------------------------------------------------------------


def test_a_gap_is_written_as_the_fewest_lengths_that_make_it():
    assert pieces(Fraction(5, 8)) == [Fraction(1, 2), Fraction(1, 8)]
    assert pieces(Fraction(7, 8)) == [Fraction(7, 8)]


def test_overlapping_notes_are_two_voices_the_upper_stems_first():
    down = [
        Placed(0, _note(10, 2, DOWN), Fraction(0)),
        Placed(1, _note(30, 2, DOWN), Fraction(1, 4)),
    ]
    up = Placed(2, _note(10, 1), Fraction(0))
    assert [[p.number for p in voice] for voice in deal([*down, up])] == [[2], [0, 1]]


def test_a_tuplet_in_a_tuplet_and_the_notes_beside_it_are_one_voice():
    notes = [replace(_note(10 + 3 * n, 4), ratio=(3, 2)) for n in range(3)]
    inner = [Placed(n, note, Fraction(n, 24), group=1, around=0) for n, note in enumerate(notes)]
    beside = Placed(3, _note(30, 3, DOWN), Fraction(1, 8), group=0)
    other = Placed(4, _note(10, 3, DOWN), Fraction(0))
    voices = deal([*inner, beside, other])
    assert [0, 1, 2, 3] in [[p.number for p in voice] for voice in voices]


def test_a_stretch_in_tuplets_is_cut_into_those_that_hold_whole_notes():
    """A quarter and an eighth, then three eighths, all three in the time of two."""
    ratio = (3, 2)
    values = [(10, 2), (20, 3), (30, 3), (36, 3), (42, 3)]
    chords = [replace(_note(x, value), ratio=ratio) for x, value in values]
    onsets, now = [], Fraction(0)
    for chord in chords:
        onsets.append(now)
        now += chord.length
    groups = in_tuplets([Group((0, 1, 2, 3, 4), ratio, False, many=True)], chords, onsets)
    assert [group.members for group in groups] == [(0, 1), (2, 3, 4)]


def test_a_voice_that_enters_late_has_an_unprinted_rest_before_it():
    voices = [[[Placed(0, _note(30, 2), Fraction(1, 4))]]]
    lane = written(voices, [], Fraction(1, 2))[0][0]
    assert [[gap.length for gap in gaps] for gaps in lane.gaps] == [[Fraction(1, 4)], []]


# --- the whole bar ------------------------------------------------------------------------


def test_a_beam_across_the_staves_keeps_its_voice():
    """Four eighths under one beam, two on each staff: one voice, of the staff it begins on."""
    beam = [_note(10, 3, staff=1, beam=0), _note(20, 3, staff=1, beam=0)]
    beam += [_note(30, 3, DOWN, beam=0), _note(40, 3, DOWN, beam=0)]
    bar = _bar([*beam, _note(10, 1)], Fraction(1, 2))
    assert bar is not None
    assert [number for number, _ in bar.staves[1][0].entries] == [0, 1, 2, 3]
    assert _onsets(bar)[3] == Fraction(3, 8)


def test_a_bar_longer_than_its_metre_keeps_its_notes_as_written():
    """A cadenza's bar: five quarters one after another under a time of four."""
    bar = _bar([_note(10 * n, 2) for n in range(1, 6)])
    assert bar is not None and bar.length == Fraction(5, 4)
    assert _onsets(bar)[4] == 1
    assert bar.cost <= SURE


def test_eighths_against_a_staff_that_fills_the_bar_are_a_tuplet_with_no_figure():
    """Three beamed eighths over two, in a bar of a quarter."""
    upper = [_note(x, 3, beam=0) for x in (10, 18, 26)]
    lower = [_note(x, 3, staff=1, beam=1) for x in (10, 22)]
    bar = _bar([*upper, *lower], Fraction(1, 4))
    assert bar is not None
    assert [_onsets(bar)[k] for k in range(3)] == [0, Fraction(1, 12), Fraction(1, 6)]


def test_a_figure_never_printed_is_told_by_the_columns_of_the_staff_that_fills_the_bar():
    """Four eighths between the bar's start and end, over three quarters: a ratio of its own."""
    upper = [_note(x, 3) for x in (10, 23.5, 37, 50.5)]
    lower = [_note(x, 2, staff=1) for x in (10, 28, 46)]
    bar = _bar([*upper, *lower], Fraction(3, 4))
    assert bar is not None
    assert [_onsets(bar)[k] for k in range(4)] == [k * Fraction(3, 16) for k in range(4)]


def test_a_bar_of_plain_notes_is_not_bent_into_tuplets():
    """A quarter, a half and a quarter over three staves; a voice of two quarters stands aside.

    Triplets nobody prints would fill the bar too, if longer notes were given no more room, or
    if they were played slower than they are written.
    """
    for stem, second, aside, third, last in (
        (UP, 15.1, 17.4, 22.4, 26.4),
        (DOWN, 15.8, 18.1, 23.7, 29.3),
    ):
        upper = [_note(10, 2), _note(second, 1), _note(last, 2, stem)]
        middle = [_note(10, 2, staff=1), _note(second, 1, staff=1), _note(last, 2, staff=1)]
        middle += [_note(x, 2, DOWN, staff=1) for x in (aside, third)]
        lower = [_note(10, 2, staff=2), _note(second, 1, DOWN, staff=2), _note(last, 2, staff=2)]
        bar = _bar([*upper, *middle, *lower])
        assert bar is not None
        quarter = Fraction(1, 4)
        outer = {k: when for k, when in enumerate((0, quarter, 3 * quarter))}
        assert _onsets(bar) == {
            **outer,
            **{3 + k: when for k, when in outer.items()},
            6: quarter,
            7: 2 * quarter,
            **{8 + k: when for k, when in outer.items()},
        }


def test_a_bar_that_adds_up_as_written_is_not_shortened_whole():
    """Two half notes, and under the second a dotted quarter and an eighth set far to its right."""
    notes = [_note(30.4, 1), _note(37.5, 1), _note(43.3, 2, DOWN, dots=1), _note(49.4, 3, DOWN)]
    ways = readings(notes, [], frozenset({3, 6}), SPACE, Fraction(1))
    assert not [group for way in ways for group in way.groups if group.many]


def test_notes_that_make_up_a_bar_with_more_after_them_do_not_fill_it():
    """Ten eighths, two quintuplets with no figure: the first eight have stems down."""
    notes = [_note(10 + 4 * n, 3, DOWN if n < 8 else UP, beam=n // 5) for n in range(10)]
    ways = readings(notes, [], frozenset({3, 5}), SPACE, Fraction(1))
    assert (5, 4) in [group.ratio for way in ways for group in way.groups if group.many]


def test_a_dotted_note_with_a_tremolos_strokes_may_be_a_triplet():
    """Four dotted quarters, each with a stroke, in a bar of four quarters."""
    notes = [replace(_note(10 + 9 * n, 2, dots=1), strokes=1) for n in range(4)]
    bar = _bar(notes)
    assert bar is not None and set(_ratios(bar).values()) == {(3, 2)}
    bar = _bar(notes, Fraction(3, 2))
    assert bar is not None and set(_ratios(bar).values()) == {None}


def test_a_bar_with_nothing_but_a_rest_of_its_length_is_left_as_it_is():
    assert _bar([_rest(42, 0)]) is None


def test_a_rest_of_the_whole_bar_takes_no_part_in_the_columns():
    notes = [_note(x, 2, staff=1) for x in (10, 30, 50, 70)]
    bar = _bar([_rest(42, 0), *notes])
    assert bar is not None and bar.cost == 0
    assert _onsets(bar) == {0: 0, 1: 0, 2: Fraction(1, 4), 3: Fraction(1, 2), 4: Fraction(3, 4)}


# --- how a bar is dealt into voices -------------------------------------------------------


def _voices(bar, staff=0):
    return [[number for number, _ in lane.entries] for lane in bar.staves[staff]]


def _ratios(bar):
    return {n: chord.ratio for staff in bar.staves for lane in staff for n, chord in lane.entries}


def test_stems_up_and_down_are_two_voices_from_the_top():
    down = [_note(x, 2, DOWN, position=-4) for x in (10, 20, 30, 40)]
    bar = _bar([*down, _note(10, 1), _note(30, 1)])
    assert bar is not None and bar.cost == 0
    assert _voices(bar) == [[4, 5], [0, 1, 2, 3]]


def test_two_stems_in_one_place_are_two_voices_though_one_line_would_fill_the_bar():
    pairs = [_note(x, 3, stem) for x in (10, 20) for stem in (UP, DOWN)]
    bar = _bar(pairs, Fraction(1, 4))
    assert bar is not None and _voices(bar) == [[0, 2], [1, 3]]


def test_a_rest_goes_to_the_voice_that_has_room_for_it():
    up = [_note(10, 2), _note(30, 1)]
    down = [_note(x, 2, DOWN, position=-4) for x in (10, 20, 30, 40)]
    bar = _bar([*up, *down, _rest(20, 2)])
    assert bar is not None and bar.cost == 0
    assert _voices(bar) == [[0, 6, 1], [2, 3, 4, 5]]


def test_three_voices_on_one_staff_are_dealt_by_their_times():
    top = [_note(x, 2, position=8) for x in (10, 30)]
    middle = [_note(10, 3, position=2, beam=0), _note(20, 3, position=2, beam=0)]
    middle.append(_note(30, 2, position=2))
    bar = _bar([*top, *middle, _note(10, 1, DOWN, position=-4)], Fraction(1, 2))
    assert bar is not None
    assert sorted(_voices(bar)) == [[0, 1], [2, 3, 4], [5]]


def test_the_notes_of_a_beam_are_one_voice_whichever_way_their_stems_go():
    beam = [_note(10, 3, UP, beam=0), _note(20, 3, DOWN, beam=0), _note(30, 3, DOWN, beam=0)]
    others = [_note(10, 2, DOWN, position=-6), _note(30, 3, DOWN, position=-6)]
    bar = _bar([*beam, *others], Fraction(3, 8))
    assert bar is not None and sorted(_voices(bar)) == [[0, 1, 2], [3, 4]]


def test_a_note_that_a_beam_passes_by_is_not_in_the_voice_of_the_beam():
    """Strings crossed: under each beam a note between, its stem the other way."""
    notes = []
    for n, x in enumerate((10, 30)):
        notes += [_note(x, 3, DOWN, beam=n), _note(x + 6, 3), _note(x + 12, 3, DOWN, beam=n)]
    bar = _bar(notes, Fraction(3, 4))
    assert bar is not None
    assert [[n for n, _ in lane.entries] for lane in bar.staves[0]] == [[1, 4], [0, 2, 3, 5]]


def test_a_voice_that_stops_short_has_an_unprinted_rest_after_it():
    bar = _bar([_note(10, 2), _note(30, 2), _note(10, 2, DOWN, position=-4)], Fraction(1, 2))
    assert bar is not None and _voices(bar) == [[0, 1], [2]]
    assert [gap.length for gap in bar.staves[0][1].gaps[-1]] == [Fraction(1, 4)]


def test_a_bar_cut_by_a_repeat_ends_with_its_notes():
    """A quarter's rest and two quarters over a dotted half, in a bar of four quarters."""
    lower = [_rest(10, 2), _note(10, 1, dots=1, position=-9), _note(20, 2), _note(30, 2)]
    notes = [[(0, _note(10, 1, dots=1))], [(n + 1, chord) for n, chord in enumerate(lower)]]
    bar = timed_bar(notes, [], UNNUMBERED, Fraction(1), SPACE, early=CUT_BAR)
    assert bar is not None and bar.length == Fraction(3, 4)
    assert _onsets(bar)[4] == Fraction(1, 2)


def test_a_figure_over_a_quarter_and_an_eighth_makes_a_triplet_of_them():
    notes = [_note(10, 2), _note(18, 3)]
    bar = _bar(notes, Fraction(1, 4), [Figure(3, 15.15, 30, 0)])
    assert bar is not None and _ratios(bar) == {0: (3, 2), 1: (3, 2)}
    assert not isinstance(_ratios(bar)[0], Unprinted)


def test_beams_of_three_with_no_figure_are_triplets_when_only_that_fills_the_bar():
    notes = [_note(10 + 5 * n, 3, beam=n // 3) for n in range(6)]
    bar = _bar(notes, Fraction(1, 2))
    assert bar is not None and set(_ratios(bar).values()) == {(3, 2)}
    assert all(isinstance(ratio, Unprinted) for ratio in _ratios(bar).values())
    bar = _bar(notes, Fraction(3, 4))
    assert bar is not None and set(_ratios(bar).values()) == {None}


def test_a_rest_and_two_beamed_notes_are_a_triplet_with_no_figure_where_only_that_fits():
    """No beam joins the rest to the notes after it."""
    notes = [_rest(10, 3), _note(15, 3, beam=0), _note(20, 3, beam=0), _note(30, 2)]
    bar = _bar(notes, Fraction(1, 2))
    assert bar is not None and _ratios(bar) == {0: (3, 2), 1: (3, 2), 2: (3, 2), 3: None}
    bar = _bar(notes, Fraction(5, 8))
    assert bar is not None and set(_ratios(bar).values()) == {None}


def test_three_sixteenths_before_an_eighth_under_one_beam_are_a_triplet():
    notes = []
    for beam in range(4):
        notes += [_note(10 + 20 * beam + 4 * n, 4, beam=beam) for n in range(3)]
        notes.append(_note(10 + 20 * beam + 12, 3, beam=beam))
    bar = _bar(notes)
    assert bar is not None and list(_ratios(bar).values()).count((3, 2)) == 12


def test_beams_of_seven_are_septuplets_only_where_the_piece_numbers_one():
    notes = [_note(10 + 5 * n, 3, beam=n // 7) for n in range(14)]
    bar = _bar(notes)
    assert bar is None or (7, 4) not in _ratios(bar).values()
    bar = _bar(notes, sizes=UNNUMBERED | {7})
    assert bar is not None and set(_ratios(bar).values()) == {(7, 4)}


def test_a_brackets_notes_go_from_its_one_end_to_the_other_whatever_their_stems():
    """A sextuplet of a note, stem up, two rests and three notes under a beam, stems down."""
    notes = [_note(26.5, 4), _rest(30.2, 4), _rest(33.7, 4)]
    notes += [_note(x, 4, DOWN, beam=0) for x in (37.4, 41.1, 44.8)]
    figure = Figure(6, 35.8, 52, 0, (26.2, 45.3), -1)
    ways = readings(notes, [figure], UNNUMBERED | {6}, SPACE, Fraction(1, 4))
    printed = {group.members for way in ways for group in way.groups if group.printed}
    assert printed == {(0, 1, 2, 3, 4, 5)}


def test_a_bracket_may_begin_at_the_stem_of_its_first_note():
    """The bracket of three beamed notes, stems up, from the first stem to the last."""
    notes = [_note(x, 4, beam=0) for x in (10, 15, 20)] + [_note(25, 3, beam=0)]
    figure = Figure(3, 17.0, 20, 0, (12.0, 22.3))
    ways = readings(notes, [figure], UNNUMBERED, SPACE, Fraction(1, 4))
    assert (0, 1, 2) in [group.members for way in ways for group in way.groups if group.printed]


def test_a_two_note_tremolo_sounds_for_half_of_what_each_note_shows():
    assert _note(10, 1).length == Fraction(1, 2)
    assert replace(_note(10, 1), pair=1).length == Fraction(1, 4)


def test_two_beamed_notes_of_a_voice_that_enters_late_are_no_duplet():
    """Nothing is printed for the silence before them; the piece has numbered no duplet so far.

    The first is far under the note before it, and stands as near to it as if it touched it.
    """
    places = ((30.3, 0), (34.8, 0), (39.2, -1))
    lower = [_note(x, 3, DOWN, beam=beam, position=-6) for x, beam in places]
    upper = [_note(27.8, 2, dots=1), _note(39.2, 3), _rest(43.9, 3), _note(47.7, 3)]
    chords = [*lower, *upper]
    for sizes, second in ((UNNUMBERED, Fraction(1, 4)), (UNNUMBERED | {2}, Fraction(3, 16))):
        assert _onsets(_bar(chords, Fraction(3, 4), sizes=sizes))[1] == second


def test_a_note_that_overlaps_the_one_before_it_is_in_its_column():
    """Two voices, stems the same way: a held note, and six eighths beginning half a head aside.

    They would be printed over it: notes far apart in height may be so, at different times.
    """
    places = (169.2, 173.5, 178.3, 183.0, 187.8, 192.5)
    eighths = [_note(x, 3, position=-2, beam=n // 3) for n, x in enumerate(places)]
    held = [_note(168.1, 2), _note(168.1, 2, DOWN, dots=1, position=-12)]
    found = _onsets(_bar([*eighths, *held], Fraction(3, 4)))
    assert [found[n] for n in range(6)] == [Fraction(n, 8) for n in range(6)]


def test_a_figure_over_its_notes_or_under_them_is_told_with_its_ratio():
    notes = [_note(x, 3, beam=0) for x in (10, 15, 20)]
    middle = notes[0].heads[0].glyph.box.middle_y
    for away, side in ((-8, Over), (8, Under)):
        bar = _bar([*notes, _note(26, 2), _note(36, 1)], figures=[Figure(3, 16, middle + away, 0)])
        assert bar is not None
        ratios = [chord.ratio for lane in bar.staves[0] for _, chord in lane.entries]
        assert [type(ratio) for ratio in ratios] == [side] * 3 + [type(None)] * 2


def _sextuplets_begun_apart(first):
    """Two quarters, stems down, under two beams of five sixteenths with ``first`` before each."""
    notes = []
    for half, x in enumerate((10, 50)):
        notes += [first(x), _note(x + 0.2, 2, DOWN, position=-6)]
        notes += [_note(x + 6 * n, 4, beam=half) for n in range(1, 6)]
    return notes


def test_a_rest_before_a_beam_one_note_short_of_a_tuplet_the_piece_numbers_begins_it():
    """No beam joins the rest to the notes, and the quarters under them are as written."""
    notes = _sextuplets_begun_apart(lambda x: _rest(x, 4))
    bar = _bar(notes, Fraction(1, 2), sizes=UNNUMBERED | {6})
    assert bar is not None
    ratios = _ratios(bar)
    assert [ratios[n] for n in (1, 8)] == [None, None]
    assert {ratios[n] for n in range(14) if n not in (1, 8)} == {(6, 4)}


def test_a_note_with_its_own_flag_before_such_a_beam_begins_the_tuplet_too():
    notes = [_note(10, 4, position=-6), *(_note(10 + 6 * n, 4, DOWN, beam=0) for n in range(1, 6))]
    notes += [_note(50 + 6 * n, 4, DOWN, beam=1) for n in range(4)]
    bar = _bar(notes, Fraction(1, 2), sizes=UNNUMBERED | {6})
    assert bar is not None
    assert list(_ratios(bar).values()) == [(6, 4)] * 6 + [None] * 4
