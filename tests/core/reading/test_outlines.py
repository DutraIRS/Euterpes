"""Which line of music a mark between two of them is of."""

from euterpes.core.reading.outlines import Outlines
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word
from euterpes.core.reading.staves import find_systems

SPACE = 1.75


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _head(x, y):
    return Glyph("noteheads.s2", Box(x, y - 0.95, x + 2.3, y + 0.95), x, y, 20.0, "Emmentaler-20")


def _word(text, left, middle):
    box = Box(left, middle - 1.0, left + 2.0 * len(text), middle + 1.0)
    return Word(text, box, 9.0, "C059-Italic", False, True)


def _page(marks=(), glyphs=(), strokes=()):
    """A page with one staff at 40 and one at 70."""
    lines = [_line(20, top + n * SPACE, 180, top + n * SPACE) for top in (40, 70) for n in range(5)]
    return Page(0, 210, 297, tuple(glyphs), tuple(marks), (*lines, *strokes))


def _owners(marks, glyphs=(), strokes=()):
    """The lines of music that words are of."""
    page = _page(marks, glyphs, strokes)
    outlines = Outlines(page, find_systems(page))
    return [outlines.owner(word.box) for word in marks]


def _low_note(x):
    """A note on the fourth ledger line under the upper staff, 7 mm over the lower one."""
    ledgers = [_line(x - 0.6, 47 + n * SPACE, x + 2.9, 47 + n * SPACE, 0.3) for n in range(1, 5)]
    return [_head(x, 54.0)], ledgers


def test_a_mark_with_no_note_near_is_of_the_nearest_staff():
    assert _owners([_word("dolce", 50, 52), _word("dolce", 90, 66)]) == [0, 1]


def test_a_mark_under_a_low_note_is_of_its_line_though_the_next_staff_is_nearer():
    glyphs, ledgers = _low_note(50)
    assert _owners([_word("mp", 50, 60)], glyphs, ledgers) == [0]
    assert _owners([_word("mp", 90, 60)], glyphs, ledgers) == [1]  # no note over this one


def test_a_mark_over_another_goes_with_it():
    """A word on a tuplet's bracket, half way between the two lines."""
    bracket = _line(50, 61.5, 70, 61.5)
    assert _owners([_word("volta", 52, 58)]) == [0]
    assert _owners([_word("volta", 52, 58)], (), [bracket, _line(50, 61.5, 50, 63)]) == [1]


def test_the_number_of_a_tuplet_stands_on_no_other_number():
    """One between two lines is nearer to the number of the next line's tuplet than to its own."""
    assert _owners([_word("4", 50, 56), _word("4", 51, 64)]) == [0, 1]
    assert _owners([_word("p", 50, 56), _word("4", 51, 64)]) == [1, 1]


def test_the_words_of_one_text_are_of_one_line():
    glyphs, ledgers = _low_note(50)
    words = [_word("poco", 46, 60), _word("a", 56, 60), _word("poco", 60, 60)]
    assert _owners(words, glyphs, ledgers) == [0, 0, 0]


def test_what_stands_over_all_the_music_is_of_the_first_line_past_its_end_too():
    """The first line ends early and leaves room for a coda; *D.S. al Coda* goes on past it."""
    ends = ((40, 100), (70, 180))
    lines = [
        _line(20, top + n * SPACE, end, top + n * SPACE) for top, end in ends for n in range(5)
    ]
    words = (_word("Coda", 105, 35), _word("Coda", 105, 60))
    page = Page(0, 210, 297, (), words, tuple(lines))
    outlines = Outlines(page, find_systems(page))
    assert [outlines.owner(word.box) for word in words] == [0, 1]


def test_how_far_a_word_is_from_the_notes_over_it():
    glyphs, ledgers = _low_note(50)
    lines = [_line(20, 40 + n * SPACE, 180, 40 + n * SPACE) for n in range(5)]
    page = Page(0, 210, 297, tuple(glyphs), (), (*lines, *ledgers))
    outlines = Outlines(page, find_systems(page))
    assert abs(outlines.gap(0, _word("arco", 50, 60).box) - (59 - 54.95)) < 0.01
    assert outlines.gap(0, _word("arco", 90, 60).box) == float("inf")


