"""Ties and slurs joined to the notes they join."""

from dataclasses import replace
from pathlib import Path

from euterpes.core.model import Clef
from euterpes.core.reading.arcs import Arc, arcs
from euterpes.core.reading.curves import _heads, _line_of, _tie, read_joins
from euterpes.core.reading.notes import Chord, Head, read_chords
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, from_json
from euterpes.core.reading.signatures import ClefSign
from euterpes.core.reading.staves import find_systems

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _fixture():
    page = from_json((FIXTURES / "joins.page.json").read_text(encoding="utf-8"))
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    return page, systems, found, read_joins(page, systems, 0, found)


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _whole(x, y):
    box = Box(x, y - 0.95, x + 2.3, y + 0.95)
    return Glyph("noteheads.s0", box, x, y, 20.0, "Emmentaler-20")


def _arc(x0, y0, x1, y1, rise):
    return Stroke(
        "MCCCLCCC",
        (
            (x0, y0),
            (x0 + (x1 - x0) * 0.25, y0 - rise),
            (x0 + (x1 - x0) * 0.75, y1 - rise),
            (x1, y1),
            (x1, y1 + 0.1),
            (x0 + (x1 - x0) * 0.75, y1 - rise + 0.1),
            (x0 + (x1 - x0) * 0.25, y0 - rise + 0.1),
            (x0, y0 + 0.1),
        ),
        filled=True,
    )


def _joined(heads, curves):
    lines = [_line(20, 40 + n * 1.75, 180, 40 + n * 1.75) for n in range(5)]
    page = Page(0, 210, 297, tuple(heads), strokes=(*lines, *curves))
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    return found, read_joins(page, systems, 0, found)


def test_a_note_is_tied_over_a_change_of_clef():
    """Middle C stands over the staff in the bass clef, and under it in the treble clef."""
    lines = [_line(20, 40 + n * 1.75, 180, 40 + n * 1.75) for n in range(5)]
    heads = (_whole(50, 38.25), _whole(80, 48.75))
    ledgers = [_line(x - 0.6, y, x + 2.9, y, 0.3) for x, y in ((50, 38.25), (80, 48.75))]
    page = Page(0, 210, 297, heads, strokes=(*lines, *ledgers, _arc(52.8, 37.0, 79.6, 37.0, 1.5)))
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    bass, treble = ClefSign(22, 0, Clef.BASS, 22), ClefSign(74, 0, Clef.TREBLE, 34)
    joins = read_joins(page, systems, 0, found, None, (bass, treble))
    assert (joins.ties, joins.slurs) == ({(0, 0)}, ())
    joins = read_joins(page, systems, 0, found, None, (bass,))
    assert (joins.ties, joins.slurs) == (set(), ((0, 1),))


def test_the_fixture_has_five_curves():
    page, *_ = _fixture()
    assert len(arcs(page)) == 5


def _curves(*points):
    """What some curves drawn one after another make, each from one point to the next but one."""
    ends = [(points[n], points[n + 1]) for n in range(0, len(points), 2)]
    strokes = tuple(_arc(*first, *last, 0.2) for first, last in ends)
    return arcs(Page(0, 210, 297, strokes=strokes))


def test_dashes_that_follow_one_another_make_a_curve_and_slurs_do_not():
    dashes = [(50 + 2 * n + x, 30 - 0.4 * min(n, 6 - n)) for n in range(7) for x in (0, 1)]
    (whole,) = _curves(*dashes)
    assert (whole.left, whole.right, whole.up) == ((50, 30), (63, 30), True)
    slurs = [(50 + 10 * n + x, 30) for n in range(4) for x in (0, 8)]
    assert len(_curves(*slurs)) == 4


def test_dashes_that_turn_sharply_are_not_of_one_curve():
    """The way goes on level, then falls: the last dash is of something else."""
    level = [(50 + 2 * n + x, 30) for n in range(4) for x in (0, 1)]
    assert len(_curves(*level)) == 1
    assert len(_curves(*level, (57.3, 32), (58.3, 32))) == 2


