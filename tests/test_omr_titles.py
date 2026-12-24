"""How a scanned page's titles are printed: measured from their ink, and written as credits."""

from dataclasses import fields, replace
from xml.etree import ElementTree

import pytest

numpy = pytest.importorskip("numpy")
pytest.importorskip("cv2")

from euterpes.core.engraving import LayoutOptions, layout_score  # noqa: E402
from euterpes.core.importers.musicxml import read_musicxml  # noqa: E402
from euterpes.core.model import FieldLook  # noqa: E402
from euterpes.core.page_scale import POINT_MM  # noqa: E402
from euterpes.omr_geometry import PageLayout, write_layout  # noqa: E402
from euterpes.omr_titles import printed, titles_printed, write_titles  # noqa: E402
from euterpes.omr_words import Header, Line, Staff  # noqa: E402

BASE, LEFT = 200, 100
SPACE = 20.0


def _page(text, size=80.0, stroke=0.1, lean=0.0, base=BASE, page=None):
    """A page with a stem for each letter, as high as the letter and leaning if asked."""
    page = numpy.full((900, 1600), 255, numpy.uint8) if page is None else page
    wide = round(stroke * size)
    x = LEFT
    for letter in text:
        rise = {**dict.fromkeys("123", 0.71), **dict.fromkeys("ABCDHLNQSdhl()", 0.74), "t": 0.62}
        high, low = rise.get(letter, 0.48) * size, size * (0.2 if letter in "gpqQ()" else 0.0)
        if letter != " ":
            for y in range(round(base - high), round(base + low)):
                at = round(x + (base - y) * numpy.tan(numpy.radians(lean)))
                page[y, at : at + wide] = 0
        x += round(0.5 * size)
    return page, Line(text, LEFT - 4, base - 0.8 * size, x, base + 0.25 * size)


@pytest.mark.parametrize(
    "text",
    [
        "Hall",
        "in a man",
        "Chapped",
        "gap hop",
        "123",
        "No. 1",
        "Qua",
        "a 1213",
        "Statt Hut",
        "hall doll",
        "(annum) man (nemo)",
    ],
)
@pytest.mark.parametrize("size", [44.0, 80.0])
def test_a_line_is_measured_by_the_letters_that_stand_on_it(text, size):
    found = printed(*_page(text, size))
    assert found.base == pytest.approx(BASE, abs=1)
    assert found.size == pytest.approx(size, rel=0.04)


def test_an_accent_over_one_capital_does_not_make_the_words_larger():
    page, line = _page("Hall Aha Lad")
    page[round(BASE - 0.88 * 80) : round(BASE - 0.74 * 80), LEFT : LEFT + 8] = 0
    assert printed(page, line).size == pytest.approx(80, rel=0.04)


def test_what_runs_into_the_words_from_outside_is_no_letter_of_them():
    """The end of a stem over them, and a staff line under them that the box of the words cuts."""
    page, line = _page("Hall")
    page[: BASE - 62, LEFT + 60 : LEFT + 68] = 0
    page[BASE + 20 :, LEFT : LEFT + 160] = 0
    found = printed(page, line)
    assert (found.size, found.base) == pytest.approx((80, BASE), rel=0.04)
    assert not found.bold


def test_stems_that_end_on_the_line_of_the_words_say_nothing_of_their_size():
    page, line = _page("Ha")
    for x in range(LEFT + 90, LEFT + 160, 12):
        page[:BASE, x : x + 5] = 0
    assert printed(page, replace(line, right=LEFT + 170)).size == pytest.approx(80, rel=0.04)


def test_letters_with_uneven_feet_stand_on_the_middle_of_them():
    page, line = _page("Hallha")
    page[BASE - 2 : BASE, LEFT : LEFT + 8] = 255
    page[BASE : BASE + 1, LEFT + 200 : LEFT + 208] = 0
    assert printed(page, line).base == pytest.approx(BASE, abs=1)


@pytest.mark.parametrize(("stroke", "bold"), [(0.09, False), (0.11, False), (0.15, True)])
def test_wide_strokes_are_bold(stroke, bold):
    assert printed(*_page("Hall and man", stroke=stroke)).bold is bold


def test_thin_serifs_across_wide_strokes_leave_them_bold():
    page, line = _page("Hall and man", stroke=0.15)
    for x in range(LEFT, LEFT + 480, 40):
        page[BASE - 3 : BASE, x - 8 : x + 20] = 0
    assert printed(page, line).bold


