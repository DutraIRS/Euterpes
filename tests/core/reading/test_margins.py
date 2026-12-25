"""The margins of the pages: running heads, feet and page numbers."""

from dataclasses import replace

import pytest

from euterpes.core.reading.margins import read_margins
from euterpes.core.reading.page import Box, Page, Stroke, Word
from euterpes.core.reading.staves import find_systems
from euterpes.core.reading.titles import footer_top, read_titles


def _word(text, left, bottom, size=11.0, italic=False, bold=False):
    font = "C059-" + ("Italic" if italic else "Bold" if bold else "Roman")
    mm = size * 25.4 / 72
    box = Box(left, bottom - 0.7 * mm, left + 0.45 * len(text) * mm, bottom)
    return Word(text, box, size, font, bold, italic)


def _right(text, bottom, **more):
    word = _word(text, 0, bottom, **more)
    return _word(text, 190 - word.box.width, bottom, **more)


def _middle(text, bottom, **more):
    word = _word(text, 0, bottom, **more)
    return _word(text, 105 - word.box.width / 2, bottom, **more)


def _laid(*pages):
    staff = tuple(
        Stroke("ML", ((20, 80 + n * 1.75), (190, 80 + n * 1.75)), width=0.18) for n in range(5)
    )
    made = [Page(n, 210, 297, (), tuple(words), strokes=staff) for n, words in enumerate(pages)]
    return [(page, find_systems(page)) for page in made]


def _margins(*pages):
    laid = _laid(*pages)
    return read_margins(laid, read_titles(*laid[0]))


TITLE = _middle("Song", 24, size=17.4, bold=True)


def _said(margins):
    return [(line.edge, line.pages, line.side, line.text) for line in margins.lines]


def test_a_single_pages_foot_is_what_stands_level_with_its_number():
    # The first line's letters hang lower than those beside it.
    foot = [_word("site", 20, 285.6, italic=True), _middle("Studies", 285), _right("16", 285)]
    margins = _margins([_right("Somebody", 12, italic=True), TITLE, *foot])
    assert (margins.first, margins.place, margins.on_first) == (16, "bottom-right", True)
    assert _said(margins) == [
        ("head", "all", "right", "Somebody"),
        ("foot", "all", "left", "site"),
        ("foot", "all", "center", "Studies"),
    ]
    assert [line.italic for line in margins.lines] == [True, True, False]


def test_figures_that_go_up_from_page_to_page_are_the_page_numbers():
    pages = [[TITLE], [_word("12", 20, 12)], [_right("13", 12)]]
    margins = _margins(*pages)
    assert (margins.first, margins.place, margins.on_first) == (11, "top-outer", False)
    assert _margins([TITLE], [_word("12", 20, 12)], [_right("20", 12)]) is None


def test_a_line_that_comes_again_is_of_every_page_and_one_of_the_later_is_theirs():
    head = _middle("Song (Nobody)", 12, italic=True)
    pages = [[head, TITLE], [head, _word("2", 20, 12)], [head, _word("3", 20, 12)]]
    assert _said(_margins(*pages)) == [("head", "all", "center", "Song (Nobody)")]
    pages[0] = [TITLE]
    assert _said(_margins(*pages)) == [("head", "later", "center", "Song (Nobody)")]


def test_a_line_level_with_a_page_number_is_the_running_head_of_its_page():
    # The name of each chapter: no two pages have the same.
    pages = [[TITLE], *([_middle(f"Chapter {n}", 12), _word(str(n), 20, 12)] for n in (2, 3))]
    assert _said(_margins(*pages)) == [("head", "later", "center", "Chapter 2")]


def test_the_titles_of_a_second_part_are_no_running_head():
    titles = [TITLE, _right("Composer", 36)]
    assert _margins(titles, titles) is None


def test_the_first_pages_footer_is_of_that_page_alone():
    foot = [_middle("Copyright", 270), _middle("Somewhere", 276)]
    assert _said(_margins([TITLE, *foot], [])) == [
        ("foot", "first", "center", "Copyright"),
        ("foot", "first", "center", "Somewhere"),
    ]


def test_what_a_program_says_of_itself_is_left_out():
    words = ["Music", "engraving", "by", "LilyPond", "2.24"]
    line = [_word(words[0], 40, 285)]
    for word in words[1:]:
        line.append(_word(word, line[-1].box.right + 1, 285))
    assert not _said(_margins([TITLE, *line, _right("4", 285)]))


def test_what_the_last_page_alone_prints_at_its_foot_is_of_that_page():
    first, last = _middle("Copyright", 280), _middle("Typeset", 280)
    pages = [[TITLE, first], [_word("2", 20, 12)], [_word("3", 20, 12), last]]
    assert _said(_margins(*pages)) == [
        ("foot", "first", "center", "Copyright"),
        ("foot", "last", "center", "Typeset"),
    ]