def test_a_level_curve_between_two_like_heads_is_a_tie():
    _, _, found, joins = _fixture()
    assert len(joins.ties) == 3
    assert (0, 0) in joins.ties
    chord = next(n for n, chord in enumerate(found.chords) if len(chord.heads) == 2)
    assert (chord, 0) in joins.ties and (chord, 1) in joins.ties


def test_another_curve_is_a_slur_from_its_first_note_to_its_last():
    _, _, _, joins = _fixture()
    assert (2, 3) in joins.slurs


def test_a_grace_notes_own_slur_is_read_from_the_grace_note_to_the_next():
    # The writer turns it into \appoggiatura or \acciaccatura (see the MusicXML importer).
    _, _, found, joins = _fixture()
    small = {n for n, chord in enumerate(found.chords) if chord.small}
    assert [slur for slur in joins.slurs if slur[0] in small] == [(13, 14)]


def test_a_level_curve_between_different_heights_is_a_slur():
    found, joins = _joined([_whole(50, 45.25), _whole(60, 43.5)], [_arc(52.8, 44.4, 59.5, 44.4, 1)])
    assert len(found.chords) == 2
    assert joins.ties == frozenset()
    assert joins.slurs == ((0, 1),)


def test_a_tie_that_runs_off_the_line_ties_its_note():
    _, joins = _joined([_whole(170, 45.25)], [_arc(172.6, 44.4, 182, 44.4, 1)])
    assert joins.ties == frozenset({(0, 0)})


def test_a_slur_from_the_line_before_only_stops():
    _, joins = _joined([_whole(40, 45.25), _whole(60, 43.5)], [_arc(34, 44, 61, 43, 1.5)])
    assert joins.slurs == ((None, 1),)


def test_a_level_curve_within_two_like_chords_is_a_tie_however_far_it_is_from_its_heads():
    """The tie of an inner note, begun over the middle of its head: a slur goes round a chord."""
    pair = [_whole(x, y) for x in (50, 60) for y in (39.0, 45.25)]
    found, joins = _joined(pair, [_arc(50.9, 43.1, 59.5, 43.1, 1)])
    ((chord, head),) = joins.ties
    assert (chord, found.chords[chord].heads[head].glyph.y) == (0, 45.25)
    assert joins.slurs == ()
    _, alone = _joined(pair[1::2], [_arc(50.9, 43.1, 59.5, 43.1, 1)])
    assert (alone.ties, alone.slurs) == (frozenset(), ((0, 1),))


def test_a_level_curve_from_the_middle_of_two_like_heads_is_a_slur_not_a_tie():
    # A tie leaves a head at its edge; a slur between two like notes starts at the head's middle.
    heads = [_whole(50, 45.25), _whole(60, 45.25)]
    found, joins = _joined(heads, [_arc(51.15, 44.4, 61.15, 44.4, 1)])
    assert len(found.chords) == 2
    assert joins.ties == frozenset()
    assert joins.slurs == ((0, 1),)


def test_a_level_curve_that_reaches_over_its_second_head_is_a_slur_not_a_tie():
    # A slur may begin beside its first head, a dotted note's; a tie still ends short of the next.
    heads = [_whole(50, 45.25), _whole(60, 45.25)]
    _, joins = _joined(heads, [_arc(52.6, 43.4, 61.5, 43.4, 1)])
    assert joins.ties == frozenset()
    assert joins.slurs == ((0, 1),)


def test_a_like_note_of_another_voice_under_a_tie_does_not_undo_it():
    heads = [_whole(50, 45.25), _whole(60, 45.25), _whole(70, 45.25)]
    _, joins = _joined(heads, [_arc(52.6, 44.4, 69.7, 44.4, 1)])
    assert joins.ties == frozenset({(0, 0)})
    assert joins.slurs == ()


def test_a_slur_that_crosses_to_the_other_staff_ends_at_the_note_played_there():
    """A bass arpeggio that runs on into the treble staff: the slur ends on the treble note."""
    page = from_json((FIXTURES / "crossslur.page.json").read_text(encoding="utf-8"))
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    joins = read_joins(page, systems, 0, found)
    staves = [chord.staff for chord in found.chords]
    # from the bass notes, not from the held treble note above them
    assert [(staves[start], staves[stop]) for start, stop in joins.slurs] == [(1, 0)] * 3


