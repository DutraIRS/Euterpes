"""Marks read from a system's signs and strokes."""

from itertools import pairwise
from pathlib import Path

import pytest

from euterpes.core.reading.along import Along
from euterpes.core.reading.marks import _Ink, _is_midway, _Mine, read_marks
from euterpes.core.reading.notes import Found, read_chords
from euterpes.core.reading.outlines import Outlines
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word, from_json
from euterpes.core.reading.staves import find_systems

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _fixture():
    page = from_json((FIXTURES / "marks.page.json").read_text(encoding="utf-8"))
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    upper = [n for n, chord in enumerate(found.chords) if chord.staff == 0]
    lower = [n for n, chord in enumerate(found.chords) if chord.staff == 1]
    return found, read_marks(page, systems, 0, found), upper, lower


def _line(x1, y1, x2, y2, width=0.18, dashed=False):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width, dashed=dashed)


def _whole(x, y):
    box = Box(x, y - 0.95, x + 2.3, y + 0.95)
    return Glyph("noteheads.s0", box, x, y, 20.0, "Emmentaler-20")


def _sign(name, x, y, size=20.0, width=1.5):
    return Glyph(name, Box(x, y - 1, x + width, y + 1), x, y, size, "Emmentaler-20")


def _made(glyphs, extra=(), words=()):
    lines = [_line(20, 40 + n * 1.75, 180, 40 + n * 1.75) for n in range(5)]
    page = Page(0, 210, 297, tuple(glyphs), tuple(words), strokes=(*lines, *extra))
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    return found, read_marks(page, systems, 0, found)


def test_scripts_go_to_their_notes():
    _, marks, upper, _ = _fixture()
    assert marks.scripts == (
        (upper[0], "staccato"),
        (upper[1], "accent"),
        (upper[2], "tenuto"),
        (upper[4], "fermata"),
    )
    assert not marks.scripts_below


def test_a_sign_is_under_its_chord_or_over_it():
    head = _whole(50, 42)
    over, under = _sign("scripts.sforzato", 50.4, 34), _sign("scripts.staccato", 50.4, 52)
    marks = _made([head, over, under])[1]
    assert marks.scripts == ((0, "accent"), (0, "staccato"))
    assert marks.scripts_below == {(0, "staccato")}


def test_signs_and_fingers_are_measured_from_their_head_and_the_top_of_the_staff():
    over = Glyph("scripts.sforzato", Box(51.9, 34, 53.4, 36), 51.9, 36, 20.0, "Emmentaler-20")
    marks = _made([_whole(50, 42), over])[1]
    ((chord, name, right, under),) = marks.spots
    assert (chord, name) == (0, "accent")
    assert (right, under) == pytest.approx((1.5 / 1.75, -5 / 1.75))
    beside = Glyph("scripts.sforzato", Box(51.7, 34, 53.2, 36), 51.7, 36, 20.0, "Emmentaler-20")
    for lower, upper in ((50, 52.3), (52.3, 50)):  # of a second, the head it is nearer to
        chord = [_whole(lower, 43.75), _whole(upper, 42)]
        _chord, _name, right, _under = _made([*chord, beside])[1].spots[0]
        assert right == pytest.approx(-1 / 1.75)
    fingers = [
        (name, under) for _chord, name, _right, under in _fixture()[1].spots if name in "135"
    ]
    assert [name for name, _under in fingers] == ["5", "3", "1"]
    assert [under for _name, under in fingers] == sorted(under for _name, under in fingers)


def test_letters_side_by_side_are_one_dynamic():
    _, marks, upper, _ = _fixture()
    assert marks.dynamics == ((upper[0], "p"), (upper[4], "mf"), (upper[-1], "pp"))


def test_two_lines_from_one_point_are_a_hairpin():
    found, marks, upper, _ = _fixture()
    assert (upper[1], "crescendo") in marks.hairpins and (upper[3], "stop") in marks.hairpins
    chord = next(n for n, c in enumerate(found.chords) if len(c.heads) == 3)
    assert (chord, "diminuendo") in marks.hairpins
    assert (upper[-1], "stop") in marks.hairpins


