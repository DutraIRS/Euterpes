"""The margins of the pages: running heads, feet and page numbers."""

from euterpes.core.reading.margins import read_margins
from euterpes.core.reading.page import Box, Page, Stroke, Word
from euterpes.core.reading.staves import find_systems
from euterpes.core.reading.titles import read_titles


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


def _margins(*pages):
    staff = tuple(
        Stroke("ML", ((20, 80 + n * 1.75), (190, 80 + n * 1.75)), width=0.18) for n in range(5)
    )
    made = [Page(n, 210, 297, (), tuple(words), strokes=staff) for n, words in enumerate(pages)]
    laid = [(page, find_systems(page)) for page in made]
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
