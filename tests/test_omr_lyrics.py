"""The verses sung under the staves of a scanned page, each syllable at its note."""

from dataclasses import replace
from xml.etree import ElementTree

import numpy
import pytest

from euterpes import omr_worker
from euterpes.omr_letter_places import letters_at
from euterpes.omr_lyrics import (
    Note,
    beside_syllables,
    in_a_verse,
    is_a_syllable,
    sung_on,
    verses,
    with_short_syllables,
    write_lyrics,
)
from euterpes.omr_words import Line, Staff

SPACE = 14.0
LETTER = 12.0
STAFF = Staff(100.0, 200.0, 1500.0, 256.0)
LOWER = Staff(100.0, 700.0, 1500.0, 756.0)
XS = (200.0, 330.0, 420.0, 600.0, 690.0, 850.0)
HEART = ("How", "dear", "to", "this", "heart", "are")


def _line(*words, top=290.0, height=36.0, score=0.98):
    """A line of text with each word's middle where it is said, as the reader gives it."""
    places = []
    for word, middle in words:
        first = middle - LETTER * (len(word) - 1) / 2
        places += [
            (first + LETTER * (number - 0.5), first + LETTER * (number + 0.5))
            for number in range(len(word))
        ]
    text = " ".join(word for word, _middle in words)
    left, right = places[0][0] - 2, places[-1][1] + 2
    return Line(text, left, top, right, top + height, score, places=tuple(places))


FURTHER = Staff(100.0, 1200.0, 1500.0, 1256.0)
AFTER = [Note(x, 1220.0) for x in (180.0, 420.0, 560.0, 900.0, 1010.0, 1390.0)]
SONG = _line(
    ("so", 180), ("it", 420), ("goes", 560), ("on", 900), ("to", 1010), ("end", 1390), top=1290
)
"""One more line of music of the same staff, plainly sung: a few words alone tell too little."""


def _verses(lines, systems, notes):
    """The verses of a page with that line of music under the others, but its own."""
    found = verses([*lines, SONG], [*systems, [FURTHER]], [*notes, *AFTER], SPACE)
    return [verse for verse in found if SONG not in verse.lines]


def _notes(*xs, staff=STAFF, held=()):
    return [Note(x, staff.top + 20, x in held) for x in xs]


def _sung(lines, notes, systems=((STAFF,),)):
    return [
        (verse.staff, verse.number, [(index, each.text) for index, each in verse.sung])
        for verse in _verses(lines, systems, notes)
    ]


def test_each_word_stands_where_its_ink_does_though_the_reader_sees_it_a_letter_off():
    ink = numpy.zeros((36, 400), bool)
    for left, right in ((20, 60), (110, 116), (170, 230), (300, 390)):
        for letter in range(left, right, 10):
            ink[8:28, letter : min(letter + 8, right)] = True
    seen = [30.0, 40.0, 50.0, 60.0, 101.0, *(160.0 + 9 * n for n in range(6)), 310.0, 340.0, 370.0]
    places = letters_at("ever - lovely sun", seen, ink)
    assert len(places) == len(seen)
    assert [round(places[at][0]) for at in (0, 4, 5, 11)] == [20, 110, 170, 300]
    assert [round(places[at][1]) for at in (3, 4, 10, 13)] == [58, 116, 228, 388]


def test_each_word_under_a_staff_is_sung_on_the_note_it_is_centred_under():
    line = _line(("How", 200), ("dear", 330), ("to", 420), ("this", 600))
    assert _sung([line], _notes(*XS)) == [(0, 1, [(0, "How"), (1, "dear"), (2, "to"), (3, "this")])]


def test_a_hyphen_joins_two_syllables_with_or_without_room_about_it():
    line = _line(("child", 200), ("-", 265), ("hood,", 330), ("tan-gled", 510))
    (verse,) = _verses([line], [[STAFF]], _notes(200, 330, 480, 570))
    assert [(each.text, each.hyphen) for _note, each in verse.sung] == [
        ("child", True),
        ("hood,", False),
        ("tan", True),
        ("gled", False),
    ]


