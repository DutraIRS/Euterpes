"""Chords read from a system's signs."""

from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from euterpes.core.reading.notes import Chord, Head, _is_cue, read_chords
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, from_json
from euterpes.core.reading.staves import find_systems

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _page(name: str) -> Page:
    return from_json((FIXTURES / f"{name}.page.json").read_text(encoding="utf-8"))


def _found(name: str):
    page = _page(name)
    return read_chords(page, find_systems(page), 0)


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _staff_lines(top, left=20.0, right=180.0, gap=1.75):
    return [_line(left, top + n * gap, right, top + n * gap) for n in range(5)]


def _head(x, y, name="noteheads.s2"):
    return Glyph(name, Box(x, y - 0.95, x + 2.3, y + 0.95), x, y, 20.0, "Emmentaler-20")


def _sign(name, left, right, y):
    return Glyph(name, Box(left, y - 0.95, right, y + 0.95), left, y, 20.0, "Emmentaler-20")


def _stem(x, top, bottom):
    return Stroke(
        "MLLLL", ((x, top), (x + 0.09, top), (x + 0.09, bottom), (x, bottom), (x, top)), filled=True
    )


def _made(glyphs, extra=(), staff_top=40.0):
    strokes = (*_staff_lines(staff_top), *extra)
    page = Page(0, 210, 297, tuple(glyphs), strokes=tuple(strokes))
    return read_chords(page, find_systems(page), 0)


def test_the_fixture_has_seven_notes_and_a_rest_in_order():
    found = _found("glyphs")
    assert len(found.chords) == 8
    assert [chord.rest is not None for chord in found.chords] == [False] * 6 + [True, False]
    assert not any(chord.small for chord in found.chords)


def test_note_values_come_from_heads_beams_and_flags():
    assert [chord.value for chord in _found("glyphs").chords] == [3, 3, 2, 2, 2, 1, 2, 2]


def test_heads_know_their_heights():
    notes = [chord for chord in _found("glyphs").chords if chord.rest is None]
    assert [chord.heads[0].position for chord in notes] == [-2, -1, 0, 1, 2, 3, -2]


def test_an_accidental_goes_to_its_note_and_the_key_signature_stays_loose():
    found = _found("glyphs")
    alters = [head.alter for chord in found.chords for head in chord.heads]
    assert alters.count(1) == 1 and alters.count(None) == 6
    assert found.chords[3].heads[0].alter == 1
    assert len(found.loose) == 1 and found.loose[0].name == "accidentals.sharp"


def test_stems_go_up_or_down():
    notes = [chord for chord in _found("glyphs").chords if chord.rest is None]
    assert all(chord.stem in (1, -1) for chord in notes)
    assert notes[0].stem == 1


def test_the_piano_fixture_has_thirty_chords_on_two_staves():
    found = _found("piano")
    assert len(found.chords) == 30
    assert sum(1 for chord in found.chords if chord.staff == 0) == 17
    assert sum(1 for chord in found.chords if chord.staff == 1) == 13
    assert sum(len(chord.heads) for chord in found.chords) == 31
    assert sum(1 for chord in found.chords if chord.rest is not None) == 3


def test_chords_hold_their_heads_lowest_first():
    first = next(chord for chord in _found("piano").chords if chord.staff == 0)
    assert [head.position for head in first.heads] == [-3, -1, 1]


@pytest.mark.parametrize(("stem", "place"), [(1, 30.0), (0, 30.0), (-1, 32.0)])
def test_a_chord_stands_where_the_heads_on_their_side_of_the_stem_do(stem, place):
    heads = tuple(Head(_head(x, y), 0) for x, y in ((30.0, 50.0), (32.0, 49.1)))
    at = _head(30.0, 50.0).box.middle_x - 30.0
    chord = Chord(heads[0].glyph.box.left, 0, heads, None, 2, 0, stem)
    assert chord.stands_at == pytest.approx(place + at)


def test_a_rest_stands_by_its_middle():
    rest = _sign("rests.2", 40.0, 42.0, 50.0)
    assert Chord(40.0, 0, (), rest, 2, 0, 0).stands_at == pytest.approx(41.0)


def test_dots_lengthen_what_they_follow():
    dotted = [chord for chord in _found("piano").chords if chord.dots == 1]
    assert sorted(chord.length for chord in dotted) == [Fraction(3, 8)] + [Fraction(3, 4)] * 3


def test_sixteenths_have_two_beams_and_a_flagged_eighth_has_none():
    upper = [chord for chord in _found("piano").chords if chord.staff == 0]
    assert sum(1 for chord in upper if chord.value == 4) == 4
    assert sum(1 for chord in upper if chord.value == 3) == 3


def test_a_whole_bar_rest_is_a_rest_of_value_nought():
    rests = [chord for chord in _found("piano").chords if chord.rest is not None]
    whole = [chord for chord in rests if chord.rest.name == "rests.0"]
    assert len(whole) == 1 and whole[0].value == 0


