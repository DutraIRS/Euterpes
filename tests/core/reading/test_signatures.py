"""Clefs, signatures and pitches read from a system."""

from dataclasses import replace
from pathlib import Path

from euterpes.core.model import Clef
from euterpes.core.reading.notes import Found, Head, read_chords
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word, from_json
from euterpes.core.reading.signatures import (
    KeySign,
    TimeSign,
    pitch_of,
    read_signs,
    regions,
)
from euterpes.core.reading.staves import find_systems

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _page(name: str) -> Page:
    return from_json((FIXTURES / f"{name}.page.json").read_text(encoding="utf-8"))


def _all(name: str):
    page = _page(name)
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    return page, systems, found, read_signs(page, systems, 0, found)


def _walk(page, systems, found, signs):
    """The MIDI pitch of every head, staff by staff, bar by bar (middle and key from signs)."""
    system = systems[0]
    fifths = signs.keys[0].fifths
    out: dict[int, list[int]] = {}
    for left, right in regions(system, found):
        memories: dict[int, dict[int, int]] = {}
        for chord in found.chords:
            if not left <= chord.x < right or chord.rest is not None:
                continue
            clef = [c for c in signs.clefs if c.staff == chord.staff and c.x < chord.x][-1]
            memory = memories.setdefault(chord.staff, {})
            for head in chord.heads:
                pitch = pitch_of(head, system.staves[chord.staff], clef.middle, fifths, memory)
                out.setdefault(chord.staff, []).append(pitch.midi)
    return out


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _staff_lines(top, left=20.0, right=180.0, gap=1.75):
    return [_line(left, top + n * gap, right, top + n * gap) for n in range(5)]


def _glyph(name, x, y, size=20.0, width=2.0):
    return Glyph(name, Box(x, y - 1.0, x + width, y + 1.0), x, y, size, "Emmentaler-20")


def _signs_of(glyphs, extra=(), loose=(), chords=(), staff_top=40.0):
    strokes = (*_staff_lines(staff_top), *extra)
    page = Page(0, 210, 297, tuple(glyphs), strokes=tuple(strokes))
    systems = find_systems(page)
    found = Found(tuple(chords), tuple(loose), ())
    return page, systems, found, read_signs(page, systems, 0, found)


def _note(x, y=45.25):
    from euterpes.core.reading.notes import Chord

    head = Head(_glyph("noteheads.s2", x, y), -2)
    return Chord(x, 0, (head,), None, 2, 0, 1)


def test_the_fixture_opens_with_a_treble_clef_one_sharp_and_two_four():
    _p, _s, _f, signs = _all("glyphs")
    assert len(signs.clefs) == 1
    assert (signs.clefs[0].clef, signs.clefs[0].middle, signs.clefs[0].staff) == (
        Clef.TREBLE,
        34,
        0,
    )
    assert len(signs.keys) == 1 and signs.keys[0].fifths == 1
    assert len(signs.times) == 1
    assert (signs.times[0].numerator, signs.times[0].denominator, signs.times[0].symbol) == (
        2,
        4,
        "",
    )


def test_the_fixture_has_four_regions():
    _p, systems, found, _signs = _all("glyphs")
    assert len(regions(systems[0], found)) == 4


def test_the_fixtures_pitches_are_those_of_its_source():
    assert _walk(*_all("glyphs")) == {0: [67, 69, 71, 73, 74, 76, 67]}


def test_the_piano_fixture_has_a_clef_on_each_staff():
    _p, _s, _f, signs = _all("piano")
    assert [(c.clef, c.staff, c.middle) for c in signs.clefs] == [
        (Clef.TREBLE, 0, 34),
        (Clef.BASS, 1, 22),
    ]


def test_one_flat_and_three_four():
    _p, _s, _f, signs = _all("piano")
    assert [k.fifths for k in signs.keys] == [-1]
    assert [(t.numerator, t.denominator) for t in signs.times] == [(3, 4)]


def test_the_piano_fixtures_first_chord_is_f_a_c():
    pitches = _walk(*_all("piano"))
    assert pitches[0][:3] == [65, 69, 72]
    assert pitches[0][3] == 70
    assert 66 in pitches[0]