def test_a_note_without_a_syllable_under_it_is_passed_over():
    line = _line(("ti", 200), ("-", 260), ("a", 600), ("mo", 850))
    assert _sung([line], _notes(*XS)) == [(0, 1, [(0, "ti"), (3, "a"), (5, "mo")])]


def test_two_words_on_one_note_stand_there_together():
    line = _line(("Not", 180), ("a", 216), ("full", 330), ("flow", 420), ("-", 500), ("ing", 600))
    assert _sung([line], _notes(200, 330, 420, 600)) == [
        (0, 1, [(0, "Not a"), (1, "full"), (2, "flow"), (3, "ing")])
    ]


def test_a_word_flush_with_its_note_and_held_over_others_is_sung_on_the_first():
    held = _line(("glo", 200), ("-", 260), ("ria", 330), ("in", 420))
    long = _line(("strength", 600 + LETTER * 3.5 - 0.6 * SPACE))
    assert _sung([held, long], _notes(200, 330, 420, 600, 665, 720))[0][2][-1] == (3, "strength")


def test_no_syllable_is_sung_on_a_note_the_one_before_is_held_over_to():
    line = _line(("one", 200), ("two", 330), ("o", 405))
    notes = _notes(200, 330, 395, 425, held=(395,))
    assert _sung([line], notes) == [(0, 1, [(0, "one"), (1, "two"), (3, "o")])]


def _halves(word, *notes, held=()):
    line = _line(("one", 100), ("and", 160), (word, 330), ("all", 500))
    (verse,) = _verses([line], [[STAFF]], _notes(100, 160, *notes, 500, held=held))
    return [(each.text, each.hyphen) for _note, each in verse.sung][2:-1]


def test_a_word_over_two_notes_is_cut_where_each_half_stands_at_its_own():
    """As printed where no room is left for the hyphen: ``pleasant`` for ``pleas - ant``."""
    assert _halves("pleasant", 312, 361) == [("pleas", True), ("ant", False)]
    assert _halves("heure", 318, 348) == [("heu", True), ("re", False)]


def test_a_word_is_whole_over_one_note_or_over_two_that_hold_it():
    assert _halves("pleasant", 330) == [("pleasant", False)]
    assert _halves("pleasant", 294, 361, held=(361,)) == [("pleasant", False)]


def test_a_word_is_cut_though_it_stands_flush_with_the_first_of_its_notes():
    assert _halves("dites", 312, 342) == [("di", True), ("tes", False)]


def test_no_half_of_a_word_is_sung_on_a_note_the_one_before_is_held_over_to():
    assert _halves("dites", 312, 342, held=(312,)) == [("dites", False)]


def test_a_part_of_a_word_held_over_the_next_note_stands_flush_with_its_own():
    """``Früh-ling``, its first note tied to the second."""
    assert _halves("fruhling", 292, 330, 356, held=(330,)) == [("fruh", True), ("ling", False)]
    assert _halves("fruhling", 292, 356) == [("fruhling", False)]


def test_a_part_of_a_word_that_reaches_over_a_note_is_no_part():
    """Each part is sung on one note; the whole word may be held over all of them."""
    assert _halves("alone", 306, 336) == [("a", True), ("lone", False)]
    assert _halves("alone", 306, 336, 350) == [("alone", False)]


def test_a_capital_or_what_follows_a_stop_begins_a_word():
    """Where the reader passed over the space, and the picture shows hardly any."""
    line = _line(("one", 200), ("starJe", 372), ("so,no", 600), ("O'er", 850))
    (verse,) = _verses([line], [[STAFF]], _notes(200, 354, 396, 588, 618, 850))
    assert [(each.text, each.hyphen) for _note, each in verse.sung] == [
        ("one", False),
        ("star", False),
        ("Je", False),
        ("so,", False),
        ("no", False),
        ("O'er", False),
    ]
    assert _said_with("so,no", tie=None) == ["one", "and", "so, no", "all"]


