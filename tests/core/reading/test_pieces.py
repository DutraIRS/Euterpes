"""The pieces of a printed line whose words are not all set alike."""

import pytest

from euterpes.core.reading.page import Box, Word
from euterpes.core.reading.phrases import POINT_MM
from euterpes.core.reading.pieces import pieces_of

SPACE = 1.757
PLAIN = 11.0
BLANK = {".": 0.07, "•": 0.13}
"""The blank that signs keep at their sides, in times their size; letters keep 0.02."""


def _line(*said):
    """Words from left to right: each its text, its size in points and the room before it.

    The room is told in staff spaces, without the blank its letters keep at their sides.
    """
    words, at = [], 0.0
    for text, points, room, *look in said:
        size = points * POINT_MM
        left = at + room * SPACE + BLANK.get(text[0], 0.02) * size
        at = left + 0.5 * size * len(text) + BLANK.get(text[-1], 0.02) * size
        words.append(
            Word(
                text,
                Box(left, 0, left + 0.5 * size * len(text), size),
                points,
                "C059",
                "bold" in look,
                "italic" in look,
            )
        )
    return words


def _told(*said):
    return [
        (run.text, run.size, run.style, run.gap, run.word_space)
        for run in pieces_of(_line(*said), SPACE)
    ]


def test_a_line_set_all_alike_is_one_piece():
    room = 0.28 * PLAIN * POINT_MM / SPACE
    assert _told(*((word, PLAIN, room) for word in ("a", "line", "of", "words"))) == [
        ("a line of words", 0, "", 0, 0)
    ]


def test_small_words_lilyponds_own_room_apart_are_told_so():
    small = PLAIN / 2**0.5
    assert _told(*((word, small, 0.61) for word in ("This", "sheet", "of", "music"))) == [
        ("This sheet of music", -3, "", 0, 0.6)
    ]
    assert _told(*((word, small, 0.8) for word in ("This", "sheet", "of", "music"))) == [
        ("This sheet of music", -3, "", 0, 0.8)
    ]


def test_too_few_words_tell_no_room_of_their_own():
    small = PLAIN / 2**0.5
    assert _told(("This", small, 0), ("sheet", small, 0.61)) == [
        ("This", -3, "", 0, 0),
        ("sheet", -3, "", 0.6, 0),
    ]


def test_pieces_of_other_sizes_and_styles_keep_the_room_between_them():
    small, room = PLAIN / 2**0.5, 0.62
    assert _told(
        ("music", PLAIN, 0),
        ("from", PLAIN, room),
        ("www.", small, room),
        ("Name", PLAIN, 0.3),
        (".org", small, 0.05),
        ("free", PLAIN, 1.8, "italic"),
        ("now", PLAIN, room, "bold"),
    ) == [
        ("music from ", 0, "", 0, 0),
        ("www.", -3, "", 0, 0),
        ("Name", 0, "", 0.3, 0),
        (".org", -3, "", 0, 0),
        ("free ", 0, "italic", 1.8, 0),
        ("now", 0, "bold", 0, 0),
    ]


def test_a_wider_gap_in_a_line_is_one_of_its_own():
    room = 0.28 * PLAIN * POINT_MM / SPACE
    words = [("Typeset", PLAIN, 0), ("here.", PLAIN, room), ("Number", PLAIN, 1.9)]
    assert _told(*words, ("one", PLAIN, room)) == [
        ("Typeset here.", 0, "", 0, 0),
        ("Number one", 0, "", 1.9, 0),
    ]


def test_signs_keep_more_blank_at_their_sides_than_letters():
    small = PLAIN / 2**0.5
    assert _told(("www.", small, 0), ("Name", PLAIN, 0.9), ("•", PLAIN, 1.5)) == [
        ("www.", -3, "", 0, 0),
        ("Name", 0, "", 0.9, 0),
        ("•", 0, "", 1.5, 0),
    ]


def test_lilyponds_own_room_is_told_though_hardly_wider_than_a_space():
    size = PLAIN * 2 ** (-1 / 6)
    assert _told(*((word, size, 0.6) for word in ("This", "sheet", "of", "music"))) == [
        ("This sheet of music", -1, "", 0, 0.6)
    ]
    font = 0.28 * size * POINT_MM / SPACE
    assert _told(*((word, size, font) for word in ("This", "sheet", "of", "music"))) == [
        ("This sheet of music", -1, "", 0, 0)
    ]


@pytest.mark.parametrize("small", [False, True])
def test_letters_of_one_word_in_two_fonts_stay_one_word(small):
    size = PLAIN / 2**0.5 if small else PLAIN
    assert _told(("Mr", size, 0), ("s", size, 0.02)) == [("Mrs", -3 if small else 0, "", 0, 0)]
