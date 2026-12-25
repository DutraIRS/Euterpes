"""Which note a mark belongs to: rules seen on engraved pages, each on the least page with it."""

from itertools import pairwise

import pytest

from euterpes.core.reading.marks import read_marks
from euterpes.core.reading.notes import read_chords
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word
from euterpes.core.reading.staves import find_systems

SPACE = 1.75


def _line(x1, y1, x2, y2, width=0.18, dashed=False):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width, dashed=dashed)


def _whole(x, y):
    return Glyph("noteheads.s0", Box(x, y - 0.95, x + 2.3, y + 0.95), x, y, 20.0, "Emmentaler-20")


def _black(x, y, size=20.0):
    """A filled head; a stem of its own is put beside it by :func:`_stem`."""
    scale = size / 20
    box = Box(x, y - 0.95 * scale, x + 2.3 * scale, y + 0.95 * scale)
    return Glyph("noteheads.s2", box, x, y, size, "Emmentaler-20")


def _stem(x, y, height=6.0):
    return _line(x + 2.2, y, x + 2.2, y - height, width=0.2)


def _ledgers(x, *heights):
    return [_line(x - 0.6, y, x + 2.9, y, width=0.3) for y in heights]


def _sign(name, x, y, size=20.0, width=1.5, height=2.0):
    """A sign whose middle is at a place."""
    box = Box(x - width / 2, y - height / 2, x + width / 2, y + height / 2)
    return Glyph(name, box, box.left, y, size, "Emmentaler-20")


def _digit(name, x, y):
    return _sign(name, x, y, size=11.0, width=1.0, height=1.6)


def _word(text, left, middle, width, italic=True):
    box = Box(left, middle - 1.4, left + width, middle + 1.4)
    return Word(text, box, 11.0, "C059-Italic", False, italic)


def _read(glyphs, tops=(40,), strokes=(), words=(), index=0, joined=False, **more):
    """The marks of a line of music on a page whose staves have their top lines at ``tops``."""
    lines = [_line(20, top + n * SPACE, 180, top + n * SPACE) for top in tops for n in range(5)]
    bars = [_line(20, tops[0], 20, tops[-1] + 4 * SPACE, width=0.3)] if joined else []
    page = Page(0, 210, 297, tuple(glyphs), tuple(words), strokes=(*lines, *bars, *strokes))
    systems = find_systems(page)
    found = read_chords(page, systems, index)
    return found, read_marks(page, systems, index, found, **more)


def test_a_sign_nearer_to_the_staff_below_is_of_the_low_note_it_hugs():
    low, high = _whole(50, 54), _whole(50, 77)
    signs = [low, high, _sign("scripts.staccato", 51.15, 56.8)]
    _, marks = _read(signs, (40, 63), _ledgers(50, 48.75, 50.5, 52.25, 54))
    assert marks.scripts == ((0, "staccato"),)


def test_a_fermata_between_two_notes_is_of_their_staff_and_not_of_an_empty_one():
    # Two and a half spaces off either note, and nearer to the empty staff over them.
    glyphs = [_whole(50, 62.75), _whole(58.5, 62.75), _sign("scripts.ufermata", 55.4, 58.5)]
    ledgers = [*_ledgers(50, 64.5, 66.25, 62.75), *_ledgers(58.5, 64.5, 66.25, 62.75)]
    _, marks = _read(glyphs, (45, 68), ledgers, joined=True)
    assert [name for _n, name in marks.scripts] == ["fermata"]


def test_a_segno_with_no_note_near_goes_to_the_note_after_the_bar_line():
    glyphs = [_whole(50, 45.25), _whole(90, 45.25), _sign("scripts.segno", 75, 35)]
    _, marks = _read(glyphs)
    assert marks.scripts == ((1, "segno"),)


def test_two_voices_that_breathe_together_print_one_breath():
    stems = [_stem(50, 41.75), _line(50.1, 45.25, 50.1, 51.25, width=0.2)]
    breaths = [_sign("scripts.rcomma", 70, 39), _sign("scripts.rcomma", 70, 39)]
    found, marks = _read([_black(50, 41.75), _black(50, 45.25), *breaths], strokes=stems)
    assert len(found.chords) == 2
    assert [name for _n, name in marks.scripts] == ["breathe"]


