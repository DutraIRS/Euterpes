"""The head of a page: who made the music, in rows and sides, and the texts under the titles."""

from dataclasses import replace

import pytest

from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word
from euterpes.core.reading.phrases import phrases, with_blanks
from euterpes.core.reading.staves import find_systems
from euterpes.core.reading.titles import headings, read_titles, said, texts_under, title_block

TOP = 80.0


def _word(text, left, bottom, size=11.0, bold=False, italic=False, width=None):
    font = "C059-" + ("Bold" if bold else "Italic" if italic else "Roman")
    mm = size * 25.4 / 72
    wide = 0.45 * len(text) * mm if width is None else width
    return Word(text, Box(left, bottom - 0.7 * mm, left + wide, bottom), size, font, bold, italic)


def _middle(text, bottom, size=11.0, middle=105.0, **more):
    wide = 0.45 * len(text) * size * 25.4 / 72
    return _word(text, middle - wide / 2, bottom, size, **more)


def _right(text, bottom, size=11.0, right=190.0, **more):
    return _word(text, right - 0.45 * len(text) * size * 25.4 / 72, bottom, size, **more)


def _page(*words, number=0):
    staff = tuple(
        Stroke("ML", ((20, TOP + n * 1.75), (190, TOP + n * 1.75)), width=0.18) for n in range(5)
    )
    page = Page(number, 210, 297, (), words, strokes=staff)
    return page, find_systems(page)


def _read(*words, number=0):
    return read_titles(*_page(*words, number=number))


TITLE = _middle("Song", 20, 17.4, bold=True)


def test_each_field_keeps_its_lines_as_printed():
    read = _read(TITLE, _right("Composer", 36, italic=True), _right("(1797-1828)", 42))
    assert read.fields["composer"] == "Composer (1797-1828)"
    lines = {
        name: [(line.text, line.size, line.italic) for line in found]
        for name, found in read.lines.items()
    }
    assert lines == {
        "title": [("Song", 17.4, False)],
        "composer": [("Composer", 11.0, True), ("(1797-1828)", 11.0, False)],
    }


def test_the_lines_beside_the_titles_are_known_by_their_row_and_side():
    read = _read(
        _middle("Dedicated", 12),
        TITLE,
        _middle("Subtitle", 27, 12.3, bold=True),
        _word("Poet", 20, 36),
        _middle("Violin", 36, 12.3, bold=True),
        _right("Composer", 36),
        _word("Metre", 20, 42),
        _right("Arranger", 42),
        _word("Allegro", 20, 60),
        _right("Op.4", 60),
    )
    assert read.fields == {
        "dedication": "Dedicated",
        "title": "Song",
        "subtitle": "Subtitle",
        "instrument": "Violin",
        "composer": "Composer",
        "arranger": "Arranger",
        "opus": "Op.4",
        "poet": "Poet",
        "meter": "Metre",
        "piece": "Allegro",
    }


@pytest.mark.parametrize("number", ["Op.39", "BWV996", "D.733", "H.288", "Wq132", "K.deest"])
def test_a_short_name_with_a_number_under_the_composer_is_a_catalogue_number(number):
    fields = _read(TITLE, _right("Composer", 36), _right(number, 42)).fields
    assert (fields["composer"], fields["opus"]) == ("Composer", number)


def test_a_name_with_the_year_after_it_is_no_catalogue_number():
    assert _read(TITLE, _right("Composer", 36), _right("Mai1815", 42)).fields["arranger"]


def test_what_stands_between_the_poet_and_the_composer_says_what_plays_it():
    """However near the poet's name puts it to the left edge."""
    words = [_word("Poet", 20, 36), _word("Violin", 60, 36), _right("Composer", 36)]
    fields = _read(TITLE, *words).fields
    assert (fields["poet"], fields["instrument"]) == ("Poet", "Violin")
    assert "piece" not in fields


