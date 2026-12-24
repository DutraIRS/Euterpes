"""The words of a scanned page: the title, the composer, the instruction, the words at notes."""

from dataclasses import replace
from xml.etree import ElementTree

import pytest

from euterpes.omr_words import (
    Head,
    Header,
    Line,
    Staff,
    expression_words,
    first_page_head,
    footnotes,
    header_of,
    is_words,
    merged,
    numbered,
    parted,
    piece_heads,
    place,
    without_poet,
    write_footnotes,
    write_header,
    write_unnumbered,
    write_words,
)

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
        ("Allegro (M. M. d = 60 to 108.)", "Allegro"),
        ("Moderato assai.", "Moderato assai."),
    ],
)
def test_what_is_left_of_a_metronome_mark_is_not_part_of_the_instruction(read, kept):
    page = [line("Waltz", 650, 40, height=45), line(read, 64, 200)]
    assert header_of(page, WIDTH, STAFF).instruction == kept


def test_a_paragraph_over_the_first_staff_is_the_whole_instruction():
    """A method book's page: the exercise's number, then five lines of advice run on."""
    page = [
        line("N. 3.", 700, 40, height=30),
        line("(2-3-4) Before beginning to practise N. 3, play through the pre-", 60, 100),
        line("ceding exercises once or twice without stopping. When N. 3 is", 60, 134),
        line("mastered, practise N. 4, and then N. 5.", 60, 168, width=500),
        line("Therefore, stop only on the last note.", 84, 230, width=460),  # a new paragraph
    ]
    got = header_of(page, WIDTH, STAFF)
    assert got.instruction == (
        "(2-3-4) Before beginning to practise N. 3, play through the preceding exercises once "
        "or twice without stopping. When N. 3 is mastered, practise N. 4, and then N. 5.\n"
        "Therefore, stop only on the last note."
    )
    assert (got.title, got.subtitle) == ("", ""), "a wide line is no subtitle"


def test_a_paragraph_in_two_languages_is_the_instruction_not_a_title_and_lost_lines():
    """A line left near the middle by the right column's end (``string.``) is no title."""
    page = [
        line("Genau aufpassen bei Gis auf der D-Saite", 60, 30, width=560),
        line("Pay attention to G on the D-string and to D", 760, 30, width=700),
        line("der A-Saite.", 60, 80, width=200),
        line("A-string.", 740, 80, width=100),
        line("Aufpassen bei D auf der A-Saite", 60, 130, width=560),
        line("Look out for D on the A-string and for Ab", 760, 130, width=700),
        line("Saite. Moderato.", 60, 180, width=300),
        line("string.", 740, 180, width=100),
    ]
    got = header_of(page, WIDTH, 240)
    assert (got.title, got.dedication) == ("", "")
    assert got.instruction.count("\n") == 7 and "string." in got.instruction


def test_an_arrangers_line_just_over_the_tempo_word_is_no_part_of_the_instruction():
    page = [
        line("Cancion de Cuna", 600, 40, height=45),
        line("Johannes Brahms (1833-1897)", 1000, 100),
        line("Arreglo por Diego F. Guillen", 64, 160),
        line("Slow Waltz", 64, 200),
    ]
    got = header_of(page, WIDTH, STAFF)
    assert (got.arranger, got.instruction) == ("Arreglo por Diego F. Guillen", "Slow Waltz")


def test_a_name_at_the_left_level_with_the_composers_is_the_poets_not_an_instruction():
    page = [
        line("The Old Oaken Bucket", 500, 40, height=48),
        line("Samuel van Woodworth (1818)", 90, 110),
        line("George F. Kiallmark", 1150, 112),
        line("Moderato", 330, 190),
        line("mp", 330, 226),
    ]
    header = header_of(page, WIDTH, STAFF)
    assert header.poet == "Samuel van Woodworth (1818)"
    assert header.composer == "George F. Kiallmark"
    assert header.instruction == "Moderato"


def test_a_subtitle_over_the_poet_is_not_the_instruction_the_poet_is_not():
    page = [
        line("Vago monte", 450, 40, height=48, width=600),
        line("from the first book of madrigals", 470, 100, width=560),
        line("Gandolfo Porrino", 90, 150),
        line("Philippe de Monte", 1150, 150),
    ]
    header = header_of(page, WIDTH, STAFF)
    assert header.subtitle == "from the first book of madrigals"
    assert (header.poet, header.instruction) == ("Gandolfo Porrino", "")


@pytest.mark.parametrize(
    "words",
    [
        "Allegro Moderato",
        "Allegretto",
        "Con fuoco",
        "Tempo Primo",
        "Langsam",
        "Moderately Slow",
        "Andantino Grazioso",
        "Marcia Funebre",
        "Sehr Langsam",
    ],
)
def test_a_tempo_level_with_the_composer_is_no_poet(words):
    page = [
        line("Gavotte", 650, 40, height=48),
        line(words, 90, 200),
        line("Händel", 1150, 202),
    ]
    header = header_of(page, WIDTH, STAFF)
    assert (header.poet, header.instruction) == ("", words)


def test_who_arranged_the_music_did_not_write_its_words():
    page = [
        line("Gavotte", 650, 40, height=48),
        line("Arr. John Smith", 90, 200),
        line("Händel", 1150, 202),
    ]
    header = header_of(page, WIDTH, STAFF)
    assert (header.poet, header.arranger) == ("", "Arr. John Smith")


def test_music_that_nobody_sings_has_no_poet():
    header = Header("Romance", poet="Violin Solo", instruction="Lento")
    assert without_poet(header) == Header("Romance", instruction="Violin Solo\nLento")
    assert without_poet(Header("Romance")) == Header("Romance")


def test_a_name_at_the_left_level_with_no_composer_is_not_known_for_a_poets():
    page = [line("Gavotte", 650, 40, height=48), line("Samuel Woodworth", 90, 200)]
    assert header_of(page, WIDTH, STAFF).poet == ""


