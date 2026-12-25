"""Sheets with two pages side by side, read as two pages."""

from dataclasses import replace
from pathlib import Path

from euterpes.core.reading.build import read_score
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word, from_json
from euterpes.core.reading.spreads import one_by_one
from euterpes.core.reading.staves import find_staves

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _music(left, *tops, final=False):
    """Staves 120 mm long from ``left``; each may end with a final bar."""
    lines = [
        _line(left, top + n * 1.75, left + 120, top + n * 1.75) for top in tops for n in range(5)
    ]
    ends = [
        _line(left + x, top, left + x, top + 7, width)
        for top in tops
        for x, width in ((118.5, 0.33), (119.5, 1.0))
    ]
    return [*lines, *(ends if final else [])]


def _sheet(*strokes, words=(), glyphs=(), number=0, width=297, height=210):
    return Page(number, width, height, tuple(glyphs), tuple(words), tuple(strokes))


def _again(sheet, number):
    return replace(sheet, number=number)


def _heights(pages):
    return [[round(staff.top) for staff in find_staves(page)] for page in pages]


def test_the_halves_of_a_sheet_are_pages_read_one_after_the_other():
    word = Word("p.", Box(160, 10, 163, 12), 9.0, "Serif", False, False)
    sign = Glyph("clefs.G", Box(165, 48, 168, 56), 165.5, 52, 20.0, "Emmentaler")
    sheet = _sheet(*_music(15, 40, 60), *_music(162, 45, 65), words=[word], glyphs=[sign])
    pages = one_by_one([sheet, _again(sheet, 1)])
    assert _heights(pages) == [[40, 60], [45, 65]] * 2
    assert [page.number for page in pages] == [0, 1, 2, 3]
    left, right = pages[:2]
    assert (left.width, right.width, right.height) == (148.5, 148.5, 210)
    assert (left.words, left.glyphs) == ((), ())
    assert right.words[0].box == Box(11.5, 10, 14.5, 12)
    assert (right.glyphs[0].box.left, right.glyphs[0].x) == (16.5, 17.0)
    assert {staff.left for staff in find_staves(right)} == {13.5}


def test_two_pages_on_a_sheet_are_read_as_on_two():
    page = from_json((FIXTURES / "hymn.page.json").read_text(encoding="utf-8"))
    across = page.width

    def beside(box):
        return Box(box.left + across, box.top, box.right + across, box.bottom)

    sheet = replace(
        page,
        width=2 * across,
        glyphs=(
            *page.glyphs,
            *(replace(g, box=beside(g.box), x=g.x + across) for g in page.glyphs),
        ),
        words=(*page.words, *(replace(w, box=beside(w.box)) for w in page.words)),
        strokes=(
            *page.strokes,
            *(replace(s, points=tuple((x + across, y) for x, y in s.points)) for s in page.strokes),
        ),
    )
    read, apart = read_score([sheet])[0], read_score([page, _again(page, 1)])[0]
    assert read == apart


def test_lines_at_different_heights_are_side_by_side_too():
    """No staff of the one page stands at the height of one of the other."""
    sheet = _sheet(*_music(15, 40, 60, 80), *_music(162, 50, 70))
    assert _heights(one_by_one([sheet])) == [[40, 60, 80], [50, 70]]


def test_a_sheet_with_something_across_its_middle_is_one_page():
    title = Word("Exercises", Box(130, 10, 165, 15), 20.0, "Serif", True, False)
    for sheet in (
        _sheet(*_music(15, 40, 60), *_music(162, 45, 65), words=[title]),
        _sheet(*_music(80, 40, 60)),
        _sheet(*_music(15, 40, 60), *_music(162, 45, 65), height=400),
        _sheet(*_music(15, 40, 60), *_music(162, 90, 110)),
    ):
        assert one_by_one([sheet]) == [sheet]


def test_exercises_two_in_a_row_are_of_one_page():
    """Each of them has its final bar; the lines of two pages of one piece do not."""
    exercises = _sheet(*_music(15, 40, 60, final=True), *_music(162, 40, final=True))
    assert one_by_one([exercises]) == [exercises]
    songs = _sheet(*_music(15, 40, 60, final=True), *_music(162, 45, final=True))
    assert _heights(one_by_one([songs])) == [[40, 60], [45]]
    piece = _sheet(*_music(15, 40, 60), *_music(162, 40, 60, final=True))
    assert _heights(one_by_one([piece])) == [[40, 60], [40, 60]]


def test_one_half_may_hold_no_music():
    """A title page at the left; an empty half after the end, which other sheets tell of."""
    titled, last = _sheet(*_music(162, 45, 65)), _sheet(*_music(15, 40, 60), number=1)
    assert _heights(one_by_one([titled, last])) == [[], [45, 65], [40, 60], []]
    assert one_by_one([last]) == [last]
    other = _sheet(*_music(15, 40, 60), number=1, width=330)
    assert len(one_by_one([titled, other])) == 3