def test_a_long_line_over_the_title_is_a_dedication_and_no_text():
    long = _word("Dedicated to all who sing it in the hills around Hall", 30, 12, width=150)
    read = _read(long, TITLE)
    assert read.fields["dedication"] == long.text
    assert not read.texts
    lines = [
        _word("All who sing it in the hills around", 30, 4 + 5 * n, width=90) for n in range(3)
    ]
    read = _read(*lines, replace(TITLE, box=replace(TITLE.box, top=20.0, bottom=26.0)))
    assert [len(text.lines) for text in read.texts] == [3], "three lines are one"


def test_the_years_under_a_name_are_of_the_one_they_stand_under():
    words = [_word("Poet", 20, 36), _right("Composer", 36)]
    dates = [_word("(1750-1819)", 20, 42), _right("(1797-1828)", 42)]
    fields = _read(TITLE, *words, *dates).fields
    assert fields == {
        "title": "Song",
        "composer": "Composer (1797-1828)",
        "poet": "Poet (1750-1819)",
    }


def test_a_year_alone_at_the_right_edge_under_the_title_is_no_page_number():
    words = [_word("Davidica,", 150, 30, italic=True, width=31), _word("1706", 182, 30, width=8)]
    assert _read(TITLE, *words).fields["composer"] == "Davidica, 1706"


def test_a_hymns_metre_is_told_by_its_figures():
    assert _read(TITLE, _word("8.7.8.7.", 20, 30)).fields["meter"] == "8.7.8.7."


def test_one_line_under_the_title_smaller_than_the_names_is_the_lower_subtitle():
    composer = _right("Composer", 36)
    assert "subsubtitle" in _read(TITLE, _middle("Air", 27, 9.8, bold=True), composer).fields
    assert "subtitle" in _read(TITLE, _middle("Air", 27, 12.3, bold=True), composer).fields


def test_a_line_over_the_title_at_an_edge_is_the_running_head_and_nobodys_name():
    read = _read(_right("Somebody", 12, italic=True), TITLE)
    assert read.fields == {"title": "Song"}
    assert [line.text for line in read.head] == ["Somebody"]


def test_three_wide_lines_one_under_another_are_a_text_and_no_names():
    lines = [_word("w" * 40, 20, 34 + 5 * n, italic=True, width=100) for n in range(3)]
    read = _read(TITLE, *lines)
    assert read.fields == {"title": "Song"}
    (text,) = read.texts
    assert (len(text.lines), text.italic, text.centred) == (3, True, False)


def test_a_text_may_set_the_first_line_of_a_paragraph_in():
    lefts = (24, 20, 20, 24, 20)
    lines = [_word("w" * 40, left, 34 + 5 * n, width=100) for n, left in enumerate(lefts)]
    (text,) = _read(TITLE, *lines).texts
    assert len(text.lines) == 5


def test_names_in_a_narrow_column_are_no_text():
    column = [_right(text, 34 + 5 * n) for n, text in enumerate(("Composer", "Arranger", "Op.4"))]
    read = _read(TITLE, *column)
    assert read.texts == () and read.fields["opus"] == "Op.4"


def test_words_with_a_metronome_mark_are_of_the_music():
    words = [_word("Allegro", 30, 40), _word("=", 45, 40), _word("96", 48, 40)]
    assert _read(TITLE, *words, _middle("legato", 40)).fields == {"title": "Song"}


def test_a_remark_in_the_middle_of_a_later_page_is_no_title_for_being_larger_than_the_figures():
    figures = [_word(str(n), 40 + 20 * n, 74, 7.8, italic=True) for n in range(1, 6)]
    for remark in (_middle("Moderato", 73, bold=True), _middle("pizz.", 73, italic=True)):
        assert _read(remark, *figures, number=1).fields == {}
        assert _read(remark, _word("dolce", 30, 73), *figures, number=1).fields == {}
        assert _read(remark, *figures).fields == {"title": remark.text}
    assert _read(_middle("Second", 60, 15.0), *figures, number=1).fields == {"title": "Second"}


def test_a_row_of_chord_names_over_the_music_is_no_title():
    chords = [_word(name, 40 + 60 * n, 60, 14.0) for n, name in enumerate(("C", "Am", "G/B"))]
    words = [_word("la", 30, 70), _word("li", 60, 70)]
    assert _read(TITLE, *chords, *words).fields == {"title": "Song"}
    assert _read(*chords, *words, number=1).fields == {}