def test_a_name_in_the_middle_level_with_the_composer_is_no_poet():
    page = [
        line("Gavotte", 650, 40, height=48),
        line("Ave Maria", 700, 110),
        line("Händel", 1150, 112),
    ]
    header = header_of(page, WIDTH, STAFF)
    assert (header.poet, header.instrument) == ("", "Ave Maria")


def test_a_name_level_with_what_is_not_at_the_right_is_no_poet():
    page = [
        line("Gavotte", 650, 40, height=48),
        line("Samuel Woodworth", 90, 110),
        line("from the Suite", 670, 112),
    ]
    assert header_of(page, WIDTH, STAFF).poet == ""


def test_a_name_level_with_a_catalogue_number_alone_is_no_poet():
    page = [
        line("Gavotte", 650, 40, height=48),
        line("Samuel Woodworth", 90, 110),
        line("Op. 28", 1300, 112),
    ]
    assert header_of(page, WIDTH, STAFF).poet == ""


def test_a_small_word_beside_a_tempo_word_is_a_part_of_it():
    page = [
        line("Con", 100, 180, height=40, width=60),
        line("fuoco", 165, 196, height=24, width=80),
    ]
    assert header_of(page, WIDTH, STAFF).instruction == "Con fuoco"


def test_a_fingers_number_beside_a_tempo_word_is_no_part_of_it():
    page = [
        line("Con fuoco", 100, 180, height=40, width=180),
        line("3", 285, 200, height=24, width=16),
        line("4", 80, 176, height=24, width=16),
    ]
    assert header_of(page, WIDTH, STAFF).instruction == "Con fuoco"


def test_a_number_as_large_as_the_words_beside_it_is_theirs():
    page = [
        line("Exercise", 100, 180, height=30, width=120),
        line("12", 230, 182, height=26, width=30),
    ]
    assert header_of(page, WIDTH, STAFF).instruction == "Exercise 12"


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


def test_a_page_number_at_the_left_of_the_title_row_is_not_joined_to_the_title():
    row = [line("Old French Song", 547, 122, width=300, height=55), line("2", 100, 130, height=40)]
    assert sorted(each.text for each in merged(row)) == ["2", "Old French Song"]


def test_a_tempo_mark_under_the_composer_at_the_left_is_not_joined_to_the_composer():
    page = [
        line("Old French Song", 547, 40, width=300, height=55),
        line("C.L.HANON.", 1250, 200, width=200),
        line("(M.M. = 60)", 150, 212, width=200),
    ]
    assert header_of(page, WIDTH, STAFF).composer == "C.L.HANON."


def test_a_line_that_says_how_fast_the_music_goes_is_no_title():
    page = [
        line("Duet", 690, 40, height=36, width=120),
        line("Anon.", 1300, 90),
        line("Très lent (= 96)", 380, 170, height=50, width=340),
    ]
    got = header_of(page, WIDTH, STAFF)
    assert (got.title, got.composer, got.instruction) == ("Duet", "Anon.", "Très lent")
    assert got.dedication == ""


@pytest.mark.parametrize(
    ("left", "top", "height"),
    [(330, 20, 30), (90, 20, 40)],  # set in from both margins; from one to the other, but taller
)
def test_a_title_as_wide_as_a_paragraph_is_a_title(left, top, height):
    title = line("Six divertissements", left, top, height, width=WIDTH - 2 * left)
    page = [title, line("3. Allegretto", 650, 90, width=200), line("Slow", 80, 190)]
    got = header_of(page, WIDTH, STAFF)
    assert (got.title, got.subtitle) == ("Six divertissements", "3. Allegretto")


@pytest.mark.parametrize(("left", "right"), [(90, 1410), (90, 1200)])
def test_a_sentence_no_taller_than_the_rest_from_the_margin_is_no_title(left, right):
    sentence = line("Play each exercise slowly at first", left, 180, width=right - left)
    page = [line("Exercises", 650, 40, width=200), sentence]
    got = header_of(page, WIDTH, STAFF)
    assert (got.title, got.instruction) == ("Exercises", sentence.text)


def test_titles_one_under_the_other_with_one_middle_are_no_paragraph():
    page = [
        line("Schubert: Trois Marches", 400, 20, width=700),
        line("Trois Marches militaires", 480, 60, height=40, width=540),
        line("Op. 51", 700, 110, width=100),
        line("Franz Schubert", 1100, 150),
    ]
    got = header_of(page, WIDTH, 300)
    assert got.dedication == "Schubert: Trois Marches"
    assert (got.title, got.subtitle, got.opus) == ("Trois Marches militaires", "Op. 51", "")


def test_what_stands_level_with_the_pages_number_is_no_dedication():
    head = line("Schubert: Trois Marches", 400, 20, width=700)
    page = [head, line("1", 1400, 20, width=15), line("Trois Marches", 480, 60, 40, width=540)]
    assert header_of(page, WIDTH, 300).dedication == ""
    assert header_of([*page[:1], *page[2:]], WIDTH, 300).dedication == head.text


def test_the_year_after_a_name_does_not_keep_it_from_being_the_poets():
    page = [
        line("Abendlied", 650, 20, height=45, width=200),
        line("Gottfried Kinkel (1815–1882), 1840", 80, 90),
        line("Volksweise, 1532 aufgezeichnet", 1050, 90),
        line("Mäßig langsam", 130, 200),
    ]
    got = header_of(page, WIDTH, STAFF)
    assert got.poet == "Gottfried Kinkel (1815–1882), 1840"
    assert got.instruction == "Mäßig langsam"


def test_a_second_name_at_the_right_is_the_arrangers():
    page = [
        line("What Power Art Thou", 600, 20, height=45, width=300),
        line("Henry Purcell (1659-1695)", 1100, 90),
        line("George Macfarren (1813-1887)", 1060, 150),
    ]
    got = header_of(page, WIDTH, STAFF)
    assert got.composer == "Henry Purcell (1659-1695)"
    assert got.arranger == "George Macfarren (1813-1887)"
    page[2] = line("Opus posthumous", 1200, 150)  # no name
    assert header_of(page, WIDTH, STAFF).arranger == ""


