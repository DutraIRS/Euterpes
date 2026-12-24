"""What a scan's pages print in their margins: told page by page, and written once they are read."""

from xml.etree import ElementTree

import pytest

numpy = pytest.importorskip("numpy")
pytest.importorskip("cv2")

from euterpes import omr_worker  # noqa: E402
from euterpes.core.importers.musicxml import read_musicxml  # noqa: E402
from euterpes.omr_geometry import PageLayout  # noqa: E402
from euterpes.omr_margins import say_lines, write_margins  # noqa: E402
from euterpes.omr_words import Header, Line, Staff  # noqa: E402

SPACE = 20.0
WIDTH, HEIGHT = 2480, 3508
LEFT, RIGHT = 200, 2280
SIZE = 44.0  # LilyPond's text beside such staves


class _Page:
    """A page with words drawn as stems: as high as capitals, and as many as their letters."""

    def __init__(self, title: str = ""):
        self.picture = numpy.full((HEIGHT, WIDTH), 255, numpy.uint8)
        self.lines: list[Line] = []
        self.header = Header(title=title) if title else None

    def word(self, text, base, left=None, right=None, middle=None, said=None, sure=1.0):
        """Words drawn, a letter each half a size; ``said`` is what was read of them."""
        step = SIZE / 2
        wide = step * len(text)
        if right is not None:
            left = right - wide
        elif middle is not None:
            left = middle - wide / 2
        places = []
        for at, letter in enumerate(text):
            x = round(left + at * step)
            if letter != " ":
                self.picture[round(base - 0.74 * SIZE) : base, x : x + 4] = 0
                places.append((float(x), x + step))
        said = said or text
        known = tuple(places) if len(said.replace(" ", "")) == len(places) else ()
        box = left - 2, base - 0.8 * SIZE, left + wide, base + 0.2 * SIZE
        self.lines.append(Line(said, *box, sure, places=known))
        return self

    def written(self, dpi=300.0):
        score = ElementTree.fromstring(
            "<score-partwise><defaults><scaling><millimeters>6.773</millimeters>"
            "<tenths>40</tenths></scaling></defaults><part-list><score-part id='P1'><part-name/>"
            "</score-part></part-list><part id='P1'><measure number='1'><attributes><divisions>1"
            "</divisions></attributes><note><pitch><step>C</step><octave>5</octave></pitch>"
            "<duration>4</duration><type>whole</type></note></measure></part></score-partwise>"
        )
        lines = [[Staff(LEFT, top, RIGHT, top + 80)] for top in (600, 1600, 2800)]
        layout = PageLayout(WIDTH, HEIGHT, dpi, SPACE, lines, [[], [], []])
        say_lines(score, self.lines, self.header, self.picture, layout)
        return score


def _read(*pages, dpi=300.0):
    written = [page.written(dpi) for page in pages]
    said = write_margins(written)
    return said, written, read_musicxml(ElementTree.tostring(written[0]))


def _foot(score):
    return [(line.text, line.side) for line in score.footer]


def test_a_footer_is_written_with_its_side_and_its_size():
    said, _pages, score = _read(
        _Page().word("Copyright HIL", 3300, middle=WIDTH / 2).word("Hall", 3300, right=RIGHT)
    )
    assert said
    assert _foot(score) == [("Copyright HIL", "center"), ("Hall", "right")]
    assert all(line.size == 0 for line in score.footer)


def test_what_stands_only_in_the_margin_of_one_page_is_not_theirs():
    """A rest of a verse, or words to the player, are no footer."""
    _said, _pages, score = _read(_Page().word("Hall and hill", 3100, left=500), _Page())
    assert not score.footer and not score.head


def test_a_plate_number_stands_under_every_page_though_it_is_read_otherwise_once():
    plate = _Page().word("H.H. 1234", 3300, middle=WIDTH / 2, sure=0.8)
    odd = _Page().word("H.H. 1234", 3302, middle=WIDTH / 2, said="H.N. 1234", sure=0.9)
    for pages, text in (((plate, odd), "H.N. 1234"), ((plate, odd, plate), "H.H. 1234")):
        _said, _pages, score = _read(*pages)
        assert {said for said, _side in _foot(score)} == {text}


