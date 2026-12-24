"""Words read from a page: the header, tempo, words at notes and lyrics."""

from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

from euterpes.core.engraving.letters import tail_of
from euterpes.core.page_scale import POINT_MM
from euterpes.core.reading.notes import Chord, Found, Head, read_chords
from euterpes.core.reading.page import Box, Glyph, Page, Stroke, Word, from_json
from euterpes.core.reading.phrases import Phrase, phrases, with_raised_letters
from euterpes.core.reading.staves import find_systems
from euterpes.core.reading.titles import read_titles
from euterpes.core.reading.words import (
    _at_note,
    _hyphen_between,
    _metronome_beat,
    _metronome_chord,
    read_words,
)

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "pdf"


def _song():
    page = from_json((FIXTURES / "song.page.json").read_text(encoding="utf-8"))
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    return page, systems, found, read_words(page, systems, 0, found, ())


def _word(text, left, bottom, size=10.0, font="C059-Roman", bold=False, italic=False, width=None):
    width = width if width is not None else 0.6 * len(text) * size * 25.4 / 72 / 1.6
    top = bottom - size * 25.4 / 72 * 0.7
    return Word(text, Box(left, top, left + width, bottom), size, font, bold, italic)


def _whole(x, y):
    box = Box(x, y - 0.95, x + 2.3, y + 0.95)
    return Glyph("noteheads.s0", box, x, y, 20.0, "Emmentaler-20")


def _line(x1, y1, x2, y2, width=0.18):
    return Stroke("ML", ((x1, y1), (x2, y2)), width=width)


def _made(glyphs, words, taken=()):
    lines = [_line(20, 40 + n * 1.75, 180, 40 + n * 1.75) for n in range(5)]
    page = Page(0, 210, 297, tuple(glyphs), tuple(words), strokes=tuple(lines))
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    return page, systems, found, read_words(page, systems, 0, found, taken)


def test_words_side_by_side_are_one_phrase():
    size = 15.65
    mm = size * 25.4 / 72
    first = _word("Prelude,", 10, 20, size, width=mm * 3)
    second = _word("Op.", first.box.right + 1, 20, size, width=mm)
    third = _word("11", second.box.right + 1, 20, size, width=mm)
    apart = _word("No.", third.box.right + 8, 20, size, width=mm)
    other = _word("x", apart.box.right + 0.1, 20, size, font="C059-Bold", width=mm)
    made = phrases([first, second, third, apart, other])
    assert [p.text for p in made] == ["Prelude, Op. 11", "No.", "x"]


def test_the_header_gives_title_and_composer():
    page, systems, _found, _words = _song()
    assert read_titles(page, systems).fields == {"title": "Song", "composer": "Nobody"}


def test_a_bold_word_over_the_staff_is_the_tempo_with_its_metronome_mark():
    _, _, _, words = _song()
    (tempo,) = words.tempos
    assert tempo.words == "Andante"
    assert tempo.beat == Fraction(1, 4) and tempo.per_minute == 72
    word = next(word for word in _song()[0].words if word.text == "Andante")
    assert (tempo.x, tempo.size) == (word.box.left, word.size)
    assert tempo.base == pytest.approx(word.box.bottom)


def test_the_metronome_marks_note_is_no_music():
    _, _, found, words = _song()
    kept = [c for n, c in enumerate(found.chords) if n not in words.metronome_chords]
    assert len(kept) == 9 and not any(c.small for c in kept)


def test_italic_words_go_to_their_notes():
    _, _, _, words = _song()
    said = [(at, text, below) for at, text, below, _look in words.at_notes]
    assert said == [(2, "dolce", False), (8, "cresc.", True)]
    looks = [look for *_, look in words.at_notes]
    assert [(look.italic, look.bold) for look in looks] == [(True, False)] * 2
    assert [look.size for look in looks] == pytest.approx([10.96, 10.96], abs=0.01)


def test_words_at_notes_are_told_with_their_place():
    """As LilyPond set them: from the left of their note, half a space off the staff."""
    _, _, _, words = _song()
    over, under = (look for *_, look in words.at_notes)
    assert (over.beside, over.under) == pytest.approx((0.0, -0.55), abs=0.05)
    assert under.beside == pytest.approx(0.0, abs=0.05)
    assert under.under > 4.5


@pytest.mark.parametrize(("foot", "under"), [(98.0, 8.0), (None, 7.0)])
def test_words_are_placed_by_the_staff_and_the_middle_of_their_note(foot, under):
    """Without a letter that stands on the line, by how far the tails of theirs hang."""
    system = SimpleNamespace(
        staves=[SimpleNamespace(lines=(top,), space=2.0) for top in (40.0, 82.0)]
    )
    found = SimpleNamespace(chords=[SimpleNamespace(x=50.0, middle=51.0, staff=1)])
    size = 2.0 / tail_of("gg", 25.4 / 72)  # their tails hang two millimetres
    words = Phrase("gg", Box(54, 90, 60, 98), size, False, True, foot)
    chord, text, below, look = _at_note(system, found, 0, words, True)
    assert (chord, text, below, look.italic) == (0, "gg", True, True)
    assert (look.beside, look.across, look.under) == pytest.approx((2.0, 3.0, under), abs=0.01)