def test_the_only_number_of_two_pages_is_the_seconds():
    margins = _margins([TITLE], [_word("2", 20, 12)])
    assert (margins.first, margins.place, margins.on_first) == (1, "top-outer", False)
    assert _margins([TITLE], [_word("3", 20, 12)]) is None
    assert _margins([TITLE], [_word("2", 60, 12)]) is None


def test_a_line_keeps_where_it_stands_and_begins():
    """At an edge of the music or in the middle it needs no place of its own from side to side."""
    foot = [_word("Typeset", 20, 276), _word("two", 40, 280), _middle("three", 284)]
    foot += [_word("four", 130, 288), _right("five", 292)]
    lines = _margins([TITLE, *foot]).lines
    assert [(line.text, line.side, line.left) for line in lines] == [
        ("Typeset", "left", None),
        ("two", "left", 40),
        ("three", "center", None),
        ("four", "left", 130),
        ("five", "right", None),
    ]
    assert [round(line.base) for line in lines] == [275, 280, 284, 288, 292], (
        "its letters hang lower"
    )


def test_a_tall_sign_in_a_footers_row_does_not_put_it_out_of_the_footer():
    row = _word("Typeset", 20, 280)
    top, end = footer_top(*_laid([TITLE, row])[0]), row.box.right
    bar = replace(row, text="|", box=Box(end + 1, top - 0.3, end + 2, 280.4))
    assert [line.text for line in _margins([TITLE, row, bar]).lines] == ["Typeset |"]


def test_the_texts_of_one_row_keep_a_place_each():
    left = [_word("Mutopia", 34, 280, size=9, bold=True), _word("Project", 35, 284, 9, bold=True)]
    right = [_word("x" * 74, 58, 279.2, size=8), _word("free to all", 58, 283.2, size=8)]
    bars = [
        replace(_word("|", 47, y + 0.8, size=12), box=Box(47, y - 3, 47.5, y + 0.8))
        for y in (280, 284)
    ]
    lines = _margins([TITLE, *left, *right, *bars]).lines
    assert [(line.text, line.side, line.left) for line in lines] == [
        ("Mutopia", "left", 34),
        ("|", "left", 47),
        ("x" * 74, "left", 58),  # though it is in the middle of the page, by the way
        ("Project", "left", 35),
        ("|", "left", 47),
        ("free to all", "left", 58),
    ]
    first, bar, _, second, *_ = (line.base for line in lines)
    assert first == bar and second - first == pytest.approx(4)
    assert {line.pages for line in lines} == {"all"}


def test_texts_of_two_weights_are_joined_only_when_near():
    near, far = _word("Typeset", 20, 276, bold=True), _word("Typeset", 20, 282, bold=True)
    after = _word("by hand", near.box.right + 3, 276), _word("by hand", far.box.right + 5, 282)
    lines = _margins([TITLE, near, far, *after]).lines
    assert [line.text for line in lines] == ["Typeset by hand", "Typeset", "by hand"]


def test_two_texts_alike_on_the_first_page_are_not_of_every_page():
    foot = [_word("Typeset", 40, 280), _word("Typeset", 80, 280)]
    lines = _margins([TITLE, *foot], [_word("other", 30, 60)]).lines
    assert [(line.text, line.left, line.pages) for line in lines] == [
        ("Typeset", 40, "first"),
        ("Typeset", 80, "first"),
    ]


@pytest.mark.parametrize("address", ["www.hall.org", "http://hall.org/", "https://hall.org."])
def test_a_footer_begins_at_a_line_with_an_address_of_the_web(address):
    lines = _margins([TITLE, _word("See", 20, 276), _word(address, 40, 280), _word("too", 20, 284)])
    assert [line.text for line in lines.lines] == [address, "too"]


def test_a_line_just_off_an_edge_or_the_middle_begins_at_its_own_place():
    """As the text of a footer that is wider than the music and hangs over both its ends."""
    foot = [_word("Typeset", 17, 276), _word("in", 22, 280)]
    foot += [_word("beside", _middle("beside", 284).box.left + 2, 284)]
    near = _word("near", _middle("near", 288).box.left + 0.5, 288)
    lines = _margins([TITLE, *foot, near]).lines
    assert [line.text for line in lines if line.left is None] == ["near"]
    assert [line.left for line in lines[:2]] == [17, 22]
    assert lines[2].left == pytest.approx(foot[2].box.left)


def test_a_line_of_two_sizes_keeps_its_pieces():
    large, small = _word("Typeset", 40, 280, size=11), _word("www.", 55, 280, size=6)
    (line,) = _margins([TITLE, large, small]).lines
    assert [run.text for run in line.runs] == ["Typeset", "www."]
    assert line.runs[0].size > line.runs[1].size
    (line,) = _margins([TITLE, large, _word("here", 53.4, 280)]).lines
    assert line.runs == ()
