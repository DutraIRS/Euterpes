"""Which words are said, and where: rules seen on engraved pages, each on the least page with it."""

import pytest

from euterpes.core.reading.notes import read_chords
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word
from euterpes.core.reading.staves import find_systems
from euterpes.core.reading.titles import read_titles
from euterpes.core.reading.words import lyric_fonts, read_words, unsung_staves

SPACE = 1.75


def _word(text, left, bottom, size=11.0, bold=False, italic=False, width=None, font="C059-Roman"):
    width = width if width is not None else 0.13 * len(text) * size
    box = Box(left, bottom - 0.25 * size, left + width, bottom)
    return Word(text, box, size, font, bold, italic)


def _whole(x, y=45.25):
    return Glyph("noteheads.s0", Box(x, y - 0.95, x + 2.3, y + 0.95), x, y, 20.0, "Emmentaler-20")


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _bar(x, top=40, width=0.3):
    return _line(x, top, x, top + 4 * SPACE, width=width)


def _page(glyphs, words, tops=(40,), strokes=(), number=0):
    lines = [_line(20, top + n * SPACE, 180, top + n * SPACE) for top in tops for n in range(5)]
    return Page(number, 210, 297, tuple(glyphs), tuple(words), strokes=(*lines, *strokes))


def _read(glyphs, words, index=0, held=None, **more):
    page = _page(glyphs, words, **more)
    systems = find_systems(page)
    found = read_chords(page, systems, index)
    known = {} if held is None else {"held": held}
    return read_words(page, systems, index, found, (), **known)


def _said(words):
    return [(chord, text) for chord, text, _below, _style in words.at_notes]


TITLE = _word("Song", 90, 15, 17.0, bold=True, width=20, font="C059-Bold")


def test_a_line_flush_left_under_the_title_is_the_metre_or_the_poet():
    metre = [_word("7", 20, 26), _word("7.", 22, 26), _word("and", 26, 26), _word("more", 31, 26)]
    words = _read([_whole(30)], [TITLE, *metre, _word("dolce", 30, 37, italic=True)])
    assert _said(words) == [(0, "dolce")]


def test_a_line_at_the_left_right_over_the_music_is_the_name_of_the_piece():
    composer = _word("Nobody", 160, 22, width=20)
    words = [TITLE, composer, _word("Words:", 20, 22), _word("Allegro", 20, 35)]
    page = _page([_whole(30)], words)
    header = read_titles(page, find_systems(page)).fields
    assert (header["composer"], header["piece"]) == ("Nobody", "Allegro")
    assert _read([_whole(30)], words).at_notes == ()


def test_the_name_of_the_part_over_a_later_page_is_no_word_at_a_note():
    page = {"tops": (60,), "number": 1}
    words = [_word("2", 20, 14), _word("Violin", 20, 30, italic=True)]
    assert _read([_whole(30, 65.25)], words, **page).at_notes == ()


def test_a_letter_alone_over_the_staff_is_no_tempo():
    letter = _word("A", 50, 37, 13.0, bold=True, font="C059-Bold")
    words = _read([_whole(50)], [letter])
    assert words.tempos == ()


def test_a_number_in_a_line_of_words_is_no_page_number():
    line = [_word("No.", 170, 20, 9.0), _word("1", 175, 20, 9.0), _word("dolce", 50, 20.5, 9.0)]
    words = _read([_whole(50, 35.25)], line, tops=(30,), number=1)
    assert "dolce" in [text for _chord, text in _said(words)]


@pytest.mark.parametrize("text", ["Op. 4", "No. 1", "BWV 533"])
def test_a_catalogue_number_over_a_line_is_no_word_at_a_note(text):
    first, second = text.split()
    words = [_word(first, 50, 97), _word(second, 50 + 0.13 * len(first) * 11 + 1, 97)]
    assert _read([_whole(50), _whole(50, 105.25)], words, index=1, tops=(40, 100)).at_notes == ()


def test_a_jump_is_of_the_note_before_the_double_bar_line_it_ends_at():
    # Fine ends at the bar line, but the note after it is the nearer one.
    bars = [_bar(99.2), _bar(100, width=0.9)]
    fine = _word("Fine", 94, 52, italic=True, width=6)
    words = _read([_whole(60), _whole(97 + 6)], [fine], strokes=bars)
    assert _said(words) == [(0, "Fine")]


def test_a_jump_between_two_lines_is_of_the_one_with_the_double_bar_line():
    bars = [_bar(149.2), _bar(150, width=0.9)]
    words = [_word("Da", 142, 53, width=3), _word("Capo", 146, 53, width=5)]
    glyphs = [_whole(140), _whole(140, 60.25)]
    page = {"tops": (40, 55), "strokes": bars}
    assert _said(_read(glyphs, words, **page)) == [(0, "Da Capo")]
    assert _said(_read(glyphs, words, index=1, **page)) == []


