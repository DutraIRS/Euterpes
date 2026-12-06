"""The words of a scanned page: which line is the title, the composer, the instruction."""

from xml.etree import ElementTree

import pytest

from euterpes.omr_words import Header, Line, header_of, merged, write_header

WIDTH = 1500
STAFF = 260


def line(text, left, top, height=30, width=None, score=1.0):
    width = width if width is not None else 12 * len(text)
    return Line(text, left, top, left + width, top + height, score)


def test_the_tallest_line_is_the_title_and_the_right_one_under_it_the_composer():
    page = [
        line("Gavotte", 650, 40, height=45),
        line("from the Aylesford Pieces", 535, 95),
        line("Georg Friedrich Händel (1685-1759)", 956, 141),
        line("Allegretto", 64, 190),
    ]
    assert header_of(page, WIDTH, STAFF) == Header(
        "Gavotte",
        "from the Aylesford Pieces",
        "Georg Friedrich Händel (1685-1759)",
        instruction="Allegretto",
    )


def test_a_catalogue_number_is_the_opus_and_not_the_composer():
    page = [
        line("Nocturne", 640, 85, height=46),
        line("Frédéric Chopin", 1223, 134),
        line("Op. 9 N. 2", 1295, 202),
    ]
    got = header_of(page, WIDTH, 300)
    assert (got.composer, got.opus) == ("Frédéric Chopin", "Op. 9 N. 2")


def test_who_arranged_the_music_is_not_the_opus():
    page = [
        line("Cancion de Cuna", 500, 50, height=45),
        line("Johannes Brahms (1833-1897)", 1000, 100),
        line("Arreglo por Diego F. Guillen", 1000, 140),
    ]
    got = header_of(page, WIDTH, 300)
    assert (got.composer, got.arranger, got.opus) == (
        "Johannes Brahms (1833-1897)",
        "Arreglo por Diego F. Guillen",
        "",
    )


def test_numbers_marks_and_lines_the_reader_doubts_are_left_out():
    page = [
        line("Waltz", 650, 40, height=45),
        line("5", 54, 200, height=22),
        line("p", 471, 210, height=30),
        line("Probably noise", 100, 100, score=0.5),
    ]
    assert header_of(page, WIDTH, STAFF) == Header("Waltz")


def test_a_tempo_word_alone_over_the_staff_is_the_instruction_not_the_title():
    page = [line("Andante", 64, 200, height=34)]
    assert header_of(page, WIDTH, STAFF) == Header(instruction="Andante")


@pytest.mark.parametrize(
    ("read", "kept"),
    [
        ("Tempo di Marcia ( = 140)", "Tempo di Marcia"),
        ("Andante (=132)", "Andante"),
        ("Vivace d= 63–76", "Vivace"),
        ("Moderato assai.", "Moderato assai."),
    ],
)
def test_what_is_left_of_a_metronome_mark_is_not_part_of_the_instruction(read, kept):
    page = [line("Waltz", 650, 40, height=45), line(read, 64, 200)]
    assert header_of(page, WIDTH, STAFF).instruction == kept


def test_what_stands_below_the_first_staff_is_not_the_header():
    page = [line("Waltz", 650, 40, height=45), line("Public Domain", 645, 1912)]
    assert header_of(page, WIDTH, STAFF) == Header("Waltz")


def test_a_page_with_no_words_has_no_header():
    assert not header_of([], WIDTH, STAFF)
    assert not header_of([line("12", 50, 50)], WIDTH, STAFF)


def test_a_title_the_reader_cut_in_two_is_joined():
    halves = [
        line("Old French", 547, 122, width=300, height=55),
        line("Song", 860, 124, width=150, height=55),
    ]
    assert [each.text for each in merged(halves)] == ["Old French Song"]
    assert header_of(halves, WIDTH, 300).title == "Old French Song"


def _score():
    return ElementTree.fromstring(
        "<score-partwise><work><work-title/></work><part-list/>"
        "<part id='P1'><measure number='1'><attributes><divisions>1</divisions></attributes>"
        "<note><rest/><duration>4</duration></note></measure></part></score-partwise>"
    )


def test_the_header_is_written_where_the_importer_looks_for_it():
    score = _score()
    write_header(
        Header("Gavotte", "from the Aylesford Pieces", "Händel", "Op. 1", "Allegretto", "Me"), score
    )
    assert score.findtext("work/work-title") == "Gavotte"
    assert score.findtext("identification/creator[@type='composer']") == "Händel"
    assert score.findtext("identification/creator[@type='arranger']") == "Me"
    assert score.findtext("identification/miscellaneous/miscellaneous-field") == "Op. 1"
    assert score.findtext("credit/credit-words") == "from the Aylesford Pieces"
    assert score.findtext("credit/credit-type") == "subtitle"
    measure = score.find("part/measure")
    kinds = [child.tag for child in measure]
    assert kinds == ["attributes", "direction", "note"]
    assert measure.findtext("direction/direction-type/words") == "Allegretto"


def test_a_title_the_score_has_already_is_kept():
    score = _score()
    score.find("work/work-title").text = "Own title"
    write_header(Header("Read title"), score)
    assert score.findtext("work/work-title") == "Own title"


def test_a_score_with_no_work_gets_one_first():
    score = ElementTree.fromstring("<score-partwise><part-list/></score-partwise>")
    write_header(Header("Gavotte", composer="Händel"), score)
    assert [child.tag for child in score] == ["work", "identification", "part-list"]