def test_a_brackets_hooks_turn_to_its_notes():
    """The bracket is nearer to the lower line, but its hooks go up."""
    bracket = [_line(50, 62, 70, 62), _line(50, 61, 50, 62), _line(70, 61, 70, 62)]
    assert _owners([_word("volta", 52, 64)], (), bracket) == [0]


def test_a_pedal_sign_is_under_its_notes():
    star = Glyph("pedal.*", Box(50, 64, 53, 67), 50, 67, 20.0, "Emmentaler-20")
    page = _page((), [star])
    assert Outlines(page, find_systems(page)).owner(star.box) == 0


def test_dynamics_are_under_their_notes_unless_far_nearer_to_the_next():
    lower = Glyph("f", Box(50, 58, 53, 61.5), 50, 61, 20.0, "Emmentaler-20")
    beside = Glyph("f", Box(90, 65, 93, 68.5), 90, 68, 20.0, "Emmentaler-20")
    page = _page((), [lower, beside])
    outlines = Outlines(page, find_systems(page))
    assert (outlines.owner(lower.box), outlines.owner(beside.box)) == (0, 1)


def test_a_tempo_is_over_its_notes():
    box = Box(50, 54, 70, 57)
    tempo = Word("Presto", box, 9.0, "C059-Bold", True, False)
    assert _owners([tempo]) == [1]


def test_the_words_of_one_row_are_of_one_line_of_music():
    """The syllables under a voice, one of them under a low note."""
    glyphs, ledgers = _low_note(50)
    words = [_word("sun", 50, 60), _word("light", 90, 60), _word("morn", 140, 60)]
    assert _owners(words, glyphs, ledgers) == [0, 0, 0]


def test_a_heading_that_begins_left_of_the_staff_is_of_the_line_below():
    """Nearer to the staff above; one that begins inside the staff is that one's."""
    assert _owners([_word("Trio", 12, 54)]) == [1]
    assert _owners([_word("Trio", 50, 54)]) == [0]


def test_the_name_beside_an_indented_line_is_of_that_line():
    """Its last row, under the height of the staff; a heading near the next line is of that one."""
    lines = [
        _line(left, top + n * SPACE, 180, top + n * SPACE)
        for left, top in ((40, 40), (20, 70))
        for n in range(5)
    ]
    name, heading = _word("di marcia", 16, 50), _word("Trio", 16, 66)
    page = Page(0, 210, 297, (), (name, heading), tuple(lines))
    outlines = Outlines(page, find_systems(page))
    assert [outlines.owner(word.box) for word in (name, heading)] == [0, 1]


def test_a_name_level_with_its_staff_is_of_that_line_though_the_next_goes_on_under_it():
    """The drum of a band, lowest on its page; the next line of music stands in by far less."""
    lefts = ((40, 60), (70, 24))
    lines = [
        _line(left, top + n * SPACE, 180, top + n * SPACE) for top, left in lefts for n in range(5)
    ]
    name = Word("Timpani", Box(14, 42, 32, 45), 9.0, "C059-Roman", False, False)
    page = Page(0, 210, 297, (), (name,), tuple(lines))
    assert Outlines(page, find_systems(page)).owner(name.box) == 0


def test_a_line_of_verse_is_of_the_music_whose_notes_its_syllables_stand_at():
    """Under the upper staff, near it: its words are over the notes of the lower one."""
    upper = [_head(x, 45.25) for x in (40, 80, 120, 160)]
    lower = [_head(x, 75.25) for x in (50, 90, 130)]
    words = [_word("la", x + 1.15 - 2.0, 52) for x in (50, 90, 130)]
    assert _owners(words, [*upper, *lower]) == [1, 1, 1]
    assert _owners(words[:2], [*upper, *lower]) == [0, 0]  # two words are no line of verse


