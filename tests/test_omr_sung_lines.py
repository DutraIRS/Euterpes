"""The hyphens between the syllables of a scanned page, and the lines after those held on."""

from dataclasses import replace
from xml.etree import ElementTree

import pytest

numpy = pytest.importorskip("numpy")
cv2 = pytest.importorskip("cv2")

from euterpes import omr_worker  # noqa: E402
from euterpes.omr_sung_lines import with_lines_between  # noqa: E402
from euterpes.omr_words import Line, Staff  # noqa: E402

SPACE = 14.0
STAFF = Staff(100, 200, 1400, 256)
BASE = 326
"""The row under the feet of the letters."""
SMALL = 20
"""How tall an *x* is."""
TALL = dict.fromkeys("bdfhklNTM", 28) | dict.fromkeys("gpqy", 20)


@pytest.fixture
def page():
    return numpy.zeros((600, 1600), numpy.uint8)


def _word(page, text, left, score=0.98):
    """A word drawn on the page, each letter an upright box 10 wide, and the line it is read as."""
    places, x = [], left
    for letter in text:
        if letter not in "- ":
            page[BASE - TALL.get(letter, SMALL) : BASE, x : x + 10] = 1
            if letter in "gpqy":
                page[BASE : BASE + 8, x : x + 10] = 1
        if letter != " ":
            places.append((float(x), float(x + 10)))
        x += 12
    return Line(text, left - 2, BASE - 32, x, BASE + 10, score, places=tuple(places))


def _hyphen(page, left, wide=12, over=9, thick=3):
    page[BASE - over - 1 : BASE - over - 1 + thick, left : left + wide] = 1


def _held(page, left, right):
    page[BASE - 2 : BASE, left:right] = 1


def _seen(page, *lines):
    found = with_lines_between(lines, [[STAFF]], page > 0, SPACE)
    return [(each.hyphens, each.held) for each in found]


def test_a_hyphen_alone_in_the_room_between_two_syllables_is_seen(page):
    lines = _word(page, "lon", 200), _word(page, "tan", 500)
    _hyphen(page, 360)
    assert _seen(page, *lines) == [((366.0,), ()), ((), ())]


def test_a_hyphen_among_the_letters_of_one_line_is_seen_at_its_place(page):
    line = _word(page, "lon  tan", 200)
    _hyphen(page, 238)
    assert _seen(page, line) == [((244.0,), ())]


def test_after_the_last_syllable_of_a_line_of_music_it_stands_as_far_as_the_staffs_end(page):
    line = _word(page, "lon", 1200)
    _hyphen(page, 1395)
    _hyphen(page, 1500)
    assert _seen(page, line) == [((1401.0,), ())]


def test_of_two_lines_that_hold_the_same_letters_the_later_has_the_hyphens_after_it(page):
    lines = _word(page, "rose", 200), _word(page, "se glo  ri", 224)
    _hyphen(page, 298)
    _hyphen(page, 400)
    assert _seen(page, *lines) == [((), ()), ((304.0, 406.0), ())]


def test_a_bar_line_through_a_hyphen_or_beside_it_does_not_hide_it(page):
    lines = _word(page, "lon", 200), _word(page, "tan", 600)
    _hyphen(page, 360)
    page[200:500, 363:367] = 1
    _hyphen(page, 460)
    page[200:500, 472:476] = 1
    ((hyphens, _held_on), _after) = _seen(page, *lines)
    assert hyphens == (366.0, 468.0)


@pytest.mark.parametrize(
    ("over", "wide", "thick"),
    [
        (18, 12, 3),  # an accent, over the letters
        (9, 4, 2),  # a speck
        (12, 8, 8),  # a dot
        (13, 26, 10),  # a rest
        (9, 70, 3),  # a line of a staff, or of a hairpin
        (13, 14, 12),  # a head
    ],
)
def test_what_is_not_short_and_level_halfway_up_the_letters_is_no_hyphen(page, over, wide, thick):
    lines = _word(page, "lon", 200), _word(page, "tan", 500)
    _hyphen(page, 360, wide, over, thick)
    assert _seen(page, *lines) == [((), ()), ((), ())]


def test_a_stroke_with_ink_over_it_is_a_piece_of_a_sign(page):
    lines = _word(page, "lon", 200), _word(page, "tan", 500)
    _hyphen(page, 360, over=6)
    _hyphen(page, 360, over=14)
    assert _seen(page, *lines) == [((), ()), ((), ())]


