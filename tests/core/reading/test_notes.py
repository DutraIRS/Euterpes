"""Chords read from a system's signs."""

from fractions import Fraction
from pathlib import Path

from euterpes.core.reading.notes import Chord, Head, read_chords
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

    work = SimpleNamespace(space=1.75)
    stem = SimpleNamespace(x=10.0)
    beams = [
        module._Beam(5.0, 10.0, 20.0, 20.1),
        module._Beam(10.0, 15.0, 20.1, 20.2),
        module._Beam(5.0, 10.0, 20.9, 21.0),
    ]
    assert module._levels(work, stem, beams, {0, 1}) == 1
    assert module._levels(work, stem, beams, {0, 1, 2}) == 2


def test_strokes_across_a_stem_are_a_tremble_not_a_beam():
    chords = _found("dotted").chords
    assert [(c.value, c.dots, c.strokes) for c in chords[8:]] == [
        (1, 1, 1),
        (2, 0, 2),
        (2, 0, 0),
        (2, 0, 0),
    ]


def test_a_head_takes_only_one_dot_of_a_column():
    heads = [_head(50.0, 43.5), _head(50.0, 45.25)]
    dots = [_sign("dots.dot", 56.2, 56.8, 43.5), _sign("dots.dot", 56.2, 56.8, 45.25)]
    found = _made([*heads, *dots], [_stem(52.21, 37.0, 45.25)])
    assert [chord.dots for chord in found.chords] == [1]


def test_a_ledger_line_cut_short_at_the_heads_edge_still_holds_the_note():
    # It is shortened there to leave room for an accidental.
    head = _head(60.0, 48.75)
    assert len(_made([head], [_line(60.1, 48.75, 63.0, 48.75)]).chords) == 1
    assert len(_made([head]).chords) == 0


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