@pytest.mark.parametrize(
    ("left", "top", "years"),
    [(1280, 125, " (1797-1828)"), (1280, 190, ""), (900, 125, "")],
)
def test_the_years_just_under_a_name_go_with_it(left, top, years):
    page = [
        line("Der Wanderer", 650, 20, height=45, width=200),
        line("Franz Schubert", 1230, 90),
        line("(1797-1828)", left, top),
    ]
    assert header_of(page, WIDTH, 300).composer == f"Franz Schubert{years}"


def test_the_years_under_a_poets_name_go_with_it_too():
    page = [
        line("Der Wanderer", 650, 20, height=45, width=200),
        line("Georg Schmidt", 100, 90),
        line("(1766-1849)", 130, 125),
        line("Franz Schubert", 1230, 90),
    ]
    assert header_of(page, WIDTH, 300).poet == "Georg Schmidt (1766-1849)"


def test_a_catalogue_number_in_the_middle_under_the_title_is_its_subtitle():
    title = line("Duetto IV", 650, 20, height=45, width=200)
    got = header_of([title, line("BWV 805", 700, 100, width=100)], WIDTH, STAFF)
    assert (got.subtitle, got.opus) == ("BWV 805", "")
    got = header_of([title, line("BWV 805", 1300, 100, width=100)], WIDTH, STAFF)
    assert (got.subtitle, got.opus) == ("", "BWV 805")


def test_a_line_in_the_middle_is_not_joined_to_the_name_beside_it():
    page = [
        line("The Old Oaken Bucket", 550, 20, height=45, width=400),
        line("Voice and Piano", 610, 100, width=300),
        line("George F. Kiallmark", 920, 100, width=440),
    ]
    got = header_of(page, WIDTH, STAFF)
    assert (got.instrument, got.composer) == ("Voice and Piano", "George F. Kiallmark")
    cut = [line("The", 500, 20, 45, 100), line("Oaken", 620, 20, 45, 260)]
    title = header_of([*cut, line("Bucket", 900, 20, 45, 100)], WIDTH, STAFF).title
    assert title == "The Oaken Bucket", "it has a word at its left too"


def test_a_name_an_instrument_and_a_name_in_one_row_are_no_text_in_two_columns():
    page = [
        line("The Three Fishers", 600, 20, height=45, width=300),
        line("Rev. C. Kingsley", 80, 96),
        line("Voice and Piano", 660, 90, width=179),
        line("J. Hullah", 1300, 93),
    ]
    got = header_of(page, WIDTH, STAFF)
    assert (got.poet, got.instrument, got.composer) == (
        "Rev. C. Kingsley",
        "Voice and Piano",
        "J. Hullah",
    )


def test_a_centred_line_level_with_a_name_says_what_the_music_is_for():
    title = line("Six divertissements", 550, 20, height=45, width=400)
    middle = line("Guitare", 700, 130, width=100)
    names = line("Fernando Sor", 1200, 131), line("Rev. C. Kingsley", 80, 131)
    for name in names:
        got = header_of([title, name, middle], WIDTH, STAFF)
        assert (got.subtitle, got.instrument) == ("", "Guitare"), name.text
        over = header_of([title, name, replace(middle, top=80, bottom=110)], WIDTH, STAFF)
        assert (over.subtitle, over.instrument) == ("Guitare", ""), "in a row of its own"
    level = line("und lebhaft", 200, 131)
    assert header_of([title, level, middle], WIDTH, STAFF).instrument == "", "no name"


def test_a_second_line_under_the_title_is_the_subtitle_under_the_subtitle():
    page = [
        line("Trois Marches", 550, 20, height=45, width=400),
        line("Op. 51", 700, 80, width=100),
        line("for four hands", 660, 120, width=180),
    ]
    got = header_of(page, WIDTH, STAFF)
    assert (got.subtitle, got.subsubtitle) == ("Op. 51", "for four hands")


def test_a_second_subtitle_stands_in_the_very_middle():
    """What the player is told over the first notes may stand near it."""
    page = [
        line("Le Lac des Cygnes", 550, 20, height=45, width=400),
        line("Danse Napolitaine", 650, 80, width=200),
        line("p grazioso", 640, 160, width=120),
    ]
    assert header_of(page, WIDTH, STAFF).subsubtitle == ""


def test_a_line_in_the_middle_that_begins_at_no_margin_is_no_instruction():
    title = line("Bourrée", 650, 20, height=45, width=200)
    long = line("The Countess of Farnham's Waltz", 450, 130, width=600)
    assert header_of([title, long], WIDTH, STAFF).subtitle == long.text
    text = [replace(long, left=x, right=1500 - x) for x in (150, 60)]
    at_the_left = line("Anon.", 60, 170)
    got = header_of([title, text[0], at_the_left], WIDTH, STAFF)
    assert got.subtitle == long.text, "it is as wide as a text, but set in"
    got = header_of([title, text[1]], WIDTH, STAFF)
    assert (got.subtitle, got.instruction) == ("", long.text), "from margin to margin"
    under = line("and slowly", 455, 165)
    got = header_of([title, long, under], WIDTH, STAFF)
    assert got.instruction == f"{long.text} and slowly", "two lines from one edge"
    tempo = line("Allegro con brio e molto vivace", 450, 130, width=600)
    assert header_of([title, tempo], WIDTH, STAFF).instruction == tempo.text