def test_small_digits_are_fingers_given_from_the_outside_in():
    found, marks, upper, _ = _fixture()
    chord = next(n for n, c in enumerate(found.chords) if len(c.heads) == 3)
    given = {(head, finger) for n, head, finger, _ in marks.fingers if n == chord}
    assert given == {(0, 1), (1, 3), (2, 5)}
    after = upper[upper.index(chord) + 1]
    assert [finger for n, _, finger, _ in marks.fingers if n == after] == [2]
    assert len(marks.fingers) == 4


def test_pedal_signs_go_to_the_lower_staff():
    _, marks, _, lower = _fixture()
    assert marks.pedals == ((lower[0], "start"), (lower[1], "stop"))


def test_a_line_under_the_staff_with_a_stroke_up_at_each_end_is_the_pedal():
    """The halves of a tuplet's bracket have one stroke each, and the figure between them."""
    heads = [_whole(50, 45.25), _whole(70, 45.25), _whole(90, 45.25)]
    ends = [_line(x, 53, x, 55) for x in (50, 90)]
    whole, halves = [_line(50, 55, 90, 55)], [_line(50, 55, 68, 55), _line(72, 55, 90, 55)]
    figure = Word("3", Box(69, 54, 71, 56), 9.0, "CenturySchL-Ital", False, True)
    assert _made(heads, [*whole, *ends])[1].pedals == ((0, "start"), (2, "stop"))
    assert _made(heads, [*halves, *ends], words=[figure])[1].pedals == ()


def test_an_octave_word_with_its_dashed_line_is_an_octave_sign():
    found, marks, upper, _ = _fixture()
    (sign,) = marks.octaves
    assert sign.staff == 0 and sign.octaves == 1 and not sign.open
    under = [n for n in upper if sign.left <= found.chords[n].x <= sign.right]
    assert under == [upper[5], upper[6]]


def test_letters_that_spell_no_dynamic_are_dropped():
    _, marks = _made([_whole(50, 45.25), _sign("z", 50, 50), _sign("z", 51.6, 50)])
    assert marks.dynamics == ()


def test_a_full_size_digit_is_not_a_finger():
    _, marks = _made([_whole(50, 45.25), _sign("four", 50.4, 37, size=20.0)])
    assert marks.fingers == ()


def test_a_dashed_line_after_another_word_is_no_octave_sign():
    word = Word("cresc.", Box(30, 30, 40, 33), 9.0, "CenturySchL-Ital", False, True)
    _, marks = _made([_whole(50, 45.25)], [_line(41, 31.5, 70, 31.5, dashed=True)], words=[word])
    assert marks.octaves == ()


def test_an_octave_word_without_a_line_is_no_octave_sign():
    word = Word("8", Box(60, 30, 62, 33), 11.0, "CenturySchL-Ital", False, True)
    _, marks = _made([_whole(50, 45.25)], words=[word])
    assert marks.octaves == ()


def test_an_octave_sign_that_goes_on_over_the_next_line_is_on_the_side_that_its_hook_tells():
    """Between two lines of music: the hook, on the next line, turns up to its notes."""
    lines = [_line(20, top + n * 1.75, 180, top + n * 1.75) for top in (40, 80) for n in range(5)]
    word = Word("8", Box(98, 58, 100, 61), 11.0, "CenturySchL-Ital", False, True)
    dashes = [_line(101, 60, 180, 60, dashed=True), _line(20.5, 92, 60, 92, dashed=True)]
    for end, staves in ((90, [0]), (94, [])):
        strokes = (*lines, *dashes, _line(60, 92, 60, end))
        glyphs = (_whole(120, 47), _whole(130, 71))
        page = Page(0, 210, 297, glyphs, (word,), strokes=strokes)
        systems = find_systems(page)
        marks = read_marks(page, systems, 0, read_chords(page, systems, 0))
        assert [sign.staff for sign in marks.octaves] == staves


def test_a_sign_is_midway_between_two_staves_when_it_is_far_from_both():
    lines = [_line(20, top + n * 1.75, 180, top + n * 1.75) for top in (40, 62) for n in range(5)]
    brace = _line(20, 40, 20, 69, width=0.3)
    page = Page(0, 210, 297, strokes=(*lines, brace))
    systems = find_systems(page)
    mine = _Mine(page, systems, 0, Found((), (), ()), Outlines(page, systems))
    note = _Ink(100.0, 57.0, 56.0, 72.0, 0, 1)
    for y, near, midway in ((54.5, [], True), (54.5, [note], False), (50, [], False)):
        inks = Along(near, lambda ink: (ink.middle,))
        assert _is_midway(mine, inks, Box(99, y - 0.5, 101, y + 0.5), 1) is midway