def test_only_the_sharp_before_a_note_is_taken():
    found = _found("piano")
    alters = [
        head.alter for chord in found.chords for head in chord.heads if head.alter is not None
    ]
    assert alters == [1]
    assert sorted(glyph.name for glyph in found.loose) == ["accidentals.flat"] * 2


def test_a_second_in_a_chord_sits_on_the_other_side_of_the_stem():
    found = _made([_head(50.0, 45.25), _head(52.3, 44.375)], [_stem(52.25, 38.5, 45.25)])
    assert len(found.chords) == 1 and len(found.chords[0].heads) == 2


def test_two_whole_notes_one_above_the_other_are_one_chord():
    found = _made([_head(60.0, 45.25, "noteheads.s0"), _head(60.0, 43.5, "noteheads.s0")])
    assert len(found.chords) == 1
    assert len(found.chords[0].heads) == 2
    assert found.chords[0].stem == 0 and found.chords[0].value == 0


def test_whole_notes_of_which_only_one_is_dotted_are_two_voices():
    """The dot stands by the lower one: the higher lasts as long as its own voice says."""
    dot = _sign("dots.dot", 55.4, 56.0, 44.375)
    high, low = _head(50, 39.125, "noteheads.s0"), _head(50, 44.375, "noteheads.s0")
    assert [(len(c.heads), c.dots) for c in _made([high, low, dot]).chords] == [(1, 1), (1, 0)]
    beside = _head(52.3, 43.5, "noteheads.s0")  # two notes next to each other share one dot
    assert [(len(c.heads), c.dots) for c in _made([low, beside, dot]).chords] == [(2, 1)]


def test_a_dot_by_a_final_bar_line_is_a_repeat_dot():
    dots = [_sign("dots.dot", 148.2, 148.8, 42.625), _sign("dots.dot", 148.2, 148.8, 44.375)]
    bar = _line(150.0, 40.0, 150.0, 47.0, 1.05)
    found = _made(dots, [bar])
    assert len(found.repeat_dots) == 2
    assert all(chord.dots == 0 for chord in found.chords)


def test_a_dot_goes_to_the_head_next_to_it_not_to_one_behind_that_head():
    heads = [_head(50.0, 44.375), _head(53.4, 44.0)]
    dot = _sign("dots.dot", 56.4, 57.0, 44.375)
    found = _made([*heads, dot], [_stem(52.21, 37.5, 44.375), _stem(53.4, 44.0, 51.0)])
    assert [chord.dots for chord in sorted(found.chords, key=lambda c: c.x)] == [0, 1]


def test_two_voices_with_dots_in_one_column_have_a_dot_each():
    heads = [_head(50.0, 43.5), _head(53.0, 44.375)]
    dots = [_sign("dots.dot", 56.2, 56.8, 43.4), _sign("dots.dot", 56.2, 56.8, 44.375)]
    found = _made([*heads, *dots], [_stem(52.21, 37.0, 43.5), _stem(53.0, 44.375, 51.0)])
    assert [chord.dots for chord in sorted(found.chords, key=lambda c: c.x)] == [1, 1]


def test_dots_that_are_enough_for_one_of_two_chords_are_all_its_own():
    """Every note of a dotted chord has its dot: the chord of three beside it has none."""
    lower = [_head(50.0, 43.5), _head(50.0, 46.125), _head(50.0, 47.0)]
    upper = [_head(53.0, 42.625), _head(53.0, 44.375)]
    dots = [_sign("dots.dot", 56.2, 56.8, 42.625), _sign("dots.dot", 56.2, 56.8, 44.375)]
    stems = [_stem(55.21, 36.0, 44.375), _stem(50.0, 43.5, 53.0)]
    found = _made([*lower, *upper, *dots], stems)
    assert {len(chord.heads): chord.dots for chord in found.chords} == {3: 0, 2: 1}


def test_a_beam_with_no_shorter_note_has_no_dotted_one():
    heads = [_head(50.0, 44.375), _head(52.3, 44.375), _head(60.0, 44.375)]
    dot = _sign("dots.dot", 56.4, 57.0, 44.375)
    extra = [
        _stem(50.0, 44.375, 51.0),
        _stem(60.0, 44.375, 51.0),
        _stem(54.5, 37.0, 44.375),
        _beam(50.0, 60.0, 50.4),
        _beam(54.5, 58.5, 37.0),
    ]
    found = _made([*heads, dot], extra)
    assert [chord.dots for chord in sorted(found.chords, key=lambda c: c.x)] == [0, 1, 0]


def _beam(left, right, y):
    corners = ((left, y), (right, y), (right, y + 0.7), (left, y + 0.7))
    return Stroke("MLLLL", (*corners, corners[0]), filled=True)