def test_names_that_end_at_the_right_margin_are_no_text_in_two_columns():
    page = [
        line("Auf dem Wasser zu singen", 500, 20, height=45, width=500),
        line("Graf Leopold zu Stolberg", 60, 80, width=400),
        line("Franz Schubert", 1200, 80, width=240),
        line("für meine Agnes", 60, 120, width=250),
        line("D 774 (Op. 72, 1823)", 1100, 120, width=340),
    ]
    got = header_of(page, WIDTH, STAFF)
    assert (got.poet, got.composer) == ("Graf Leopold zu Stolberg", "Franz Schubert")
    assert got.opus == "D 774 (Op. 72, 1823)"


def test_a_tempo_word_is_read_however_far_over_the_staff_it_stands():
    title = line("Prélude", 650, 20, height=45, width=200)
    far = line("Poco Adagio", 60, 80, height=30)
    assert header_of([title, far], WIDTH, 400).instruction == "Poco Adagio"
    assert header_of([title, replace(far, text="Klavier")], WIDTH, 400).instruction == ""


@pytest.mark.parametrize(
    ("text", "is_one"),
    [
        ("Aria", True),
        ("1. Prélude", True),
        ("Nº 3. Canon motu recto e contrario", True),
        ("II. Rondeau", True),
        ("Menuetto. Allegretto", False),  # a tempo too: it sets how fast the music goes
        ("Tempo di Menuetto", False),
        ("Ariadne", False),
        ("Klavier", False),
    ],
)
def test_a_piece_called_by_its_form_at_the_margin_has_its_name(text, is_one):
    title = line("Cello Suite VI", 600, 20, height=45, width=300)
    name = line(text, 60, 150)
    got = header_of([title, name], WIDTH, STAFF, margin=70)
    assert (got.piece, got.instruction) == ((text, "") if is_one else ("", text))
    over_the_staff = header_of([title, replace(name, left=90)], WIDTH, STAFF, margin=70)
    assert (over_the_staff.piece, over_the_staff.instruction) == ("", text)
    assert header_of([name], WIDTH, STAFF, margin=70).piece == "", "nothing else is its title"


def test_the_margin_is_that_of_the_pages_longest_staves():
    staves = [Staff(300, 400, 1400, 440), Staff(60, 600, 1400, 640)]
    title = line("Cello Suite VI", 580, 20, height=45, width=300)
    for left, piece in ((65, "Aria"), (90, "")):
        assert _head([title, line("Aria", left, 330)], staves=staves)[0].piece == piece


@pytest.mark.parametrize(
    ("text", "is_one"),
    [
        ("8.7. 8.7. 8 8.7.", True),
        ("8.7.8.7.D.", True),
        ("7 7.7 7. and Hallelujahs", True),
        ("C. M.", True),
        ("L.M.D.", True),
        ("5 4 3 2", False),  # fingers
        ("8.7.", False),
        ("12", False),
        ("Op. 8.7.", False),
    ],
)
def test_the_syllables_of_a_hymns_lines_stand_at_the_left(text, is_one):
    title = line("Luther", 650, 20, height=45, width=200)
    got = header_of([title, line(text, 80, 150)], WIDTH, STAFF)
    assert got.meter == (text if is_one else "")
    assert not (is_one and got.instruction)
    for other in (
        line(text, 80, STAFF + 10),
        line(text, 1200, 150),
        line(text, 80, 150, score=0.3),
    ):
        assert header_of([title, other], WIDTH, STAFF).meter == ""


def test_two_letters_alone_over_the_staff_are_no_words():
    title = line("Duet", 650, 20, height=45, width=200)
    got = header_of([title, line("DA", 735, 120, width=30)], WIDTH, STAFF)
    assert got == Header("Duet")


def test_the_fields_that_have_no_element_of_their_own_are_written_by_name():
    score = ElementTree.fromstring("<score-partwise><part-list/></score-partwise>")
    said = {"subsubtitle": "for four hands", "instrument": "Guitare", "piece": "Aria"}
    write_header(Header("Luther", opus="Op. 1", **said), score)
    fields = score.findall("identification/miscellaneous/miscellaneous-field")
    assert {each.get("name"): each.text for each in fields} == {**said, "opus": "Op. 1"}
    assert len(score.findall("identification/miscellaneous")) == 1
    empty = ElementTree.fromstring("<score-partwise><part-list/></score-partwise>")
    write_header(Header("Luther"), empty)
    assert empty.find("identification") is None


FIRST = [Staff(100, 400, 1400, 440), Staff(60, 600, 1400, 640)]
"""The staves of a first page."""


def _head(lines, apart=(), marks=(), staves=FIRST, width=WIDTH):
    header, noted = first_page_head(lines, apart, marks, staves, width)
    return header, [each.text for each in noted]


def test_words_level_with_the_tempo_word_are_at_their_notes():
    tempo, over = line("Allegretto", 200, 360), line("più mosso", 850, 362)
    name = line("Anon.", 1330, 360, width=70)
    header, noted = _head([tempo, over, name])
    assert (header.instruction, header.composer, noted) == ("Allegretto", "Anon.", ["più mosso"])
    assert header.subtitle == ""
    assert _head([line("Allegretto", 200, 100), over])[1] == [], "a line by itself"
    assert _head([line("Felix Horetzky", 200, 360), over])[1] == [], "a poet's name"
    assert _head([tempo, line("Franz Schubert", 850, 362)])[1] == [], "a composer's"
    assert _head([tempo, line("Sonate", 850, 340, height=60)])[1] == [], "a title"
    assert _head([line("Allegretto", 200, 100), line("Suite", 700, 100)])[1] == [], "far over it"


def test_words_level_with_a_metronome_mark_are_at_their_notes():
    mark = line("Allegro (♩ = 96)", 200, 355, height=40)
    assert _head([line("legato", 700, 360)], marks=[mark])[1] == ["legato"]


def test_what_was_read_over_the_first_staff_by_itself_fills_up_what_the_page_lacks():
    page = [line("Presto", 200, 360)]
    apart = [line("Prest0", 204, 358), line("Song", 700, 200, height=45, width=100)]
    header, _noted = _head(page, apart)
    assert (header.title, header.instruction) == ("Song", "Presto")
    page = [replace(page[0], score=0.5)]
    assert _head(page, apart)[0].instruction == "Prest0", "one it doubts it lacks"


