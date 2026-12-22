"""What an edition prints before its music, taken off the page: incipits and voices' ranges."""

from euterpes.core.reading.page import Box, Glyph, Page, Stroke
from euterpes.core.reading.prefatory import without_prefaces
from euterpes.core.reading.staves import find_systems

SPACE = 1.75
TOPS = (40.0, 65.0)


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _staff(top, left, right):
    return [_line(left, top + n * SPACE, right, top + n * SPACE) for n in range(5)]


def _glyph(name, x, y, wide=2.0):
    return Glyph(name, Box(x, y - 0.9, x + wide, y + 0.9), x, y, 20.0, "Emmentaler-20")


def _page(glyphs, before=()):
    """Two staves joined at their left edge, from 80 on, and what stands ``before`` them."""
    strokes = [line for top in TOPS for line in _staff(top, 80, 180)]
    joined = _line(80, TOPS[0], 80, TOPS[1] + 4 * SPACE, 0.3)
    return Page(0, 210, 297, tuple(glyphs), strokes=(*strokes, joined, *before))


def _names(page):
    return [glyph.name for glyph in page.glyphs]


MUSIC = [_glyph("clefs.G", 83, 45), _glyph("noteheads.s2", 100, 45)]


def test_a_page_with_neither_is_left_as_it_is():
    page = _page(MUSIC)
    assert without_prefaces(page) is page


def test_an_incipit_under_an_old_clef_is_no_music():
    old = [_glyph("clefs.petrucci.c2", 32, 45), _glyph("noteheads.s0mensural", 45, 45)]
    page = without_prefaces(_page([*old, *MUSIC], _staff(TOPS[0], 30, 70)))
    assert _names(page) == ["clefs.G", "noteheads.s2"]
    assert [len(system.staves) for system in find_systems(page)] == [2]


def test_short_staves_each_alone_before_joined_ones_are_incipits_in_any_clef():
    short = [line for top in TOPS for line in _staff(top, 30, 70)]
    page = without_prefaces(_page([_glyph("clefs.C", 32, 45), *MUSIC], short))
    assert _names(page) == ["clefs.G", "noteheads.s2"]


def test_the_range_of_a_voice_before_its_clef_is_no_notes():
    lowest, highest = _glyph("noteheads.s2", 81, 46, 1.5), _glyph("noteheads.s2", 81, 42, 1.5)
    page = without_prefaces(_page([lowest, highest, *MUSIC]))
    assert _names(page) == ["clefs.G", "noteheads.s2"]


def test_notes_before_a_change_of_clef_are_notes():
    """On a line that opens with no clef, the first one is a change among its notes."""
    page = _page([_glyph("noteheads.s2", 90, 45), _glyph("clefs.F_change", 130, 45)])
    assert without_prefaces(page) is page