def test_a_bold_heading_high_over_a_later_page_is_a_title_though_hardly_larger_than_the_words():
    figures = [_word(str(n), 40 + 20 * n, 74, 7.8, italic=True) for n in range(1, 6)]
    others = [
        _word("cresc.", 60, 74, 11.0, italic=True),
        _word("Secondo", 150, 77, 12.0, bold=True),
    ]
    for left, bottom, name in ((22, 60, "Fugue"), (98, 60, "Secondo")):
        heading = _word(name, left, bottom, 12.0, bold=True)
        found = _read(heading, *others[: 1 + (name == "Secondo")], *figures, number=1)
        assert found.fields == {"title": name}
        low = replace(heading, box=Box(left, 70, heading.box.right, 74))
        assert _read(low, others[0], *figures, number=1).fields == {}


def test_a_word_goes_on_in_another_font_without_a_space_where_none_is():
    site = [_middle("www.", 30, middle=100), _word("Site", 103.6, 30, bold=True)]
    assert _read(TITLE, *site).fields["subtitle"] == "www.Site"


def test_a_bar_number_over_the_clef_is_none_of_the_words_in_italics_too():
    number, finger = _word("17", 20, TOP - 2, 8.0, italic=True), _word("3", 60, TOP - 2, 8.0)
    assert said(*_page(number, finger)) == (finger,)


def test_the_number_of_a_bar_that_goes_on_stands_in_brackets():
    assert said(*_page(_word("(9)", 17, TOP - 2, 8.0))) == ()
    assert len(said(*_page(_word("(9)", 60, TOP - 2, 8.0)))) == 1


def test_a_long_bar_number_reaches_over_the_clef():
    number = _word("118", 20, TOP - 2, 12.0, italic=True)
    assert number.box.right > 20 + 3 * 1.75
    assert said(*_page(number)) == ()


def test_a_mark_over_the_clef_is_no_heading_however_far_left_it_begins():
    """The name of a variation is centred on the clef; a heading begins at the margin."""
    clef = Glyph("clefs.G", Box(21, TOP - 2, 25, TOP + 9), 21, TOP + 5, 20.0, "Emmentaler-20")

    def flush(text, middle):
        page, systems = _page(TITLE, _middle(text, TOP - 6, middle=middle))
        return [line.text for line in title_block(replace(page, glyphs=(clef,)), systems)]

    assert flush("Variation 1", 23) == ["Song"]
    assert flush("Variation 1", 26) == ["Song", "Variation 1"]


def test_a_mark_over_the_clef_of_a_later_line_is_no_heading_of_a_piece():
    lines = [
        ((20, TOP + 40 * k + n * 1.75), (190, TOP + 40 * k + n * 1.75))
        for k in (0, 1)
        for n in range(5)
    ]
    strokes = tuple(Stroke("ML", line, width=0.18) for line in lines)
    clef = Glyph("clefs.G", Box(21, TOP + 38, 25, TOP + 49), 21, TOP + 45, 20.0, "Emmentaler-20")
    for middle, found in ((23, []), (26, ["Variation 1"])):
        words = (_middle("Variation 1", TOP + 34, middle=middle),)
        page = Page(0, 210, 297, (clef,), words, strokes=strokes)
        assert [line.text for line in headings(page, find_systems(page), 1)] == found


def _two_lines(*words):
    """A page with two lines of music, 40 mm apart, and what is written over the second."""
    strokes = tuple(
        Stroke("ML", ((20, y), (190, y)), width=0.18)
        for top in (TOP, TOP + 40)
        for y in (top + n * 1.75 for n in range(5))
    )
    page = Page(0, 210, 297, (), words, strokes=strokes)
    return page, find_systems(page)


def test_what_is_sung_or_played_at_the_left_edge_is_no_heading():
    word = _word("Gloria", 20, TOP + 34)
    assert [line.text for line in headings(*_two_lines(word), 1)] == ["Gloria"]
    assert headings(*_two_lines(word), 1, (word,)) == ()
    names = [_word(text, x, TOP + 34) for text, x in (("Am", 20), ("G7", 60), ("Dm", 100))]
    assert headings(*_two_lines(*names), 1) == ()