def test_long_thin_strokes_across_do_not_make_letters_bold():
    page, line = _page("HHHH")
    for x in range(LEFT, LEFT + 160, 40):
        for y in (BASE - 38, BASE - 23, BASE - 8):
            page[y : y + 8, x : x + 34] = 0
    assert not printed(page, line).bold


@pytest.mark.parametrize(("lean", "italic"), [(0, False), (3, False), (12, True), (17, True)])
def test_letters_that_lean_are_italics(lean, italic):
    assert printed(*_page("Hall and man", lean=lean)).italic is italic


def test_figures_alone_say_nothing_of_leaning():
    assert not printed(*_page("123", lean=14)).italic


def test_an_empty_line_says_nothing():
    page = numpy.full((900, 1600), 255, numpy.uint8)
    assert printed(page, Line("Hall", 100, 100, 300, 180)) is None
    assert printed(page, Line("Hall", 100, 100, 103, 102)) is None


def _score():
    return ElementTree.fromstring(
        "<score-partwise><work><work-title>Hall</work-title></work>"
        "<identification><creator type='composer'>Bach</creator></identification>"
        "<defaults/><part-list/><part id='P1'/></score-partwise>"
    )


def _written(header, *lines, page, dpi=300.0):
    score = _score()
    staff = Staff(100, 1500, 700, 780)
    layout = PageLayout(1600, 900, dpi, SPACE, [[staff]], [[]])
    write_titles(score, titles_printed(header, lines, page, layout), layout)
    return score, {
        credit.findtext("credit-type"): credit.find("credit-words").attrib
        for credit in score.findall("credit")
    }


def test_each_field_is_written_with_its_size_its_line_and_its_style():
    page, title = _page("Hall", size=105.0, stroke=0.15)
    page, composer = _page("Bach", size=43.0, lean=14, base=400, page=page)
    header = Header(title="Hall", composer="Bach", poet="Heine")
    score, said = _written(header, composer, title, page=page)
    assert set(said) == {"title", "composer"}, "nothing on the page says the poet"
    assert said["title"]["font-weight"] == "bold" and "font-style" not in said["title"]
    assert said["composer"]["font-style"] == "italic" and "font-weight" not in said["composer"]
    points = {name: float(style["font-size"]) for name, style in said.items()}
    assert points["title"] == pytest.approx(105 * 72 / 300, rel=0.03), "between two steps: as is"
    assert points["composer"] == pytest.approx(2.2 * SPACE * 72 / 300, abs=0.01), "about a step"
    heights = {name: float(style["default-y"]) for name, style in said.items()}
    assert heights["title"] == pytest.approx((900 - 200) * 10 / SPACE, abs=1)
    assert heights["composer"] == pytest.approx((900 - 400) * 10 / SPACE, abs=1)
    tags = [child.tag for child in score]
    assert tags.index("defaults") < tags.index("credit") < tags.index("part-list")


@pytest.mark.parametrize(("left", "align"), [(100, "left"), (400, "right"), (250, "center")])
def test_a_field_on_two_lines_is_set_line_by_line(left, align):
    """A name and its years, each line read by itself, along one side or around one middle."""
    page, name = _page("Hall and Hilda Hall", size=60.0, stroke=0.15, base=200)
    page, years = _page("(1213)", size=60.0, base=300, page=page)
    page[230:330] = numpy.roll(page[230:330], left - LEFT, axis=1)
    years = replace(years, left=left, right=left + 300)
    name = replace(name, left=100, right=700)
    header = Header(composer="Hall and Hilda Hall (1213)")
    score, said = _written(header, years, name, page=page)
    assert set(said) == {"composer"}
    assert (said["composer"]["justify"], said["composer"]["font-weight"]) == (align, "bold")
    first, second = score.findall("credit/credit-words")
    assert (first.text, second.text) == ("Hall and Hilda Hall", "\n(1213)")
    assert second.get("font-weight") is None, "the years are not bold as the name is"
    assert second.get("font-size") == first.get("font-size")
    height = float(said["composer"]["default-y"])
    assert height == pytest.approx((900 - 200) * 10 / SPACE, abs=1)
    page, beside = _page("(1213)", size=60.0, base=200, page=page)
    beside = replace(beside, left=1000, right=1200)
    _same, said = _written(header, name, beside, page=page)
    assert "justify" not in said["composer"], "one line, read in two"