def test_two_beamed_voices_on_one_pitch_side_by_side_share_one_dot():
    """Beamed heads of equal value on one line, side by side, are printed with a single dot."""
    heads = [_head(50.0, 44.375), _head(52.3, 44.375)]
    dot = _sign("dots.dot", 56.4, 57.0, 44.375)
    extra = [
        _stem(50.0, 44.375, 51.0),
        _stem(54.5, 37.0, 44.375),
        _beam(50.0, 54.0, 50.4),
        _beam(54.5, 58.5, 37.0),
    ]
    found = _made([*heads, dot], extra)
    assert [chord.dots for chord in sorted(found.chords, key=lambda c: c.x)] == [1, 1]


def test_unbeamed_voices_on_one_pitch_keep_the_dot_to_one_head():
    """A half note and a dotted one on one pitch: the dot is the dotted note's alone."""
    heads = [_head(50.0, 44.375), _head(52.3, 44.375)]
    dot = _sign("dots.dot", 56.4, 57.0, 44.375)
    found = _made([*heads, dot], [_stem(50.0, 44.375, 51.0), _stem(54.5, 37.0, 44.375)])
    assert sorted(chord.dots for chord in found.chords) == [0, 1]


def test_accidentals_in_two_columns_both_reach_their_chord():
    heads = [_head(60.0, 45.25, "noteheads.s0"), _head(60.0, 43.5, "noteheads.s0")]
    accidentals = [
        _sign("accidentals.sharp", 57.8, 59.7, 43.5),
        _sign("accidentals.sharp", 55.7, 57.6, 45.25),
    ]
    found = _made([*heads, *accidentals])
    assert [head.alter for head in found.chords[0].heads] == [1, 1]
    assert found.loose == ()


def test_a_natural_right_before_a_sharp_is_half_of_its_sign():
    """It takes back a double sharp; two voices on the line do not share the halves out."""
    heads = [_head(60.0, 45.25), _head(63.0, 45.25)]
    stems = [_stem(62.2, 39.0, 45.0), _stem(63.0, 45.5, 51.5)]
    signs = [
        _sign("accidentals.natural", 56.5, 57.6, 45.25),
        _sign("accidentals.sharp", 57.8, 59.7, 45.25),
    ]
    found = _made([*heads, *signs], stems)
    assert sorted(head.alter for chord in found.chords for head in chord.heads if head.alter)
    assert not any(head.alter == 0 for chord in found.chords for head in chord.heads)


def test_an_accidental_left_of_the_grace_notes_before_a_note_is_not_its_own():
    """The last sharp of a new key, on the line of the first note after the grace notes."""
    graces = [replace(_head(x, 43.5), size=14.0) for x in (57.8, 60.4)]
    sharp = _sign("accidentals.sharp", 54.1, 56.0, 45.25)
    found = _made([*graces, _head(63.0, 45.25), sharp])
    assert found.loose == (sharp,)


def test_an_accidental_far_before_a_note_is_loose():
    found = _made([_head(60.0, 45.25), _sign("accidentals.sharp", 54.1, 56.0, 45.25)])
    assert found.chords[0].heads[0].alter is None
    assert len(found.loose) == 1


def test_the_last_flat_of_a_key_signature_is_not_the_first_notes_when_it_is_on_its_line():
    # A key signature is a row of touching accidentals: the last one stays the key's even
    # when the first note after it stands on the same line.
    flats = [
        _sign("accidentals.flat", 22.0 + 1.9 * n, 23.9 + 1.9 * n, y)
        for n, y in enumerate((45.25, 43.5, 46.0, 43.5))
    ]
    found = _made([*flats, _head(31.5, 43.5)])
    assert found.chords[0].heads[0].alter is None
    assert len(found.loose) == 4


def test_chords_under_one_beam_share_a_group():
    found = _found("piano")
    upper = [chord for chord in found.chords if chord.staff == 0]
    lower = [chord for chord in found.chords if chord.staff == 1]
    eighths = [chord for chord in upper if chord.value == 3 and chord.group >= 0]
    sixteenths = [chord for chord in upper if chord.value == 4]
    assert len(eighths) == 2 and len({chord.group for chord in eighths}) == 1
    assert len(sixteenths) == 4 and len({chord.group for chord in sixteenths}) == 1
    assert eighths[0].group != sixteenths[0].group
    assert all(chord.group == -1 for chord in upper if chord.value == 2)
    beamed = [chord for chord in lower if chord.group >= 0]
    assert len(beamed) == 4 and len({chord.group for chord in beamed}) == 1


def test_a_stroke_through_the_flag_marks_an_acciaccatura():
    small = [chord for chord in _found("joins").chords if chord.small]
    assert len(small) == 3
    assert [chord.slashed for chord in small] == [True, False, False]


def test_a_ratio_shortens_a_chord():
    box = Box(10, 44, 12.3, 46)
    head = Glyph("noteheads.s2", box, 10, 45, 20.0, "Emmentaler-20")
    chord = Chord(10, 0, (Head(head, 0),), None, 3, 0, 1, ratio=(3, 2))
    assert chord.length == Fraction(1, 12)
    assert chord.written == Fraction(1, 8)