def test_a_jump_between_the_staves_of_a_line_is_of_that_line():
    """Though the next line has a double bar line right under it."""
    joins = [_line(20, top, 20, top + 22, width=0.3) for top in (40, 90)]
    double = [_line(149.2, 90, 149.2, 112, width=0.3), _line(150, 90, 150, 112, width=0.9)]
    fine = _word("Fine", 144, 52, italic=True, width=6)
    glyphs = [_whole(140), _whole(140, 60.25), _whole(140, 95.25), _whole(140, 110.25)]
    page = {"tops": (40, 55, 90, 105), "strokes": [*joins, *double]}
    assert _said(_read(glyphs, [fine], **page)) == [(0, "Fine")]
    assert _said(_read(glyphs, [fine], index=1, **page)) == []


def test_words_after_a_dynamic_are_said_at_the_dynamics_note():
    page = _page([_whole(50), _whole(60)], [_word("dolce", 56, 53, italic=True)])
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    words = read_words(page, systems, 0, found, (), dynamics=[(0, 50, 55, 52)])
    assert _said(words) == [(0, "dolce")]


def test_words_right_before_a_dynamic_are_said_at_the_dynamics_note():
    page = _page([_whole(50), _whole(60)], [_word("poco", 53, 53, italic=True, width=5)])
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    words = read_words(page, systems, 0, found, (), dynamics=[(1, 58.5, 62, 52)])
    assert _said(words) == [(1, "poco")]


def test_words_are_of_the_bar_they_begin_in():
    # The last note of the bar before is the nearer one.
    words = _read(
        [_whole(50), _whole(59)], [_word("dolce", 54, 53, italic=True)], strokes=[_bar(53.6)]
    )
    assert _said(words) == [(1, "dolce")]


def test_words_over_an_empty_stretch_go_to_the_nearest_note_of_their_bar():
    words = _read([_whole(80), _whole(120)], [_word("Stop", 40, 37)], strokes=[_bar(110)])
    assert _said(words) == [(0, "Stop")]


def test_words_of_a_line_with_no_bar_lines_go_to_the_note_they_begin_right_at():
    """No bar line says which bar they are in: a note of the other staff does."""
    joined = _line(20, 40, 20, 63 + 4 * SPACE)
    words = _read(
        [_whole(80), _whole(84, 68.25)], [_word("Stop", 84, 37)], tops=(40, 63), strokes=[joined]
    )
    assert _said(words) == [(1, "Stop")]


def test_the_remarks_of_two_notes_are_two_however_near():
    # Nine tenths of their size apart: more than a word space.
    size = 11 * 25.4 / 72
    poco = _word("poco", 50, 53, italic=True, width=6)
    rit = _word("rit.", 56 + 0.8 * size, 53, italic=True, width=4)
    words = _read([_whole(50), _whole(59)], [poco, rit])
    assert _said(words) == [(0, "poco"), (1, "rit.")]


def test_chord_names_in_a_row_are_each_at_its_note_with_their_raised_numbers():
    sans = {"font": "NimbusSans-Regular", "width": 3.0}
    row = [_word("C", 50, 37, 13.0, **sans), _word("G", 54.5, 37, 13.0, **sans)]
    row += [_word("7", 58, 35, 9.2, font="NimbusSans-Regular", width=1.5)]
    row += [_word("/F", 59.6, 37, 13.0, **sans)]
    words = _read([_whole(50), _whole(54.5)], row)
    assert _said(words) == [(0, "C"), (1, "G7/F")]


def _sung(*words, held=None, notes=(50, 60, 70, 80), extra=()):
    read = _read([_whole(x) for x in notes], [*words, *extra], held=held)
    return [(s.chord, s.text) for s in read.syllables]


def _at(text, x, font="C059-Roman"):
    """A syllable centred on the whole note at ``x``."""
    return _word(text, x + 1.15 - 2, 53, width=4, font=font)


def test_a_syllable_held_over_several_notes_is_set_flush_with_the_first():
    held = _word("glo", 60, 53, width=9)  # its middle is nearer to the note after
    got = _sung(_at("Sing", 50), held, _at("ry", 80), held=(2,))
    assert got == [(0, "Sing"), (1, "glo"), (3, "ry")]


