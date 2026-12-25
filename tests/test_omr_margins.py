"""What a scan's pages print in their margins: told page by page, and written once they are read."""

from dataclasses import replace
from xml.etree import ElementTree

import pytest

numpy = pytest.importorskip("numpy")
pytest.importorskip("cv2")

from euterpes import omr_worker  # noqa: E402
from euterpes.core.importers.musicxml import read_musicxml  # noqa: E402
from euterpes.omr_margins import say_lines, write_margins  # noqa: E402
from euterpes.omr_words import Header, Line, Staff  # noqa: E402
from tests.scanned_page import HEIGHT, LEFT, RIGHT, SPACE, WIDTH, ScannedPage  # noqa: E402


class _Page(ScannedPage):
    """A page that says its margins in a file of one bar."""

    def written(self, dpi=300.0):
        score = ElementTree.fromstring(
            "<score-partwise><defaults><scaling><millimeters>6.773</millimeters>"
            "<tenths>40</tenths></scaling></defaults><part-list><score-part id='P1'><part-name/>"
            "</score-part></part-list><part id='P1'><measure number='1'><attributes><divisions>1"
            "</divisions></attributes><note><pitch><step>C</step><octave>5</octave></pitch>"
            "<duration>4</duration><type>whole</type></note></measure></part></score-partwise>"
        )
        say_lines(score, self.lines, self.header, self.picture, self.layout(dpi))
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


@pytest.mark.parametrize("kind", ["dedication", "other"])
def test_a_line_over_the_title_that_later_pages_print_too_is_no_dedication(kind):
    """Alone on its page the running head is taken for one, with what stands under it."""
    first = _Page().word("Bach: Hall", 100, middle=WIDTH / 2).word("To Hal", 200, middle=WIDTH / 2)
    first.word("Hall in a hill", 400, middle=WIDTH / 2)
    first.header = Header(title="Hall in a hill", dedication="Bach: Hall To Hal")
    later = [_Page().word("Bach: Hall", 100, middle=WIDTH / 2) for _ in range(2)]
    for pages, left in ((later, "To Hal"), (later[:0], "Bach: Hall To Hal")):
        written = [page.written() for page in (first, *pages)]
        for words in ("Bach: Hall To Hal", "Bach: Hall"):
            credit = ElementTree.SubElement(written[0], "credit")
            ElementTree.SubElement(credit, "credit-type").text = kind
            ElementTree.SubElement(credit, "credit-words").text = words
        write_margins(written)
        credits = [
            credit.findtext("credit-words")
            for credit in written[0].findall("credit")
            if credit.findtext("credit-type") == kind
        ]
        assert credits == ([left] if pages else [left, "Bach: Hall"])
        head = read_musicxml(ElementTree.tostring(written[0])).head
        assert [(line.text, line.later_only) for line in head] == (
            [("Bach: Hall", False)] if pages else []
        )


def test_what_is_left_of_a_dedication_is_set_as_its_own_line():
    """It was set as the running head over it, the first of its lines."""
    first = _Page().word("Bach: Hall", 100, middle=WIDTH / 2)
    first.word("To Hal", 200, middle=WIDTH / 2, size=56).word("Hill", 400, middle=WIDTH / 2)
    first.header = Header(title="Hill", dedication="Bach: Hall To Hal")
    written = [
        page.written() for page in (first, _Page().word("Bach: Hall", 100, middle=WIDTH / 2))
    ]
    for look in ({"default-y": "1704", "font-style": "italic", "justify": "center"}, {}):
        credit = ElementTree.SubElement(written[0], "credit")
        ElementTree.SubElement(credit, "credit-type").text = "dedication"
        ElementTree.SubElement(credit, "credit-words", look).text = "Bach: Hall\nTo Hal"
    write_margins(written)
    look, plain = [
        credit.find("credit-words")
        for credit in written[0].findall("credit")
        if credit.findtext("credit-type") == "dedication"
    ]
    assert (look.text, plain.text, plain.attrib) == ("To Hal", "To Hal", {})
    assert set(look.attrib) == {"default-y", "font-size"}
    assert float(look.get("default-y")) == pytest.approx((HEIGHT - 200) * 10 / SPACE, abs=1)
    assert float(look.get("font-size")) == pytest.approx(56 * 72 / 300, abs=0.5)


def test_a_page_number_is_no_part_of_a_catalogue_number():
    """The 7 beside *Op. 7*: what one letter says is not told by the letters around it."""
    first = _Page().word("7", 3300, right=RIGHT).word("Hill", 400, middle=WIDTH / 2)
    first.word("7", 200, left=LEFT)
    first.header = Header(title="Hill", opus="Op. 7", composer="Hal Hall (1801)")
    _said, _pages, score = _read(first, _Page().word("8", 200, right=RIGHT))
    assert score.first_page == 7


def _with_a_margin(score, top, distance):
    page = ElementTree.fromstring(
        f"<page-layout><page-margins><top-margin>{top}</top-margin>"
        "<bottom-margin>63</bottom-margin></page-margins></page-layout>"
    )
    score.find("defaults").append(page)
    printed = ElementTree.fromstring(
        "<print><system-layout><top-system-distance>"
        f"{distance}</top-system-distance></system-layout></print>"
    )
    score.find("part/measure").insert(0, printed)
    return score