def test_a_tie_begins_at_the_like_head_and_not_at_a_nearer_one_before_it():
    # close notes: the head of the note before is at the curve's height, and leads nowhere
    heads = [_whole(47, 44.375), _whole(50.4, 45.25), _whole(54, 45.25)]
    _, joins = _joined(heads, [_arc(52, 44.3, 54.5, 44.3, 0.6)])
    assert joins.ties == frozenset({(1, 0)})


def test_a_tie_does_not_lead_to_the_other_head_of_a_unison():
    # two voices on one pitch, their heads side by side; the tie goes over the line's end
    _, joins = _joined([_whole(170, 45.25), _whole(172.3, 45.25)], [_arc(174, 44.4, 182, 44.4, 1)])
    assert len(joins.ties) == 1 and joins.slurs == ()


def test_the_first_half_of_a_slur_may_be_very_short():
    _, joins = _joined([_whole(170, 45.25)], [_arc(177.9, 42, 180.1, 41.5, 0.4)])
    assert joins.slurs == ()  # too far from the note
    _, joins = _joined([_whole(175, 45.25)], [_arc(177.9, 42, 180.1, 41.5, 0.4)])
    assert joins.slurs == ((0, None),)


def test_a_level_half_of_a_slur_ends_over_its_note_and_that_of_a_tie_before_it():
    _, joins = _joined([_whole(40, 45.25), _whole(60, 43.5)], [_arc(34, 44, 41.1, 44, 1)])
    assert joins.slurs == ((None, 0),)
    _, joins = _joined([_whole(40, 45.25), _whole(60, 43.5)], [_arc(34, 44, 39.5, 44, 1)])
    assert joins.slurs == () and joins.ties == frozenset()


def _quarter(x, y, stem):
    """A quarter note's head and its stem, which ends at the height ``stem``."""
    head = Glyph("noteheads.s2", Box(x, y - 0.95, x + 2.3, y + 0.95), x, y, 20.0, "Emmentaler-20")
    side = x + 2.2 if stem < y else x + 0.1
    return head, _line(side, y, side, stem)


def _two_lines(notes, curves):
    """Two systems of one staff, the notes on the second, and the joins of each."""
    lines = [_line(20, top + n * 1.75, 180, top + n * 1.75) for top in (40, 60) for n in range(5)]
    heads, stems = zip(*notes, strict=True)
    page = Page(0, 210, 297, (_whole(100, 45.25), *heads), strokes=(*lines, *stems, *curves))
    systems = find_systems(page)
    assert len(systems) == 2
    return [read_joins(page, systems, n, read_chords(page, systems, n)) for n in (0, 1)]


def test_a_slur_over_high_stems_belongs_to_their_notes_not_to_the_nearer_line():
    notes = [_quarter(50, 61.75, 52.5), _quarter(60, 61.75, 52.5), _quarter(70, 61.75, 52.5)]
    above, below = _two_lines(notes, [_arc(52.2, 51.6, 62.2, 51.6, 1)])
    assert above.slurs == ()
    assert below.slurs == ((0, 1),)


def test_a_slur_is_not_at_the_end_of_a_stem_that_comes_down_to_it():
    """A quarter note of the line above has its stem's end nearer to the slur than its own have."""
    notes = [_quarter(x, 61.75, 52.5) for x in (50, 60, 70)] + [_quarter(50, 45.25, 51.0)]
    above, below = _two_lines(notes, [_arc(52.2, 51.6, 62.2, 51.6, 1)])
    assert above.slurs == ()
    assert below.slurs == ((0, 1),)


def test_a_curve_over_the_lines_end_is_a_tie_only_if_the_next_line_has_its_other_half():
    lines = [_line(20, top + n * 1.75, 180, top + n * 1.75) for top in (40, 60) for n in range(5)]
    first, second = [_whole(170, 45.25)], [_whole(40, 65.25), _whole(60, 65.25)]
    start = _arc(172.6, 44.4, 182, 44.4, 1)
    for end, ties, slurs in (
        (_arc(34, 64.4, 39.5, 64.4, 1), {(0, 0)}, ()),
        (_arc(34, 64.4, 61.1, 64.4, 1), set(), ((0, None),)),
    ):
        page = Page(0, 210, 297, (*first, *second), strokes=(*lines, start, end))
        systems = find_systems(page)
        joins = read_joins(page, systems, 0, read_chords(page, systems, 0))
        assert joins.ties == ties and joins.slurs == slurs