def test_a_wide_chord_has_one_dot_per_head_not_two_on_one_head():
    chords = _found("dotted").chords
    assert [(c.value, c.dots) for c in chords[:4]] == [(2, 1), (3, 0), (3, 0), (3, 0)]
    assert [(c.value, c.dots) for c in chords[4:8]] == [(2, 1), (3, 0), (3, 0), (3, 0)]


def test_one_beam_drawn_in_pieces_counts_once_on_a_stem():
    from types import SimpleNamespace

    from euterpes.core.reading import notes as module

    work = SimpleNamespace(space=1.75, least=1.75)
    stem = SimpleNamespace(x=10.0)
    beams = [
        module._Beam(5.0, 10.0, 20.0, 20.1),
        module._Beam(10.0, 15.0, 20.1, 20.2),
        module._Beam(5.0, 10.0, 20.9, 21.0),
    ]
    assert module._levels(work, stem, beams, {0, 1}) == 1
    assert module._levels(work, stem, beams, {0, 1, 2}) == 2


def test_a_beam_drawn_in_pieces_laid_end_to_end_is_one_beam():
    from euterpes.core.reading.notes import _beams

    def piece(left, right):
        corners = ((left, 38.0), (right, 38.0), (right, 38.9), (left, 38.9), (left, 38.0))
        return Stroke("MLLLL", corners, filled=True)

    pieces = (piece(32.2, 37.0), piece(37.0, 42.2), piece(42.2, 52.3))
    apart = (piece(62.2, 72.0), piece(74.0, 82.0))
    found = _beams(Page(0, 210, 297, (), strokes=(*pieces, *apart)), 1.75, 0.5)
    ends = sorted((round(beam.left, 1), round(beam.right, 1)) for beam in found)
    assert ends == [(32.2, 52.3), (62.2, 72.0), (74.0, 82.0)]


def test_a_stroke_set_along_a_slanting_beam_is_found_and_a_steep_one_is_not():
    """The slash of a grace note's stem is steep."""
    from euterpes.core.reading.notes import _beams

    def stroke(x, y, along, down):
        length = (along**2 + down**2) ** 0.5
        square = (-0.7 * down / length, 0.7 * along / length)
        ends = ((x, y), (x + along, y + down))
        far = [(a + square[0], b + square[1]) for a, b in reversed(ends)]
        return Stroke("MLLLL", (*ends, *far, ends[0]), filled=True)

    page = Page(0, 210, 297, (), strokes=(stroke(40, 30, 1.6, 0.2), stroke(60, 30, 1, 1.5)))
    (found,) = _beams(page, 1.75, 0.5)
    assert round(found.right - found.left, 1) == 1.6
    assert round(found.right_y - found.left_y, 1) == 0.2


def test_strokes_across_a_stem_are_a_tremble_not_a_beam():
    chords = _found("dotted").chords
    assert [(c.value, c.dots, c.strokes) for c in chords[8:]] == [
        (1, 1, 1),
        (2, 0, 2),
        (2, 0, 0),
        (2, 0, 0),
    ]


def test_the_strokes_across_a_stem_with_a_flag_are_a_tremble_too():
    flag = Glyph("flags.u3", Box(52.3, 34.0, 54.0, 40.0), 52.3, 34.0, 20.0, "Emmentaler-20")
    strokes = [
        Stroke("MLLLL", tuple((x + 52.25, y) for x, y in corners), filled=True)
        for top in (37.4, 38.7)
        for corners in (
            [(-0.7, top), (0.7, top - 0.3), (0.84, top + 0.3), (-0.56, top + 0.6), (-0.7, top)],
        )
    ]
    found = _made([_head(50.0, 43.5), flag], [_stem(52.21, 34.0, 43.1), *strokes])
    assert [(chord.value, chord.strokes) for chord in found.chords] == [(3, 2)]
    passing = [_beam(44.0, 70.0, y) for y in (36.0, 37.4)]  # of another voice
    heads = [_head(x, 45.25) for x in (41.8, 67.8)]
    stems = [_stem(x + 2.21, 36.0, 44.9) for x in (41.8, 67.8)]
    found = _made([_head(50.0, 43.5), flag, *heads], [_stem(52.21, 34.0, 43.1), *passing, *stems])
    assert [(chord.value, chord.strokes) for chord in found.chords] == [(4, 0), (3, 0), (4, 0)]


def test_a_head_takes_only_one_dot_of_a_column():
    heads = [_head(50.0, 43.5), _head(50.0, 45.25)]
    dots = [_sign("dots.dot", 56.2, 56.8, 43.5), _sign("dots.dot", 56.2, 56.8, 45.25)]
    found = _made([*heads, *dots], [_stem(52.21, 37.0, 45.25)])
    assert [chord.dots for chord in found.chords] == [1]


def _values(found):
    return sorted((chord.value, chord.stem, len(chord.heads)) for chord in found.chords)


def _small(x, y, name="noteheads.s2"):
    return Glyph(name, Box(x, y - 0.7, x + 1.65, y + 0.7), x, y, 14.1, "Emmentaler-20")


