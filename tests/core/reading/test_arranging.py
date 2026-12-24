"""Which score of a file, and which of its staves, each printed system is."""

from dataclasses import replace

from euterpes.core.reading.arranging import Place, ensembles, place_systems, widths
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word
from euterpes.core.reading.staves import Boundary, Staff, System


def _thick(box):
    corners = [(x, y) for x in (box.left, box.right) for y in (box.top, box.bottom)]
    return Stroke("MLLL", (corners[0], corners[1], corners[3], corners[2]), filled=True)


def _system(signs, braces=(), left=10.0, names=(), top=40.0, number=0, brackets=()):
    """A page of one system whose staves open with the clefs ``signs`` (G, F or C).

    ``braces`` and ``brackets`` list the staves each joins, and ``names`` the (staff, text)
    written at the left. The staves are 20 mm apart, their lines 1.75 mm.
    """
    staves, glyphs, words = [], [], []
    for index, sign in enumerate(signs):
        line = top + 20.0 * index
        staves.append(Staff(tuple(line + 1.75 * n for n in range(5)), left, 190.0))
        box = Box(left + 1.0, line, left + 5.0, line + 7.0)
        glyphs.append(Glyph(f"clefs.{sign}", box, left + 1.0, line + 3.5, 20.0, "Emmentaler-20"))
    for first, last in braces:
        box = Box(left - 3.0, top + 20.0 * first, left - 1.0, top + 20.0 * last + 7.0)
        glyphs.append(Glyph("brace200", box, left - 3.0, box.top, 20.0, "Emmentaler-20"))
    for index, text in names:
        line = top + 20.0 * index
        words.append(Word(text, Box(1.0, line + 2.0, left - 4.0, line + 5.0), 10.0, "Serif"))
    strokes = [
        _thick(Box(left - 2.5, top + 20.0 * first, left - 1.5, top + 20.0 * last + 7.0))
        for first, last in brackets
    ]
    page = Page(number, 210, 297, tuple(glyphs), tuple(words), tuple(strokes))
    return page, System(tuple(staves), ())


def _places(*systems):
    return place_systems(list(systems))


def test_a_braced_pair_stays_a_pair_whatever_clefs_it_opens_with():
    """Piano alone, while the voice rests, is the braced pair; a clef change may carry over."""
    full = _system("GGG", braces=[(1, 2)])
    piano = _system("GG", braces=[(0, 1)])  # the bass staff opens in treble: a change carried over
    assert _places(piano, full, full) == [
        Place(0, (1, 2)),
        Place(0, (0, 1, 2)),
        Place(0, (0, 1, 2)),
    ]


def test_a_lone_staff_is_a_window_by_its_braces_not_by_its_clef():
    full = _system("GGF", braces=[(1, 2)])
    voice = _system("G")
    assert _places(full, voice, full) == [Place(0, (0, 1, 2)), Place(0, (0,)), Place(0, (0, 1, 2))]


def test_a_run_of_short_systems_at_the_end_is_read_as_windows():
    full = _system("GGF", braces=[(1, 2)])
    piano = _system("GF", braces=[(0, 1)])
    assert _places(full, piano, piano, piano) == [Place(0, (0, 1, 2))] + [Place(0, (1, 2))] * 3


def test_two_windows_that_fit_equally_are_flagged_not_refused():
    full = _system("GGG")  # no brace, no name, three clefs alike: nothing tells the windows apart
    pair = _system("GG")
    found = _places(full, pair, full)
    assert [place.flagged for place in found] == [False, True, False]
    assert found[1].slots in ((0, 1), (1, 2))


def test_the_clef_a_staff_last_ended_with_decides_between_windows():
    full = _system("GGF")
    pair = _system("GF")  # it can only be the last two staves: the middle one ended in G
    assert _places(full, pair)[1] == Place(0, (1, 2))
    low = _system("FF")
    assert _places(_system("GFF"), low)[1] == Place(0, (1, 2))


def test_the_instrument_name_places_a_system():
    full = _system("GGG", names=[(0, "Flute"), (1, "Oboe"), (2, "Bassoon")])
    oboe = _system("G", names=[(0, "Oboe")])
    assert _places(full, oboe)[1] == Place(0, (1,))


def test_what_other_lines_show_of_the_staves_places_a_system():
    """The names and clefs of a line that comes later, and those that a smaller line had."""
    named = _system("GGG", names=[(0, "Flute"), (1, "Oboe"), (2, "Bassoon")])
    assert _places(_system("G", names=[(0, "Oboe")]), named)[0] == Place(0, (1,))
    trio = _system("GCF")
    assert _places(_system("CF"), trio)[0] == Place(0, (1, 2))
    low, viola = (
        _system(signs, names=list(enumerate(names)))
        for signs, names in (("CF", ("Vla.", "Vc.")), ("G", ("Vla.",)))
    )
    assert _places(trio, low, viola)[2] == Place(0, (1,)), "it opens in the violin's clef"