def test_the_next_line_of_a_heading_need_not_reach_as_far_as_the_first():
    first = _middle("A piece for those who begin", TOP + 28)
    last = replace(
        first, text="and for their masters", box=replace(first.box, right=first.box.right - 9)
    )
    last = replace(
        last, box=replace(last.box, top=first.box.bottom + 2, bottom=first.box.bottom + 4.7)
    )
    for size, found in ((11.0, 2), (8.0, 1)):
        page, systems = _two_lines(first, replace(last, size=size))
        text = " ".join(line.text for line in headings(page, systems, 1))
        assert ("masters" in text) == (found == 2)


def test_one_line_under_the_last_music_is_a_text_at_the_margin_or_on_the_very_middle():
    """A single word may be there by chance, *Da Capo* is of the music, *Refrain* of the verse."""

    def under(line, *sung):
        page, systems = _page(line, *sung)
        return [[line.text for line in text] for text in texts_under(page, systems, sung)]

    foot = TOP + 20
    assert under(_middle("Example one", foot)) == [["Example one"]]
    assert under(_word("Example one", 20, foot)) == [["Example one"]]
    for line in (
        _middle("Example one", foot, middle=109),
        _middle("dolce", foot),
        _middle("Da Capo", foot),
    ):
        assert under(line) == []
    assert under(_word("Refrain, all:", 20, foot), _word("The", 60, foot)) == []


def test_a_line_or_two_as_wide_as_the_music_are_a_text_if_their_words_are_plain():
    wide = _word("A remark that goes from edge to edge", 24, 34, width=165)
    narrow = _word("A remark that does not", 24, 34, width=120)
    for word, texts in ((wide, 1), (narrow, 0), (replace(wide, bold=True), 0)):
        assert len(_read(TITLE, word).texts) == texts
        under = replace(word, box=Box(word.box.left, TOP + 20, word.box.right, TOP + 23))
        assert len(texts_under(*_page(under), ())) == texts


def test_a_line_at_the_margin_over_the_verses_under_the_music_is_of_them():
    verses = [_word(f"{n} line of a verse of the song", 60, TOP + 40 + 5 * n) for n in (1, 2, 3)]
    page, systems = _page(_word("Refrain:", 20, TOP + 30), *verses)
    said_under = [line.text for text in texts_under(page, systems, ()) for line in text]
    assert said_under == ["Refrain:", *(word.text for word in verses)]


def test_a_large_word_over_the_metre_of_a_later_page_is_a_tempo_and_no_title():
    word = _word("Presto", 40, TOP - 12, 17.4, bold=True)
    page, systems = _page(word, number=1)
    assert read_titles(page, systems).fields == {"title": "Presto"}
    for name in ("four", "timesig.C44"):
        sign = Glyph(name, Box(40, TOP, 42, TOP + 7), 40, TOP + 3.5, 20.0, "Emmentaler-20")
        assert read_titles(replace(page, glyphs=(sign,)), systems).fields == {}


def test_a_row_at_the_left_clear_over_the_name_of_the_piece_is_a_text():
    row = _word("Grade", 20, 40), _word("three", 60, 40)
    found = _read(TITLE, *row, _word("A name", 20, 68), _word("of two lines", 20, 72))
    assert found.fields == {"title": "Song", "piece": "A name of two lines"}
    assert [text.lines for text in found.texts] == [("Grade three",)]


def test_a_blank_to_write_in_stands_on_the_line_of_the_words_beside_it():
    """Its ink is under the line."""
    name, date = _word("Name:", 20, 40), _word("Date:", 100, 40)
    blanks = [Word("____", Box(x, 40.2, x + 30, 40.4), 11.0, "C059-Roman") for x in (31, 111)]
    page = Page(0, 210, 297, (), (name, blanks[0], date, blanks[1]))
    assert [line.text for line in phrases(with_blanks(page).words)] == ["Name: ____", "Date: ____"]