def test_an_instruments_name_left_of_the_first_staff_is_no_header():
    assert _head([line("Viola", 20, 420, width=60)])[0].instruction == ""
    assert _head([line("Viola", 20, 373, height=30, width=60)])[0].instruction == ""
    assert _head([line("Slow", 20, 360, width=60)])[0].instruction == "Slow"


def test_the_middle_of_a_first_page_is_that_of_its_staves():
    staves = [Staff(700, 400, 1480, 440), Staff(300, 600, 1480, 640)]
    title = line("Vostro fui", 840, 100, height=45, width=200)  # in the middle of the staves
    subtitle = line("Il primo libro", 860, 160, width=180)
    poet, composer = line("Bernardo Tasso", 300, 240), line("Philippe de Monte", 1180, 240)
    page = [title, subtitle, poet, composer]
    assert _head(page, staves=staves)[0].subtitle == "Il primo libro"
    header = _head([line("Luther", 700, 100, 45, 100)], staves=[Staff(100, 400, 600, 440)])[0]
    assert header.title == "Luther", "a short line of music shows no margin"
    assert _head([title], staves=[]) == (Header(), [])


def test_a_page_printed_for_two_countries():
    """Wohlfahrt's Op. 45 as Schirmer printed it: German at the left, English at the right."""
    page = [
        line("Etuden.", 455, 75, height=45, width=175),
        line(". Studies.", 885, 75, height=45, width=190),
        line("Herunterstrich.", 525, 190, width=200),
        line("Down-bow.", 815, 190, width=150),
        line("Hinaufstrich.", 525, 220, width=180),
        line("Up-bow.", 815, 220, width=110),
        line("Die Finger möglichst lange liegen lassen.", 100, 265, width=530),
        line("Hold the fingers down as long as possible.", 790, 265, width=520),
        line("Franz Wohlfahrt.Op.45, Book I.", 1000, 330, width=420),
    ]
    got = header_of(page, WIDTH, 400)
    assert got.title == "Etuden. / Studies."
    assert (got.composer, got.opus) == ("Franz Wohlfahrt", "Op.45, Book I.")
    assert got.instruction.split("\n") == [
        "Herunterstrich.",
        "Hinaufstrich.",
        "Die Finger möglichst lange liegen lassen.",
        "Down-bow.",
        "Up-bow.",
        "Hold the fingers down as long as possible.",
    ]
    assert not got.subtitle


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


@pytest.mark.parametrize(
    ("instruction", "written"),
    [
        ("Allegretto\nLa 6e corde en Re", ["La 6e corde en Re", "Allegretto"]),
        ("Poco allegro.\nsempre", ["sempre", "Poco allegro."]),
        ("Play slowly\nand well", ["Play slowly\nand well"]),
        ("Allegretto", ["Allegretto"]),
    ],
)
def test_what_stands_under_a_tempo_word_is_a_mark_of_its_own(instruction, written):
    score = ElementTree.fromstring(
        "<score-partwise><part id='P1'><measure number='1'><note/></measure></part>"
        "</score-partwise>"
    )
    write_header(Header(instruction=instruction), score)
    assert [each.text for each in score.iter("words")] == written, "the nearest to the staff first"


def test_the_poet_is_written_as_who_made_the_words():
    score = _score()
    write_header(Header(poet="Samuel Woodworth"), score)
    assert score.findtext("identification/creator[@type='poet']") == "Samuel Woodworth"


def test_a_title_the_score_has_already_is_kept():
    score = _score()
    score.find("work/work-title").text = "Own title"
    write_header(Header("Read title"), score)
    assert score.findtext("work/work-title") == "Own title"


def test_a_score_with_no_work_gets_one_first():
    score = ElementTree.fromstring("<score-partwise><part-list/></score-partwise>")
    write_header(Header("Gavotte", composer="Händel"), score)
    assert [child.tag for child in score] == ["work", "identification", "part-list"]


UPPER = Staff(100, 500, 1400, 540)
LOWER = Staff(100, 620, 1400, 660)
SYSTEM = [UPPER, LOWER]


def word(text, left, top, height=24, score=0.99):
    return Line(text, left, top, left + 14 * len(text), top + height, score)


def kept(lines, staves=SYSTEM, first_page=False):
    return [each.text for each in expression_words(lines, staves, first_page)]


def test_a_note_set_in_short_lines_one_under_the_other_is_one_mark_in_several_lines():
    column = [
        word("As soon as Ex.", 1300, 470),
        word("1 is mastered,", 1300, 496),
        word("go on to Ex. 2", 1300, 522),
    ]
    assert kept([*column, word("dolce", 300, 470)]) == [
        "dolce",
        "As soon as Ex.\n1 is mastered,\ngo on to Ex. 2",
    ]


def test_a_word_past_the_end_of_a_staff_traced_short_of_the_others_is_kept():
    short = Staff(100, 500, 1200, 540)
    assert kept([word("dolce", 1250, 470)], [short, LOWER]) == ["dolce"]
    assert kept([word("dolce", 1450, 470)], [short, LOWER]) == []


def test_the_words_between_and_around_the_staves_are_kept():
    lines = [word("espress. dolce", 300, 570), word("cresc.", 900, 680), word("Tempo I.", 600, 450)]
    assert kept(lines) == ["Tempo I.", "espress. dolce", "cresc."]


def test_signs_and_numbers_the_reader_took_for_words_are_left_out():
    lines = [
        word("Red.", 300, 680),  # the pedal sign
        word("Seo.", 500, 680),
        word("崇", 600, 680),  # the pedal released
        word("12121", 700, 470),  # fingering
        word("pp", 800, 570),  # a dynamic, written by itself
        word("pp3", 850, 570),  # one with a finger's number beside it
        word("mf. p", 400, 570),  # two of them
        word("8va", 900, 450),
        word("dolce", 1000, 570, score=0.5),  # doubted
    ]
    assert kept(lines) == []