@pytest.mark.parametrize(
    ("head", "number", "foot", "top"),
    [
        (100, None, None, 100 - 0.74 * 44),  # a running head, over the number's height
        (None, 150, None, 150 - 0.76 * 44),  # a number alone
        (100, 150, None, 100 - 0.74 * 44),
        (None, None, 3300, None),  # the number under the music: the margin stays
        (1700, None, None, None),  # words between the lines of music are no head
    ],
)
def test_the_top_margin_ends_where_what_heads_the_pages_begins(head, number, foot, top):
    """The later pages tell it: the first has its titles. Its own music stays where it is."""
    pages = [_Page("Hill").word("Hill", 400, middle=WIDTH / 2), _Page(), _Page()]
    for at, page in enumerate(pages[1:], 2):
        for base, text in ((head, "Hall"), (number, str(at)), (foot, str(at))):
            if base is not None:
                side = {"middle": WIDTH / 2} if text == "Hall" else {"right": RIGHT}
                page.word(text, base, **side)
    written = [page.written() for page in pages]
    write_margins([_with_a_margin(written[0], 59, 241), *written[1:]])
    margin = float(written[0].findtext("defaults/page-layout/page-margins/top-margin"))
    system = "part/measure/print/system-layout/top-system-distance"
    assert margin + float(written[0].findtext(system)) == pytest.approx(300)
    assert margin == pytest.approx(59 if top is None else top * 10 / SPACE, abs=0.6)


@pytest.mark.parametrize(
    ("feet", "end"),
    [
        ({"Copyright": 3300}, 3300 + 0.2 * 44),  # as low as its letters hang
        ({"Copyright": 3300, "Hall": 3390}, 3390),  # lower than the margin of a page without one
        ({}, None),
        ({"1": 3390}, None),  # a page number has a place of its own there
    ],
)
def test_the_bottom_margin_ends_where_the_lowest_footer_does(feet, end):
    page = _Page("Hill").word("Hill", 400, middle=WIDTH / 2)
    for text, base in feet.items():
        page.word(text, base, middle=WIDTH / 2)
    written = [_with_a_margin(page.written(), 59, 241)]
    write_margins(written)
    margin = float(written[0].findtext("defaults/page-layout/page-margins/bottom-margin"))
    assert margin == pytest.approx(63 if end is None else (HEIGHT - end) * 10 / SPACE, abs=0.6)


def test_a_line_under_the_music_moves_no_top_margin():
    pages = [_Page("Hill").word("Hill", 400, middle=WIDTH / 2), _Page(), _Page()]
    written = [page.word("Hall", 3300, middle=WIDTH / 2).written() for page in pages]
    write_margins([_with_a_margin(written[0], 59, 241), *written[1:]])
    assert _foot(read_musicxml(ElementTree.tostring(written[0]))) == [("Hall", "center")]
    assert written[0].findtext("defaults/page-layout/page-margins/top-margin") == "59"


def test_music_over_the_heads_of_other_pages_begins_the_pages(monkeypatch):
    """Such as a page with no title and no number, its music at the top."""
    pages = [_Page("Hill").word("Hill", 400, middle=WIDTH / 2), _Page(), _Page()]
    for at, page in enumerate(pages[1:], 2):
        page.word(str(at), 300, right=RIGHT)
    layout = _Page.layout
    monkeypatch.setattr(
        _Page,
        "layout",
        lambda self, dpi: (
            replace(layout(self, dpi), lines=[[Staff(LEFT, 90, RIGHT, 170)]])
            if self is pages[0]
            else layout(self, dpi)
        ),
    )
    pages[0].lines, pages[0].header = [], None
    written = [page.written() for page in pages]
    write_margins([_with_a_margin(written[0], 59, 241), *written[1:]])
    margin = float(written[0].findtext("defaults/page-layout/page-margins/top-margin"))
    assert margin == pytest.approx(45)


def test_a_title_or_music_over_the_heads_begins_the_pages():
    titled = _Page("Hill").word("Hill", 60, middle=WIDTH / 2)
    later = _Page().word("2", 150, left=LEFT)
    written = [page.written() for page in (titled, later)]
    write_margins([_with_a_margin(written[0], 59, 241), written[1]])
    margin = float(written[0].findtext("defaults/page-layout/page-margins/top-margin"))
    assert margin == pytest.approx((60 - 0.74 * 44) * 10 / SPACE, abs=0.6)


def test_a_page_without_a_title_has_no_running_head_over_it():
    first = _Page().word("Hal Hall", 200, right=RIGHT)
    first.header = Header(composer="Hal Hall")
    _said, _pages, score = _read(first, _Page().word("Hal Hall", 200, right=RIGHT))
    assert not score.head


def test_a_later_pages_words_elsewhere_leave_a_dedication_alone():
    first = _Page().word("To Hal", 100, middle=WIDTH / 2).word("Hill", 400, middle=WIDTH / 2)
    first.header = Header(title="Hill", dedication="To Hal")
    written = [page.written() for page in (first, _Page().word("To Hal", 3300, left=LEFT))]
    credit = ElementTree.SubElement(written[0], "credit")
    ElementTree.SubElement(credit, "credit-type").text = "dedication"
    ElementTree.SubElement(credit, "credit-words").text = "To Hal"
    write_margins(written)
    assert credit in list(written[0])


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