def test_two_words_that_a_small_tie_joins_are_joined_in_the_text():
    assert _said_with("te om", tie=330) == ["one", "and", "te‿om", "all"]
    assert _said_with("teom", tie=330) == ["one", "and", "te‿om", "all"]  # read as one word
    assert _said_with("te om", tie=None) == ["one", "and", "te om", "all"]
    assert _said_with("te om", tie=370) == ["one", "and", "te om", "all"]  # it is elsewhere


def test_what_a_small_tie_joins_is_not_cut_between_two_notes_there():
    assert _said_with("tuoim", 312, 342, tie=336) == ["one", "and", "tu", "o‿im", "all"]
    assert _said_with("te om", 312, 342, tie=330) == ["one", "and", "te‿om", "all"]


def test_a_small_tie_joins_no_two_letters_of_a_line_that_has_one():
    lone = replace(_line(("o", 330)), ties=(330.0,))
    row = [_line(("one", 100), ("and", 160)), lone, _line(("all", 500))]
    (verse,) = _verses(row, [[STAFF]], _notes(100, 160, 330, 500))
    assert [each.text for _note, each in verse.sung] == ["one", "and", "o", "all"]


def _said_with(text, *notes, tie):
    """What is sung where this text stands about 330, with a small tie at ``tie``."""
    letters = _line(("".join(text.split()), 330))
    joined = replace(letters, text=text, ties=() if tie is None else (float(tie),))
    row = [_line(("one", 100), ("and", 160)), joined, _line(("all", 500))]
    (verse,) = _verses(row, [[STAFF]], _notes(100, 160, *(notes or (330,)), 500))
    return [each.text for _note, each in verse.sung]


def test_the_line_of_a_held_syllable_parts_it_from_the_word_after():
    """The line is in no reading: the reader is shown the words without it."""
    held = replace(_line(("one", 200), ("two", 420)), held=(230.0,))
    (verse,) = _verses([held, _line(("three", 690))], [[STAFF]], _notes(*XS))
    assert [(each.text, each.drawn) for _note, each in verse.sung] == [
        ("one", True),
        ("two", False),
        ("three", False),
    ]
    joined = replace(held, text="onetwo")
    (verse,) = _verses([joined, _line(("three", 690))], [[STAFF]], _notes(*XS))
    assert [each.text for _note, each in verse.sung] == ["one", "two", "three"]


@pytest.mark.parametrize("sign", ["hyphens", "held"])
@pytest.mark.parametrize("letter", [2, 3])
def test_a_hyphen_or_a_held_line_cuts_no_letter_off_a_word(sign, letter):
    """The reader may see the last letter of a word, or the first of the next, on its ink."""
    line = _line(("one", 200), ("two", 420))
    begun, ended = line.places[letter]
    at = begun + 1 if letter == 2 else ended - 1
    line = replace(line, **{sign: (at,)})
    (verse,) = _verses([line, _line(("three", 690))], [[STAFF]], _notes(*XS))
    said = [(each.text, each.hyphen or each.drawn) for _note, each in verse.sung]
    assert said == [("one", True), ("two", False), ("three", False)]


@pytest.mark.parametrize(("text", "apart"), [("dio", 2), ("addio", 1)])
def test_a_hyphen_beside_the_one_letter_of_a_syllable_parts_it_from_the_others(text, apart):
    """The reader has the two as one word, however wide the room between them."""
    line = _line((text, 200), ("two", 420))
    places = [
        (x + 80 * (at >= apart), y + 80 * (at >= apart)) for at, (x, y) in enumerate(line.places)
    ]
    line = replace(line, places=tuple(places), hyphens=(places[apart][0] - 40,))
    (verse,) = _verses([line, _line(("three", 690))], [[STAFF]], _notes(200, 280, 500, 690))
    said = [(each.text, each.hyphen) for _note, each in verse.sung]
    assert said[:2] == [(text[:apart], True), (text[apart:], False)]