def test_a_slur_from_a_grace_note_that_reaches_over_many_notes_is_kept():
    small = Glyph("noteheads.s2", Box(50, 44.6, 51.6, 45.9), 50, 45.25, 14.0, "Emmentaler-14")
    big = [_quarter(56, 45.25, 38.5), _quarter(66, 45.25, 38.5), _quarter(76, 45.25, 38.5)]
    heads, stems = zip(*big, strict=True)
    stems = (*stems, _line(51.5, 45.25, 51.5, 40.5))
    _, joins = _joined([small, *heads], [*stems, _arc(50.8, 46.4, 77.1, 46.6, -2)])
    assert joins.slurs == ((0, 3),)


def test_a_tie_midway_between_two_heads_is_that_of_the_one_it_bends_away_from():
    # Two notes a third apart, each tied: the curves are drawn close together.
    heads = [_whole(50, 45.25), _whole(50, 43.5), _whole(60, 45.25), _whole(60, 43.5)]
    _, joins = _joined(heads, [_arc(52.8, 44.35, 59.5, 44.35, 1)])
    low = joins.ties
    _, joins = _joined(heads, [_arc(52.8, 44.3, 59.5, 44.3, -1)])
    assert low == {(0, 0)} and joins.ties == {(0, 1)}


def test_the_ties_of_a_chord_go_one_to_each_head():
    # Both bend up; the lower begins nearer to the upper head than to its own.
    heads = [_whole(50, 43.5), _whole(50, 45.25), _whole(60, 43.5), _whole(60, 45.25)]
    curves = [_arc(53.4, 44.0, 59.5, 44.0, 1), _arc(53.4, 42.3, 59.5, 42.3, 1)]
    _, joins = _joined(heads, curves)
    assert joins.ties == {(0, 0), (0, 1)} and joins.slurs == ()


def test_a_second_level_curve_from_a_tied_head_is_a_slur():
    # Both run over the end of the line: a note tied to the next that begins a slur too.
    curves = [_arc(172.6, 44.4, 182, 44.4, 1), _arc(172.6, 43.6, 182, 43.6, 1.5)]
    _, joins = _joined([_whole(170, 45.25)], curves)
    assert joins.ties == {(0, 0)} and joins.slurs == ((0, None),)


def test_a_tie_with_one_end_over_a_head_lies_nearer_to_it_than_a_slur():
    # A stem or another head of the chord may leave a tie no room at one of its ends.
    heads = [_whole(50, 45.25), _whole(60, 45.25)]
    for start, end in ((50.8, 59.5), (52.8, 61.5)):
        _, joins = _joined(heads, [_arc(start, 44.0, end, 44.0, 1)])
        assert joins.ties == {(0, 0)}, start
        _, joins = _joined(heads, [_arc(start, 43.4, end, 43.4, 1)])
        assert joins.ties == frozenset(), start


def test_a_tie_with_one_end_stands_level_with_its_head():
    heads = [_whole(50, 45.25), _whole(80, 45.25)]
    for left, right, ringing, resumed in ((77, 79.7, set(), {1}), (52.6, 55.5, {0}, set())):
        _, joins = _joined(heads, [_arc(left, 44.4, right, 44.4, 0.6)])
        assert (joins.ringing, joins.resumed, joins.slurs) == (ringing, resumed, ()), left
        # A short slur over the stems of high notes is as level, and far over the heads.
        _, joins = _joined(heads, [_arc(left, 42.0, right, 42.0, 0.6)])
        assert not joins.ringing and not joins.resumed, left
    # Nor is one that leads to the next line, or comes from the one before.
    for left, right in ((174.8, 178.8), (47.0, 49.5)):
        _, joins = _joined([heads[0], _whole(172, 45.25)], [_arc(left, 44.4, right, 44.4, 0.6)])
        assert not joins.ringing and not joins.resumed, left
    # An accidental may keep it from the head it leads to.
    _, joins = _joined([_whole(50, 45.25), _whole(58, 45.25)], [_arc(52.6, 44.4, 55.8, 44.4, 0.6)])
    assert joins.ties == {(0, 0)} and not joins.ringing
    for y in (45.25, 47.0):  # the slur of a grace note, to its own height or another
        small = Glyph("noteheads.s2", Box(76.4, y - 0.6, 77.7, y + 0.6), 76.4, y, 12.0, "Emm")
        _, joins = _joined([*heads, small], [_arc(77.3, 44.4, 79.7, 44.4, 0.6)])
        assert not joins.resumed, y