def test_the_clef_a_staff_changed_to_is_that_of_its_next_line():
    page, system = _system("GG")
    box = Box(100.0, 60.0, 103.0, 67.0)
    change = Glyph("clefs.F_change", box, 100.0, 63.5, 20.0, "Emmentaler-20")
    changed = replace(page, glyphs=(*page.glyphs, change)), system
    assert _places(changed, _system("F"))[1] == Place(0, (1,))


def test_a_system_that_fits_in_several_places_is_flagged_at_the_nearest():
    full = _system("GGG", names=[(0, "Flute"), (1, "Oboe"), (2, "Clarinet")])
    clarinet = _system("G", names=[(0, "Clarinet")])
    assert _places(full, clarinet, _system("G"))[2] == Place(0, (2,), flagged=True)
    four = _system("FCGG")  # the first staff is told, and not which of the last two
    assert _places(four, _system("FG"))[1] == Place(0, (0, 2), flagged=True)


def test_a_short_name_is_that_of_the_whole_one():
    names = ["Violino I", "Violino II", "Viola", "Violoncello"]
    full = _system("GGGG", names=list(enumerate(names)))
    for shown, slots in (
        (("Vl. I", "Vc."), (0, 3)),
        (("Vl. 2", "Vla."), (1, 2)),
        (("Vla.", "Vc."), (2, 3)),
        (("Violino II", "Violoncello"), (1, 3)),
    ):
        pair = _system("GG", names=list(enumerate(shown)))
        assert _places(full, pair)[1] == Place(0, slots), shown


def test_the_staves_left_out_may_stand_between_those_that_play():
    """The clefs tell the violoncello, and nothing which of the violins plays with it."""
    full = _system("GGCF")
    assert _places(full, _system("GF"))[1] == Place(0, (0, 3), flagged=True)
    assert _places(full, _system("CF"))[1] == Place(0, (2, 3))
    assert _places(full, _system("GCF"))[1] == Place(0, (1, 2, 3))
    song = _system("GGFG", braces=[(1, 2)])  # with a flute under the piano
    assert _places(song, _system("GG"))[1] == Place(0, (0, 3))
    assert _places(song, _system("GFG", braces=[(0, 1)]))[1] == Place(0, (1, 2, 3))


def test_the_staves_of_a_bracket_stay_within_one():
    full = _system("GGGGG", brackets=[(0, 1), (2, 4)])
    assert _places(full, _system("GGG", brackets=[(0, 2)]))[1] == Place(0, (2, 3, 4))
    assert _places(full, _system("GGG", brackets=[(1, 2)]))[1].slots == (1, 2, 3)
    assert _places(full, _system("GGGG", brackets=[(0, 1), (2, 3)]))[1].slots[:2] == (0, 1)


def test_a_name_is_before_the_first_line_and_the_short_one_before_the_next():
    lines = [
        _system("GGF", names=[(0, "Flute"), (1, "Oboe"), (2, "Cello")]),
        _system("GF", names=[(0, "Fl."), (1, "Vc.")]),
        _system("GF", names=[(0, "Ob."), (1, "V.")]),
    ]
    (found,) = ensembles(lines, _places(*lines))
    assert found.names == ((0, "Flute", "Fl."), (1, "Oboe", "Ob."), (2, "Cello", "Vc."))


def test_the_staves_joined_first_are_the_fewest():
    """A piano's brace within the bracket of all is a group of its own in that of the others."""
    line = _system("GGGF", braces=[(2, 3)], brackets=[(0, 3)])
    (found,) = ensembles([line], _places(line))
    assert found.groups == (("brace", 2, 3), ("bracket", 0, 3))


def test_the_margins_of_a_books_left_and_right_pages_are_no_indents():
    """Mirrored margins: the lines of every second page begin farther in, all of them alike."""
    lines = [_system("G", left=10.0 + 8.0 * (page % 2), number=page) for page in (0, 0, 1, 1, 2)]
    assert _places(*lines) == [Place(0, (0,))] * 5
    indented = _system("G", left=26.0, number=1)
    assert [each.piece for each in _places(*lines[:3], indented, *lines[3:])] == [0, 0, 0, 1, 1, 1]