@pytest.mark.parametrize(("size", "alone"), [(60.0, 1), (57.5, 1), (44.0, 2)])
def test_lines_set_alike_are_said_together(size, alone):
    page, name = _page("Hall and Hilda Hall", size=60.0, base=200)
    page, years = _page("(1213)", size=size, base=300, page=page)
    header = Header(composer="Hall and Hilda Hall (1213)")
    score, _said = _written(header, name, years, page=page)
    words = score.findall("credit/credit-words")
    assert len(words) == alone
    assert "".join(each.text for each in words) == "Hall and Hilda Hall\n(1213)"
    if alone == 2:
        sizes = [float(each.get("font-size")) for each in words]
        assert sizes[1] / sizes[0] == pytest.approx(44 / 60, abs=0.03)


def test_a_line_whose_letters_cannot_be_told_is_set_as_the_one_over_it():
    page, name = _page("Hall and Hilda Hall", size=60.0, base=200)
    years = Line("(1213)", 100, 260, 400, 310)  # read, but nothing is seen there
    page, land = _page("Hanau", size=44.0, base=400, page=page)
    header = Header(composer="Hall and Hilda Hall (1213) Hanau")
    score, _said = _written(header, name, years, land, page=page)
    words = score.findall("credit/credit-words")
    assert [each.text for each in words] == ["Hall and Hilda Hall", "\n(1213)", "\nHanau"]
    sizes = [each.get("font-size") for each in words]
    assert sizes[0] == sizes[1] != sizes[2]


def test_a_line_that_says_a_field_is_not_joined_with_one_of_its_words_further_down():
    page, name = _page("Hall and Hilda Hall", size=60.0, base=200)
    page, other = _page("Hall", size=60.0, base=300, page=page)
    _score, said = _written(Header(composer="Hall and Hilda Hall"), name, other, page=page)
    assert "justify" not in said["composer"]


def test_a_field_read_with_another_letter_is_found_and_other_words_are_not():
    page, line = _page("Hall and man")
    _, said = _written(Header(title="Hall and rnan"), line, page=page)
    assert "title" in said
    _, said = _written(Header(title="Something else"), line, page=page)
    assert set(said) == {"other"}, "whose they are is settled later"
    page, line = _page("12 7")
    _, said = _written(Header(title="Something else"), line, page=page)
    assert not said, "a number is no title"


@pytest.mark.parametrize(
    "name",
    [each.name for each in fields(Header) if each.name != "instruction"],
)
def test_every_field_of_a_header_is_looked_for(name):
    page, line = _page("Hall")
    _, said = _written(Header(**{name: "Hall"}), line, page=page)
    assert set(said) == {name}


def test_words_under_the_first_line_of_music_are_no_title():
    page, line = _page("Hall", base=850)
    _, said = _written(Header(title="Hall"), line, page=page)
    assert not said


def test_a_page_of_no_known_size_says_nothing():
    page, line = _page("Hall")
    _, said = _written(Header(title="Hall"), line, page=page, dpi=None)
    assert not said


@pytest.mark.parametrize("base", [300, 130])
def test_the_titles_of_a_scan_are_read_as_printed(base):
    """All the way: a bold title at LilyPond's size, and a plain one larger and lower down.

    The higher of the titles begins over the margin a page would have without it.
    """
    note = (
        "<note><pitch><step>C</step><octave>5</octave></pitch>"
        "<duration>4</duration><type>whole</type></note>"
    )
    score = _score()
    part = score.find("part")
    part.append(
        ElementTree.fromstring(
            f"<measure number='1'><attributes><divisions>1</divisions></attributes>{note}</measure>"
        )
    )
    layout = PageLayout(1600, 900, 300.0, SPACE, [[Staff(100, 1500, 700, 780)]], [[1500.0]])
    page, title = _page("Hall", size=70.6, stroke=0.15, base=base)
    page, composer = _page("Bach", size=55.0, base=base + 200, page=page)
    header = Header(title="Hall", composer="Bach")
    found = titles_printed(header, [title, composer], page, layout)
    layout = replace(layout, head=found["title", "Hall"].top)
    write_layout(score, layout, [[(0, (300.0, 300.0))]], True)
    write_titles(score, found, layout)
    read = read_musicxml(ElementTree.tostring(score))
    assert read.header_look("title") == FieldLook(4.0, bold=True)
    look = read.header_look("composer")
    assert (look.steps, look.bold) == (2.0, False)
    assert look.lower == pytest.approx(200 / SPACE - 3.5, abs=0.1)
    header_drawn = layout_score(read, LayoutOptions(width=90.0)).header
    drawn = next(each for each in header_drawn if each.text == "Hall")
    engraved = read.margins_mm[0] + drawn.y * read.staff_size * POINT_MM / 4
    assert engraved == pytest.approx(base * 25.4 / 300, abs=0.2)