def test_the_notes_of_a_chord_may_all_be_shared_with_the_other_voice():
    """Two heads with a stem up at their right and one down at their left: two chords of two."""
    heads = [_head(50.0, 45.25), _head(50.0, 43.5)]
    found = _made(heads, [_stem(50.0, 43.9, 51.0), _stem(52.21, 37.0, 44.9)])
    assert _values(found) == [(2, -1, 2), (2, 1, 2)]


def test_a_beamed_stem_and_a_shorter_one_drawn_on_it_are_two_voices():
    """A quarter and a beamed eighth on one head, both stems up: the quarter's ends sooner."""
    heads = [_head(50.0, 45.25), _head(60.0, 45.25)]
    stems = [_stem(52.2, 34.0, 45.0), _stem(52.2, 38.0, 45.0), _stem(62.2, 34.0, 45.0)]
    found = _made(heads, [*stems, _beam(52.2, 62.2, 34.0)])
    assert _values(found) == [(2, 1, 1), (3, 1, 1), (3, 1, 1)]


def test_a_beamed_chord_shares_the_half_note_of_the_other_voice():
    """The lowest note of the beamed chord has no head of its own on the half note's place."""
    heads = [_head(50.0, 45.25, "noteheads.s1"), _head(50.0, 43.5), _head(60.0, 43.5)]
    stems = [_stem(50.0, 45.6, 52.0), _stem(52.21, 34.0, 44.9), _stem(62.21, 34.0, 43.2)]
    found = _made(heads, [*stems, _beam(52.2, 62.3, 34.0)])
    assert _values(found) == [(1, -1, 1), (3, 1, 1), (3, 1, 2)]


def test_a_half_note_under_a_beam_is_held_while_the_beamed_note_sounds():
    heads = [_head(50.0, 45.25, "noteheads.s1"), _head(60.0, 43.5)]
    stems = [_stem(52.21, 34.0, 44.9), _stem(62.21, 34.0, 43.2)]
    found = _made(heads, [*stems, _beam(52.2, 62.3, 34.0)])
    assert _values(found) == [(1, 0, 1), (3, 1, 1), (3, 1, 1)]


def test_a_half_note_with_its_own_stem_is_not_counted_twice():
    heads = [_head(50.0, 45.25, "noteheads.s1"), _head(60.0, 43.5)]
    stems = [_stem(50.0, 45.6, 52.0), _stem(52.21, 34.0, 44.9), _stem(62.21, 34.0, 43.2)]
    found = _made(heads, [*stems, _beam(52.2, 62.3, 34.0)])
    assert _values(found) == [(1, -1, 1), (3, 1, 1), (3, 1, 1)]


def test_a_head_set_a_little_aside_is_the_stems_it_stands_at():
    """The lowest head is set with the upper voice's: the stem down only passes near it."""
    heads = [_head(50.3, 47.0), _head(50.0, 45.25), _head(50.3, 42.625)]
    found = _made(heads, [_stem(50.0, 45.6, 52.0), _stem(52.51, 35.0, 46.7)])
    assert _values(found) == [(2, -1, 1), (2, 1, 2)]


def test_a_head_at_the_wrong_side_of_a_stem_is_the_other_stems():
    """Two voices back to back: the head right of the stem going up is the other voice's."""
    heads = [_head(50.0, 45.25), _head(52.3, 47.0)]
    found = _made(heads, [_stem(52.21, 38.0, 46.5), _stem(52.4, 47.3, 54.0)])
    assert _values(found) == [(2, -1, 1), (2, 1, 1)]


def test_filled_and_hollow_heads_on_one_line_are_two_voices():
    heads = [_head(50.0, 43.5), _head(50.0, 47.0, "noteheads.s1")]
    found = _made(heads, [_stem(52.21, 37.0, 46.7)])
    assert _values(found) == [(1, -1, 1), (2, 1, 1)]


def test_a_stem_that_touches_a_whole_note_does_not_bear_it():
    heads = [_head(50.0, 47.0, "noteheads.s0"), _head(50.0, 43.5)]
    found = _made(heads, [_stem(52.21, 37.0, 46.8)])
    assert _values(found) == [(0, 0, 1), (2, 1, 1)]


def test_a_stem_cut_short_by_a_steep_beam_is_a_stem():
    heads = [_head(50.0, 45.25), _head(60.0, 38.25)]
    stems = [_stem(52.21, 43.8, 45.0), _stem(62.21, 31.0, 38.0)]
    corners = ((52.2, 43.8), (62.3, 31.0), (62.3, 31.7), (52.2, 44.5))
    beam = Stroke("MLLLL", (*corners, corners[0]), filled=True)
    ledger = _line(59.4, 38.25, 62.9, 38.25)
    assert _values(_made(heads, [*stems, beam, ledger])) == [(3, 1, 1), (3, 1, 1)]