def test_lyrics_are_syllables_with_their_hyphens_and_extender():
    _, _, _, words = _song()
    got = [(s.text, s.syllabic, s.extender) for s in words.syllables]
    assert got == [
        ("Sing", "single", False),
        ("a", "single", False),
        ("mer", "begin", False),
        ("ry", "end", False),
        ("tune", "single", True),
        ("to", "begin", False),
        ("geth", "middle", False),
        ("er", "end", False),
    ]
    assert {s.verse for s in words.syllables} == {1}
    assert [s.chord for s in words.syllables] == [0, 1, 2, 3, 4, 6, 7, 8]


def test_upright_digits_left_of_a_line_are_a_bar_number():
    five = _word("5", 12, 38, 7.8)
    _, _, _, words = _made([_whole(50, 45.25)], [five])
    assert words.at_notes == ()


def test_syllables_that_nearly_touch_are_of_one_word_though_no_hyphen_is_drawn():
    """There was no room for it. The space between two words is wider."""
    word = _word("glo", 40, 50, width=5.0)
    em = 10.0 * 25.4 / 72
    assert _hyphen_between(word, 45 + 0.16 * em, [], 1.75)
    assert not _hyphen_between(word, 45 + 0.2 * em, [], 1.75)


def test_two_words_under_a_staff_are_no_lyrics():
    chords = [_whole(50, 45.25), _whole(70, 45.25)]
    spoken = [_word("one", 49, 53), _word("two", 69, 53)]
    _, _, _, words = _made(chords, spoken)
    assert words.syllables == ()
    assert [(text, below) for _n, text, below, _s in words.at_notes] == [
        ("one", True),
        ("two", True),
    ]


def test_a_row_of_smaller_text_under_the_lyrics_is_a_footer_and_no_second_verse():
    chords = [_whole(50, 45.25), _whole(70, 45.25), _whole(90, 45.25)]
    verse = [_word("la", 49.8, 53), _word("la", 69.8, 53), _word("la", 89.8, 53)]
    credit = [_word("Typeset", 49, 58, 7.0), _word("using", 69, 58, 7.0), _word("it", 89, 58, 7.0)]
    _, _, _, words = _made(chords, verse + credit)
    assert [(s.text, s.verse) for s in words.syllables] == [("la", 1)] * 3


def test_a_word_left_of_the_staves_is_left_out():
    piano = _word("Piano", 8, 45, width=9.0)
    _, _, _, words = _made([_whole(50, 45.25)], [piano])
    assert words.at_notes == () and words.syllables == ()


def test_a_metronome_mark_alone_is_a_tempo_without_words():
    head = Glyph("noteheads.s2", Box(40, 31, 42.0, 32.7), 40, 31.85, 14.0, "Emmentaler-14")
    equals = _word("=", 44, 32.6, width=1.8)
    number = _word("132", 47, 33.4, width=4.5)
    _, _, found, words = _made([_whole(50, 45.25), head], [equals, number])
    (tempo,) = words.tempos
    assert tempo.words == "" and tempo.per_minute == 132
    assert not found.chords[0].small
    assert (tempo.x, tempo.size, tempo.base) == (40, number.size, 33.4), "from its note on"


def test_a_metronome_mark_whose_note_is_not_found_tells_no_place():
    equals, number = _word("=", 44, 32.6, width=1.8), _word("132", 47, 33.4, width=4.5)
    _, _, _, words = _made([_whole(50, 45.25)], [equals, number])
    assert [(tempo.x, tempo.size) for tempo in words.tempos] == [(44, 0)]


def test_letters_that_hang_do_not_lower_the_line_of_a_tempo():
    tempo = _word("Largo", 40, 33, 11.0, bold=True, font="C059-Bold")
    _, _, _, words = _made([_whole(50, 45.25)], [tempo])
    assert words.tempos[0].base == pytest.approx(
        33 - tail_of("Largo", 11.0 * POINT_MM), abs=0.02
    )


