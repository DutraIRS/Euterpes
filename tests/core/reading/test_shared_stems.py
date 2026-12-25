"""Heads and stems where two voices share a place, and small notes that are no grace notes."""

import pytest

from euterpes.core.reading.notes import read_chords
from euterpes.core.reading.page import Box, Glyph, Page, Stroke
from euterpes.core.reading.staves import find_systems


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _staff_lines(top, left=20.0, right=180.0, gap=1.75):
    return [_line(left, top + n * gap, right, top + n * gap) for n in range(5)]


def _head(x, y, value=2, size=20.0):
    wide = 2.3 * size / 20.0
    box = Box(x, y - 0.95 * size / 20.0, x + wide, y + 0.95 * size / 20.0)
    return Glyph(f"noteheads.s{value}", box, x, y, size, "Emmentaler-20")


def _sign(name, left, right, y):
    return Glyph(name, Box(left, y - 0.95, right, y + 0.95), left, y, 20.0, "Emmentaler-20")


def _stem(x, top, bottom):
    return _line(x, top, x, bottom, 0.2)


def _beam(left, right, y, right_y=None):
    end = y if right_y is None else right_y
    corners = ((left, y), (right, end), (right, end + 0.7), (left, y + 0.7))
    return Stroke("MLLLL", (*corners, corners[0]), filled=True)


def _read(glyphs, strokes=(), staves=(40.0,), systems=1):
    lines = [line for top in staves for line in _staff_lines(top)]
    if systems == 1 and len(staves) > 1:
        lines.append(_line(100.0, staves[0], 100.0, staves[-1] + 7.0, 0.3))
    page = Page(0, 210, 297, tuple(glyphs), strokes=(*lines, *strokes))
    found = find_systems(page)
    assert len(found) == systems
    return [read_chords(page, found, index) for index in range(systems)]


def _values(chords, x=None):
    return sorted(c.value for c in chords if x is None or abs(c.x - x) < 0.5)


def test_a_head_goes_to_the_stem_on_its_edge_not_to_one_beside_it():
    heads = [_head(50.0, 44.375), _head(52.7, 45.25)]
    stems = [_stem(52.3, 37.0, 44.2), _stem(52.7, 45.4, 52.0)]
    chords = _read(heads, stems)[0].chords
    assert [(len(chord.heads), chord.stem) for chord in chords] == [(1, 1), (1, -1)]


def test_a_half_and_a_quarter_side_by_side_take_the_stem_on_their_own_side():
    heads = [_head(50.0, 43.5, value=1), _head(52.31, 43.5)]
    stems = [_stem(52.2, 37.0, 43.3), _stem(52.4, 43.7, 50.0)]
    chords = _read(heads, stems)[0].chords
    assert [(chord.value, chord.stem) for chord in chords] == [(1, 1), (2, -1)]


@pytest.mark.parametrize("own_stem", [False, True])
def test_a_half_note_on_a_beamed_stem_is_held_beside_the_first_beamed_note(own_stem):
    heads = [_head(50.0, 45.25, value=1), _head(60.0, 43.5)]
    strokes = [_stem(52.2, 37.0, 45.0), _stem(62.2, 37.0, 43.3), _beam(52.1, 62.3, 37.0)]
    if own_stem:  # the held note is drawn as well, and is not made twice
        heads.append(_head(50.0, 45.25, value=1))
        strokes.append(_stem(50.1, 45.5, 52.0))
    chords = _read(heads, strokes)[0].chords
    assert _values(chords, 50.0) == [1, 3]
    assert _values(chords, 60.0) == [3]


def test_a_chord_keeps_the_note_it_shares_with_the_other_voice():
    heads = [_head(50.0, 41.75), _head(50.0, 43.5)]
    stems = [_stem(50.1, 43.7, 50.0), _stem(52.2, 35.0, 43.3)]
    chords = _read(heads, stems)[0].chords
    assert sorted((chord.stem, len(chord.heads)) for chord in chords) == [(-1, 1), (1, 2)]


def test_a_stem_cut_short_by_a_steep_beam_is_a_stem():
    heads = [_head(50.0, 47.0), _head(56.0, 41.75), _head(62.0, 47.0)]
    stems = [_stem(52.2, 38.0, 46.8), _stem(58.2, 40.4, 41.6), _stem(64.2, 40.0, 46.8)]
    chords = _read(heads, [*stems, _beam(52.1, 64.3, 39.0, 41.0)])[0].chords
    assert [chord.value for chord in chords] == [3, 3, 3]
    assert len({chord.group for chord in chords}) == 1


def test_ledger_lines_lead_a_head_to_the_staff_they_grow_from():
    ledgers = [_line(49.5, 60.0 - 1.75 * n, 52.8, 60.0 - 1.75 * n) for n in (1, 2, 3, 4)]
    head = _head(50.0, 53.0)  # six spaces from the staff above, four ledger lines from below
    chords = _read([head], ledgers, staves=(40.0, 60.0))[0].chords
    assert [chord.staff for chord in chords] == [1]