def test_two_heads_on_one_spot_have_an_accidental_each():
    heads = [_head(50.0, 43.5), _head(50.0, 43.5)]
    stems = [_stem(50.0, 43.9, 51.0), _stem(52.21, 36.0, 43.1)]
    sharp = _sign("accidentals.sharp", 47.6, 49.5, 43.5)
    for signs in ([sharp], [sharp, _sign("accidentals.sharp", 47.5, 49.5, 43.5)]):
        found = _made([*heads, *signs], stems)
        assert [head.alter for chord in found.chords for head in chord.heads] == [1, 1]
        assert found.loose == ()


def test_an_accidental_stands_before_both_voices_of_a_column():
    """The upper voice is set aside right of the lower: its sharp is still left of both."""
    heads = [_head(50.0, 44.375), _head(52.4, 43.5)]
    sharp = _sign("accidentals.sharp", 47.6, 49.5, 43.5)
    found = _made([*heads, sharp], [_stem(50.0, 44.7, 51.0), _stem(54.61, 36.0, 43.1)])
    assert [chord.heads[0].alter for chord in found.chords] == [None, 1]


def test_a_page_with_more_small_notes_than_full_ones_keeps_their_sizes_apart():
    small = [_small(x, 43.5) for x in (60.0, 66.0, 72.0)]
    stems = [_stem(x + 1.6, 38.0, 43.3) for x in (60.0, 66.0, 72.0)]
    found = _made([_head(50.0, 43.5), *small], [_stem(52.21, 37.0, 43.1), *stems])
    assert [chord.small for chord in found.chords] == [False, True, True, True]


@pytest.mark.parametrize("after", [80.0, 62.5])
def test_small_notes_in_step_with_a_full_one_are_a_voice(after):
    """A beam of small notes whose first stands in a full note's column: no grace notes.

    Not either where a full note that is not on their beam stands close after one of them.
    """
    small = [_small(50.0, 41.75), _small(60.0, 41.75)]
    stems = [_stem(51.6, 34.0, 41.5), _stem(61.6, 34.0, 41.5), _stem(50.0, 47.3, 54.0)]
    full = [_head(x, 43.5) for x in (50.0, after, 90.0)]
    full[0] = _head(50.0, 47.0)
    found = _made([*full, *small], [*stems, _beam(51.6, 61.7, 34.0)])
    assert [chord.small for chord in found.chords] == [False] * 5


@pytest.mark.parametrize(("place", "small"), [(77.5, True), (72.0, False)])
def test_a_small_note_right_before_a_full_one_on_its_beam_is_its_grace_note(place, small):
    heads = [_head(80.0, 43.5), _small(place, 41.75)]
    stems = [_stem(place + 1.6, 34.0, 41.5), _stem(82.2, 34.0, 43.2)]
    others = [_head(x, 43.5) for x in (30.0, 100.0)]
    found = _made([*others, *heads], [*stems, _beam(place + 1.6, 82.3, 34.0)])
    assert [chord.small for chord in found.chords] == [False, small, False, False]


def test_grace_notes_over_the_head_a_second_sets_aside_are_grace_notes():
    """The chord stands where its other head does: the small notes are not in step with it."""
    small = [_small(41.0, 39.125), _small(47.7, 39.125)]
    stems = [_stem(42.6, 32.0, 38.9), _stem(49.3, 32.0, 38.9), _stem(50.0, 43.8, 51.0)]
    full = [_head(50.0, 43.5), _head(47.7, 44.375), _head(80.0, 43.5)]
    found = _made([*full, *small], [*stems, _beam(42.6, 49.4, 32.0)])
    assert [chord.small for chord in found.chords if len(chord.heads) == 1] == [True, True, False]


def test_a_stem_across_an_octave_goes_to_the_end_where_it_is_the_farther_from_its_heads():
    """An octave, stem down, whose lower note has a second voice's stem up as well."""
    heads = [_head(50.0, 41.75), _head(50.0, 47.875)]
    found = _made(heads, [_stem(50.0, 42.1, 51.0), _stem(52.21, 43.2, 47.5)])
    assert _values(found) == [(2, -1, 2), (2, 1, 1)]


def test_a_hollow_head_that_a_long_stem_passes_by_is_of_its_own_stem_only():
    """A quarter's stem goes down past a half note whose own stem goes up."""
    heads = [_head(50.0, 40.0), _head(50.0, 46.125, "noteheads.s1")]
    found = _made(heads, [_stem(50.0, 40.4, 49.0), _stem(52.21, 41.6, 45.7)])
    assert sorted((chord.value, len(chord.heads)) for chord in found.chords) == [(1, 1), (2, 1)]


def test_a_beamed_stem_that_ends_inside_a_head_shares_it():
    """A small note on a full one's place is not drawn: its stem ends inside the large head."""
    small = _small(60.0, 41.75)
    stems = [_stem(50.0, 45.6, 52.0), _stem(51.55, 34.0, 45.0), _stem(61.6, 34.0, 41.5)]
    found = _made([_head(50.0, 45.25), small], [*stems, _beam(51.5, 61.7, 34.0)])
    assert _values(found) == [(2, -1, 1), (3, 1, 1), (3, 1, 1)]


