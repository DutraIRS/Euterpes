"""Where one score of a file ends and another, with a title of its own, begins."""

from euterpes.core.reading.documents import documents
from euterpes.core.reading.page import Box, Page, Stroke, Word


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _page(number, title="", size=20.0, ended=True):
    """A page of one line of music, with a title over it and a final bar line or a plain one."""
    lines = [_line(20, 80 + n * 1.75, 190, 80 + n * 1.75) for n in range(5)]
    bars = [_line(188.4, 80, 188.4, 87, 0.3), _line(189.5, 80, 189.5, 87, 1.0)]
    if not ended:
        bars = [_line(189.9, 80, 189.9, 87, 0.3)]
    wide = 0.16 * size * len(title)
    box = Box(105 - wide / 2, 30, 105 + wide / 2, 30 + 0.25 * size)
    words = [Word(title, box, size, "Plantin", bold=False, italic=False)] if title else []
    foot = Word("printed", Box(100, 280, 110, 283), 9.0, "Plantin", bold=False, italic=False)
    return Page(number, 210, 297, (), (*words, foot), strokes=(*lines, *bars))


def _counts(*pages):
    return [[page.number for page in part] for part in documents(pages)]


def test_the_parts_of_a_piece_are_each_a_score_with_pages_numbered_from_the_first():
    flute = [_page(0, "Bumblebee", ended=False), _page(1)]
    second = [_page(2, "Bumblebee", ended=False), _page(3), _page(4, "Bumblebee")]
    assert _counts(*flute, *second) == [[0, 1], [0, 1], [0]]


def test_a_title_smaller_than_the_first_is_a_movements_or_an_exercises():
    assert _counts(_page(0, "Sonata"), _page(1, "Adagio", size=14.0)) == [[0, 1]]


def test_a_title_in_the_middle_of_the_music_begins_no_score():
    assert _counts(_page(0, "Sonata", ended=False), _page(1, "Sonata")) == [[0, 1]]


def test_pages_without_a_title_or_without_music_go_with_those_before():
    empty = Page(1, 210, 297, ())
    assert _counts(_page(0, "Song"), empty, _page(2)) == [[0, 1, 2]]
    assert _counts(_page(0), _page(1, "Song")) == [[0, 1]]
    assert _counts(empty) == [[0]]
