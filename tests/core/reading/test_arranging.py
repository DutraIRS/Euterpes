"""Which score of a file, and which of its staves, each printed system is."""

from euterpes.core.reading.arranging import Place, place_systems, widths
from euterpes.core.reading.page import Box, Glyph, Page, Word
from euterpes.core.reading.staves import Staff, System


def _system(signs, braces=(), left=10.0, names=(), top=40.0, number=0):
    """A page of one system whose staves open with the clefs ``signs`` (G, F or C).

    ``braces`` lists the staves each brace joins, and ``names`` the (staff, text) written at the
    left. The staves are 20 mm apart, their lines 1.75 mm.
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
    page = Page(number, 210, 297, tuple(glyphs), tuple(words))
    return page, System(tuple(staves), ())


def _places(*systems):
    return place_systems(list(systems))


def test_a_braced_pair_stays_a_pair_whatever_clefs_it_opens_with():
    """Piano alone, while the voice rests, is the braced pair; a clef change may carry over."""
    full = _system("GGG", braces=[(1, 2)])
    piano = _system("GG", braces=[(0, 1)])  # the bass staff opens in treble: a change carried over
    assert _places(piano, full, full) == [Place(0, 1), Place(0, 0), Place(0, 0)]


def test_a_lone_staff_is_a_window_by_its_braces_not_by_its_clef():
    full = _system("GGF", braces=[(1, 2)])
    voice = _system("G")
    assert _places(full, voice, full) == [Place(0, 0), Place(0, 0), Place(0, 0)]


def test_a_run_of_short_systems_at_the_end_is_read_as_windows():
    full = _system("GGF", braces=[(1, 2)])
    piano = _system("GF", braces=[(0, 1)])
    assert _places(full, piano, piano, piano) == [Place(0, 0)] + [Place(0, 1)] * 3


def test_two_windows_that_fit_equally_are_flagged_not_refused():
    full = _system("GGG")  # no brace, no name, three clefs alike: nothing tells the windows apart
    pair = _system("GG")
    found = _places(full, pair, full)
    assert [place.flagged for place in found] == [False, True, False]
    assert found[1].offset in (0, 1)


def test_the_clef_a_staff_last_ended_with_decides_between_windows():
    full = _system("GGF")
    pair = _system("GF")  # it can only be the last two staves: the middle one ended in G
    assert _places(full, pair)[1] == Place(0, 1)
    low = _system("FF")
    assert _places(_system("GFF"), low)[1] == Place(0, 1)


def test_the_instrument_name_places_a_system():
    full = _system("GGG", names=[(0, "Flute"), (1, "Oboe"), (2, "Bassoon")])
    oboe = _system("G", names=[(0, "Oboe")])
    assert _places(full, oboe)[1] == Place(0, 1)


def test_a_block_of_staves_that_braces_cannot_place_is_another_score():
    """A choir on a bracket, then a braced piano pair: the pair is no window of the choir."""
    choir = _system("GGGF")
    piano = _system("GF", braces=[(0, 1)])
    found = _places(choir, choir, piano, piano)
    assert [place.piece for place in found] == [0, 0, 1, 1]
    assert widths([choir, choir, piano, piano], found) == [4, 2]


def test_an_indented_line_after_the_first_begins_another_score():
    """A score's first line stands in from the others, for the instruments' names."""
    first = _system("GGF", left=25.0)
    plain = _system("GGF")
    flute = _system("G", left=25.0, number=1)
    found = _places(first, plain, flute, _system("G", number=1))
    assert [place.piece for place in found] == [0, 0, 1, 1]