@pytest.mark.parametrize(
    ("words", "beat", "number"),
    [
        (["\u2669", "=", "120"], Fraction(1, 4), 120),
        (["\u266a.", "=", "96"], Fraction(3, 16), 96),
        (["(\U0001d15e", "=", "c.", "60)"], Fraction(1, 2), 60),
        (["\u266a=88"], Fraction(1, 8), 88),
    ],
)
def test_a_metronome_mark_in_bold_with_its_note_as_a_letter_is_no_word_of_the_tempo(
    words, beat, number
):
    """MuseScore sets a tempo and its mark in one bold text."""
    x, made = 45.0, [_word("Allegro", 25, 33, bold=True, font="Edwin-Bold", width=15.0)]
    for text in words:
        made.append(_word(text, x, 33, bold=True, font="Edwin-Bold", width=1.5 * len(text)))
        x = made[-1].box.right + 1
    _, _, _, read = _made([_whole(30, 45.25), _whole(60, 45.25)], made)
    (tempo,) = read.tempos
    assert (tempo.words, tempo.beat, tempo.per_minute) == ("Allegro", beat, number)
    assert not read.at_notes


def test_the_dot_of_a_metronome_marks_note_may_be_a_sign():
    letter, equals = _word("\u2669", 40, 33, width=1.5), _word("=", 44, 33, width=1.5)
    dot = Glyph("dots.dot", Box(41.8, 31.8, 42.4, 32.4), 41.8, 32.1, 20.0, "Leland")
    page = Page(0, 210, 297, (dot,), (letter, equals))
    assert _metronome_beat(page, equals, 1.75, letter) == Fraction(3, 8)
    assert _metronome_beat(replace(page, glyphs=()), equals, 1.75, letter) == Fraction(1, 4)


def test_bold_italics_over_the_staff_are_said_at_a_note_and_no_tempo():
    fine = _word("Fine", 60, 33, bold=True, italic=True, font="C059-BdIta")
    _, _, _, words = _made([_whole(60, 45.25)], [fine])
    assert not words.tempos and [text for _, text, *_ in words.at_notes] == ["Fine"]


def test_two_tempos_over_one_line_have_each_its_own_metronome_mark():
    marks = []
    for left, name, number in ((40, "Andante", "60"), (100, "Allegro", "120")):
        marks += [_word(name, left, 33, bold=True, font="C059-Bold", width=15.0)]
        marks += [_word("=", left + 21, 33, width=1.8), _word(number, left + 24, 33, width=4.0)]
    heads = [
        Glyph("noteheads.s2", Box(x, 31, x + 2, 32.7), x, 31.85, 14.0, "E-14") for x in (57, 117)
    ]
    _, _, _, words = _made([_whole(50, 45.25), _whole(110, 45.25), *heads], marks)
    assert [(t.words, t.per_minute) for t in words.tempos] == [("Andante", 60), ("Allegro", 120)]


def test_words_already_taken_are_left_out():
    spoken = _word("dolce", 49, 38, italic=True)
    _, _, _, words = _made([_whole(50, 45.25)], [spoken], taken=[spoken])
    assert words.at_notes == ()


def test_the_footer_with_the_licence_is_no_words_at_notes():
    # The line that credits the typesetter or names the licence, and all below it, is the page's
    # footer, however near the last system it stands.
    dolce = _word("dolce", 49, 52, italic=True)
    footer = [_word("Public", 49, 60, 9.0), _word("Domain", 59, 60, 9.0), _word("by", 49, 64, 7.0)]
    _, _, _, words = _made([_whole(50, 45.25)], [dolce, *footer])
    assert [text for _n, text, _below, _style in words.at_notes] == ["dolce"]


def test_a_line_of_the_title_block_flush_right_names_no_words_at_notes():
    # The opus number set under the composer is part of the title block, not a word at a note.
    title = _word("Song", 90, 15, 17.0, font="C059-Bold", bold=True, width=20)
    composer = _word("Nobody", 160, 22, 11.0, width=20)
    opus = _word("Op. 5", 162, 27, 11.0, width=18)
    tempo = _word("dolce", 150, 37, 11.0, italic=True)
    _, _, _, words = _made([_whole(150, 45.25), _whole(170, 45.25)], [title, composer, opus, tempo])
    assert [text for _n, text, _below, _style in words.at_notes] == ["dolce"]


def test_the_running_head_beside_a_page_number_is_no_words_at_notes():
    # A page after the first has its page number far over the staves and, on its line, the title
    # again; a bar number close over the staff has no such line.
    page_number = _word("2", 12, 30)
    head = _word("Franz", 49, 30, italic=True)
    dolce = _word("dolce", 49, 38, italic=True)
    _, _, _, words = _made([_whole(50, 45.25)], [page_number, head, dolce])
    assert [text for _n, text, _below, _style in words.at_notes] == ["dolce"]


@pytest.mark.parametrize(("number", "said"), [(1, [(50, "Primo", False, True)]), (0, [])])
def test_whose_page_it_is_of_two_players_is_said_at_the_first_note_after_page_one(number, said):
    page, _, _, _ = _made([_whole(90, 45.25), _whole(50, 45.25)], [])
    head = (_word("4", 12, 12), _word("Marches", 80, 12), _word("Primo", 97, 22, bold=True))
    page = replace(page, number=number, words=head)
    systems = find_systems(page)
    found = read_chords(page, systems, 0)
    words = read_words(page, systems, 0, found, ())
    read = [(round(found.chords[at].x), *rest, look.bold) for at, *rest, look in words.at_notes]
    assert read == said