def test_the_tiny_tie_of_a_head_set_aside_in_its_chord_is_read():
    # Seconds in two chords close together leave 0.4 mm for the tie of the right-hand head.
    heads = [_whole(50, 45.25), _whole(54.2, 45.25)]
    _, joins = _joined(heads, [_arc(52.8, 44.9, 53.2, 44.9, 0.2)])
    assert joins.ties == {(0, 0)}
    _, joins = _joined(heads, [_arc(52.9, 44.9, 53.11, 44.9, 0.1)])  # no more than a dot
    assert joins.ties == {(0, 0)}


def test_the_other_half_of_a_tie_may_stand_between_two_heads_of_a_chord():
    lines = [_line(20, top + n * 1.75, 180, top + n * 1.75) for top in (40, 60) for n in range(5)]
    heads = [_whole(170, 45.25), _whole(40, 65.25), _whole(40, 63.5)]
    curves = [_arc(172.6, 44.4, 182, 44.4, 1), _arc(34, 64.0, 39.5, 64.0, 1)]
    page = Page(0, 210, 297, tuple(heads), strokes=(*lines, *curves))
    systems = find_systems(page)
    joins = read_joins(page, systems, 0, read_chords(page, systems, 0))
    assert joins.ties == {(0, 0)} and joins.slurs == ()


def test_a_slur_is_not_of_the_notes_it_bends_towards():
    # The line above has a stem that comes down closer to the slur than the slur's own notes.
    notes = [_quarter(50, 56.0, 63.0), _quarter(60, 56.0, 63.0)]
    low = _quarter(60.5, 45.25, 52.6)
    lines = [_line(20, top + n * 1.75, 180, top + n * 1.75) for top in (40, 60) for n in range(5)]
    ledger = [_line(x - 0.6, 58.25, x + 2.9, 58.25) for x in (50, 60)]
    ledger += [_line(x - 0.6, 56.5, x + 2.9, 56.5) for x in (50, 60)]
    heads, stems = zip(low, *notes, strict=True)
    curve = _arc(51.2, 54.0, 61.2, 54.0, 1)
    page = Page(0, 210, 297, heads, strokes=(*lines, *stems, *ledger, curve))
    systems = find_systems(page)
    above, below = (read_joins(page, systems, n, read_chords(page, systems, n)) for n in (0, 1))
    assert above.slurs == () and below.slurs == ((0, 1),)


def test_a_head_known_to_be_of_a_line_is_not_counted_with_the_nearer_one():
    lines = [_line(20, top + n * 1.75, 180, top + n * 1.75) for top in (40, 60) for n in range(5)]
    low = _whole(50, 56.0)  # on ledger lines under the first line of music, nearer to the second
    systems = find_systems(Page(0, 210, 297, (low,), strokes=tuple(lines)))
    (_, near), *_ = _heads(Page(0, 210, 297, (low,)), systems).near(low.box.middle_x, 1)
    assert near == 1
    assert _line_of(low, near, (0, {low})) == 0
    assert _line_of(low, near, (0, set())) == 1
    assert _line_of(low, near, (1, set())) is None


def test_a_tie_passes_over_the_other_voices_note_drawn_beside_its_own():
    """A unison of two values is two heads side by side: the second is no note in between."""
    heads = [replace(_whole(x, 43.5), name="noteheads.s1") for x in (50, 52.31, 80)]
    stems = [_line(52.2, 37, 52.2, 43.3), _line(52.4, 43.7, 52.4, 50), _line(82.2, 37, 82.2, 43.3)]
    _, joins = _joined(heads, [*stems, _arc(53.5, 42.0, 80.5, 42.0, 2.0)])
    assert joins.ties == {(0, 0)}
    assert joins.slur_starts == ()