def test_a_held_line_and_a_small_tie_in_one_line_each_stand_at_their_place():
    both = replace(_line(("oneo", 200), ("two", 420), ("si", 600)), held=(450.0,), ties=(212.0,))
    (verse,) = _verses([both, _line(("end", 850))], [[STAFF]], _notes(*XS))
    assert [(each.text, each.drawn) for _note, each in verse.sung] == [
        ("one‿o", False),
        ("two", True),
        ("si", False),
        ("end", False),
    ]


def test_no_half_of_a_word_is_without_a_vowel():
    assert _halves("strings", 306, 348) == [("strings", False)]


def test_the_foot_of_the_page_is_no_verse():
    foot = _line(("Placed", 200), ("in", 330), ("the", 420), ("public", 600), ("domain", 850))
    assert not verses([foot], [[STAFF]], _notes(*XS), SPACE)


def test_where_one_voice_is_held_the_other_voice_is_sung_on():
    line = _line(("one", 200), ("two", 330), ("three", 420))
    notes = [*_notes(200, 330, 420, held=(330,)), Note(332, 240)]
    assert _sung([line], notes) == [(0, 1, [(0, "one"), (3, "two"), (2, "three")])]


def test_a_line_that_says_nothing_has_no_letters():
    assert letters_at("", [], numpy.ones((20, 40), bool)) == ()
    assert letters_at("a b", [5.0, 30.0], numpy.zeros((20, 40), bool)) == pytest.approx(
        numpy.array([(1.4, 8.6), (26.4, 33.6)])
    )


def test_the_rows_under_a_staff_are_its_verses_without_their_numbers():
    rows = [
        _line(("1.", 130), ("How", 200), ("dear", 330), ("to", 420), top=290),
        _line(("2.", 130), ("The", 200), ("moss", 330), ("cov", 420), top=328),
        _line(("3.", 130), ("How", 200), ("soon", 330), ("from", 420), top=366),
    ]
    assert [(number, sung[0]) for _staff, number, sung in _sung(rows, _notes(*XS))] == [
        (1, (0, "How")),
        (2, (0, "The")),
        (3, (0, "How")),
    ]


def test_letters_that_two_lines_of_a_row_both_hold_are_taken_once():
    first = _line(("to", 200), ("this", 330), ("heart", 420))
    again = _line(("t", 444), ("are", 600), ("the", 690), top=292)
    assert _sung([first, again], _notes(*XS))[0][2] == [
        (0, "to"),
        (1, "this"),
        (2, "heart"),
        (3, "are"),
        (4, "the"),
    ]


def test_a_sentence_for_the_player_is_no_verse():
    x, words = 200.0, []
    for word in ("sempre", "con", "molta", "espressione"):
        words.append((word, x + LETTER * (len(word) - 1) / 2))
        x += LETTER * (len(word) + 1)
    assert not _sung([_line(*words)], _notes(200, 230, 260, 290, 320, 350, 380, 410, 440, 470, 500))


def _text(words, left=130.0, room=1.6, top=290.0):
    """Words one after the other, as a line of text has them, with more room by turns."""
    out = []
    for at, word in enumerate(words.split()):
        out.append((word, left + LETTER * (len(word) - 1) / 2))
        left += LETTER * (len(word) + room + at % 3)
    return _line(*out, top=top)


def test_words_as_even_as_a_sentence_are_a_verse_where_they_stand_at_the_notes():
    """As where the notes are close, and no word is cut: of so many words it is no luck."""
    words = ["up", "in", "the", "old", "dark", "house", "sat", "two", "men"]
    xs, x = [], 200.0
    for word in words:
        xs.append(x + LETTER * (len(word) - 1) / 2)
        x += LETTER * (len(word) + 1)
    line = _line(*zip(words, xs, strict=True))
    assert len(_sung([line], _notes(*xs))) == 1
    assert not _sung([line], _notes(*(x + 1.5 * SPACE for x in xs[::3])))