def test_a_head_between_two_staves_is_on_the_one_its_ledger_lines_lead_from():
    """Nearer to the upper staff, but the ledger lines go down to the lower one."""
    ledgers = [_line(49.4, y, 52.9, y) for y in (58.25, 56.5, 54.75, 53.0)]
    page = Page(
        0,
        210,
        297,
        (_head(50.0, 53.0),),
        strokes=(
            *_staff_lines(40.0),
            *_staff_lines(60.0),
            _line(20.0, 40.0, 20.0, 67.0),
            _line(180.0, 40.0, 180.0, 67.0),
            *ledgers,
            _stem(50.0, 53.3, 60.0),
        ),
    )
    found = read_chords(page, find_systems(page), 0)
    assert [chord.staff for chord in found.chords] == [1]


def test_a_flat_midway_between_two_staves_is_on_the_staff_of_its_note():
    """The stem of a flat rises to the other staff; its body stands where the note does."""
    flat = Glyph("accidentals.flat", Box(47.8, 50.4, 49.4, 54.8), 47.8, 53.6, 20.0, "Emmentaler-20")
    ledgers = [_line(49.4, y, 52.9, y) for y in (58.25, 56.5, 54.75)]
    page = Page(
        0,
        210,
        297,
        (flat, _head(50.0, 53.6)),
        strokes=(
            *_staff_lines(40.0),
            *_staff_lines(60.0),
            _line(20.0, 40.0, 20.0, 67.0),
            _line(180.0, 40.0, 180.0, 67.0),
            *ledgers,
            _stem(50.0, 53.9, 60.0),
        ),
    )
    found = read_chords(page, find_systems(page), 0)
    assert [(chord.staff, chord.heads[0].alter) for chord in found.chords] == [(1, -1)]


def test_both_dots_of_a_note_high_over_a_line_of_music_are_on_that_line():
    """They stand nearer to the line of music over it."""
    ledgers = [_line(49.4, y, 52.9, y) for y in (58.25, 56.5, 54.75, 53.0)]
    dots = [
        Glyph("dots.dot", Box(x, 51.7, x + 0.8, 52.5), x, 52.1, 20.0, "E") for x in (53.7, 55.0)
    ]
    strokes = (*_staff_lines(40.0), *_staff_lines(60.0), *ledgers, _stem(50.0, 53.3, 60.0))
    page = Page(0, 210, 297, (_head(50.0, 53.0), *dots), strokes=strokes)
    (chord,) = read_chords(page, find_systems(page), 1).chords
    assert chord.dots == 2


def test_a_head_far_off_the_staff_needs_a_ledger_line_of_its_own():
    """The line of another note's ledger, next to the staff, does not carry a head far above."""
    near = _line(49.4, 38.25, 52.9, 38.25)
    own = _line(49.4, 34.75, 52.9, 34.75)
    between = _line(49.4, 36.5, 52.9, 36.5)
    high = _head(50.0, 34.75)
    stem = _stem(50.0, 35.1, 42.0)
    assert _made([high], [near, stem]).chords == ()
    assert len(_made([high], [near, between, own, stem]).chords) == 1


def test_a_double_sharp_and_a_double_flat_raise_and_lower_by_two():
    for name, alter in (("accidentals.4", 2), ("accidentals.M4", -2)):
        found = _made([_head(50.0, 43.5), _sign(name, 47.6, 49.5, 43.5)])
        assert found.chords[0].heads[0].alter == alter


def test_a_small_heads_ledger_line_may_be_as_short_as_the_head():
    small = _small(50.0, 49.6)
    stems = [_stem(51.56, 43.0, 49.3), _stem(62.21, 36.0, 43.1), _stem(72.21, 36.0, 43.1)]
    full = [_head(60.0, 43.5), _head(70.0, 43.5)]
    found = _made([small, *full], [*stems, _line(49.9, 48.75, 51.8, 48.75)])
    assert [chord.small for chord in found.chords] == [True, False, False]


def test_a_ledger_line_cut_short_at_the_heads_edge_still_holds_the_note():
    # It is shortened there to leave room for an accidental.
    head = _head(60.0, 48.75)
    assert len(_made([head], [_line(60.1, 48.75, 63.0, 48.75)]).chords) == 1
    assert len(_made([head]).chords) == 0


def test_the_ledger_line_of_a_second_is_as_wide_as_its_two_heads_and_a_little_more():
    heads = [_head(60.0, 48.75), _head(62.2, 47.875)]
    found = _made(heads, [_stem(62.2, 48.0, 54.5), _line(59.4, 48.75, 65.0, 48.75)])
    assert [len(chord.heads) for chord in found.chords] == [2]


