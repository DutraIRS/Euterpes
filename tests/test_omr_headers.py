"""The header of a scan's first page, told by where its lines stand."""

import pytest

numpy = pytest.importorskip("numpy")
pytest.importorskip("cv2")

from euterpes.omr_headers import header_by_place  # noqa: E402
from euterpes.omr_words import Header  # noqa: E402
from tests.scanned_page import LEFT, RIGHT, WIDTH, ScannedPage  # noqa: E402

MIDDLE = WIDTH / 2


def _titled():
    return ScannedPage().word("Hall in a hill", 200, middle=MIDDLE, size=80)


def _header(page, said=None, dpi=300.0):
    return header_by_place(said or Header(), page.lines, page.picture, page.layout(dpi))


def test_the_lines_are_fields_by_their_rows_and_sides():
    page = (
        _titled()
        .word("To Hal", 80, middle=MIDDLE)
        .word("A dance", 280, middle=MIDDLE, size=56)
        .word("Tilda Bell", 370, left=LEFT)
        .word("Flute", 370, left=800)
        .word("Bill Hall", 370, right=RIGHT)
        .word("(1801-1877)", 430, right=RIGHT)
        .word("8.7. 8.7. 8 8.7.", 430, left=LEFT)
        .word("Op. 3", 500, right=RIGHT)
    )
    assert _header(page) == Header(
        title="Hall in a hill",
        dedication="To Hal",
        subtitle="A dance",
        poet="Tilda Bell",
        instrument="Flute",
        composer="Bill Hall (1801-1877)",
        meter="8.7. 8.7. 8 8.7.",
        opus="Op. 3",
    )


def test_a_tempo_is_neither_the_title_nor_another_field():
    """It may be printed larger than all else; the words tell it, and it instructs."""
    page = _titled().word("Bill Hall", 370, right=RIGHT).word("Andante", 370, left=LEFT)
    said = Header(title="Andante = 63", dedication="Hall in a hill", subtitle="Old air")
    got = _header(page, said)
    assert got == Header(title="Hall in a hill", composer="Bill Hall", instruction="Andante")


def test_a_page_whose_title_would_be_a_tempo_keeps_what_its_words_say():
    page = ScannedPage().word("Andante", 200, middle=MIDDLE, size=80)
    said = Header(instruction="Andante")
    assert _header(page, said) is said


def test_a_page_without_a_title_or_of_unknown_size_keeps_what_its_words_say():
    said = Header(piece="1. Aria")
    assert _header(ScannedPage().word("1. Aria", 560, left=LEFT), said) is said
    assert _header(_titled(), said, dpi=None) is said


def test_what_stands_beside_the_same_title_is_kept_beside_it():
    page = _titled().word("Aria", 560, left=LEFT).word("Hall", 370, right=RIGHT)
    said = Header("Hall in a hill", "Lento", instruction="dolce\nHall", piece="Aria", poet="Bell")
    got = _header(page, said)
    assert got == Header(
        "Hall in a hill", composer="Hall", instruction="Lento\ndolce", piece="Aria", poet="Bell"
    )
    other = _header(page, Header("Another hill", poet="Bell", piece="Aria"))
    assert (other.title, other.poet, other.piece) == ("Hall in a hill", "", "Aria")


@pytest.mark.parametrize("noise", ["90 70", "79 96 8'", "ff"])
def test_signs_read_as_a_few_figures_are_no_fields(noise):
    page = _titled().word("Bill Hall", 370, right=RIGHT).word(noise, 440, right=RIGHT)
    assert _header(page) == Header(title="Hall in a hill", composer="Bill Hall")


def test_a_line_the_reader_is_not_sure_of_is_no_field():
    page = _titled().word("Bill Hall", 370, right=RIGHT, sure=0.5)
    assert _header(page) == Header(title="Hall in a hill")


def test_the_lines_of_a_text_before_the_music_are_no_fields():
    line = "Hold the flute " * 6
    page = _titled().word("Bill Hall", 370, right=RIGHT)
    page.word(line, 430, left=LEFT).word(line, 480, left=LEFT)
    page.word("hold it", 530, left=LEFT).word("no fear", 530, right=RIGHT)  # a line read in two
    said = Header("Hall in a hill", instruction="Hold the flute")
    assert _header(page, said) == Header(
        "Hall in a hill", composer="Bill Hall", instruction="Hold the flute"
    )


def test_two_long_lines_apart_are_no_text():
    line = ("To Hal of the hill " * 5).strip()
    page = _titled().word(line, 80, middle=MIDDLE).word(line, 330, middle=MIDDLE)
    page.word("Bill Hall", 440, right=RIGHT)
    got = _header(page)
    assert (got.title, got.dedication, got.composer) == ("Hall in a hill", line, "Bill Hall")


def test_words_are_of_one_field_only():
    """What the words took for a smaller subtitle is the subtitle, where it is the only one."""
    page = _titled().word("A dance", 280, middle=MIDDLE, size=56).word("Hall", 370, right=RIGHT)
    got = _header(page, Header("Hall in a hill", subsubtitle="A dance", composer="Hall"))
    assert got == Header("Hall in a hill", subtitle="A dance", composer="Hall")


def test_a_tempo_with_its_number_in_the_set_is_the_name_of_the_piece():
    page = _titled().word("3. Andantino", 280, middle=MIDDLE, size=56)
    assert _header(page).subtitle == "3. Andantino"


def test_one_long_line_over_the_title_dedicates_it():
    line = ("To Hal of the hill " * 5).strip()
    page = _titled().word(line, 80, middle=MIDDLE)
    assert _header(page).dedication == line


def test_what_stands_under_the_first_staff_is_no_field():
    page = _titled().word("Bill Hall", 900, right=RIGHT)
    assert _header(page) == Header(title="Hall in a hill")