def test_text_under_close_notes_is_no_verse_though_each_word_is_near_one():
    text = _text("The fourth and fifth fingers being weak it should be seen that these are strong")
    assert not verses([text], [[STAFF]], _notes(*range(120, 1500, 28)), SPACE)


def test_a_line_of_text_that_meets_the_notes_by_luck_is_none_where_the_others_do_not():
    lucky = _line(*zip(HEART, XS, strict=True))
    others = [
        _text("play it over every day for a time and rest the hand", 110, top=290 + 40 * at)
        for at in (1, 2, 3)
    ]
    assert len(verses([lucky], [[STAFF]], _notes(*XS), SPACE)) == 1
    assert not verses([lucky, *others], [[STAFF]], _notes(*XS), SPACE)


def test_three_words_at_notes_are_too_few_to_tell():
    """As a tempo between two lines of music."""
    line = _line(("Allegro", 200), ("non", 330), ("tanto", 420))
    assert not verses([line], [[STAFF]], _notes(*XS), SPACE)


def test_words_away_from_the_notes_are_no_verse():
    line = _line(("poco", 265), ("a", 510), ("poco", 770))
    assert not _sung([line], _notes(*XS))


def test_a_word_alone_is_sung_where_the_same_staff_is_in_another_line_of_music():
    line = _line(("How", 200), ("dear", 330), ("to", 420), ("this", 600))
    last = _line(("heart.", 330), top=790)
    notes = [*_notes(*XS), *_notes(330, staff=LOWER)]
    assert _sung([line, last], notes, ((STAFF,), (LOWER,)))[1] == (0, 1, [(6, "heart.")])
    assert not verses([last], [[STAFF], [LOWER]], notes, SPACE)


def test_a_word_alone_is_not_sung_where_no_line_has_a_verse_under_that_staff():
    """As a remark for the pianist under the right hand, in a song."""
    piano, left = Staff(100.0, 500.0, 1500.0, 556.0), Staff(100.0, 800.0, 1500.0, 856.0)
    line = _line(*zip(HEART, XS, strict=True))
    remark = _line(("leggiero", 330), top=590)
    notes = [*_notes(*XS), *_notes(*XS, staff=piano)]
    found = _sung([line, remark], notes, ((STAFF, piano, left),))
    assert [staff for staff, _number, _sung in found] == [0]


def test_a_word_alone_is_sung_where_its_staff_was_sung_on_the_page_before():
    before = verses([_line(*zip(HEART, XS, strict=True))], [[STAFF]], _notes(*XS), SPACE)
    sung = sung_on(before, SPACE)
    assert sung == {(1, 0): (36.0 / SPACE, 1)}
    last, notes = _line(("heart.", 330)), _notes(330, 600)
    assert not verses([last], [[STAFF]], notes, SPACE)
    assert [verse.sung[0][0] for verse in verses([last], [[STAFF]], notes, SPACE, sung)] == [0]
    assert not verses([last], [[STAFF, LOWER]], notes, SPACE, sung), "another line of music"
    small = _line(("dolce", 330), height=22)
    assert not verses([small], [[STAFF]], notes, SPACE, sung)


def test_a_page_keeps_which_staves_are_sung_for_the_one_after_it():
    score = ElementTree.fromstring(
        "<score-partwise><part><measure>"
        + "".join(f"<note><!-- imgpos: {x:.0f}, 220 --><pitch/></note>" for x in XS)
        + "</measure></part></score-partwise>",
        ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True)),
    )
    pages = {
        number: omr_worker.PageFound(page=number, signs=[], lines=[[STAFF]], space=SPACE)
        for number in range(3)
    }
    pages[0].signs = [_line(*zip(HEART, XS, strict=True))]
    omr_worker._go_on_from(pages, 0)
    omr_worker._write_verses(score, pages[0])
    assert [each.text for each in score.iter("text")] == list(HEART)
    for number in (1, 2):  # over a page without a word too
        omr_worker._go_on_from(pages, number)
        assert pages[number].sung == {(1, 0): (36.0 / SPACE, 1)}