def test_a_short_curve_over_the_lines_last_note_is_a_slur_that_goes_on():
    heads = [_whole(50, 45.25), _whole(90, 45.25)]
    _, joins = _joined(heads, [_arc(91.2, 42.5, 92.6, 42.3, 0.4)])
    assert joins.slurs == ((1, None),)
    _, joins = _joined(heads, [_arc(50.2, 42.3, 51.2, 42.5, 0.4)])
    assert joins.slurs == ((None, 0),)


def test_a_curve_over_the_lines_end_far_over_its_note_is_a_slur():
    """A tie begins hardly a space from its head."""
    heads = [_whole(170, 45.25)]
    assert _joined(heads, [_arc(172.6, 44.4, 182, 44.4, 1)])[1].ties == {(0, 0)}
    joins = _joined(heads, [_arc(172.6, 43.1, 182, 43.1, 1)])[1]
    assert (joins.ties, joins.slurs) == (frozenset(), ((0, None),))


def test_a_tie_does_not_pass_over_the_notes_of_its_own_beam():
    """Two voices have the head a tie begins at: it is the one that plays no note in between."""

    def chord(x, position, group):
        glyph = _whole(x, 43.5 - position * 0.875)
        return Chord(x, 0, (Head(glyph, position),), None, 3, 0, 1, group=group)

    arc = Arc((42.6, 42.8), (59.6, 42.8), True)
    chords = [chord(40, 0, 1), chord(41, 0, -1), chord(50, 2, 1), chord(60, 0, -1)]
    assert _tie(arc, chords, 1.75, 180, set()) == ((1, 0), (3, 0))
    assert _tie(arc, [chords[0], *chords[2:]], 1.75, 180, set()) == ((0, 0), (2, 0))


def test_a_tie_to_a_unison_leads_to_the_head_of_its_own_voice():
    """Two voices have a head there in one place: the stems tell which is the tie's."""

    def chord(x, stem):
        return Chord(x, 0, (Head(_whole(x, 43.5), 0),), None, 2, 0, stem)

    arc = Arc((42.6, 42.8), (59.6, 42.8), True)
    for stem, end in ((1, 2), (-1, 1)):
        chords = [chord(40, stem), chord(60, -1), chord(60, 1)]
        assert _tie(arc, chords, 1.75, 180, set()) == ((0, 0), (end, 0))


def _over_the_edge(clefs, second, end):
    """The joins of a line whose last note has a curve over the edge, the next on another page."""
    lines = [_line(20, 40 + n * 1.75, 180, 40 + n * 1.75) for n in range(5)]
    signs = [Glyph(name, Box(22, 41, 26, 46), 22, 45.25, 20.0, "Emmentaler-20") for name in clefs]
    first = Page(
        0,
        210,
        297,
        (signs[0], _whole(170, 45.25)),
        strokes=(*lines, _arc(172.6, 44.4, 182, 44.4, 1)),
    )
    after = Page(1, 210, 297, (signs[1], *second), strokes=(*lines, end))
    systems = find_systems(first)
    return read_joins(
        first, systems, 0, read_chords(first, systems, 0), (after, find_systems(after))
    )


def test_the_other_half_of_a_tie_is_looked_for_on_the_next_page():
    tie, slur = _arc(34, 44.4, 39.5, 44.4, 1), _arc(34, 44.4, 61.1, 44.4, 1)
    notes = [_whole(40, 45.25), _whole(60, 45.25)]
    assert _over_the_edge(["clefs.G"] * 2, notes, tie).ties == {(0, 0)}
    assert _over_the_edge(["clefs.G"] * 2, notes, slur).slurs == ((0, None),)


def test_the_other_half_of_a_tie_stands_at_another_height_only_in_another_clef():
    other = _arc(34, 41.8, 39.5, 41.8, 1)
    notes = [_whole(40, 42.625)]
    assert _over_the_edge(["clefs.G", "clefs.C"], notes, other).ties == {(0, 0)}
    assert _over_the_edge(["clefs.G", "clefs.G"], notes, other).ties == frozenset()