def test_a_block_of_staves_that_braces_cannot_place_is_another_score():
    """A choir on a bracket, then a braced piano pair: the pair is no window of the choir."""
    choir = _system("GGGF")
    piano = _system("GF", braces=[(0, 1)])
    found = _places(choir, choir, piano, piano)
    assert [place.piece for place in found] == [0, 0, 1, 1]
    assert widths([choir, choir, piano, piano], found) == [4, 2]


def _line(*times, heavy=0, space=1.75, top=40.0):
    """A line of music on one staff with 3/4 printed at each of ``times``, and its last bar line."""
    staff = Staff(tuple(top + space * n for n in range(5)), 10.0, 190.0)
    glyphs = []
    for x in times:
        for name, y in (("three", staff.lines[2]), ("four", staff.lines[4])):
            box = Box(x, y - 2 * space, x + 2.0, y)
            glyphs.append(Glyph(name, box, x, y, 20.0, "Emmentaler-20"))
    ends = Boundary(180.0, 181.0, heavy > 0, 1 + heavy, heavy)
    return Page(0, 210, 297, tuple(glyphs)), System(
        (staff,), (Boundary(90.0, 90.0, False, 1), ends)
    )


def _scores_of(*lines):
    return [place.piece for place in _places(*lines)]


def test_a_time_signature_after_the_end_begins_another_score_without_an_indent():
    """The dances of a suite one under another, each line beginning at the margin."""
    ended, after = _line(20.0, heavy=1), _line(20.0)
    assert _scores_of(ended, after, _line()) == [0, 1, 1]
    assert _scores_of(ended, _line(), after) == [0, 0, 0]  # nothing tells the second line's metre
    assert _scores_of(_line(20.0), after) == [0, 0]  # the music did not end
    assert _scores_of(ended, _line(120.0)) == [0, 0]  # a change within the line


def test_a_number_alone_on_the_middle_of_a_staff_is_no_time_signature():
    ended, (page, system) = _line(20.0, heavy=1), _line(20.0)
    alone = replace(page, glyphs=page.glyphs[:1])
    assert _scores_of(ended, (alone, system)) == [0, 0]


def test_a_change_of_metre_that_the_line_before_told_begins_no_score():
    told = _line(20.0, 184.0, heavy=1)
    assert _scores_of(told, _line(20.0)) == [0, 0]


def test_a_time_signature_in_another_size_begins_another_score():
    """A bar shown as an example, in small staves, over the study it is of."""
    example = _line(20.0, space=1.2)
    assert _scores_of(example, _line(20.0)) == [0, 1]
    assert _scores_of(example, _line()) == [0, 0]


def test_a_heading_after_the_end_begins_another_score_and_a_fine_at_the_right_does_not():
    """However near to the line after it the *Fine* stands, the trio is of the same piece."""
    lines = []
    for top in (40.0, 80.0):
        staff = Staff(tuple(top + 1.75 * n for n in range(5)), 10.0, 190.0)
        lines.append(System((staff,), (Boundary(188.0, 190.0, True, 2, heavy=1),)))

    def pieces(text, left, right, ended=True):
        page = Page(0, 200, 297, (), (Word(text, Box(left, 66, right, 69), 11.0, "Serif"),))
        first = lines[0] if ended else replace(lines[0], boundaries=())
        return [place.piece for place in _places((page, first), (page, lines[1]))]

    assert pieces("2. Trio", 10, 25) == pieces("Trio", 95, 105) == [0, 1]
    assert pieces("2. Trio", 10, 25, ended=False) == pieces("Fine", 180, 190) == [0, 0]


def test_a_heading_tells_a_new_metre_from_a_part_of_the_piece_before():
    """A second study after a thin double bar line; and the *Minore* of one rondo."""

    def pieces(*lines, heading=True):
        words = (Word("II. Minore", Box(10, 86, 30, 89), 11.0, "Serif"),) if heading else ()
        glyphs = tuple(glyph for page, _system in lines for glyph in page.glyphs)
        page = Page(0, 210, 297, glyphs, words)
        return [place.piece for place in _places(*((page, system) for _page, system in lines))]

    first, second = _line(20.0), _line(20.0, top=100.0)
    assert pieces(first, second) == [0, 1]
    assert pieces(first, second, heading=False) == [0, 0]
    assert pieces(_line(20.0, heavy=1), _line(top=100.0)) == [0, 0]
    assert pieces(_line(heavy=1), _line(top=100.0)) == [0, 1]


def test_an_indented_line_after_the_first_begins_another_score():
    """A score's first line stands in from the others, for the instruments' names."""
    first = _system("GGF", left=25.0)
    plain = _system("GGF")
    flute = _system("G", left=25.0, number=1)
    found = _places(first, plain, flute, _system("G", number=1))
    assert [place.piece for place in found] == [0, 0, 1, 1]