def test_the_bass_staff_reads_in_the_bass_clef():
    pitches = _walk(*_all("piano"))
    assert pitches[1][0] == 53
    assert min(min(v) for v in pitches.values()) == 41
    assert max(pitches[1]) == 60


def test_an_eight_under_a_treble_clef_lowers_it_an_octave():
    clef = _glyph("clefs.G", 22.0, 45.25, width=4.0)
    eight = Glyph("eight", Box(23.0, 49.0, 24.0, 50.0), 23.0, 50.0, 14.0, "Emmentaler-14")
    _p, _s, _f, signs = _signs_of([clef, eight], chords=[_note(60.0)])
    assert (signs.clefs[0].clef, signs.clefs[0].middle) == (Clef.TREBLE_8VB, 27)


def test_an_eight_over_a_clef_raises_it_an_octave_but_the_number_of_a_bar_does_not():
    clef = Glyph("clefs.G", Box(22.0, 37.5, 26.0, 49.8), 22.0, 45.25, 20.0, "Bravura")
    for left, middle in ((23.5, 41), (20.5, 34)):  # over the clef; where the staff begins
        over = Word("8", Box(left, 35.5, left + 1.0, 37.2), 7.0, "Georgia-Italic", False, True)
        page = Page(0, 210, 297, (clef,), (over,), tuple(_staff_lines(40.0)))
        signs = read_signs(page, find_systems(page), 0, Found((_note(60.0),), (), ()))
        assert signs.clefs[0].middle == middle


def test_a_c_clef_is_alto_on_the_middle_line_and_tenor_a_line_up():
    middle = _glyph("clefs.C", 22.0, 43.5, width=4.0)
    tenor = _glyph("clefs.C", 22.0, 41.75, width=4.0)
    _p, _s, _f, alto = _signs_of([middle], chords=[_note(60.0)])
    _p, _s, _f, high = _signs_of([tenor], chords=[_note(60.0)])
    assert (alto.clefs[0].clef, alto.clefs[0].middle) == (Clef.ALTO, 28)
    assert (high.clefs[0].clef, high.clefs[0].middle) == (Clef.TENOR, 26)


def test_a_small_clef_inside_a_line_is_a_clef_too():
    glyphs = [_glyph("clefs.G", 22.0, 45.25, width=4.0), _glyph("clefs.F_change", 120.0, 41.75)]
    _p, _s, _f, signs = _signs_of(glyphs, chords=[_note(60.0), _note(130.0)])
    assert [c.clef for c in signs.clefs] == [Clef.TREBLE, Clef.BASS]


def test_naturals_cancel_and_count_for_nothing():
    loose = [
        _glyph("accidentals.natural", 104.0, 41.75),
        _glyph("accidentals.natural", 106.0, 43.5),
        _glyph("accidentals.flat", 108.0, 45.25),
        _glyph("accidentals.flat", 110.0, 43.5),
        _glyph("accidentals.flat", 112.0, 47.0),
    ]
    bar = _line(100.0, 40.0, 100.0, 47.0, 0.33)
    _p, _s, _f, signs = _signs_of(loose, [bar], loose, [_note(60.0), _note(130.0)])
    assert [k.fifths for k in signs.keys] == [0, -3]


def test_a_small_flat_after_a_bar_line_is_a_grace_notes_and_no_key():
    """A key signature is as large as the notes; a small accidental is a grace note's."""
    loose = [_glyph("accidentals.flat", 104.0, 45.25, size=14.0)]
    bar = _line(100.0, 40.0, 100.0, 47.0, 0.33)
    _p, _s, _f, signs = _signs_of(loose, [bar], loose, [_note(60.0), _note(130.0)])
    assert [k.fifths for k in signs.keys] == [0]


