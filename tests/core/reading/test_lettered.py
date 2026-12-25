"""Heads with the name of the note in them, as in books for beginners."""

from euterpes.core.reading.lettered import with_lettered_heads
from euterpes.core.reading.page import Box, Page, Stroke, Word
from euterpes.core.reading.staves import find_systems


def _lettered(height, *others):
    """A page with a staff and the letter G in a disc so high, as it is read."""
    lines = [
        Stroke("ML", ((20, 40 + n * 1.75), (180, 40 + n * 1.75)), width=0.18) for n in range(5)
    ]
    left, top, right, bottom = 50, 43.5 - height / 2, 50 + height, 43.5 + height / 2
    corners = ((left, 43.5), (left + 1, top), (right, 43.5), (left + 1, bottom), (left, 43.5))
    disc = Stroke("M" + 12 * "C", tuple(p for p in corners for _ in range(3))[2:], filled=True)
    middle = (left + right) / 2
    letter = Word("G", Box(middle - 0.4, 43, middle + 0.4, 44), 5.0, "Sans-Bold", True, False)
    page = Page(0, 210, 297, (), (letter, *others), strokes=(*lines, disc))
    return page, disc, with_lettered_heads(page, find_systems(page))


def test_a_disc_with_a_letter_in_it_is_a_head_and_nothing_else():
    said = Word("Go", Box(60, 30, 64, 32), 9.0, "Sans", False, False)
    page, disc, read = _lettered(2.0, said)
    assert [glyph.name for glyph in read.glyphs] == ["noteheads.s2"]
    assert disc in page.strokes and disc not in read.strokes
    assert read.words == (said,)


def test_a_ring_drawn_in_two_halves_is_as_large_as_its_ink():
    """The points that bend a half circle stand a third of the radius outside it."""
    lines = [
        Stroke("ML", ((20, 40 + n * 1.75), (180, 40 + n * 1.75)), width=0.18) for n in range(5)
    ]
    middle, bend = 43.5, 4 / 3
    halves = [(x, middle + y * bend) for y in (-1, 1) for x in (50, 52)]
    points = [(50, middle), *halves[:2], (52, middle), *halves[:1:-1], (50, middle)]
    letter = Word("C", Box(50.6, 43, 51.4, 44), 5.0, "Sans-Bold", True, False)
    page = Page(0, 210, 297, (), (letter,), (*lines, Stroke("MCCCCCC", tuple(points), width=0.2)))
    (head,) = with_lettered_heads(page, find_systems(page)).glyphs
    assert head.name == "noteheads.s0"
    assert [round(edge, 2) for edge in (head.box.top, head.box.bottom)] == [42.4, 44.6]


def test_a_disc_that_is_larger_than_a_head_is_none():
    page, _disc, read = _lettered(5.0)
    assert read is page