def test_two_pedal_signs_side_by_side_are_not_joined_into_words():
    assert kept([word("Sed.", 300, 680), word("Seo.", 360, 680)]) == []


def test_an_instruments_name_a_footer_and_what_stands_far_away_are_left_out():
    lines = [
        word("Piano", 20, 570),  # left of the staves
        word("Creative Commons Attribution-ShareAlike 3.0", 300, 1900),
        word("Public Domain", 600, 700),
        word("Nocturne", 600, 100),  # far above
    ]
    assert kept(lines) == []


def test_an_instruments_name_that_reaches_into_its_staff_is_no_word_at_the_notes():
    assert kept([word("Pianoforte", 30, 570)]) == []


def test_a_word_level_with_the_first_staffs_top_line_is_of_the_header_by_its_middle():
    assert kept([word("dolce", 300, 478)], first_page=True) == []
    assert kept([word("dolce", 300, 490)], first_page=True) == ["dolce"]


def test_on_the_first_page_what_stands_over_the_first_staff_is_the_header():
    lines = [word("Allegretto", 120, 460), word("dolce", 300, 570)]
    assert kept(lines, first_page=True) == ["dolce"]
    assert kept(lines, first_page=False) == ["Allegretto", "dolce"]


def test_the_running_head_of_a_page_is_no_words_at_the_notes():
    head = word("Sechs Lieder", 666, 425)  # in the middle, more than a staff's height over it
    assert kept([head]) == []
    assert kept([word("Sechs Lieder", 666, 440)]) == ["Sechs Lieder"]
    assert kept([word("Langsam", 200, 425)]) == ["Langsam"]
    assert kept([word("Langsam und zart", 638, 570)]) == ["Langsam und zart"]


def test_a_line_in_the_middle_level_with_the_pages_number_is_its_running_head():
    head, number = word("Voice and Piano", 648, 440), word("2", 110, 440)
    assert kept([head, number]) == []
    assert kept([head, word("2", 110, 300)]) == ["Voice and Piano"]
    assert kept([word("Langsam", 200, 440), number]) == ["Langsam"]


@pytest.mark.parametrize(
    ("texts", "words"),
    [
        (("fmf", "sfzy", "xx", "bb", "5bb", " xd.", "D.C."), False),
        (("rh", "rit", "LH", "simile", "Jazz", "sf dolce"), True),
    ],
)
def test_small_letters_without_a_vowel_are_no_words(texts, words):
    assert [is_words(text) for text in texts] == [words] * len(texts)


def test_two_letters_alone_are_no_words():
    assert kept([word("re", 300, 470)]) == []
    assert kept([word("DD", 300, 470)]) == []
    for text in ("lh", "RH", "ad lib.", "Vo", "più"):
        assert kept([word(text, 300, 470)]) == [text]


def test_a_number_beside_words_is_a_line_of_its_own():
    places = (*((300.0 + 12 * n, 312.0 + 12 * n) for n in range(6)), (400.0, 410.0))
    both = Line("legato 6", 298, 470, 412, 500, 0.95, places=places)
    words, number = parted(both, 6)
    assert (words.text, words.left, words.right) == ("legato", 298, 372)
    assert (number.text, number.left, number.right) == ("6", 400, 410)
    assert (len(words.places), len(number.places)) == (6, 1)
    both = replace(both, text="5 pizz.", left=300, places=((302.0, 310.0), *places[1:]))
    words, number = parted(both, 0)
    assert (words.text, words.left, words.right) == ("pizz.", 312, 412)
    assert (number.text, number.left, number.right) == ("5", 302, 310)


def test_whose_page_it_is_goes_to_the_first_note_however_far_over_the_music():
    secondo = word("Secondo", 700, 300)
    [found] = expression_words([secondo], SYSTEM, first_page=False)
    assert (found.text, found.left) == ("Secondo", UPPER.left)
    assert kept([secondo], first_page=True) == []
    assert kept([word("Allegro", 700, 300)]) == []


def test_a_row_of_lyrics_is_left_out():
    verse = [
        word(text, 150 + 200 * i, 680) for i, text in enumerate(["Ave", "Maria", "gratia", "plena"])
    ]
    assert kept(verse) == []
    assert kept([word("Ky - ri - e", 300, 680)]) == []


def test_the_dash_that_draws_words_on_and_what_is_left_of_a_metronome_mark_are_dropped():
    assert kept([word("poco ritard. –", 300, 450)]) == ["poco ritard."]
    assert kept([word("Andante (=132)", 300, 450), word("( = 60)", 900, 450)]) == ["Andante"]


def test_a_page_without_staves_has_no_words_between_them():
    assert expression_words([word("dolce", 300, 570)], [], first_page=False) == []


def test_each_word_goes_to_the_note_nearest_its_start_on_its_staff():
    notes = [(310.0, 520.0), (600.0, 520.0), (305.0, 640.0), (905.0, 640.0)]
    words = [word("dolce", 300, 560), word("cresc.", 880, 680)]
    got = [(each.text, note, above) for each, note, above in place(words, SYSTEM, notes)]
    assert got == [("dolce", 0, False), ("cresc.", 3, False)]


@pytest.mark.parametrize(
    ("upper", "given"),
    [
        ([(320.0, 520.0)], (0, False)),  # its own staff has none there: the other hand's
        ([(620.0, 520.0)], (1, True)),  # nor has that one: the nearest of all
        ([], (0, True)),
    ],
)
def test_a_word_where_its_staff_begins_nothing_goes_to_the_note_beginning_there(upper, given):
    dolce = word("dolce", 300, 588)  # between the staves, nearer the lower
    notes = [*upper, (560.0, 640.0)]
    [(_word, note, above)] = place([dolce], SYSTEM, notes, [SYSTEM])
    assert (note, above) == given
    [(_word, note, above)] = place([dolce], SYSTEM, notes)  # which staves go together not known
    assert (note, above) == (len(upper), True)