def test_signatures_after_another_staffs_grace_notes_are_as_if_before_them():
    """LilyPond sets them there where only one staff of the line has the grace notes."""
    sharps = ((104.0, 40.0), (106.0, 42.625))
    loose = [_glyph("accidentals.sharp", x, y, width=1.8) for x, y in sharps]
    metre = [_glyph("two", 110.0, 43.5), _glyph("four", 110.0, 47.0)]
    glyphs = [_glyph("clefs.G", 22.0, 45.25), *loose, *metre]
    lines = [*_staff_lines(40.0), *_staff_lines(60.0)]
    bars = [_line(x, 40.0, x, 67.0, 0.33) for x in (20.0, 95.0)]
    page = Page(0, 210, 297, tuple(glyphs), strokes=(*lines, *bars))
    systems = find_systems(page)
    under = replace(_note(100.0, 65.25), staff=1, small=True)
    for grace in (under, replace(under, staff=0)):
        found = Found((_note(60.0), grace, _note(120.0)), tuple(loose), ())
        signs = read_signs(page, systems, 0, found)
        late = [(99.9, 2)] if grace.staff == 1 else []
        assert [(key.x, key.fifths) for key in signs.keys] == [(20.0, 0), *late]
        assert [(time.x, time.numerator) for time in signs.times] == late


def test_a_flat_over_the_staff_is_an_editors_and_no_key():
    """A signature has no ledger lines: over a note, or over a turn, a flat is a remark."""
    loose = [_glyph("accidentals.flat", 104.0, 36.0)]
    bar = _line(100.0, 40.0, 100.0, 47.0, 0.33)
    _p, _s, _f, signs = _signs_of(loose, [bar], loose, [_note(60.0), _note(130.0)])
    assert [k.fifths for k in signs.keys] == [0]


def test_a_line_without_accidentals_says_no_sharps_or_flats():
    _p, systems, _f, signs = _signs_of([], chords=[_note(60.0)])
    assert signs.keys == (KeySign(systems[0].left, 0),)


def test_a_twelve_eight_signature_reads_both_digits():
    glyphs = [
        _glyph("one", 30.0, 43.5, width=1.0),
        _glyph("two", 31.2, 43.5, width=1.0),
        _glyph("eight", 30.0, 47.0, width=1.0),
    ]
    _p, _s, _f, signs = _signs_of(glyphs, chords=[_note(60.0)])
    assert signs.times == (TimeSign(30.0, 12, 8, ""),)


def test_one_number_in_the_middle_of_the_staff_is_the_time_signature_of_older_music():
    r"""Bach's bourrées print a lone 2 for 2/2 (LilyPond's ``single-digit`` style)."""
    for name, time in (("two", (2, 2)), ("three", (3, 4))):
        _p, _s, _f, signs = _signs_of([_glyph(name, 30.0, 45.25)], chords=[_note(60.0)])
        assert signs.times == (TimeSign(30.0, *time, ""),)
    _p, _s, _f, signs = _signs_of([_glyph("two", 30.0, 43.5)], chords=[_note(60.0)])
    assert signs.times == ()  # the upper number alone, its lower one missing


def test_a_c_clef_stands_on_any_of_the_five_lines():
    lines = {
        47.0: (Clef.SOPRANO, 32),
        45.25: (Clef.MEZZOSOPRANO, 30),
        40.0: (Clef.BARITONE, 24),
    }
    for y, expected in lines.items():
        _p, _s, _f, signs = _signs_of([_glyph("clefs.C", 22.0, y, width=4.0)], chords=[_note(60.0)])
        assert (signs.clefs[0].clef, signs.clefs[0].middle) == expected


def test_the_numbers_of_a_time_signature_set_smaller_than_the_staff_meet_at_its_middle():
    six = Glyph("six", Box(30.0, 40.7, 32.0, 43.5), 30.0, 43.5, 20.0, "Emmentaler-16")
    eight = Glyph("eight", Box(30.0, 43.5, 32.0, 46.3), 30.0, 46.3, 20.0, "Emmentaler-16")
    _p, _s, _f, signs = _signs_of([six, eight], chords=[_note(60.0)])
    assert signs.times == (TimeSign(30.0, 6, 8, ""),)


def test_a_small_digit_is_no_time_signature():
    glyphs = [_glyph("four", 30.0, 43.5, size=11.0), _glyph("four", 30.0, 47.0, size=11.0)]
    _p, _s, _f, signs = _signs_of(glyphs, chords=[_note(60.0)])
    assert signs.times == ()