def test_a_sign_on_the_number_of_a_finger_is_of_the_note_under_both():
    """A trill over a 1 over the left hand's note, far from it but not midway, or even nearer
    to the other hand's staff than to its own."""
    lines = [_line(20, top + n * 1.75, 180, top + n * 1.75) for top in (40, 62) for n in range(5)]
    strokes = (*lines, _line(20, 40, 20, 69, width=0.3))
    strokes += tuple(_line(98.3, y, 101.6, y, 0.35) for y in (58.5, 60.25))
    for y, low in ((57.0, 63.75), (53.5, 58.5)):
        trill = Glyph("scripts.trill", Box(98.5, y - 2.5, 101.5, y), 100, y, 20.0, "Emmentaler-20")
        box = Box(99.5, y + 1, 100.5, y + 2.8)
        finger = Glyph("one", box, 99.5, y + 2.8, 11.0, "Emmentaler-11")
        for signs, chord in (((trill, finger), 1), ((trill,), 0)):
            page = Page(0, 210, 297, (_whole(98.8, 45.25), _whole(98.8, low), *signs), (), strokes)
            systems = find_systems(page)
            marks = read_marks(page, systems, 0, read_chords(page, systems, 0))
            assert marks.scripts == ((chord, "trill"),), y


def test_a_dashed_line_that_opens_a_system_continues_a_sign():
    _, marks = _made([_whole(50, 45.25)], [_line(20.5, 32, 45, 32, dashed=True)])
    assert len(marks.octaves) == 1
    sign = marks.octaves[0]
    assert sign.octaves == 0 and sign.left <= 20.5


def test_a_hairpin_with_no_note_under_its_start_is_dropped():
    lines = [_line(100, 52, 130, 53.2), _line(100, 52, 130, 50.8)]
    _, marks = _made([_whole(50, 45.25)], lines)
    assert marks.hairpins == ()


def test_cresc_with_dashes_is_a_hairpin_set_as_words_and_ends_at_the_note_the_dashes_reach():
    word = Word("cresc.", Box(48, 30, 58, 33), 9.0, "CenturySchL-Ital", False, True)
    notes = [_whole(50, 45.25), _whole(80, 45.25), _whole(110, 45.25)]
    _, marks = _made(notes, [_line(59, 31.5, 100, 31.5, dashed=True)], words=[word])
    assert marks.hairpins == ((0, "crescendo text"), (2, "stop"))
    assert marks.taken == (word,)


def test_cresc_with_no_dashes_is_words_and_no_hairpin():
    word = Word("cresc.", Box(48, 30, 58, 33), 9.0, "CenturySchL-Ital", False, True)
    _, marks = _made([_whole(50, 45.25), _whole(80, 45.25)], words=[word])
    assert marks.hairpins == () and marks.taken == ()


def test_the_letters_of_two_dynamics_one_over_the_other_are_two_dynamics():
    # Sorted by their left edges the letters of the two interleave: s, s, f, f.
    letters = [_sign("s", 50, 52), _sign("s", 50, 33), _sign("f", 50.6, 52), _sign("f", 50.6, 33)]
    _, marks = _made([_whole(50, 45.25), *letters])
    assert sorted(text for _chord, text in marks.dynamics) == ["sf", "sf"]


def test_a_sign_a_little_off_its_head_still_goes_to_it_and_one_far_off_does_not():
    # A head shoved aside by a second or an accidental stands off the sign's middle.
    near = _sign("scripts.sforzato", 52.85, 52, width=1.5)  # middle 1.4 spaces from the head's
    far = _sign("scripts.staccato", 58.0, 52, width=1.5)
    _, marks = _made([_whole(50, 45.25), near, far])
    assert marks.scripts == ((0, "accent"),)