def test_the_letters_of_a_page_give_it_its_dynamics_and_its_short_syllables():
    page = omr_worker.PageFound(signs=[_line(("dear", 330))], space=SPACE)
    omr_worker._take_letters(page, [_line(("lu", 200)), _line(("mf", 420))])
    assert [each.text for each in page.dynamics or []] == ["mf"]
    assert [each.text for each in page.signs or []] == ["dear", "lu"]


def test_three_syllables_far_apart_are_sung_though_the_room_between_them_is_even():
    line = _line(("How", 200), ("are", 330), ("the", 460))
    assert _sung([line], _notes(200, 330, 460)) == [(0, 1, [(0, "How"), (1, "are"), (2, "the")])]


def test_a_dynamic_under_a_sung_staff_is_no_syllable():
    line = _line(*zip(HEART[1:], XS[1:], strict=True))
    assert _sung([line, _line(("mf", 200))], _notes(*XS))[0][2][0] == (1, "dear")


def test_what_is_written_short_for_the_player_is_no_syllable_but_where_it_ends_a_word():
    line = _line(*zip(HEART[:5], XS[:5], strict=True))
    for_the_player = _line(("rit.", 850))
    assert _sung([line, for_the_player], _notes(*XS))[0][2][-1] == (4, "heart")
    line = _line(*zip(HEART[:4], XS[:4], strict=True), ("spi", 690), ("-", 770))
    assert _sung([line, for_the_player], _notes(*XS))[0][2][-1] == (5, "rit.")


@pytest.mark.parametrize("text", ["Rit:", "D.C.", "d. s.", "b", "xx", "Λ"])
def test_what_is_for_the_player_or_has_no_vowel_is_no_syllable_of_a_verse(text):
    line = _line(*zip(HEART[:5], XS[:5], strict=True))
    assert _sung([line, _line((text, 850))], _notes(*XS))[0][2][-1] == (4, "heart")


def test_words_over_the_first_staff_that_stand_at_its_notes_are_a_verse_too():
    """As where two voices sing apart on one staff, each with its own words."""
    over = _line(*zip(("Now", "sing", "we", "all", "of", "love"), XS, strict=True), top=120)
    under = _line(*zip(HEART, XS, strict=True))
    found = _verses([over, under], [[STAFF]], _notes(*XS))
    assert [(verse.number, verse.sung[0][1].text) for verse in found] == [
        (2, "Now"),
        (1, "How"),
    ]
    assert not verses([over], [[STAFF]], _notes(*XS), SPACE), "nothing else says it is sung"
    pianos = _line(*zip(HEART, XS, strict=True), top=790)
    notes = [*_notes(*XS), *_notes(*XS, staff=LOWER)]
    below = verses([over, pianos], [[STAFF, LOWER]], notes, SPACE)
    assert [verse.staff for verse in below] == [1], "it is another staff that is sung"
    few = _line(("con", 200), ("molto", 330), ("moto", 420), top=120)
    assert len(_sung([few, under], _notes(*XS))) == 1


def test_a_short_syllable_read_by_itself_is_among_the_lines_for_the_piece_read_of_it():
    piece, whole = _line(("l", 200)), _line(("lu", 203))
    other = _line(("dear", 330))
    assert with_short_syllables([piece, other], [whole]) == [other, whole]


@pytest.mark.parametrize("text", ["p", "mf", "tr", "3", "=", "8va", "f."])
def test_what_has_no_vowel_or_is_a_dynamic_is_no_short_syllable(text):
    assert with_short_syllables([], [_line((text, 200))]) == []
    assert with_short_syllables([], [_line(("é", 200), score=0.5)]) == []


