"""The words of a scanned page: the title, the composer, the instruction, the words at notes."""

from xml.etree import ElementTree

import pytest

from euterpes.omr_words import (
    Head,
    Header,
    Line,
    Staff,
    expression_words,
    footnotes,
    header_of,
    merged,
    numbered,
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
    assert (header.poet, header.subtitle) == ("", "Ave Maria")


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


def test_a_word_does_not_go_to_a_note_of_another_system():
    other = Staff(UPPER.left, UPPER.top - 100, UPPER.right, UPPER.bottom - 100)
    over = word("dolce", 300, UPPER.top - 30)
    notes = [(300.0, UPPER.top - 90.0), (700.0, UPPER.top + 10.0)]
    assert place([over], [other, UPPER], notes, [[other], [UPPER]]) == [(over, 1, True)]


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