def test_a_line_of_an_arpeggio_is_of_the_system_whose_heads_it_runs_along():
    # The chord stands far over the second system, and its line nearer to the first.
    heads = [_whole(50, y) for y in (62.75, 66.25)]
    line = [_sign("scripts.arpeggio", 47.5, y, width=1.0, height=2.6) for y in (57, 59.6, 62.2)]
    ledgers = _ledgers(50, 62.75, 64.5, 66.25, 68, 69.75, 71.5)
    glyphs = [_whole(50, 45.25), *heads, *line]
    _first, above = _read(glyphs, (40, 73.25), ledgers)
    _second, below = _read(glyphs, (40, 73.25), ledgers, index=1)
    assert above.scripts == ()
    assert below.scripts == ((0, "arpeggio"),)


def test_a_slanted_line_from_head_to_head_is_a_glissando():
    slide = _line(52.8, 46, 79.5, 42.6)
    _, marks = _read([_whole(50, 46.1), _whole(80, 42.5)], strokes=[slide])
    assert marks.scripts == ((0, "glissando"),)


def test_a_zigzag_from_head_to_head_is_a_glissando():
    points = [(52.8 + n * 1.335, 46 - n * 0.17 + 0.3 * (n % 2)) for n in range(21)]
    zigzag = [_line(*a, *b) for a, b in pairwise(points)]
    _, marks = _read([_whole(50, 46.1), _whole(80, 42.5)], strokes=zigzag)
    assert marks.scripts == ((0, "glissando"),)


def test_a_dynamic_at_a_grace_note_is_the_grace_notes():
    grace, main = _black(50, 43.5, 14.0), _whole(54, 45.25)
    _, marks = _read([grace, main, _sign("f", 50.8, 52)], strokes=[_stem(49.4, 43.5)])
    assert marks.dynamics == ((0, "f"),)


def test_a_dynamic_under_an_empty_staff_is_of_the_nearest_staff_with_a_note():
    glyphs = [_whole(51, 68.25), _whole(50, 91.25), _sign("f", 51, 52)]
    found, marks = _read(glyphs, (40, 63, 86), joined=True)
    ((chord, _text),) = marks.dynamics
    assert found.chords[chord].staff == 1


def test_a_dynamic_right_at_the_other_staffs_note_is_said_there():
    """It is centred on the low note, and well aside from the high one before it."""
    glyphs = [_whole(50, 45.25), _whole(54, 68.25), _sign("f", 54.4, 56)]
    found, marks = _read(glyphs, (40, 63), joined=True)
    ((chord, _text),) = marks.dynamics
    assert found.chords[chord].staff == 1
    bar_line = _line(100, 40, 100, 70)
    found, marks = _read(glyphs, (40, 63), strokes=[bar_line], joined=True)
    assert found.chords[marks.dynamics[0][0]].staff == 0  # a bar line tells its bar


def test_a_dynamic_with_no_command_of_its_own_is_read_by_its_letters():
    letters = [_sign("f", 50, 52), _sign("f", 51.6, 52), _sign("z", 53.2, 52)]
    _, marks = _read([_whole(50, 45.25), *letters])
    assert marks.dynamics == ((0, "ffz"),)


def test_a_pedal_sign_is_of_the_note_over_its_middle():
    glyphs = [_whole(50, 45.25), _whole(57, 45.25), _whole(90, 45.25)]
    _, marks = _read([*glyphs, _sign("pedal.Ped", 58.2, 55, width=8)])
    assert marks.pedals == ((1, "start"),)


def test_a_release_between_two_notes_is_of_the_note_before_it():
    glyphs = [_whole(50, 45.25), _whole(90, 45.25)]
    _, marks = _read([*glyphs, _sign("pedal.*", 74, 55, width=2)])
    assert marks.pedals == ((0, "stop"),)