@pytest.mark.parametrize(("tall", "sung"), [(14, "o"), (22, "O")])
def test_a_nought_is_an_o_only_level_with_other_syllables(tall, sung):
    """A small letter is as tall as two fifths of its line, a capital as three."""
    row = _line(("child", 200), ("-", 260), ("hood", 330))
    nought = _line(("0", 420), top=300, height=tall)
    assert [line.text for line in with_short_syllables([row], [nought])] == [row.text, sung]
    assert with_short_syllables([_line(("dolce", 200))], [nought]) == [_line(("dolce", 200))]


@pytest.mark.parametrize(("text", "score", "kept"), [("o", 0.4, 0.8), ("O", 0.9, 1.0)])
def test_a_lone_o_is_as_sure_as_the_ring_it_may_be_too(text, score, kept):
    """The reader is in doubt between the letter and the figure, and of neither is it sure."""
    row = _line(("child", 200), ("-", 260), ("hood", 330))
    ring = _line((text, 420), top=300, height=14, score=score)
    (_row, sung) = with_short_syllables([row], [ring])
    assert (sung.text, sung.score) == ("o", pytest.approx(kept))
    assert with_short_syllables([row], [_line(("a", 420), top=300, score=0.4)]) == [row]


def test_a_box_level_with_several_lines_that_make_up_a_verse_stands_beside_syllables():
    lines = [_line(("How", 200)), _line(("dear", 330)), _line(("to", 420))]
    assert beside_syllables(295.0, 320.0, lines)
    assert not beside_syllables(295.0, 320.0, lines[:2])


def test_a_row_of_pedal_signs_is_no_verse():
    signs = [_line(("Ped.", x)) for x in XS]
    assert _sung(signs, _notes(*XS)) == []
    assert len(_sung([_line(*zip(HEART, XS, strict=True))], _notes(*XS))) == 1


def test_a_staff_has_no_more_verses_than_it_has_elsewhere():
    """The words over the next staff, in letters as large, are no verse of the one over them."""
    line, over_the_next = _line(*zip(HEART, XS, strict=True)), _line(("Largo", 330), top=335)
    assert _sung([line, over_the_next], _notes(*XS)) == [
        (0, 1, list(enumerate(HEART))),
    ]


def test_a_staff_has_as_many_verses_as_on_the_page_before():
    first, second = (_line(("heart.", 330), top=top) for top in (290.0, 335.0))
    notes = _notes(330, 600)
    for count in (1, 2):
        found = verses([first, second], [[STAFF]], notes, SPACE, {(1, 0): (36.0 / SPACE, count)})
        assert [verse.number for verse in found] == [1, 2][:count]


def test_a_word_is_cut_before_the_consonant_that_begins_a_syllable():
    assert _halves("saudade", 310, 352) == [("sau", True), ("dade", False)]
    assert _halves("qu'il", 316, 346) == [("qu'", True), ("il", False)], "no letter goes before"


@pytest.mark.parametrize(
    ("word", "notes", "cut"),
    [
        ("sorcha", (315, 351), ("sor", "cha")),  # *ch* is one sound; no word begins with *rch*
        ("weather", (309, 351), ("wea", "ther")),
        ("rosta", (312, 342), ("ro", "sta")),  # either way, as its notes stand
        ("rosta", (318, 348), ("ros", "ta")),
        ("canto", (314, 344), ("can", "to")),  # no word begins with *nt*
    ],
)
def test_a_word_is_cut_before_as_many_consonants_as_a_word_begins_with(word, notes, cut):
    """Where one way alone is right, the notes stand midway between it and the other."""
    assert [each for each, _hyphen in _halves(word, *notes)] == list(cut)


def test_a_word_is_cut_over_as_many_notes_as_its_parts_stand_at():
    assert _halves("saudade", 306, 336, 360) == [("sau", True), ("da", True), ("de", False)]


def test_a_word_held_over_several_notes_from_the_first_is_whole():
    """As where a note is struck again and again on one syllable, and no slur says so."""
    assert _halves("breath", 302, 340, 372) == [("breath", False)]


def test_no_part_of_a_word_is_sung_where_it_is_not_centred_under_the_note():
    assert _halves("breath", 312, 348) == [("bre", True), ("ath", False)]
    assert _halves("breath", 322, 348) == [("breath", False)]


