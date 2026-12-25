"""The wavy lines of trills: from the sign to the note after the trill, or on into the next line."""

from euterpes.core.reading.notes import read_chords
from euterpes.core.reading.outlines import Outlines
from euterpes.core.reading.page import Box, Glyph, Page, Stroke
from euterpes.core.reading.staves import find_systems
from euterpes.core.reading.trills import TrillLines, read_trill_lines

HEADS = (60, 90, 120)


def _wave(left, right, y=30.0):
    """A wavy line, set of pieces of 2 mm."""
    count = round((right - left) / 2)
    boxes = [Box(left + 2 * n, y - 0.6, left + 2 * n + 2, y + 0.6) for n in range(count)]
    name = "scripts.trill_element"
    return [Glyph(name, box, box.left, y, 20.0, "Emmentaler-20") for box in boxes]


def _lines(waves, sign=None, coming=()):
    """What is read of a line of three whole notes; ``sign`` is the note with a ``tr``."""
    heads = [
        Glyph("noteheads.s0", Box(x, 44.3, x + 2.3, 46.2), x, 45.25, 20.0, "Emmentaler-20")
        for x in HEADS
    ]
    strokes = tuple(
        Stroke("ML", ((20, 40 + n * 1.75), (180, 40 + n * 1.75)), width=0.18) for n in range(5)
    )
    page = Page(0, 210, 297, (*heads, *waves), strokes=strokes)
    systems = find_systems(page)
    chords = read_chords(page, systems, 0).chords
    signs = {}
    if sign is not None:
        box = Box(HEADS[sign], 28.5, HEADS[sign] + 3, 31.5)
        signs = {Glyph("scripts.trill", box, box.left, 30, 20.0, "Emmentaler-20"): sign}
    where = systems, 0, Outlines(page, systems)
    return read_trill_lines(page, where, chords, signs, coming)


def test_a_trill_line_ends_right_before_the_note_after_the_trill():
    assert _lines(_wave(64, 88), sign=0) == TrillLines(((0, "start"), (1, "stop")))


def test_a_trill_line_with_no_note_after_it_goes_on_into_the_next_line_of_music():
    assert _lines(_wave(124, 178), sign=2) == TrillLines(((2, "start"),), frozenset({0}))


def test_a_trill_line_that_comes_from_the_line_before_ends_where_its_rest_does():
    assert _lines(_wave(40, 88), coming={0}) == TrillLines(((1, "stop"),))
    assert _lines([], coming={0}) == TrillLines(((0, "stop"),))
    assert _lines(_wave(40, 88)) == TrillLines()