def test_a_head_knows_whether_its_dot_stands_over_it():
    """On a line the dot goes to the space over it, or to the one under it for a second voice."""
    dot = Glyph("dots.dot", Box(63.0, 42.4, 63.8, 43.0), 63.0, 42.7, 20.0, "Emmentaler-20")
    found = _made([_head(60.0, 43.5), dot], [_stem(62.3, 37.5, 43.4)])
    assert found.chords[0].dots == 1 and found.chords[0].heads[0].dot == 1


def test_a_large_accidental_before_a_grace_note_is_of_the_key_signature():
    small = Glyph("noteheads.s2", Box(60.0, 44.6, 61.6, 45.9), 60.0, 45.25, 14.0, "Emmentaler-14")
    little = Glyph(
        "accidentals.sharp", Box(58.0, 44.6, 59.3, 45.9), 58.0, 45.25, 14.0, "Emmentaler-14"
    )
    others = [_head(70.0 + 10 * n, 45.25) for n in range(3)]
    found = _made([small, _sign("accidentals.sharp", 57.4, 59.3, 45.25), *others])
    assert [glyph.name for glyph in found.loose] == ["accidentals.sharp"]
    found = _made([small, little, *others])
    assert not found.loose and found.chords[0].heads[0].alter == 1


def _signs_of(found):
    """The alteration of each head, from the left and then from the lowest."""
    return [
        head.alter
        for chord in sorted(found.chords, key=lambda chord: chord.heads[0].glyph.box.left)
        for head in chord.heads
    ]


def test_an_accidental_stands_before_both_voices_heads_side_by_side():
    # The other voice's head stands between the sharp and its note.
    heads = [_head(64.6, 44.375), _head(67.3, 42.625)]
    stems = [_stem(64.6, 44.375, 51.0), _stem(69.5, 36.0, 42.625)]
    signs = [_sign("accidentals.sharp", 62.2, 64.1, 42.625)]
    assert _signs_of(_made([*heads, *signs], stems)) == [None, 1]


def test_the_parentheses_of_a_reminder_do_not_part_an_accidental_from_its_note():
    heads = [_head(66.5, 44.375), _head(66.5, 42.625)]
    near = [
        _sign("accidentals.leftparen", 62.6, 63.4, 44.375),
        _sign("accidentals.natural", 63.6, 64.9, 44.375),
        _sign("accidentals.rightparen", 65.1, 65.9, 44.375),
    ]
    far = [
        _sign("accidentals.leftparen", 59.2, 60.0, 42.625),
        _sign("accidentals.natural", 60.2, 61.5, 42.625),
        _sign("accidentals.rightparen", 61.7, 62.5, 42.625),
    ]
    assert _signs_of(_made([*heads, *near, *far], [_stem(68.7, 36.0, 44.375)])) == [0, 0]


def test_two_accidentals_before_two_heads_on_one_line_go_one_to_each():
    # Voices a half step apart: the outer sign is that of the head set aside.
    heads = [_head(64.6, 44.375), _head(67.0, 44.375)]
    stems = [_stem(64.6, 44.375, 51.0), _stem(69.2, 37.0, 44.375)]
    signs = [
        _sign("accidentals.sharp", 60.6, 62.5, 44.375),
        _sign("accidentals.natural", 62.7, 64.0, 44.375),
    ]
    assert _signs_of(_made([*heads, *signs], stems)) == [0, 1]


def test_a_beam_between_two_heads_of_a_chord_is_the_other_voices():
    """A wide chord's stem crosses the beams of the notes that stand among its heads."""
    heads = [_head(50.0, 47.0), _head(50.0, 41.75), _head(70.0, 47.0)]
    lower = [_head(47.6, 40.875), _head(56.0, 40.875)]
    extra = [
        _stem(52.2, 34.0, 47.0),
        _stem(72.2, 34.0, 47.0),
        _beam(52.2, 72.3, 33.6),
        _stem(47.6, 40.875, 46.0),
        _stem(56.0, 40.875, 46.0),
        _beam(47.6, 56.1, 45.3),
        _beam(47.6, 56.1, 43.9),
    ]
    found = _made([*heads, *lower], extra)
    assert [c.value for c in found.chords if len(c.heads) == 2] == [3]
    assert [c.value for c in found.chords if c.stem == -1] == [4, 4]


def test_small_notes_alone_in_a_bar_are_played_in_time_when_they_last_a_beat():
    """A shorter one, or one with a stroke across its flag, is the grace note of a later bar."""

    def of(*values, slashed=False):
        head = Head(_small(50.0, 43.5), 0)
        return [Chord(50, 0, (head,), None, v, 0, 1, small=True, slashed=slashed) for v in values]

    assert _is_cue(of(2)) and _is_cue(of(3, 3))
    assert not _is_cue(of(3)) and not _is_cue(of(3, 3, slashed=True))
    full = Chord(60, 0, (Head(_head(60.0, 43.5), 0),), None, 2, 0, 1)
    assert not _is_cue([*of(2), full]) and _is_cue([*of(2), replace(full, heads=())])