def test_lines_with_other_figures_are_not_one_line():
    first = _Page().word("Hall Hall Hall Hall 12", 3300, middle=WIDTH / 2)
    second = _Page().word("Hall Hall Hall Hall 13", 3300, middle=WIDTH / 2)
    _said, _pages, score = _read(first, second)
    assert not score.footer


def test_the_pages_are_numbered_as_their_figures_say():
    pages = [
        _Page().word("Hall", 200, middle=WIDTH / 2),
        _Page().word("6", 200, left=LEFT).word("Hall", 200, middle=WIDTH / 2),
        _Page().word("7", 200, right=RIGHT).word("Hall", 200, middle=WIDTH / 2),
    ]
    _said, _pages, score = _read(*pages)
    assert (score.first_page, score.page_number_place) == (5, "top-outer")
    assert score.first_page_numbered is False
    assert [line.text for line in score.head] == ["Hall"]


def test_a_running_head_stands_over_the_title():
    """The titles of a file with a part for each player come again at their place: not theirs."""
    pages = [
        _Page("Hall in a hill").word("Hall in a hill", 400, middle=WIDTH / 2),
        _Page().word("Bach: Hall", 200, middle=WIDTH / 2).word("Hall in a hill", 400, left=LEFT),
        _Page().word("Bach: Hall", 200, middle=WIDTH / 2).word("Hall in a hill", 400, left=LEFT),
    ]
    _said, _pages, score = _read(*pages)
    assert [(line.text, line.later_only) for line in score.head] == [("Bach: Hall", True)]


def test_what_a_library_stamped_on_the_pages_is_left_out():
    pages = [_Page().word("Digitized by Hall", 3300, middle=WIDTH / 2) for _ in range(2)]
    _said, _pages, score = _read(*pages)
    assert not score.footer


def test_a_page_read_alone_has_its_foot_and_its_number_in_the_file(tmp_path):
    page = _Page().word("Copyright Hall", 3300, left=LEFT).word("7", 3300, right=RIGHT)
    foot, number = page.lines
    found = omr_worker.PageFound(
        lines=[[Staff(LEFT, top, RIGHT, top + 80)] for top in (600, 1600, 2800)],
        size=(WIDTH, HEIGHT),
        dpi=300.0,
        space=SPACE,
        signs=[foot],
        numbers=[number],
        beams=(SPACE, page.picture),
    )
    score = _Page().written(dpi=None)
    for name, change in omr_worker._changes_in(score, found):
        if name in ("layout", "page number"):
            change(score)
    file = tmp_path / "page.musicxml"
    ElementTree.ElementTree(score).write(file)
    omr_worker._join([str(file)], tmp_path / "all.musicxml")
    read = read_musicxml((tmp_path / "all.musicxml").read_bytes())
    assert _foot(read) == [("Copyright Hall", "left")]
    assert (read.first_page, read.page_number_place) == (7, "bottom-outer")
    assert read.first_page_numbered


def test_nothing_of_it_is_left_in_the_file():
    said, pages, _score = _read(_Page().word("Copyright", 3300, left=LEFT), _Page())
    assert said
    assert not any("euterpes-page-lines" in ElementTree.tostring(page, "unicode") for page in pages)


def test_a_sheet_of_unknown_size_says_nothing():
    said, _pages, score = _read(_Page().word("Copyright", 3300, left=LEFT), dpi=None)
    assert not said and not score.footer


def test_words_whose_letters_were_not_placed_share_their_line():
    page = _Page().word("Copyright of Hall", 3300, left=LEFT)
    page.lines = [
        Line(line.text, line.left, line.top, line.right, line.bottom) for line in page.lines
    ]
    _said, _pages, score = _read(page)
    assert _foot(score) == [("Copyright of Hall", "left")]
