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


def test_the_words_of_one_text_are_of_one_line():
    glyphs, ledgers = _low_note(50)
    words = [_word("poco", 46, 60), _word("a", 56, 60), _word("poco", 60, 60)]
    assert _owners(words, glyphs, ledgers) == [0, 0, 0]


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


def test_a_line_of_verse_is_of_the_music_whose_notes_its_syllables_stand_at():
    """Under the upper staff, near it: its words are over the notes of the lower one."""
    upper = [_head(x, 45.25) for x in (40, 80, 120, 160)]
    lower = [_head(x, 75.25) for x in (50, 90, 130)]
    words = [_word("la", x + 1.15 - 2.0, 52) for x in (50, 90, 130)]
    assert _owners(words, [*upper, *lower]) == [1, 1, 1]
    assert _owners(words[:2], [*upper, *lower]) == [0, 0]  # two words are no line of verse