def test_a_long_line_at_the_feet_after_a_syllable_holds_it(page):
    lines = _word(page, "lon", 200), _word(page, "ma", 500)
    _held(page, 240, 480)
    assert _seen(page, *lines) == [((), (240.0,)), ((), ())]


def test_a_line_far_from_the_syllable_or_a_short_one_holds_none(page):
    lines = _word(page, "lon", 200), _word(page, "ma", 500)
    _held(page, 300, 480)
    _held(page, 240, 250)
    assert _seen(page, *lines) == [((), ()), ((), ())]


def test_a_line_under_the_letters_feet_holds_none(page):
    lines = _word(page, "lon", 200), _word(page, "ma", 500)
    page[BASE + 10 : BASE + 12, 240:480] = 1
    assert _seen(page, *lines) == [((), ()), ((), ())]


def test_the_end_of_a_held_line_that_was_read_as_a_hyphen_is_none(page):
    """The box of the next word begins with a piece of it."""
    lines = _word(page, "lon", 200), _word(page, "-ma", 480)
    _held(page, 240, 490)
    before, after = with_lines_between(lines, [[STAFF]], page > 0, SPACE)
    assert before.held == (240.0,)
    assert (after.text, len(after.places)) == ("ma", 2)


def test_a_hyphen_that_was_read_stays(page):
    line = _word(page, "lon-ma", 200)
    _hyphen(page, 236, 10)
    (found,) = with_lines_between([line], [[STAFF]], page > 0, SPACE)
    assert found.text == "lon-ma"


@pytest.mark.parametrize("word", ["più", "Td", "bdM"])
def test_letters_without_a_plain_small_one_tell_how_tall_that_is(page, word):
    line = _word(page, word, 200)
    _hyphen(page, 360)
    _hyphen(page, 460, over=17)
    assert _seen(page, line)[0][0] == (366.0,)


def test_letters_that_hang_under_the_line_do_not_tell_where_it_is(page):
    line = _word(page, "yuppy", 200)
    _hyphen(page, 360)
    assert _seen(page, line)[0][0] == (366.0,)


@pytest.mark.parametrize("over", [32, 40])
def test_neither_a_sign_over_the_letters_nor_the_tall_ones_make_the_small_ones_taller(page, over):
    line = replace(_word(page, "bald", 200), top=BASE - 44)
    page[BASE - over : BASE - 30, 190:250] = 1  # a hairpin; or the letters' own tall strokes
    page[BASE - 30 : BASE - 20, [*range(200, 210), *range(236, 246)]] = over == 40
    _hyphen(page, 360, over=6)
    assert _seen(page, line)[0][0] == (366.0,)


def test_an_unsure_line_and_a_page_without_staves_stay_as_they_are(page):
    line = _word(page, "lon", 200, score=0.3)
    _hyphen(page, 360)
    assert _seen(page, line) == [((), ())]
    sure = replace(line, score=0.98)
    assert with_lines_between([sure], [], page > 0, SPACE) == [sure]


def test_syllables_joined_by_hyphens_that_were_not_read_are_one_word(page):
    lines = [_word(page, text, left) for text, left in (("lon", 200), ("ta", 400), ("na", 600))]
    lines += [_word(page, text, left) for text, left in (("ma", 800), ("so", 1000))]
    _hyphen(page, 320)
    _hyphen(page, 360)
    _hyphen(page, 1200)
    _held(page, 424, 590)
    score = ElementTree.fromstring(
        "<score-partwise><part id='P1'><measure number='1'/></part></score-partwise>"
    )
    for left in (200, 400, 600, 800, 1000):
        note = ElementTree.SubElement(score[0][0], "note")
        note.append(ElementTree.Comment(f" imgpos: {left + 17}, 230"))
    beams = SPACE, 255 * (1 - page)
    found = omr_worker.PageFound(signs=lines, lines=[[STAFF]], space=SPACE, beams=beams)
    ((verse,), _notes) = omr_worker._verses(score, found)
    assert [(each.text, each.hyphen, each.drawn) for _at, each in verse.sung] == [
        ("lon", True, False),
        ("ta", False, True),
        ("na", False, False),
        ("ma", False, False),
        ("so", True, False),
    ]