def test_the_signs_of_a_small_staff_with_nothing_but_rests_are_as_large_as_it():
    fours = tuple(_glyph("four", 30.0, y, size=11.3) for y in (42.0, 44.0))
    strokes = (*_staff_lines(40.0, gap=1.0), _line(100.0, 40.0, 100.0, 44.0))
    page = Page(0, 210, 297, fours, strokes=strokes)
    signs = read_signs(page, find_systems(page), 0, Found((), (), ()))
    assert signs.times == (TimeSign(30.0, 4, 4, ""),)


def test_the_metre_of_a_small_staff_over_the_others_is_as_small_as_it():
    """A singer's staff over a piano's."""
    metre = (_glyph("three", 30.0, 42.5, size=14.2), _glyph("four", 30.0, 45.0, size=14.2))
    strokes = (*_staff_lines(40.0, gap=1.25), *_staff_lines(60.0), _line(20.0, 40.0, 20.0, 67.0))
    page = Page(0, 210, 297, metre, strokes=(*strokes, _line(100.0, 40.0, 100.0, 67.0)))
    signs = read_signs(page, find_systems(page), 0, Found((), (), ()))
    assert signs.times == (TimeSign(30.0, 3, 4, ""),)


def test_a_common_time_sign_is_four_four():
    _p, _s, _f, signs = _signs_of([_glyph("timesig.C44", 30.0, 43.5)], chords=[_note(60.0)])
    assert signs.times == (TimeSign(30.0, 4, 4, "common"),)


def test_an_accidental_holds_for_its_height_until_the_bar_ends():
    staff = _signs_of([], chords=[_note(60.0)])[1][0].staves[0]
    memory: dict[int, int] = {}
    sharp = Head(_glyph("noteheads.s2", 0, 0), 1, 1)
    plain = Head(_glyph("noteheads.s2", 0, 0), 1, None)
    assert pitch_of(sharp, staff, 34, 0, memory).midi == 73
    assert pitch_of(plain, staff, 34, 0, memory).midi == 73
    assert pitch_of(plain, staff, 34, 0, {}).midi == 72


def test_a_natural_overrules_the_key():
    staff = _signs_of([], chords=[_note(60.0)])[1][0].staves[0]
    natural = Head(_glyph("noteheads.s2", 0, 0), -3, 0)
    plain = Head(_glyph("noteheads.s2", 0, 0), -3, None)
    assert pitch_of(natural, staff, 34, 1, {}).midi == 65
    assert pitch_of(plain, staff, 34, 1, {}).midi == 66


def test_a_stretch_without_notes_is_no_region():
    bars = [_line(40.0, 40.0, 40.0, 47.0, 0.33), _line(100.0, 40.0, 100.0, 47.0, 0.33)]
    _p, systems, found, _signs = _signs_of([], bars, chords=[_note(60.0)])
    assert regions(systems[0], found) == [(40.0, 100.0)]


def test_each_staff_prints_its_own_key_signature():
    """A key belongs to its staff: a part in F over a piano part in E flat."""
    _page, _systems, _found, signs = _all("staffkeys")
    assert [k.fifths for k in signs.keys] == [-1]
    assert [(k.staff, k.fifths) for k in signs.staff_keys] == [(1, -3), (2, -3)]


def test_staves_that_print_the_same_key_say_nothing_more_than_the_top_staff():
    _page, _systems, _found, signs = _all("piano")
    assert [k.fifths for k in signs.keys] == [-1]
    assert signs.staff_keys == ()


def _after_bar(*accidentals):
    clef = _glyph("clefs.G", 22.0, 45.25, width=4.0)
    bar = _line(100.0, 40.0, 100.0, 47.0, 0.33)
    glyphs = [clef, *accidentals]
    _p, _s, _f, signs = _signs_of(glyphs, [bar], accidentals, [_note(60.0), _note(130.0)])
    return [k.fifths for k in signs.keys]


def test_a_row_of_sharps_is_a_key_and_a_flat_set_apart_from_it_is_the_first_notes():
    sharps = [
        _glyph("accidentals.sharp", 104.0, 40.0),
        _glyph("accidentals.sharp", 106.0, 42.625),
        _glyph("accidentals.sharp", 108.0, 39.125),
    ]
    note_flat = _glyph("accidentals.flat", 124.0, 45.25)
    assert _after_bar(*sharps) == [0, 3]
    assert _after_bar(*sharps, note_flat) == [0, 3]