def test_ledger_lines_lead_a_head_to_the_next_line_of_music():
    ledgers = [_line(49.5, 60.0 - 1.75 * n, 52.8, 60.0 - 1.75 * n) for n in (1, 2, 3, 4)]
    signs = [_head(50.0, 53.0), _sign("accidentals.sharp", 47.4, 49.3, 53.0)]
    above, below = _read(signs, ledgers, staves=(40.0, 60.0), systems=2)
    assert above.chords == ()
    assert [chord.heads[0].alter for chord in below.chords] == [1]


def _small_voice(first):
    """A voice in small print beamed over a half note of full size it begins with."""
    heads = [_head(50.0, 45.25), *first, _head(56.0, 43.5, size=14.0)]
    strokes = [
        _stem(50.1, 45.5, 52.0),
        _stem(51.55, 37.0, 45.0),
        _stem(57.55, 37.0, 43.3),
        _beam(51.45, 57.65, 37.0),
    ]
    others = [_head(100.0 + 10 * n, 43.5) for n in range(4)]  # most heads are of full size
    return _read([*heads, *others], strokes)[0].chords


@pytest.mark.parametrize("drawn", [False, True])
def test_small_notes_beamed_from_a_full_sized_note_are_played_in_time(drawn):
    chords = _small_voice([_head(50.0, 45.25, size=14.0)] if drawn else [])
    assert _values(chords, 50.0) == [2, 3]
    assert not any(chord.small for chord in chords)


def test_small_notes_in_a_place_of_their_own_are_grace_notes():
    heads = [_head(50.0, 45.25, size=14.0), _head(56.0, 43.5, size=14.0), _head(60.0, 43.5)]
    strokes = [_stem(51.55, 37.0, 45.0), _stem(57.55, 37.0, 43.3), _beam(51.45, 57.65, 37.0)]
    others = [_head(100.0 + 10 * n, 43.5) for n in range(4)]
    chords = _read([*heads, *others], strokes)[0].chords
    assert [chord.small for chord in chords[:3]] == [True, True, False]


def test_the_accidental_of_a_unison_is_both_notes():
    heads = [_head(50.0, 43.5), _head(50.0, 43.5)]
    stems = [_stem(50.1, 43.7, 50.0), _stem(52.2, 37.0, 43.3)]
    sharp = _sign("accidentals.sharp", 47.4, 49.3, 43.5)
    chords = _read([*heads, sharp], stems)[0].chords
    assert [chord.heads[0].alter for chord in chords] == [1, 1]


def test_a_beam_that_runs_past_its_last_stem_goes_on_on_the_next_line():
    heads = [_head(150.0, 43.5), _head(160.0, 43.5)]
    stems = [_stem(152.2, 37.0, 43.3), _stem(162.2, 37.0, 43.3)]
    cut = _read(heads, [*stems, _beam(152.1, 179.0, 37.0)])[0]
    assert (cut.from_before, cut.to_next) == (frozenset(), {0})
    ended = _read(heads, [*stems, _beam(152.1, 162.3, 37.0)])[0]
    assert (ended.from_before, ended.to_next) == (frozenset(), frozenset())
    begun = _read(heads, [*stems, _beam(140.0, 162.3, 37.0)])[0]
    assert (begun.from_before, begun.to_next) == ({0}, frozenset())


def test_the_dot_of_a_unison_is_the_longer_notes_when_the_beam_has_no_shorter_one():
    """Plain eighths over a dotted quarter that shares the first one's place."""
    heads = [_head(50.0, 43.5), _head(50.0, 43.5), _head(60.0, 43.5), _head(70.0, 43.5)]
    dot = Glyph("dots.dot", Box(53.3, 42.3, 53.9, 42.9), 53.3, 42.6, 20.0, "Emmentaler-20")
    downs = [_stem(x + 0.1, 43.7, 50.5) for x in (50.0, 60.0, 70.0)]
    strokes = [*downs, _stem(52.2, 36.0, 43.3), _beam(50.0, 70.2, 50.0)]
    chords = _read([*heads, dot], strokes)[0].chords
    assert sorted((chord.value, chord.dots) for chord in chords) == [(2, 1), (3, 0), (3, 0), (3, 0)]


def test_a_half_note_past_the_beam_of_another_voice_is_not_on_its_stem():
    """The held note under a beam of short ones: a stem's own heads are clear of its beam."""
    heads = [_head(50.0, 41.75), _head(52.3, 43.5), _head(50.0, 51.4, value=1)]
    ledgers = [_line(49.4, y, 52.9, y) for y in (48.75, 50.5)]
    stems = [_stem(50.1, 41.9, 50.5), _stem(52.4, 43.7, 50.5), _stem(50.1, 51.6, 57.0)]
    chords = _read(heads, [*ledgers, *stems, _beam(50.0, 52.5, 49.8)])[0].chords
    assert sorted((len(chord.heads), chord.value) for chord in chords) == [(1, 1), (1, 3), (1, 3)]