def test_a_star_right_before_ped_changes_the_pedal_at_the_note_of_ped():
    """The two make one sign, that begins under the bar line; with room between they are two."""
    glyphs = [_whole(50, 45.25), _whole(66, 45.25), _whole(80, 45.25)]
    ped = _sign("pedal.Ped", 81, 55, width=8)
    _, marks = _read([*glyphs, ped, _sign("pedal.*", 75.7, 55, width=2.6)])
    assert marks.pedals == ((2, "change"),)
    _, marks = _read([*glyphs, ped, _sign("pedal.*", 72, 55, width=2.6)])
    assert marks.pedals == ((1, "stop"), (2, "start"))


def test_the_sostenuto_pedal_is_its_words_and_the_end_of_its_bracket():
    words = [_word("Sost.", 49, 55, 6), _word("Ped.", 56, 55, 5)]
    bracket = [_line(62, 56, 91, 56), _line(91, 56, 91, 54.3)]
    _, marks = _read([_whole(50, 45.25), _whole(90, 45.25)], strokes=bracket, words=words)
    assert marks.pedals == ((0, "sostenuto down"), (1, "sostenuto up"))
    assert marks.taken == tuple(words)


def test_fingers_set_to_the_left_of_their_heads_are_read():
    glyphs = [_whole(50, 41.75), _whole(50, 45.25)]
    fingers = [_digit("three", 48.2, 41.75), _digit("one", 48.2, 45.25)]
    _, marks = _read([*glyphs, *fingers])
    assert {(head, finger) for _n, head, finger, _below in marks.fingers} == {(0, 1), (1, 3)}


def test_a_stack_of_fingers_follows_the_one_that_hugs_the_note():
    # The upper digits stand nearer to the staff over them than to their own.
    stack = [_digit("one", 51.15, 60), _digit("three", 51.15, 57.8), _digit("five", 51.15, 55.6)]
    chord = [_whole(50, y) for y in (64.25, 67.75, 71.25)]
    found, marks = _read([*chord, *stack], (45, 66), _ledgers(50, 64.25), joined=True)
    assert len(found.chords) == 1
    assert sorted(finger for _n, _head, finger, _below in marks.fingers) == [1, 3, 5]


def test_a_change_of_finger_is_one_finger_beyond_those_of_the_heads():
    row = [_digit("three", 50.6, 37), _digit("hyphen", 51.65, 37), _digit("five", 52.7, 37)]
    _, marks = _read([_whole(50, 45.25), *row])
    assert marks.fingers == () and marks.more_fingers == ((0, "3-5", False),)


def test_a_stack_of_fingers_over_one_note_names_them_all():
    stack = [_digit("one", 51.15, 37), _digit("two", 51.15, 35)]
    _, marks = _read([_whole(50, 45.25), *stack])
    assert marks.fingers == ((0, 0, 1, False),) and marks.more_fingers == ((0, "2", False),)


def test_marks_under_words_that_are_sung_are_of_the_staff_below_them():
    """A singer's staff with its words, and the piano's under it: each has its own hairpin."""
    glyphs = [_whole(x, y) for y in (43.5, 73.5) for x in (50, 80)]
    glyphs.append(_sign("f", 51, 66))
    wedges = [_line(52, y, 80, y + turn) for y in (37, 66) for turn in (-1, 1)]
    words = [_word(text, x, 56, 5, italic=False) for text, x in (("dear", 50), ("to", 80))]
    font = ("C059-Italic", 11.0)
    found, marks = _read(glyphs, (40, 70), wedges, words, joined=True, sung=[font])
    assert {found.chords[n].staff for n, _ in marks.dynamics} == {1}
    assert sorted(
        (found.chords[n].staff, kind) for n, kind in marks.hairpins if kind != "stop"
    ) == [(0, "crescendo"), (1, "crescendo")]
    found, marks = _read(glyphs, (40, 70), wedges, words, joined=True)
    assert {found.chords[n].staff for n, _ in marks.dynamics} == {0}  # words that nobody sings