def test_accidentals_that_are_not_on_the_notes_of_the_order_are_no_key():
    """Two sharps on the notes G and D are not the first two sharps, F and C."""
    wrong = [_glyph("accidentals.sharp", 104.0, 39.125), _glyph("accidentals.sharp", 106.0, 41.75)]
    assert _after_bar(*wrong) == [0]


def test_an_accidental_that_breaks_the_step_of_the_row_is_the_first_notes():
    """Four flats at one step, then a fifth that is not a step further: a note's own."""
    flats = [
        _glyph("accidentals.flat", 104.0, 43.5),
        _glyph("accidentals.flat", 106.0, 40.875),
        _glyph("accidentals.flat", 108.0, 44.375),
        _glyph("accidentals.flat", 110.0, 41.75),
    ]
    stacked = _glyph("accidentals.flat", 114.0, 45.25)
    assert _after_bar(*flats, stacked) == [0, -4]


def test_a_notes_accidental_over_one_of_the_key_is_no_step_of_it():
    """A step taken for a note's is given back to the row, but steps never share a column."""
    clef = _glyph("clefs.G", 22.0, 45.25, width=4.0)
    bar = _line(100.0, 40.0, 100.0, 47.0, 0.33)
    last = _glyph("accidentals.sharp", 106.0, 42.625)
    for x, fifths in ((104.0, 2), (105.6, 0)):
        taken = _glyph("accidentals.sharp", x, 40.0)
        chords = [_note(60.0), _note(130.0)]
        *_, signs = _signs_of([clef, taken, last], [bar], [last], chords)
        assert [k.fifths for k in signs.keys][-1] == fifths


def _metre(*signs):
    """The time signatures read from signs, each a name, where it stands and its height."""
    heights = {"over": 43.5, "under": 47.0, "between": 45.2}
    glyphs = [_glyph(name, x, heights[at], width=1.5) for name, x, at in signs]
    _p, _s, _f, signs = _signs_of(glyphs, chords=[_note(60.0)])
    return [(time.x, time.numerator, time.denominator) for time in signs.times]


def test_the_parts_of_a_metre_joined_by_a_plus_sign_are_added():
    over_one = [("three", 30, "over"), ("plus", 32, "over"), ("two", 34, "over")]
    assert _metre(*over_one, ("eight", 32, "under")) == [(30.0, 5, 8)]
    each_its_own = [("three", 30, "over"), ("eight", 30, "under"), ("plus", 32, "between")]
    assert _metre(*each_its_own, ("two", 34, "over"), ("four", 34, "under")) == [(30.0, 7, 8)]


def test_a_metre_printed_twice_in_one_place_is_one():
    assert _metre(*2 * [("three", 30, "over")], *2 * [("two", 30, "under")]) == [(30.0, 3, 2)]
    _p, _s, _f, signs = _signs_of(2 * [_glyph("timesig.C44", 30.0, 43.5)], chords=[_note(60.0)])
    assert signs.times == (TimeSign(30.0, 4, 4, "common"),)


def test_of_two_metres_side_by_side_the_first_counts():
    first = [("three", 30, "over"), ("four", 30, "under")]
    assert _metre(*first, ("six", 34, "over"), ("eight", 34, "under")) == [(30.0, 3, 4)]


def test_a_lone_flat_with_room_after_it_is_the_keys_though_the_first_note_is_on_its_line():
    """The accidental of a note stands close to it: a third of a space, half a space at most."""
    for x, fifths, alter in ((31.2, -1, None), (29.8, 0, -1)):
        clef, flat = _glyph("clefs.G", 21, 45.25, width=4.5), _glyph("accidentals.flat", 27, 43.5)
        glyphs = (clef, flat, _glyph("noteheads.s2", x, 43.5))
        page = Page(0, 210, 297, glyphs, strokes=tuple(_staff_lines(40.0)))
        systems = find_systems(page)
        found = read_chords(page, systems, 0)
        assert [key.fifths for key in read_signs(page, systems, 0, found).keys if key] == [fifths]
        assert found.chords[0].heads[0].alter == alter