def _finger(middle, top, digit="four"):
    box = Box(middle - 0.8, top, middle + 0.8, top + 2.0)
    return Glyph(digit, box, middle - 0.8, top + 2.0, 12.0, "Emmentaler-20")


def _slur(x1, x2, y, middle):
    """A curve from one place to another at one height, as far up or down as ``middle``."""
    bend = y + (middle - y) * 4 / 3
    there, back = ((x1, y), (x1 + 2, bend), (x2 - 2, bend), (x2, y)), (x2, y)
    points = (*there, back, (x2 - 2, bend + 0.2), (x1 + 2, bend + 0.2), (x1, y))
    return Stroke("MCCCLCCC", points, filled=True)


def _owner(page, box):
    return Outlines(page, find_systems(page)).owner(box)


def test_a_finger_is_of_the_note_it_is_set_on_the_middle_of():
    """Though a note of the other line is nearer, which it stands aside of."""
    finger = _finger(51.15, 56.0)
    page = _page((), [_head(50, 54.0), _head(51, 59.2), finger])
    assert _owner(page, finger.box) == 0


def test_a_finger_over_a_slur_is_of_the_slurs_notes():
    """The slur's middle and the finger over it all but touch a low note of the line before."""
    slur, finger = _slur(41, 61, 66.0, 61.0), _finger(52.5, 58.6)
    glyphs = [_head(40, 69.5), _head(50, 69.5), _head(60, 69.5), _head(49.8, 57.2), finger]
    page = _page((), glyphs, [slur])
    assert _owner(page, slur.box) == _owner(page, finger.box) == 1


def test_a_finger_far_over_its_note_is_near_it_by_the_slur_between():
    slur, finger = _slur(41, 61, 67.0, 63.0), _finger(51.15, 60.0)
    glyphs = [_head(40, 69.5), _head(50, 69.5), _head(60, 69.5), _head(51.8, 58.8), finger]
    assert _owner(_page((), glyphs, [slur]), finger.box) == 1


def test_a_curve_bends_away_from_its_notes():
    glyphs = [_head(40, 54.0), _head(60, 54.0), _head(41, 59.6), _head(61, 59.6)]
    for y, middle, side in ((56.5, 55.5, 1), (57.0, 58.0, 0)):
        slur = _slur(41, 61, y, middle)
        assert _owner(_page((), glyphs, [slur]), slur.box) == side


def test_a_finger_is_far_from_the_low_end_of_a_steep_beam():
    """The beam's bounds reach as high under the finger as at its other end."""
    beam = Stroke("MLLLL", ((50, 58), (70, 66), (70, 67), (50, 59), (50, 58)), filled=True)
    stems = [_line(x, y, x, 75, 0.2) for x, y in ((50.1, 58.5), (69.9, 66.5))]
    finger = _finger(66, 59.0)
    glyphs = [_head(50, 75), _head(69.8, 75), _head(64, 56.8), finger]
    assert _owner(_page((), glyphs, [beam, *stems]), finger.box) == 0


def test_two_fingers_side_by_side_are_not_one_over_the_other():
    """Each is of its own line: one right under its note, one 3 mm over its own."""
    for beside in (_finger(48.6, 56.0), None):
        digits = Word("0", Box(47.8, 56.0, 49.4, 58.0), 9.0, "C059-Bold", True, False)
        finger = _finger(50.4, 56.6)
        glyphs = [_head(47.45, 54.0), _head(49.25, 62.6), finger, *([beside] if beside else [])]
        page = _page(() if beside else (digits,), glyphs)
        assert _owner(page, finger.box) == 1
        assert _owner(page, beside.box if beside else digits.box) == 0


def test_the_number_of_a_tuplet_is_no_finger():
    """Set by chance on the middle of a note of the other line, but nearer to its own."""
    number = _word("3", 50.15, 57.5)
    assert _owners([number], [_head(50, 54.0), _head(52, 59.9)]) == [1]