def test_a_flagged_grace_note_that_crosses_a_beam_is_not_under_it():
    heads = [_head(50.0, 45.25), _head(60.0, 45.25), _head(55.0, 42.0, size=14.0)]
    flag = Glyph("flags.u3", Box(56.6, 34.0, 57.6, 38.0), 56.6, 34.0, 14.0, "Emmentaler-14")
    stems = [_stem(52.2, 37.0, 45.0), _stem(62.2, 37.0, 45.0), _stem(56.6, 34.0, 41.8)]
    chords = _read([*heads, flag], [*stems, _beam(52.1, 62.3, 37.0)])[0].chords
    assert [(chord.small, chord.group >= 0) for chord in sorted(chords, key=lambda c: c.x)] == [
        (False, True),
        (True, False),
        (False, True),
    ]


def test_the_long_stem_of_two_voices_does_not_count_the_short_ones_beams():
    heads = [_head(50.0, 41.75), _head(50.0, 46.1), _head(60.0, 41.75), _head(56.0, 46.1)]
    stems = [
        _stem(52.2, 33.0, 41.6),
        _stem(52.2, 38.0, 46.0),
        _stem(62.2, 33.0, 41.6),
        _stem(58.2, 38.0, 46.0),
    ]
    beams = [_beam(52.1, 62.3, 33.0), _beam(52.1, 58.3, 38.0), _beam(52.1, 58.3, 39.4)]
    chords = _read(heads, [*stems, *beams])[0].chords
    assert {(round(chord.x), chord.heads[0].position): chord.value for chord in chords} == {
        (50, 2): 3,
        (60, 2): 3,
        (50, -3): 4,
        (56, -3): 4,
    }


def test_a_rest_midway_between_two_lines_of_music_is_on_the_one_it_is_set_by():
    """Rests are set by half spaces from their own staff."""
    for y, line in ((58.375, 0), (58.0, 1)):
        rest = Glyph("rests.3", Box(50, y - 1.0, 52, y + 1.0), 50, y, 20.0, "Emmentaler-20")
        heads = [_head(50.0, 45.25), _head(50.0, 74.75)]
        found = _read([*heads, rest], staves=(40.0, 69.375), systems=2)
        has_it = [any(chord.rest is not None for chord in lines.chords) for lines in found]
        assert has_it == [line == 0, line == 1]


def test_a_stem_across_the_staves_is_a_chord_on_each_of_them():
    """One stem from the head in the lower staff to the beam over the upper: the beam is of both."""
    heads = [_head(x, y) for x in (50, 60) for y in (43.5, 73.5)]
    stems = [_stem(x + 2.2, 32, 73.4) for x in (50, 60)]
    (found,) = _read(heads, [*stems, _beam(52.1, 62.3, 32)], staves=(40.0, 70.0))
    assert sorted((chord.staff, chord.value, len(chord.heads)) for chord in found.chords) == [
        (0, 3, 1),
        (0, 3, 1),
        (1, 3, 1),
        (1, 3, 1),
    ]


def test_of_a_half_note_and_a_beams_first_on_one_spot_each_has_its_own_head():
    """The filled head is drawn on the hollow one; the stem down has no beam."""
    heads = [_head(50, 45.25), _head(50, 45.25, 1), _head(60, 43.5)]
    stems = [_stem(52.2, 36, 45.1), _stem(62.2, 36, 43.3), _stem(50.1, 45.4, 52)]
    (found,) = _read(heads, [*stems, _beam(52.1, 62.3, 36)])
    assert sorted((chord.value, chord.stem) for chord in found.chords) == [(1, -1), (3, 1), (3, 1)]


def test_a_thick_bar_line_drawn_as_a_box_is_no_beam():
    """The last note before the end of the music is a quarter note."""
    box = ((52.2, 40.0), (53.0, 40.0), (53.0, 47.0), (52.2, 47.0))
    thick = Stroke("MLLLL", (*box, box[0]), filled=True)
    strokes = [_stem(52.2, 40.0, 46.0), thick]
    assert _values(_read([_head(50.0, 46.1)], strokes)[0].chords) == [2]


def test_a_bar_line_close_after_a_head_is_not_its_stem():
    """The upper head of a second stands past its stem, and the bar line right after it."""
    heads = [_head(50.0, 46.1), _head(52.2, 45.25)]
    strokes = [_stem(52.2, 40.0, 46.0), _line(54.6, 40.0, 54.6, 47.0, 0.3)]
    assert [len(chord.heads) for chord in _read(heads, strokes)[0].chords] == [2]