def test_the_same_vowel_twice_is_one_sound_and_not_cut():
    assert _halves("seest", 312, 342, 354) == [("seest", False)]


def test_two_words_are_not_sung_together_on_the_first_of_many_notes():
    line = _line(("one", 100), ("and", 160), ("what", 318), ("light", 378), ("all", 500))
    (verse,) = _verses([line], [[STAFF]], _notes(100, 160, 302, 330, 356, 378, 402, 500))
    sung = [(index, each.text) for index, each in verse.sung]
    assert sung[2:4] == [(2, "what"), (4, "light")]


def test_words_far_apart_are_not_sung_together_on_one_note():
    line = _line(("one", 100), ("and", 160), ("is", 310), ("it", 370), ("all", 500))
    (verse,) = _verses([line], [[STAFF]], _notes(100, 160, 340, 500))
    assert "is it" not in [each.text for _note, each in verse.sung]


def test_smaller_words_alone_are_none_of_the_verse():
    line = _line(("How", 200), ("dear", 330), ("to", 420), ("this", 600))
    small = _line(("dolce", 330), top=790, height=22)
    notes = [*_notes(*XS), *_notes(330, staff=LOWER)]
    assert len(_sung([line, small], notes, ((STAFF,), (LOWER,)))) == 1


def test_what_is_far_below_the_verses_is_none():
    line = _line(("How", 200), ("dear", 330), ("to", 420), ("this", 600))
    foot = _line(("Set", 200), ("by", 330), ("some", 420), ("one", 600), top=600)
    assert len(_sung([line, foot], _notes(*XS))) == 1


def test_a_verse_of_two_staves_together_is_the_upper_ones():
    line = _line(*zip(HEART, XS, strict=True))
    notes = [*_notes(*XS), *_notes(*XS, staff=LOWER)]
    assert [
        (staff, number) for staff, number, _sung in _sung([line], notes, ((STAFF, LOWER),))
    ] == [(0, 1)]


def test_words_for_the_player_that_are_a_piece_of_a_verse_are_known():
    line = _line(("How", 200), ("dear", 330), ("to", 420), ("this", 600))
    found = _verses([line], [[STAFF]], _notes(*XS))
    assert in_a_verse(_line(("dear", 330)), found)
    assert not in_a_verse(_line(("dolce", 330), top=150), found)


@pytest.mark.parametrize(("text", "sung"), [("it,", True), ("-", True), ("3", False), ("a", True)])
def test_what_a_narrow_box_level_with_a_verse_may_hold(text, sung):
    row = _line(("child", 200), ("-", 260), ("hood", 330))
    assert beside_syllables(295.0, 320.0, [row])
    assert not beside_syllables(400.0, 430.0, [row])
    assert not beside_syllables(295.0, 320.0, [_line(("dolce", 200))])
    assert is_a_syllable(_line((text, 600))) == sung


def test_the_syllables_are_written_with_what_goes_on_from_line_to_line():
    line = _line(
        ("won", 200), ("-", 260), ("der", 330), ("-", 370), ("ful", 420), ("won", 600), ("-", 660)
    )
    after = _line(("der,", 200), ("all", 330), ("day", 420), top=790)
    notes = [*_notes(*XS), *_notes(*XS, staff=LOWER)]
    elements = [ElementTree.fromstring("<note><play/></note>") for _note in notes]
    write_lyrics(_verses([line, after], [[STAFF], [LOWER]], notes), elements)
    said = [
        (each.findtext("lyric/syllabic"), each.findtext("lyric/text"))
        for each in elements
        if each.find("lyric") is not None
    ]
    assert said == [
        ("begin", "won"),
        ("middle", "der"),
        ("end", "ful"),
        ("begin", "won"),
        ("end", "der,"),
        ("single", "all"),
        ("single", "day"),
    ]
    assert [child.tag for child in elements[0]] == ["lyric", "play"]