def test_a_stack_of_wavy_signs_before_a_chord_is_one_arpeggio_of_that_chord():
    # The line is one sign above another, an arrow at one end; the chord stands just right of it.
    heads = [_whole(50, 45.25), _whole(50, 43.5), _whole(50, 41.75), _whole(80, 45.25)]
    stack = [_sign("scripts.arpeggio", 47, y, width=1.4) for y in (42, 44, 46)]
    arrow = _sign("scripts.arpeggio.arrow.M1", 47, 48, width=1.4)
    _, marks = _made([*heads, *stack, arrow])
    assert marks.scripts == ((0, "arpeggio"),)
    assert marks.arpeggios == ((0, "down", False),)


def test_a_wavy_line_through_two_staves_is_one_arpeggio_of_both():
    lines = [_line(20, 60 + n * 1.75, 180, 60 + n * 1.75) for n in range(5)]
    brace = _line(20, 40, 20, 67, 0.3)
    heads = [_whole(50, 45.25), _whole(50, 41.75), _whole(50, 65.25), _whole(50, 61.75)]
    stack = [_sign("scripts.arpeggio", 47, y, width=1.4) for y in range(42, 67, 2)]
    _, marks = _made([*heads, *stack], [*lines, brace])
    assert {name for _chord, name in marks.scripts} == {"arpeggio"}
    assert [each[1:] for each in marks.arpeggios] == [("", True), ("", True)]


def test_a_zigzag_before_a_chord_is_its_arpeggio():
    """Some programs draw the line, from one short stroke to the next, and set no sign."""
    heads = [_whole(50, 45.25), _whole(50, 43.5), _whole(50, 41.75), _whole(80, 45.25)]
    points = [(47.5 + 0.6 * (n % 2), 41 + n) for n in range(6)]
    zigzag = [_line(*a, *b) for a, b in pairwise(points)]
    assert _made(heads, zigzag)[1].scripts == ((0, "arpeggio"),)
    assert _made(heads, zigzag[:3])[1].scripts == ()


def test_a_dynamic_set_aside_from_every_note_is_that_of_the_last_before_it_in_its_bar():
    line = _line(100, 40, 100, 47, 0.3)
    heads = [_whole(30, 45.25), _whole(50, 45.25), _whole(130, 45.25)]
    _, marks = _made([*heads, _sign("f", 66, 53)], [line])
    assert marks.dynamics == ((1, "f"),)
    _, marks = _made([*heads, _sign("f", 110, 53)], [line])
    assert marks.dynamics == ()  # no note of its bar is before it


def test_an_octave_sign_between_two_lines_is_for_the_notes_its_hook_turns_to():
    lines = [_line(20, top + n * 1.75, 180, top + n * 1.75) for top in (40, 60) for n in range(5)]
    notes = (_whole(62, 48.75), _whole(62, 65.25))
    word = Word("8", Box(60, 52, 62, 54.5), 11.0, "Times-Italic")
    dashes = _line(62.5, 53.5, 66, 53.5, dashed=True)
    for hook, expected in ((52.0, [[-1], []]), (55.0, [[], [1]])):
        strokes = (*lines, dashes, _line(66, 53.5, 66, hook))
        page = Page(0, 210, 297, notes, (word,), strokes=strokes)
        systems = find_systems(page)
        signs = [read_marks(page, systems, n, read_chords(page, systems, n)) for n in (0, 1)]
        assert [[sign.octaves for sign in each.octaves] for each in signs] == expected


def test_an_octave_sign_far_above_its_note_is_not_of_the_line_before():
    # The sign stands 6 mm under the line before and 7 mm over its own staff.
    lines = [_line(20, top + n * 1.75, 180, top + n * 1.75) for top in (40, 60) for n in range(5)]
    note = _whole(62, 57.5)
    ledger = _line(61.5, 58.25, 64.8, 58.25)
    dashes = _line(62.5, 53, 66, 53, dashed=True)
    word = Word("8", Box(60, 51.5, 62, 54), 11.0, "Times-Italic")
    page = Page(0, 210, 297, (_whole(100, 45.25), note), (word,), strokes=(*lines, ledger, dashes))
    systems = find_systems(page)
    signs = [read_marks(page, systems, n, read_chords(page, systems, n)).octaves for n in (0, 1)]
    assert signs[0] == ()
    assert [(sign.staff, sign.octaves) for sign in signs[1]] == [(0, 1)]