def test_two_words_on_one_note_are_one_syllable():
    mid, the = _word("'mid", 57.4, 53, width=3.4), _word("the", 61.6, 53, width=3.3)
    got = _sung(_at("Come", 50), mid, the, _at("snow", 70), _at("falls", 80))
    assert got == [(0, "Come"), (1, "'mid the"), (2, "snow"), (3, "falls")]


def test_a_sign_set_right_after_a_syllable_is_of_the_same_note():
    oh, sign = _word("Oh", 59.4, 53, width=3.4), _word("!", 63.0, 53, width=0.3)
    got = _sung(_at("Come", 50), oh, sign, _at("snow", 70), _at("falls", 80))
    assert got == [(0, "Come"), (1, "Oh !"), (2, "snow"), (3, "falls")]


def test_a_syllable_at_its_own_note_is_not_joined_to_the_next_however_the_two_fall():
    """A word whose hyphens were left out for want of room has both its notes over it."""
    birds, singing = _at("are", 60), _word("singing,", 63.9, 53, width=19.25)
    got = _sung(_at("birds", 50), birds, singing)
    assert got == [(0, "birds"), (1, "are"), (2, "singing,")]


def test_a_remark_on_the_line_of_the_lyrics_in_a_font_of_its_own_is_not_sung():
    dolce = _word("dolce", 90, 53, italic=True, font="C059-Italic")
    lyrics = [_at("One", 50), _at("two", 60), _at("three", 70)]
    words = _read([_whole(x) for x in (50, 60, 70, 90)], [*lyrics, dolce])
    assert [s.text for s in words.syllables] == ["One", "two", "three"]
    assert _said(words) == [(3, "dolce")]


def test_a_row_of_remarks_that_falls_under_the_notes_is_no_lyrics_of_a_piece():
    # Of all the words in this font, over the piece, most are not at notes.
    row = [_at("un", 50), _at("poco", 60), _at("dim", 70)]
    away = [_word("sempre", 24 + 12 * n, 153, width=5) for n in range(5)]
    glyphs = [_whole(50), _whole(60), _whole(70), _whole(100, 145.25)]
    page = _page(glyphs, [*row, *away], tops=(40, 140))
    assert lyric_fonts([(page, find_systems(page))]) == frozenset()


def test_three_remarks_at_notes_of_a_long_line_are_no_lyrics():
    """*poco*, *leggiero* and *dolce* under one line of quick notes, each right at one."""
    words = [_at(text, x) for text, x in (("poco", 40), ("leggiero", 85), ("dolce", 130))]
    for step, lines, sung in (
        (5, (), False),
        (15, (), True),
        (5, (_line(44, 52.9, 60, 52.9),), True),
    ):
        page = _page([_whole(x) for x in range(40, 135, step)], words, strokes=lines)
        fonts = lyric_fonts([(page, find_systems(page))])
        assert fonts == ({("C059-Roman", 11.0)} if sung else set())


def test_a_row_of_chord_names_under_the_notes_is_no_lyrics():
    page = _page([_whole(50), _whole(60), _whole(70)], [_at("Am", 50), _at("Dm", 60), _at("G", 70)])
    assert lyric_fonts([(page, find_systems(page))]) == frozenset()


def test_syllables_of_two_words_sung_on_one_note_do_not_keep_a_row_from_being_lyrics():
    """Each of the two stands beside the note, and only both together at it."""
    glyphs = [_whole(50), _whole(70), _whole(90)]
    row = []
    for middle in (51.15, 71.15, 91.15):
        row += [
            _word("se", middle - 4.7, 53, width=4),
            _word("un", middle + 0.7, 53, width=4),
        ]
    page = _page(glyphs, row)
    fonts = lyric_fonts([(page, find_systems(page))])
    assert fonts == {("C059-Roman", 11.0)}
    systems = find_systems(page)
    sung = read_words(page, systems, 0, read_chords(page, systems, 0), (), sung=fonts)
    assert [syllable.text for syllable in sung.syllables] == ["se un", "se un", "se un"]
    assert sung.at_notes == ()
    alone = _page(glyphs, row[:2])
    said = read_words(alone, systems, 0, read_chords(alone, systems, 0), (), sung=fonts)
    assert said.syllables == () and _said(said) == [(0, "se un")]