def test_a_word_after_a_bar_line_is_of_the_bar_it_begins():
    slowly = word("Sehr langsam", 420, 450)
    notes = [(400.0, 520.0), (460.0, 520.0)]
    bars = [(410.0, 500.0, 660.0)]
    assert place([slowly], SYSTEM, notes)[0][1] == 0
    assert place([slowly], SYSTEM, notes, bars=bars)[0][1] == 1
    assert place([slowly], SYSTEM, notes, bars=[(410.0, 900.0, 1060.0)])[0][1] == 0, "of others"
    assert place([slowly], SYSTEM, notes, bars=[(430.0, 500.0, 660.0)])[0][1] == 0, "over it"
    assert place([slowly], SYSTEM, notes[:1], bars=bars)[0][1] == 0, "none is left"


def test_words_that_begin_apart_one_under_the_other_are_no_column():
    assert kept([word("marcato", 360, 676), word("2da volta", 300, 704)]) == [
        "marcato",
        "2da volta",
    ]
    assert kept([word("marcato", 345, 676), word("2da volta", 300, 704)]) == [
        "marcato",
        "2da volta",
    ]
    assert kept([word("marcato", 320, 676), word("2da volta", 306, 704)]) == ["marcato\n2da volta"]
    assert kept([word("un", 300, 676), word("poco marcato", 300, 704)]) == ["un\npoco marcato"]
    assert kept([word("un", 372, 676), word("poco marcato", 324, 704)]) == ["un\npoco marcato"]


def test_a_word_under_a_syllable_of_a_verse_is_no_column_with_it():
    rose, marcato = word("rose", 300, 677), word("marcato", 300, 705)
    verse = [word("bel", 500, 676), word("la", 700, 676), word("che", 900, 676), rose]
    assert "marcato" in kept([*verse, marcato])
    assert kept([rose, marcato]) == ["rose\nmarcato"]


def test_a_word_does_not_go_to_a_note_of_another_system():
    other = Staff(UPPER.left, UPPER.top - 100, UPPER.right, UPPER.bottom - 100)
    over = word("dolce", 300, UPPER.top - 30)
    notes = [(300.0, UPPER.top - 90.0), (700.0, UPPER.top + 10.0)]
    assert place([over], [other, UPPER], notes, [[other], [UPPER]]) == [(over, 1, True)]


def test_a_word_that_begins_before_its_staff_heads_the_staff_under_it():
    over = Staff(100, 380, 1400, 420)  # the line of music before, nearer to the word
    notes = [(200.0, 400.0), (200.0, 520.0)]
    heading = word("Var. 2", 60, 425)
    assert place([heading], [over, UPPER], notes, [[over], [UPPER]])[0][1:] == (1, True)
    inside = word("Var. 2", 160, 425)
    assert place([inside], [over, UPPER], notes, [[over], [UPPER]])[0][1:] == (0, False)
    far = replace(UPPER, top=UPPER.top + 200, bottom=UPPER.bottom + 200)
    assert place([heading], [over, far], notes, [[over], [far]])[0][1] == 0


def test_a_word_over_the_staff_stands_above_its_note():
    [(_word, note, above)] = place([word("Tempo I.", 600, 450)], SYSTEM, [(610.0, 520.0)])
    assert (note, above) == (0, True)


def test_a_staff_with_no_note_takes_no_word():
    assert place([word("dolce", 300, 560)], SYSTEM, []) == []


def _measure():
    return ElementTree.fromstring(
        "<score-partwise><part id='P1'><measure number='1'>"
        "<note><pitch><step>C</step><octave>4</octave></pitch><staff>2</staff></note>"
        "<note><chord/><pitch><step>E</step><octave>4</octave></pitch><staff>2</staff></note>"
        "<note><pitch><step>D</step><octave>4</octave></pitch></note>"
        "</measure></part></score-partwise>"
    )


def test_the_words_are_written_before_their_note_with_its_staff():
    score = _measure()
    _first, second, third = score.iter("note")
    write_words([(third, "dolce", True), (second, "cresc.", False)], score)
    measure = score.find("part/measure")
    assert [child.tag for child in measure] == ["direction", "note", "note", "direction", "note"]
    chord_words, _c, _e, plain_words, _d = list(measure)
    assert chord_words.findtext("direction-type/words") == "cresc."
    assert (chord_words.get("placement"), chord_words.findtext("staff")) == ("below", "2")
    assert plain_words.findtext("direction-type/words") == "dolce"
    assert (plain_words.get("placement"), plain_words.find("staff")) == ("above", None)


FOOTNOTE = [  # under the lower staff, which ends at 660: two lines from one edge, one indented
    word("(1) For brevity, we shall indicate only by their figures those fin-", 130, 700),
    word("gers which are to be specially trained in each exercise.", 100, 728),
]
PRINTED = "Printed in the United States of America by G. Schirmer, Inc."


def test_the_sentences_under_the_music_are_footnotes_run_on_into_one_text():
    assert footnotes(FOOTNOTE, SYSTEM) == [
        "(1) For brevity, we shall indicate only by their figures those fingers "
        "which are to be specially trained in each exercise."
    ]


def test_the_footnotes_are_no_words_at_the_notes_and_a_word_under_the_staff_still_is():
    lines = [*FOOTNOTE, word("descending", 600, 680)]
    assert kept(lines) == ["descending"]
    assert footnotes(lines, SYSTEM) == footnotes(FOOTNOTE, SYSTEM)


def test_a_misread_line_just_over_the_footer_is_the_footers():
    staves = [Staff(100, 1000, 2300, 1080)]
    low = [
        line("accelerando", 900, 1110),
        line("Pablic Domain", 1000, 1200),
        line("Typeset using www.LilyPond.org", 700, 1240),
    ]
    assert [each.text for each in expression_words(low, staves, False)] == ["accelerando"]