def test_a_dynamic_and_a_hairpin_are_on_the_side_of_the_staff_they_are_printed_on():
    notes = [_whole(50, 45.25), _whole(80, 45.25), _whole(110, 45.25)]
    over = [_line(51, 36, 78, 35), _line(51, 36, 78, 37)]
    under = [_line(81, 53, 108, 52), _line(81, 53, 108, 54)]
    _, marks = _read([*notes, _sign("f", 51, 32), _sign("p", 111, 53)], strokes=[*over, *under])
    assert (marks.dynamics_above, marks.hairpins_above) == ({0}, {0})
    dashes = [_line(93, 36, 110, 36, dashed=True)]
    _, marks = _read(notes, strokes=dashes, words=[_word("cresc.", 80, 36, 12)])
    assert marks.hairpins[0] == (1, "crescendo text") and 1 in marks.hairpins_above


def test_where_a_dynamic_and_a_hairpin_stand_is_told_in_staff_spaces():
    second = [_whole(50, 105.25), _whole(80, 105.25)]
    wedge = [_line(82, 116, 108, 115), _line(82, 116, 108, 117)]
    signs = [_sign("f", 50.45, 117.5), *[_whole(50, 45.25), _whole(110, 105.25)]]
    found, marks = _read([*second, *signs], (40, 100), strokes=wedge, joined=True)
    of = {number: chord.staff for number, chord in enumerate(found.chords)}
    ((chord, right, down),) = marks.dynamic_spots
    assert of[chord] == 1 and right == pytest.approx(-0.7 / SPACE)
    assert down == pytest.approx(17.5 / SPACE), "from its own staff, not the line's first"
    ((chord, down),) = marks.hairpin_spots
    assert of[chord] == 1 and down == pytest.approx(16 / SPACE)


def test_a_short_hairpin_is_a_hairpin():
    wedge = [_line(51, 53, 53.4, 52.2), _line(51, 53, 53.4, 53.8)]
    _, marks = _read([_whole(50, 45.25), _whole(56, 45.25)], strokes=wedge)
    assert marks.hairpins == ((0, "crescendo"), (1, "stop"))


def test_a_hairpin_right_after_another_begins_at_the_next_note():
    opening = [_line(51, 53, 80, 52), _line(51, 53, 80, 54)]
    closing = [_line(80.5, 52, 110, 53), _line(80.5, 54, 110, 53)]
    notes = [_whole(50, 45.25), _whole(77.5, 45.25), _whole(84, 45.25), _whole(110, 45.25)]
    _, marks = _read(notes, strokes=[*opening, *closing])
    kinds = dict(marks.hairpins)
    assert kinds[0] == "crescendo" and kinds[2] == "diminuendo" and kinds[3] == "stop"


def _broken():
    """A diminuendo from the first line of music into the second."""
    first = [_line(150, 51.8, 179, 52.6), _line(150, 54.2, 179, 53.4)]
    second = [_line(26, 111.6, 60, 112), _line(26, 112.4, 60, 112)]
    notes = [_whole(150, 45.25), _whole(170, 45.25), _whole(30, 105.25), _whole(60, 105.25)]
    return notes, [*first, *second]


def test_a_hairpin_whose_lines_have_not_met_goes_on_in_the_next_line():
    notes, wedges = _broken()
    _, marks = _read(notes, (40, 100), strokes=wedges)
    assert marks.hairpins == ((0, "diminuendo"),) and marks.unfinished == {0}


def test_the_rest_of_a_broken_hairpin_only_ends_it():
    notes, wedges = _broken()
    _, marks = _read(notes, (40, 100), strokes=wedges, index=1, running=(0,))
    assert marks.hairpins == ((1, "stop"),) and marks.unfinished == frozenset()


def test_the_signs_of_an_organists_feet_are_marks_of_their_notes():
    glyphs = [_whole(50, 45.25), _sign("scripts.upedalheel", 51.15, 50)]
    _, marks = _read([*glyphs, _sign("scripts.dpedaltoe", 51.15, 38)])
    assert marks.scripts == ((0, "lheel"), (0, "rtoe"))