def test_a_tie_may_stand_aside_for_the_notes_of_another_voice():
    """Two spaces from its heads: a tie, unless heads stand nearer to it."""
    heads = [_whole(40, 45.25), _whole(60, 45.25)]
    _found, joins = _joined(heads, [_arc(42.5, 41.9, 59.8, 41.9, 1)])
    assert joins.slurs == ()
    assert joins.ties == {(0, 0)}


def test_a_level_slur_that_begins_a_note_after_a_like_one_is_no_tie():
    """F, a slur over three notes, F: two spaces over the first F, over one off it across."""
    places = ((40, 45.25), (43.5, 43.5), (50, 42.6), (56.5, 43.5), (60, 45.25))
    _found, joins = _joined(
        [_whole(x, y) for x, y in places], [_arc(44.33, 41.66, 57.97, 41.66, 1)]
    )
    assert joins.ties == frozenset()
    assert joins.slurs == ((1, 3),)


def test_a_level_curve_over_like_notes_is_a_slur():
    """A tie leads to the very next note in its place: here one of its own beam."""

    def chord(x, position):
        return Chord(x, 0, (Head(_whole(x, 43.5 - position), position),), None, 3, 0, 1, group=1)

    arc = Arc((42.6, 42.8), (59.6, 42.8), True)
    like, other = [chord(40, 0), chord(50, 0), chord(60, 0)], [chord(40, 0), chord(60, 0)]
    assert _tie(arc, like, 1.75, 180, set()) == (None, None)
    assert _tie(arc, other, 1.75, 180, set()) == ((0, 0), (1, 0))


def test_a_level_curve_from_the_line_before_over_a_like_note_is_a_slur():
    heads = [_whole(x, y) for x, y in ((40, 45.25), (47, 43.5), (54, 45.25))]
    _found, joins = _joined(heads, [_arc(34, 44.0, 54.6, 44.0, 1)])
    assert joins.slurs == ((None, 2),) and joins.loose == ()
    _found, joins = _joined(heads, [_arc(34, 44.4, 39.5, 44.4, 1)])
    assert joins.slurs == () and joins.loose == (0,)


def test_a_curve_over_a_bar_line_and_the_end_of_the_line_is_a_slur():
    """A tie goes from a bar into the next, not past it; a line may end with a new signature."""
    second = [_whole(40, 45.25)]
    rest = _arc(34, 44.4, 39.5, 44.4, 1)
    lines = [_line(20, 40 + n * 1.75, 180, 40 + n * 1.75) for n in range(5)]
    for bar, notes, ties in (
        (110, 1, {(0, 0)}),
        (172, 1, {(0, 0)}),
        (172, 2, frozenset()),
    ):
        bars = [_line(x, 40, x, 47, 0.3) for x in (bar, 180)]
        curve = _arc(172.6 - 5, 44.4, 182, 44.4, 1)
        heads = (_whole(165, 45.25), _whole(175, 41.75))[:notes]
        first = Page(0, 210, 297, heads, strokes=(*lines, *bars, curve))
        after = Page(1, 210, 297, tuple(second), strokes=(*lines, rest))
        systems = find_systems(first)
        found = read_chords(first, systems, 0)
        joins = read_joins(first, systems, 0, found, (after, find_systems(after)))
        assert joins.ties == ties, (bar, notes)


def test_each_curve_is_told_the_side_it_is_bent_to():
    heads = [_whole(x, 45.25) for x in (50, 60, 90, 100)]
    ties = [_arc(52.6, 44.4, 59.7, 44.4, 1), _arc(92.6, 46.1, 99.7, 46.1, -1)]
    _, joins = _joined(heads, ties)
    assert joins.tie_sides == {(0, 0): 1, (2, 0): -1}
    heads = [_whole(50, 45.25), _whole(60, 43.5), _whole(90, 45.25), _whole(100, 43.5)]
    slurs = [_arc(51, 47, 61, 45.5, -1.5), _arc(91, 43.5, 101, 42, 1.5)]
    _, joins = _joined(heads, slurs)
    assert dict(zip(joins.slurs, joins.sides, strict=True)) == {(0, 1): -1, (2, 3): 1}