def test_a_row_set_as_a_sentence_under_quick_notes_is_a_direction_not_lyrics():
    heads = [_whole(50 + 4 * n, 43.5) for n in range(12)]
    even = (("molto", 50.0), ("agitato", 59.2), ("subito", 68.4))
    sentence = [_word(text, left, 58.0, width=8.0) for text, left in even]
    _, _, _, words = _made(heads, sentence)
    assert words.syllables == ()
    assert [text for _n, text, _below, _style in words.at_notes] == ["molto agitato subito"]
    at_notes = (("La", 50.0), ("belle", 59.2), ("rose", 71.2))
    sung = [_word(text, left, 58.0, width=8.0) for text, left in at_notes]
    assert len(_made(heads, sung)[3].syllables) == 3


def test_remarks_side_by_side_that_begin_at_notes_are_no_lyrics():
    heads = [_whole(40 + 20 * n, 43.5) for n in range(5)]
    middle = heads[3].box.middle_x
    said = [
        _word(text, left, 58.0, italic=True, width=8.0)
        for text, left in (("dolce", 40.0), ("cantabile", 60.0), ("legato", middle - 4))
    ]
    _, _, _, words = _made(heads, said)
    assert words.syllables == ()
    assert [text for _n, text, _below, _style in words.at_notes] == ["dolce", "cantabile", "legato"]
    said[1] = _word("cantabile", heads[1].box.middle_x - 4, 58.0, italic=True, width=8.0)
    assert len(_made(heads, said)[3].syllables) == 3


def test_the_lines_of_a_text_under_the_last_music_are_no_words_at_notes():
    notes = [_whole(40, 43.5), _whole(80, 43.5)]
    text = [_word(line, 40, 56 + 5 * n) for n, line in enumerate(("Translation", "He", "When"))]
    _, _, _, words = _made(notes, text)
    assert not words.at_notes
    _, _, _, words = _made(notes, text[:1])
    assert [said[1] for said in words.at_notes] == ["Translation"]
    heading = _word("In English", 20.2, 52)
    _, _, _, words = _made(notes, [heading, *text])
    assert not words.at_notes and words.texts[0][0].text == "In English"


def test_a_line_too_high_for_a_tempo_is_the_name_of_the_piece():
    title = _word("Sonata", 90, 12, 18.0, bold=True)
    composer = _word("Bach", 174, 17)
    piece = _word("Poco", 40, 22, 12.0, bold=True)
    page, systems, _, words = _made([_whole(40, 43.5)], [title, composer, piece])
    assert read_titles(page, systems).fields["piece"] == "Poco"
    assert not words.tempos


def test_a_grace_note_under_a_metronome_mark_is_not_its_note():
    """The mark's note stands level with the ``=``, and a flag of its own on its stem over it."""
    head = Glyph("noteheads.s2", Box(40, 31, 42.0, 32.7), 40, 31.85, 14.0, "Emmentaler-14")
    grace = Glyph("noteheads.s2", Box(42, 37.4, 43.5, 38.6), 42, 38.25, 14.0, "Emmentaler-14")
    flag = Glyph("flags.u3", Box(43.4, 33, 44.4, 36), 43.4, 33.5, 14.0, "Emmentaler-14")
    equals = _word("=", 44, 32.6, width=1.8)
    page = Page(0, 210, 297, (head, grace, flag), (equals,))
    assert _metronome_beat(page, equals, 1.75) == Fraction(1, 4)
    chords = [Chord(g.x, 0, (Head(g, 0),), None, 2, 0, 1, small=True) for g in (head, grace)]
    assert _metronome_chord(Found(tuple(chords), (), ()), equals, 1.75) == 0
    assert _metronome_chord(Found(tuple(chords[1:]), (), ()), equals, 1.75) is None


def test_small_raised_letters_are_of_the_number_they_stand_after():
    """Those after a letter are the name of a chord, and those on the line another word."""

    def word(text, left, bottom, size=11.0):
        return Word(text, Box(left, bottom - 0.7 * size * 0.353, left + 2, bottom), size, "C059")

    def read(base, bottom):
        page = Page(0, 210, 297, (), (word(base, 20, 50), word("rd", 22.1, bottom, 7.0)))
        return [w.text for w in with_raised_letters(page).words]

    assert read("3", 48.5) == ["3rd"]
    assert read("N", 48.5) == ["Nrd"]
    assert read("A", 48.5) == ["A", "rd"]
    assert read("3", 50) == ["3", "rd"]
