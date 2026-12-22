"""Ties and slurs joined to the notes they join."""

from dataclasses import replace
from pathlib import Path

from euterpes.core.reading.curves import arcs, read_joins
from euterpes.core.reading.notes import read_chords
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, from_json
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


def test_the_fixture_has_five_curves():
    page, *_ = _fixture()
    assert len(arcs(page)) == 5


def test_a_level_curve_between_two_like_heads_is_a_tie():
    _, _, found, joins = _fixture()
    assert len(joins.ties) == 3
    assert (0, 0) in joins.ties
    chord = next(n for n, chord in enumerate(found.chords) if len(chord.heads) == 2)
    assert (chord, 0) in joins.ties and (chord, 1) in joins.ties


def test_another_curve_is_a_slur_from_its_first_note_to_its_last():
    _, _, _, joins = _fixture()
    assert (2, 1) in joins.slur_starts
    assert (3, 1) in joins.slur_stops


def test_a_grace_notes_own_slur_is_read_from_the_grace_note_to_the_next():
    # The writer turns it into \appoggiatura or \acciaccatura (see the MusicXML importer).
    _, _, found, joins = _fixture()
    small = {n for n, chord in enumerate(found.chords) if chord.small}
    assert small & {n for n, _ in joins.slur_starts} == {13}
    assert (14, 1) in joins.slur_stops


def test_a_level_curve_between_different_heights_is_a_slur():
    found, joins = _joined([_whole(50, 45.25), _whole(60, 43.5)], [_arc(52.8, 44.4, 59.5, 44.4, 1)])
    assert len(found.chords) == 2
    assert joins.ties == frozenset()
    assert joins.slur_starts == ((0, 1),) and joins.slur_stops == ((1, 1),)


def test_a_tie_that_runs_off_the_line_ties_its_note():
    _, joins = _joined([_whole(170, 45.25)], [_arc(172.6, 44.4, 182, 44.4, 1)])
    assert joins.ties == frozenset({(0, 0)})


def test_a_slur_from_the_line_before_only_stops():
    _, joins = _joined([_whole(40, 45.25), _whole(60, 43.5)], [_arc(34, 44, 61, 43, 1.5)])
    assert joins.slur_starts == ()
    assert joins.slur_stops == ((1, 1),)


def test_a_level_curve_from_the_middle_of_two_like_heads_is_a_slur_not_a_tie():
    # A tie leaves a head at its edge; a slur between two like notes starts at the head's middle.
    heads = [_whole(50, 45.25), _whole(60, 45.25)]
    found, joins = _joined(heads, [_arc(51.15, 44.4, 61.15, 44.4, 1)])
    assert len(found.chords) == 2
    assert joins.ties == frozenset()
    assert joins.slur_starts == ((0, 1),) and joins.slur_stops == ((1, 1),)


def test_a_slur_that_crosses_to_the_other_staff_ends_at_the_note_played_there():
    """A bass arpeggio that runs on into the treble staff: the slur ends on the treble note."""
    page = from_json((FIXTURES / "crossslur.page.json").read_text(encoding="utf-8"))
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    joins = read_joins(page, systems, 0, found)
    staves = [chord.staff for chord in found.chords]
    begun = [staves[number] for number, _ in joins.slur_starts]
    ended = [staves[number] for number, _ in joins.slur_stops]
    assert begun == [1, 1, 1]  # at the bass notes, not at the held treble note above them
    assert ended == [0, 0, 0]


def test_a_tie_passes_over_the_other_voices_note_drawn_beside_its_own():
    """A unison of two values is two heads side by side: the second is no note in between."""
    heads = [replace(_whole(x, 43.5), name="noteheads.s1") for x in (50, 52.31, 80)]
    stems = [_line(52.2, 37, 52.2, 43.3), _line(52.4, 43.7, 52.4, 50), _line(82.2, 37, 82.2, 43.3)]
    _, joins = _joined(heads, [*stems, _arc(53.5, 42.0, 80.5, 42.0, 2.0)])
    assert joins.ties == {(0, 0)}
    assert joins.slur_starts == ()