def test_the_footer_in_the_bottom_margin_is_no_footnote_and_a_centred_line_is_its_own_block():
    assert footnotes([word(PRINTED, 300, 940)], SYSTEM) == []
    centred = word(PRINTED, 400, 756)  # just under the footnote, but not from its edge
    assert footnotes([*FOOTNOTE, centred], SYSTEM) == footnotes(FOOTNOTE, SYSTEM)


def test_a_short_line_alone_under_the_music_is_no_footnote():
    assert footnotes([word("Fine.", 700, 700)], SYSTEM) == []


def test_the_footnotes_are_written_as_credits_of_their_own_type_after_the_head():
    score = ElementTree.fromstring(
        "<score-partwise><work><work-title>T</work-title></work>"
        "<credit page='1'><credit-type>subtitle</credit-type><credit-words>S</credit-words>"
        "</credit><part-list/><part id='P1'/></score-partwise>"
    )
    write_footnotes(["(1) One.", "(2) Two."], score, page=3)
    assert [child.tag for child in score] == [
        "work",
        "credit",
        "credit",
        "credit",
        "part-list",
        "part",
    ]
    written = [c for c in score.findall("credit") if c.findtext("credit-type") == "footnote"]
    assert [(c.get("page"), c.findtext("credit-words")) for c in written] == [
        ("3", "(1) One."),
        ("3", "(2) Two."),
    ]


# Pieces beginning in the middle of a page -----------------------------------------------------

NEXT_LINE = [Staff(100, 1100, 1400, 1140), Staff(100, 1220, 1400, 1260)]
INSTRUCTION = [
    word("(3-4) When this exercise is mastered, repeat", 200, 720),
    word("the preceding one.", 200, 754),
]
NUMBER = word("N. 2.", 715, 680)  # centred on the staff, just over the instruction


def test_a_piece_beginning_between_two_lines_has_its_number_and_instruction_as_its_head():
    fingerings = word("1 2 1 2", 300, 680)  # in the number's row, no part of it
    heads = piece_heads([NUMBER, fingerings, *INSTRUCTION], [SYSTEM, NEXT_LINE])
    assert heads == [
        Head(1, "N. 2.", ("(3-4) When this exercise is mastered, repeat the preceding one.",))
    ]
    assert heads[0].found == (NUMBER, *INSTRUCTION)


def test_the_head_of_a_piece_is_no_words_at_the_notes():
    lines = [NUMBER, *INSTRUCTION, word("dolce", 600, 1150)]
    heads = piece_heads(lines, [SYSTEM, NEXT_LINE])
    staves = [*SYSTEM, *NEXT_LINE]
    assert kept(lines, staves) == ["(3-4) When this exercise is mastered, repeat", "dolce"]
    assert [each.text for each in expression_words(lines, staves, False, heads)] == ["dolce"]


def test_a_number_alone_begins_a_piece_and_a_word_alone_or_a_number_off_centre_does_not():
    assert piece_heads([NUMBER], [SYSTEM, NEXT_LINE]) == [Head(1, "N. 2.", ())]
    assert piece_heads([word("Fine.", 715, 680)], [SYSTEM, NEXT_LINE]) == []
    assert piece_heads([word("N. 2.", 200, 680)], [SYSTEM, NEXT_LINE]) == []
    assert piece_heads([NUMBER], [SYSTEM]) == [], "nothing begins after the last line"


def test_an_instruction_with_no_title_over_it_is_a_head_of_paragraphs_alone():
    between_the_staves = word("N. 2.", 715, 560)  # of the line before: not over the piece
    heads = piece_heads([between_the_staves, *INSTRUCTION], [SYSTEM, NEXT_LINE])
    assert heads == [
        Head(1, "", ("(3-4) When this exercise is mastered, repeat the preceding one.",))
    ]


def test_a_tempo_between_two_lines_begins_no_piece():
    tempo = word("Un peu mouvementé (mais très peu)", 120, 720)
    tempo = replace(tempo, right=tempo.left + 0.5 * 1300)  # as wide as a sentence, on a line
    assert piece_heads([tempo], [SYSTEM, NEXT_LINE]) == []
    assert [head.title for head in piece_heads([NUMBER, tempo], [SYSTEM, NEXT_LINE])] == ["N. 2."]
    whole = replace(tempo, right=tempo.left + 0.9 * 1300)  # from margin to margin: a paragraph
    assert len(piece_heads([whole], [SYSTEM, NEXT_LINE])) == 1


def test_a_centred_line_over_the_title_is_the_dedication():
    page = [line("flutetunes.com", 670, 20), line("Badinerie", 650, 70, height=45)]

    header = header_of(page, WIDTH, STAFF)
    score = ElementTree.fromstring("<score-partwise><part-list/></score-partwise>")
    write_header(header, score)

    assert (header.title, header.dedication) == ("Badinerie", "flutetunes.com")
    credit = score.find("credit")
    assert (credit.findtext("credit-type"), credit.findtext("credit-words")) == (
        "dedication",
        "flutetunes.com",
    )


@pytest.mark.parametrize(
    ("page", "found"),
    [
        ([], False),
        ([line("- 12 -", 700, 1950)], True),
        ([line("12", 60, 30)], True),
        ([line("12", 700, 1000)], False),
        ([line("Op. 12", 700, 30)], False),
    ],
)
def test_a_number_at_the_head_or_the_foot_numbers_the_page(page, found):
    assert numbered(page, 2000) is found


def test_a_first_page_without_a_number_is_marked_so():
    score = ElementTree.fromstring("<score-partwise><part-list/></score-partwise>")

    write_unnumbered(score)

    field = score.find("identification/miscellaneous/miscellaneous-field")
    assert field.get("name") == "euterpes-unnumbered"