def test_two_words_at_notes_under_a_staff_that_never_sings_are_a_remark():
    """The piano's ``dol. express.`` in the font of the lyrics, each word at a note by chance."""
    glyphs = [_whole(x, y) for x in (50, 60, 70) for y in (45.25, 75.25)]
    lyrics = [_at("One", 50), _at("two", 60), _at("three", 70)]
    remark = [_word("dol:", 60, 83, width=4), _word("express:", 70, 83, width=9)]
    page = _page(glyphs, [*lyrics, *remark], tops=(40, 70, 90), strokes=[_line(20, 40, 20, 97)])
    systems = find_systems(page)
    fonts = lyric_fonts([(page, systems)])
    assert unsung_staves([(page, systems)], fonts) == {(3, 1), (3, 2)}
    found = read_chords(page, systems, 0)
    words = read_words(page, systems, 0, found, (), sung=fonts, unsung={1, 2})
    assert [s.text for s in words.syllables] == ["One", "two", "three"]
    assert [text for _, text in _said(words)] == ["dol:", "express:"]


def test_a_voice_that_sings_one_word_is_told_by_the_hyphen_in_it():
    """The bass of a motet that comes in at its end: ``A - ve``."""
    glyphs = [_whole(x, y) for x in (50, 60, 70) for y in (45.25, 75.25)]
    lyrics = [_at("One", 50), _at("two", 60), _at("three", 70)]
    last = [_word("A", 59.15, 83, width=4), _word("ve", 69.15, 83, width=4)]
    for drawn in ((), (_line(65, 82.2, 66, 82.2),)):
        strokes = [_line(20, 40, 20, 97), *drawn]
        page = _page(glyphs, [*lyrics, *last], tops=(40, 70, 90), strokes=strokes)
        laid = [(page, find_systems(page))]
        assert ((3, 1) in unsung_staves(laid, lyric_fonts(laid))) == (not drawn)


def test_a_figure_at_the_start_of_any_line_is_a_bar_number():
    """Over the edge of the staff; one over a note is not."""
    glyphs = [_whole(x, y) for y in (45.25, 85.25) for x in (30, 60)]
    number = _word("5", 19, 77, 8.0)
    assert _said(_read(glyphs, [number], 1, tops=(40, 80))) == []
    assert _said(_read(glyphs, [_word("5", 60, 77, 8.0)], 1, tops=(40, 80))) == [(1, "5")]


def test_a_tempo_at_the_top_of_a_later_page_is_no_title():
    """Bold, over the first line, and it begins right at a note."""
    tempo = _word("Allegro", 50, 36, bold=True, font="C059-Bold")
    assert "Allegro" in str(_read([_whole(50), _whole(90)], [tempo], number=1))


def test_the_words_of_the_highest_voice_of_a_choir_may_be_over_its_staff():
    over = [_word(text, x - 0.85, 36, width=4) for text, x in (("One", 50), ("two", 60), ("O", 70))]
    page = _page([_whole(x) for x in (50, 60, 70)], over)
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    sung = read_words(page, systems, 0, found, (), sung={("C059-Roman", 11.0)}).syllables
    assert [(s.chord, s.text) for s in sung] == [(0, "One"), (1, "two"), (2, "O")]


def test_words_between_two_staves_are_sung_by_the_one_whose_notes_they_are_at():
    """The tenor's, over his staff and under the soprano's words."""
    glyphs = [_whole(x) for x in (50, 90)] + [_whole(x, 75.25) for x in (50, 60, 70, 90)]
    rows = [_at("Ah", 50), _at("men", 90)]
    rows += [
        _word(text, x - 0.85, 58, width=4)
        for text, x in (("One", 50), ("two", 60), ("three", 70), ("four", 90))
    ]
    page = _page(glyphs, rows, tops=(40, 70), strokes=[_line(20, 40, 20, 77)])
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    fonts = {("C059-Roman", 11.0)}
    sung = read_words(page, systems, 0, found, (), sung=fonts).syllables
    assert [(found.chords[s.chord].staff, s.text) for s in sung] == [
        (0, "Ah"),
        (0, "men"),
        (1, "One"),
        (1, "two"),
        (1, "three"),
        (1, "four"),
    ]


def test_words_that_go_on_in_another_font_are_one_text_of_the_first_note():
    """A pedal's stop, then *senza rep.* in italics, which runs on under the next note."""
    slanted = {"italic": True, "font": "C059-Italic", "width": 12}
    stops = [_word("Bourdon", 30, 55, width=14), _word("senza", 45.5, 55, **slanted)]
    assert _said(_read([_whole(30), _whole(46)], stops)) == [(0, "Bourdon senza")]
    apart = [_word("dolce", 30, 55, width=9), _word("rit.", 46, 55, **slanted)]
    assert _said(_read([_whole(30), _whole(46)], apart)) == [(0, "dolce"), (1, "rit.")]
    lower = [stops[0], _word("retenir", 45.5, 55.4, **slanted)]  # its letters stand lower
    assert _said(_read([_whole(30), _whole(46)], lower)) == [(0, "Bourdon"), (1, "retenir")]
