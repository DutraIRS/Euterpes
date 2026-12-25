"""What is printed on a scanned page, its words and staff lines, on drawn letters."""

import pytest

numpy = pytest.importorskip("numpy")
pytest.importorskip("cv2")

from euterpes.omr_page import printed_page, without_signs  # noqa: E402
from euterpes.omr_words import Line, Staff  # noqa: E402

DPI = 254.0  # ten pixels a millimetre
EM = 100
WIDE = 40


def _page():
    return numpy.full((1000, 2000), 255, numpy.uint8)


def _write(page, text, left, foot=500, stroke=10, gaps=None):
    """Letters as frames of two upright strokes, tall or low, and what a reader says of them."""
    x, places = left, []
    for at, letter in enumerate(text):
        x += (gaps or {}).get(at, 5)
        if letter == " ":
            x += 25
            continue
        width = 20 if letter == "-" else WIDE
        if letter == "-":
            page[foot - 25 : foot - 20, x : x + width] = 0
        else:
            top = foot - (74 if letter in "bdhklT0123456789" else 49)
            page[top:foot, x : x + stroke] = page[top:foot, x + width - stroke : x + width] = 0
            page[foot - 5 : foot, x : x + width] = 0
        places.append((float(x), float(x + width)))
        x += width
    return Line(text, left, foot - 90, x, foot + 20, 0.9, places=tuple(places))


def _words(page, *lines, dpi=DPI):
    return printed_page(0, page, dpi, lines, []).page.words


def test_each_word_has_its_own_place_in_millimetres():
    page = _page()
    first, second = _words(page, _write(page, "ha one", 100))
    assert (first.text, second.text) == ("ha", "one")
    assert first.box.left == pytest.approx(10.5, abs=0.05)
    assert first.box.right == pytest.approx(19.0, abs=0.05)
    assert (first.box.top, first.box.bottom) == pytest.approx((42.6, 50.0), abs=0.05)
    assert second.box.top == pytest.approx(45.1, abs=0.05)  # it has low letters alone


def test_a_page_is_as_large_as_its_picture_and_300_dots_an_inch_where_that_says_none():
    known, unknown = (printed_page(3, _page(), dpi, [], []).page for dpi in (DPI, None))
    assert (known.number, known.width, known.height) == (3, 200, 100)
    assert unknown.width == pytest.approx(2000 / 300 * 25.4)


@pytest.mark.parametrize("text", ["hand", "one", "aha one"])
def test_the_size_of_the_font_is_told_by_tall_letters_and_by_low_ones(text):
    page = _page()
    sizes = [word.size for word in _words(page, _write(page, text, 100))]
    assert sizes == pytest.approx([EM / 254 * 72] * len(sizes), rel=0.02)


def _with_places(line, places):
    return Line(line.text, line.left, line.top, line.right, line.bottom, places=tuple(places))


def test_a_low_letter_that_takes_in_a_tall_one_does_not_make_the_font_larger():
    page = _page()
    line = _write(page, "ah", 100)
    (left, right), tall = line.places
    (word,) = _words(page, _with_places(line, [(left, right + 25), tall]))
    assert word.size == pytest.approx(EM / 254 * 72, rel=0.02)


def test_the_tail_of_the_letter_beside_does_not_make_the_font_larger():
    page = _page()
    line = _write(page, "hhh", 100)
    page[500:518, int(line.places[1][0]) : int(line.places[2][1])] = 0
    (word,) = _words(page, line)
    assert word.size == pytest.approx(EM / 254 * 72, rel=0.02)


def test_a_face_with_wide_strokes_is_bold():
    page = _page()
    lines = _write(page, "one", 100), _write(page, "one", 600, stroke=16)
    assert [word.bold for word in _words(page, *lines)] == [False, True]


def test_syllables_and_the_hyphen_between_them_are_three_words_where_room_is_seen():
    page = _page()
    apart = _write(page, "one-one", 100, gaps={3: 12, 4: 12})
    close = _write(page, "one-one", 900, gaps={3: 2, 4: 2})
    assert [word.text for word in _words(page, apart, close)] == ["one", "-", "one", "one-one"]


def test_two_years_are_one_word():
    page = _page()
    years = _write(page, "1658-1695", 100, gaps={4: 12, 5: 12})
    assert [word.text for word in _words(page, years)] == ["1658-1695"]


def test_letters_whose_places_the_reader_does_not_say_share_the_line():
    page = _page()
    line = Line("ab cd", 100, 400, 200, 500, 0.9)
    assert [(word.text, word.box.left, word.box.right) for word in _words(page, line)] == [
        ("ab", 10, 14),
        ("cd", 16, 20),
    ]


def test_what_the_reader_is_not_sure_of_is_no_word():
    assert not _words(_page(), Line("ab", 100, 400, 200, 500, 0.4))
    assert not _words(_page(), Line(" ", 100, 400, 200, 500, 0.9))


def test_the_staff_lines_keep_their_groups():
    staff = [[(100.0, 100.0 + 20 * index), (900.0, 110.0 + 20 * index)] for index in range(5)]
    printed = printed_page(0, _page(), DPI, [], [[staff, staff], [staff]])
    assert [len(line) for line in printed.staves] == [2, 1]
    assert printed.staves[0][1][4] == ((10.0, 18.0), (90.0, 19.0))


def test_a_head_or_what_stands_on_a_staff_is_no_letter():
    staff = Staff(100, 200, 900, 280)
    note, flat, voice = (
        Line("P", 500, 100, 530, 170),
        Line("b", 200, 220, 215, 260),
        Line("S", 50, 220, 70, 250),
    )
    beside = Line("7", 300, 100, 320, 130)
    kept = without_signs([note, flat, voice, beside], [staff], [(500, 150, 530, 168)])
    assert kept == [voice, beside]
