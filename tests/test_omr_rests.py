"""The rests of a scanned page: told by their shapes, and what the recogniser read set by them."""

from __future__ import annotations

import io
import xml.etree.ElementTree as ElementTree
from collections import defaultdict
from fractions import Fraction
from typing import Any

import pytest

from euterpes import omr_worker
from euterpes.core.engraving.rests import usual_place
from euterpes.omr_accidentals import Accidental
from euterpes.omr_bars import BarLine
from euterpes.omr_lines import Lines
from euterpes.omr_rests import (
    Rest,
    as_long_as_their_bars,
    as_whole_rests,
    find_rests,
    heights_of,
    is_of_a_beam,
    with_rests_as_printed,
    write_heights,
)
from euterpes.omr_words import Line, Staff
from euterpes.paths import resource_path

SPACE = 20
STAFF, LOWER = (Lines(Staff(50, top, 950, top + 80), (50,), (top,), SPACE) for top in (100, 340))
"""The two staves of a piano, their lines 20 pixels apart."""


def _page():
    numpy = pytest.importorskip("numpy")
    return numpy.zeros((400, 1000), numpy.uint8)


def _block(page, x: int, top: int, width: int = 28, height: int = 12) -> None:
    page[top : top + height, x : x + width] = 255


def _hooked(page, x: int, top: int, balls: int, lean: float = 0.3, tall: int = 0) -> None:
    """An eighth rest, or a shorter one: a ball for each flag to the left of a slanted stem."""
    cv2 = pytest.importorskip("cv2")
    tall = tall or round((balls + 0.9) * SPACE)
    right = x + 22
    cv2.line(page, (right, top), (round(right - lean * tall), top + tall), 255, 2)
    for at in range(balls):
        y = top + 4 + at * SPACE
        end = round(right - lean * (y + 4 - top))
        cv2.circle(page, (end - 14, y), 4, 255, -1)
        cv2.line(page, (end - 14, y + 3), (end, y + 3), 255, 2)


def _zigzag(page, x: int, top: int, wide: int = 18, tall: int = 54) -> None:
    """A quarter rest."""
    cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
    across = (0.3, 0.9, 0.3, 0.9, 0.2, 0.6)
    down = (0, 0.26, 0.48, 0.74, 0.78, 1)
    way = [(x + round(a * wide), top + round(b * tall)) for a, b in zip(across, down, strict=True)]
    cv2.polylines(page, [numpy.array(way, "int32")], False, 255, 5)


def _dot(page, x: int, y: int) -> None:
    pytest.importorskip("cv2").circle(page, (x, y), 4, 255, -1)


def _told(page, *signs: Accidental, staves=(STAFF,)) -> list[tuple[int, int]]:
    """The value and the dots of each rest of a page, from the left."""
    found = find_rests(page, SPACE, signs, staves)
    return [(rest.value, rest.dots) for rest in sorted(found, key=lambda rest: rest.box)]


def test_a_block_is_a_whole_rest_under_a_line_and_a_half_rest_on_one():
    page = _page()
    _block(page, 100, 122)
    _block(page, 200, 128)
    _block(page, 300, 82)  # over the staff, where a second voice has it
    _block(page, 400, 88)
    assert _told(page) == [(0, 0), (1, 0), (0, 0), (1, 0)]


def test_a_block_too_small_or_with_a_hole_or_by_no_staff_is_no_rest():
    page = _page()
    _block(page, 100, 122, width=18)
    _block(page, 200, 122, height=20)
    _block(page, 600, 122, height=10)  # a staff line that a slur runs into
    _block(page, 300, 122)
    page[125:131, 304:324] = 0
    assert _told(page) == []
    _block(page, 970, 122)
    assert _told(page) == []


def test_a_block_that_a_stem_or_a_ledger_line_runs_into_is_a_rest():
    page = _page()
    _block(page, 100, 121, height=13)
    _block(page, 101, 60, width=3, height=100)  # through its left end, and on
    _block(page, 200, 127, height=13)
    _block(page, 228, 60, width=3, height=90)  # just past its right end
    _block(page, 300, 200, height=13)
    _block(page, 290, 199, width=48, height=3)
    _block(page, 400, 121, height=13)
    _block(page, 397, 60, width=3, height=100)  # right beside its left end
    _block(page, 500, 122, height=13)
    _block(page, 501, 60, width=3, height=100)
    _block(page, 504, 121, width=20, height=1)  # its edge is not quite straight
    assert _told(page) == [(0, 0), (1, 0), (0, 0), (0, 0), (0, 0)]


def test_a_half_rest_under_the_head_of_another_voice_is_a_rest():
    page = _page()
    _block(page, 100, 127, height=13)
    _block(page, 110, 120, width=13, height=8)
    assert _told(page) == [(1, 0)]


def test_the_inside_of_a_black_blot_and_a_thick_line_are_no_rests():
    page = _page()
    for x in (100, 300):
        _block(page, x, 122, height=13)
        for row in range(1, 9):  # rounded off over and under
            _block(page, x + row, 122 - row, width=28 - 2 * row, height=13 + 2 * row)
    _block(page, 200, 121, width=46, height=13)
    _block(page, 220, 60, width=3, height=100)
    assert not _told(page)


def test_a_short_beam_that_slants_is_no_rest():
    page = _page()
    for x in range(100, 132):
        page[122 + (x - 100) // 6 : 134 + (x - 100) // 6, x] = 255
    _block(page, 100, 122, width=3, height=70)
    _block(page, 129, 127, width=3, height=70)
    assert _told(page) == []


def test_a_beam_is_no_rest_that_a_stem_runs_into():
    page = _page()
    for left, wide in ((100, 24), (200, 120)):  # of one note, and of two, thicker in the middle
        _block(page, left, 122, width=wide, height=10)
        _block(page, left + wide // 2 - 14, 121, height=13)
        _block(page, left, 122, width=3, height=70)
    page[120:135, 124:130] = page[120:135, 90:100] = 0
    assert _told(page) == []


def test_a_head_that_a_stem_runs_into_is_no_rest():
    cv2 = pytest.importorskip("cv2")
    page = _page()
    cv2.ellipse(page, (120, 130), (17, 10), 0, 0, 360, 255, -1)
    _block(page, 135, 60, width=3, height=70)
    assert _told(page) == []


@pytest.mark.parametrize("balls", [1, 2, 3, 4])
def test_a_rest_has_a_ball_for_each_flag_of_its_note(balls):
    page = _page()
    _hooked(page, 100, 120, balls, lean=0.2)
    assert _told(page) == [(2 + balls, 0)]


def test_a_stem_that_is_upright_or_has_no_ball_is_no_rests():
    page = _page()
    _hooked(page, 100, 120, 1, lean=0)
    pytest.importorskip("cv2").line(page, (330, 120), (310, 160), 255, 3)
    assert _told(page) == []


def test_a_zigzag_is_a_quarter_rest():
    page = _page()
    _zigzag(page, 100, 112)
    assert _told(page) == [(2, 0)]


def test_an_upright_of_that_size_is_no_quarter_rest():
    """A note's stem with a flag, or a letter."""
    cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
    page = _page()
    page[112:166, 116:119] = 255
    flag = [(116, 116), (102, 132), (112, 146)]
    cv2.polylines(page, [numpy.array(flag, "int32")], False, 255, 4)
    assert _told(page) == []


def test_a_figure_of_that_size_but_wide_for_its_height_is_no_quarter_rest():
    page = _page()
    _zigzag(page, 100, 112, wide=28, tall=42)
    assert _told(page) == []


def test_the_c_of_a_metre_is_no_quarter_rest():
    """Its ink has spread, and hardly any is left of its thin right side."""
    page = _page()
    _zigzag(page, 100, 118, wide=15, tall=40)
    assert _told(page) == []


def test_an_accidental_is_no_rest():
    page = _page()
    _zigzag(page, 100, 112)
    (rest,) = find_rests(page, SPACE, (), (STAFF,))
    assert _told(page, Accidental(rest.box, "N", 139, None)) == []
    assert _told(page, Accidental(rest.box, None, 139, None)) == [(2, 0)]  # one not to be told


def test_a_curve_or_a_stem_with_a_flag_of_another_height_is_no_rest():
    cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
    page = _page()
    two = [(100, 121), (116, 121), (123, 138), (106, 158)]
    cv2.polylines(page, [numpy.array(two, "int32")], False, 255, 3)
    _hooked(page, 200, 120, 1, tall=60)
    _hooked(page, 300, 120, 2, tall=40)
    cv2.line(page, (412, 120), (404, 160), 255, 3)  # a stroke
    cv2.line(page, (404, 124), (411, 124), 255, 3)
    assert _told(page) == []


def test_what_is_small_or_large_beside_a_rest_is_no_dot():
    page = _page()
    _zigzag(page, 100, 112)
    page[136:139, 126:129] = 255  # a speck
    _zigzag(page, 200, 112)
    pytest.importorskip("cv2").circle(page, (236, 138), 8, 255, -1)  # a head
    assert _told(page) == [(2, 0), (2, 0)]


def test_a_small_or_a_large_zigzag_is_no_rest():
    page = _page()
    _zigzag(page, 100, 112, wide=12, tall=32)
    _zigzag(page, 200, 112, wide=26, tall=74)
    assert _told(page) == []


def test_a_blot_of_that_size_is_no_quarter_rest():
    cv2, numpy = pytest.importorskip("cv2"), pytest.importorskip("numpy")
    page = _page()
    blot = [(110, 112), (120, 132), (120, 142), (110, 162), (100, 142), (100, 132)]
    cv2.fillPoly(page, [numpy.array(blot, "int32")], 255)
    assert _told(page) == []


def test_the_dots_after_a_rest_are_its_own():
    page = _page()
    _hooked(page, 100, 120, 1)
    _dot(page, 135, 130)
    _block(page, 200, 128)
    _dot(page, 240, 130)
    _dot(page, 256, 130)
    _zigzag(page, 300, 112)
    _dot(page, 330, 190)  # under it: a staccato's
    _zigzag(page, 400, 112)
    _dot(page, 460, 138)  # far to the right
    assert _told(page) == [(3, 1), (1, 2), (2, 0), (2, 0)]


BARS = (50, 350, 650, 950)
"""Where the bar lines of a line of music are printed: at its start, after each bar, at its end."""


def _sign(value: int, x: float, y: float = 140, dots: int = 0) -> Rest:
    return Rest((round(x) - 10, round(y) - 10, round(x) + 10, round(y) + 10), value, dots)


def _symbol(rhythm: str, x: float | None = None, position: str = "upper", y: float = 0) -> Any:
    vocabulary = pytest.importorskip("homr.transformer.vocabulary")
    pitch = "C4" if rhythm.startswith("note") else "."
    symbol = vocabulary.EncodedSymbol(rhythm, pitch, position=position if x is not None else ".")
    if x is not None:
        symbol.image_coordinates = (x, y or (140 if position.startswith("upper") else 380))
    return symbol


def _of(score: ElementTree.Element) -> list[ElementTree.Element]:
    return list(score.iter("rest"))


@pytest.mark.parametrize(
    ("value", "over", "height"),
    [(0, 1.0, 0), (0, 3.0, 4), (1, 0.624, 0), (2, 1.584, 0), (2, 2.55, 2), (3, -1.2, -4)],
)
def test_the_height_of_a_rest_is_that_of_the_place_it_is_set_at(value, over, height):
    """Of a whole rest it is the line under the one it hangs from, as LilyPond counts."""
    top = 140 - over * SPACE  # from the middle line of the staff
    rest = Rest((200, round(top), 215, round(top) + 20), value)
    assert heights_of([rest], [STAFF, LOWER]) == {(208, round(top) + 10): height}
    assert usual_place(value, 0) - (2 if value == 0 else 0) == 0


def test_a_rest_past_the_ends_of_every_staff_has_no_height():
    assert heights_of([Rest((980, 100, 995, 120), 3)], [STAFF, LOWER]) == {}


def test_the_height_of_a_rest_is_told_by_the_clef_it_stands_under():
    """That of its own staff, as it is there: each says which note is so high."""

    def rest(staff: int, x: int, what: str = "<rest/>") -> str:
        return f"<note id='{x}'>{what}<staff>{staff}</staff></note>"

    clef = "<attributes><clef number='{}'><sign>{}</sign><line>{}</line>{}</clef></attributes>"
    score = ElementTree.fromstring(
        "<score-partwise><part><measure>"
        + clef.format(1, "G", 2, "")
        + clef.format(2, "F", 4, "")
        + rest(1, 1)
        + rest(2, 2)
        + clef.format(1, "G", 2, "<clef-octave-change>-1</clef-octave-change>")
        + rest(1, 3)
        + rest(1, 4)  # was seen at no sign
        + rest(1, 5, "<pitch/>")
        + rest(1, 6, "<rest><display-step>C</display-step></rest>")
        + "</measure></part></score-partwise>"
    )
    seen = [(note, (int(note.get("id", 0)), 0)) for note in score.iter("note")]
    write_heights(score, {(1, 0): 2, (2, 0): -3, (3, 0): 0, (5, 0): 1, (6, 0): 1}, seen)
    said = [(rest.findtext("display-step"), rest.findtext("display-octave")) for rest in _of(score)]
    assert said == [("D", "5"), ("A", "2"), ("B", "3"), (None, None), ("C", None)]
    assert score.find(".//pitch/display-step") is None


HEADS = {(100, 140): None, (300, 140): None}


def _mended(voice: list[Any], *rests: Rest, bars: tuple[tuple[int, ...], ...] = (BARS,)) -> str:
    """The symbols with the rests as printed, each with its hand and where it was seen at last.

    Every note stands at a head.
    """
    heads = {s.image_coordinates: None for s in voice if s.rhythm.startswith("note")}
    (out,) = with_rests_as_printed([voice], rests, [STAFF, LOWER], heads, bars, SPACE)
    return _said(out)


def _said(voice: list[Any]) -> str:
    said = ""
    for symbol in voice:
        if symbol.rhythm == "chord":
            said += "&"
        elif symbol.rhythm.startswith(("note", "rest")):
            kind = symbol.rhythm.replace("note_", "").replace("rest_", "r")
            low = {"upper": "", "lower": "_"}.get(symbol.position, "'")
            whole = "w" if getattr(symbol, "whole_bar", False) else ""
            said += f" {kind}{whole}{low}@{symbol.image_coordinates[0]:.0f}"
        else:
            said += " |"
    return said.replace("& ", "&").strip()


def _bar(*own: tuple[str, float], end: float | None = None) -> list[Any]:
    """A bar's notes and rests, and its bar line, seen at ``end`` if anywhere."""
    return [*(_symbol(rhythm, x) for rhythm, x in own), _symbol("barline", end)]


def test_a_rest_is_as_long_as_its_sign_says_and_stands_where_it_does():
    voice = _bar(("note_4", 100), ("rest_4", 196), ("note_8", 260))
    assert _mended(voice, _sign(3, 180)) == "4@100 r8@180 8@260 |"
    assert _mended(voice, _sign(3, 180, dots=1)) == "4@100 r8.@180 8@260 |"
    assert _mended(voice, _sign(2, 180, dots=1)) == "4@100 r4.@180 8@260 |"
    assert voice[1].rhythm == "rest_4"  # what homr read is not changed


def test_a_rest_in_a_tuplet_stays_in_it():
    voice = _bar(("note_12", 100), ("rest_12", 196), ("note_12", 260))
    assert _mended(voice, _sign(4, 200)) == "12@100 r24@200 12@260 |"


def test_the_sign_of_a_rest_is_between_the_notes_beside_it():
    """The one past a note is another's, which was not read."""
    voice = _bar(("note_4", 100), ("rest_4", 150), ("note_4", 200))
    assert _mended(voice, _sign(3, 250)) == "4@100 r4@150 4@200 r8@250 |"


def test_of_two_signs_a_rest_has_the_one_of_its_value_then_the_nearer():
    voice = _bar(("note_4", 100), ("rest_8", 180), ("rest_4", 220), ("note_4", 300))
    assert _mended(voice, _sign(3, 170), _sign(2, 190)) == "4@100 r8@170 r4@190 4@300 |"
    said = "4@100 r4@180 r8@230 4@300 |"  # the two as they follow one another
    assert _mended(voice, _sign(2, 180), _sign(3, 230)) == said


def test_the_sign_of_a_rest_is_on_its_hands_staff_wherever_it_was_seen():
    voice = _bar(("note_4", 100), ("rest_4", 200), ("note_4", 300))
    voice[1:1] = [_symbol("chord"), _symbol("note_4", 100, "lower")]
    low = "4@100&4_@100 r4@200 4@300 |"
    assert _mended(voice, _sign(3, 200, 380)) == low.replace("r4@200", "r4@200&r8_@200")
    voice[3].image_coordinates = (200, 270)  # nearer the lower staff
    assert _mended(voice, _sign(3, 210)) == low.replace("r4@200", "r8@210")


def test_the_staff_of_a_hand_is_the_one_most_of_its_notes_are_on():
    voice = _bar(("note_4", 100), ("note_4", 200), ("note_4", 300), ("rest_4", 330))
    voice[2].image_coordinates = (300, 300)  # given to this hand by mistake
    assert _mended(voice, _sign(3, 332)) == "4@100 4@200 4@300 r8@332 |"
    line = [*voice, _symbol("newline"), *_bar(("note_4", 100), ("note_4", 150), ("rest_4", 200))]
    for symbol in line[-4:-1]:
        symbol.image_coordinates = (symbol.image_coordinates[0], 380)
    line[-2].image_coordinates = (200, 240)
    said = "4@100 4@200 4@300 r8@332 | | 4@100 4@150 r8@210 |"
    assert _mended(line, _sign(3, 332), _sign(3, 210, 380), bars=(BARS, BARS)) == said


def test_a_note_at_no_head_does_not_say_which_staff_its_hand_is_on():
    voice = _bar(("note_4", 100), ("note_4", 150), ("note_4", 200), ("rest_4", 300))
    voice[0].image_coordinates, voice[1].image_coordinates = (100, 330), (150, 330)
    heads = {(200, 140): None}
    (out,) = with_rests_as_printed([voice], [_sign(3, 300)], [STAFF, LOWER], heads, [BARS], SPACE)
    assert _said(out) == "4@100 4@150 4@200 r8@300 |"


def test_a_sign_far_off_or_past_a_bar_line_is_another_rests():
    far = _bar(("note_4", 100), ("rest_8", 120), ("note_4", 900))
    assert _mended(far, _sign(2, 800), bars=((50, 950),)) == "4@100 r8@120 r4@800 4@900 |"
    past = [*_bar(("note_4", 100)), *_bar(("rest_4", 400), ("note_4", 500))]
    assert _mended(past, _sign(2, 300)) == "4@100 r4@300 | r4@400 4@500 |"


def _two_voices(first: tuple[str, float], second: tuple[str, float]) -> list[Any]:
    """The rests of two voices between two notes, each at its height."""
    one, two = _symbol(first[0], 200, y=first[1]), _symbol(second[0], 200, "upper2", second[1])
    note = _symbol("note_4", 100)
    return [note, one, _symbol("chord"), two, _symbol("note_4", 300), _symbol("barline")]


def test_of_two_rests_one_over_the_other_each_has_the_sign_nearest_to_it():
    voice = _two_voices(("rest_4", 125), ("rest_4", 155))
    low, high = _sign(2, 198, 160), _sign(2, 202, 120)
    assert _mended(voice, low, high) == "4@100 r4@202&r4'@198 4@300 |"
    assert _mended(voice, low) == "4@100 r4'@198 4@300 |"  # the other was made up


def test_the_sign_of_a_rests_value_is_its_own_before_a_nearer_one():
    voice = _two_voices(("rest_4", 130), ("rest_8", 150))
    assert _mended(voice, _sign(3, 198, 128), _sign(2, 202, 152)) == "4@100 r4@202&r8'@198 4@300 |"


def test_a_whole_rest_is_not_in_a_row_with_the_others():
    """It is in the middle of its bar, and begins with it."""
    voice = _bar(("rest_1", 90), ("rest_8", 150), ("note_4", 250))
    assert _mended(voice, _sign(3, 150), _sign(0, 200, 110)) == "r1w@200 r8@150 4@250 |"


def test_the_rests_of_two_lines_of_music_do_not_follow_one_another():
    voice = _bar(("note_4", 100), ("rest_4", 220), ("note_4", 300))
    more = _bar(("note_4", 100), ("rest_4", 180), ("note_4", 300))
    for symbol in more[:-1]:
        symbol.image_coordinates = (symbol.image_coordinates[0], 380)
    voice += [_symbol("newline"), *more]
    said = "4@100 r4@220 4@300 | | 4@100 r4@180 4@300 |"
    assert _mended(voice, _sign(2, 220), _sign(2, 180, 380), bars=(BARS, BARS)) == said


def test_a_rest_that_was_seen_nowhere_stays():
    voice = _bar(("note_4", 100), ("rest_4", 200), ("note_4", 300))
    voice[1].image_coordinates = None
    (out,) = with_rests_as_printed([voice], [], [STAFF], {}, [BARS], SPACE)
    assert out == voice


def test_a_rest_with_no_sign_is_left_out_where_the_others_of_its_value_have_one():
    voice = _bar(("note_4", 100), ("rest_4", 160), ("note_4", 220), ("rest_4", 290))
    assert _mended(voice, _sign(2, 160)) == "4@100 r4@160 4@220 |"
    assert _mended(voice, _sign(3, 160)) == "4@100 r8@160 4@220 r4@290 |"
    assert _mended(voice) == "4@100 r4@160 4@220 r4@290 |"  # such rests are not told here


def test_a_note_read_at_the_sign_of_a_rest_is_none():
    """A block on the stem of a note above it is as black as a head."""
    voice = _bar(("note_4", 100), ("note_4", 200), ("note_2", 300), end=350)
    voice[1:1] = [_symbol("chord"), _symbol("note_1", 104, y=170)]
    sign = _sign(0, 104, 170)
    for box, said in ((sign.box, "4@100&r1w'@104 4@200 2@300 |"), ((90, 150, 118, 190), None)):
        heads = {each.image_coordinates: None for each in voice if each.rhythm != "chord"}
        heads[104, 170] = box
        (out,) = with_rests_as_printed([voice], [sign], [STAFF, LOWER], heads, (BARS,), SPACE)
        assert _said(out) == (said or "4@100&1@104 4@200 2@300 |")


@pytest.mark.parametrize("none", ["_", "."])
def test_a_note_that_was_read_without_a_pitch_is_the_rest_whose_sign_stands_there(none):
    voice = _bar(("note_4", 100), ("note_12", 200), ("note_4", 300))
    voice[1].pitch, voice[1].lift = none, "#"
    out = with_rests_as_printed([voice], [_sign(4, 205)], [STAFF], HEADS, [BARS], SPACE)[0]
    assert _said(out) == "4@100 r24@205 4@300 |"  # in the tuplet it was read in
    assert (out[1].pitch, out[1].lift) == ("_", "_")
    whole = with_rests_as_printed([voice], [_sign(0, 205)], [STAFF], HEADS, [BARS], SPACE)[0]
    assert whole[1].read_as == "rest_12"


@pytest.mark.parametrize("rhythm", ["note_4", "note_8G"])
def test_a_note_without_a_pitch_keeps_its_time_where_no_rest_is_to_be_seen(rhythm):
    """Whatever it is, it lasted so long; a rest that is not to be seen was made up."""
    voice = _bar(("note_4", 100), (rhythm, 150), ("rest_4", 200), ("note_4", 300), ("rest_4", 350))
    voice[1].pitch = "."
    out = with_rests_as_printed([voice], [_sign(2, 350)], [STAFF], HEADS, [BARS], SPACE)[0]
    assert _said(out) == f"4@100 {rhythm[5:]}@150 4@300 r4@350 |"


def test_a_grace_note_without_a_pitch_is_no_rest():
    voice = _bar(("note_4", 100), ("note_8G", 200), ("note_4", 300))
    voice[1].pitch = "."
    out = with_rests_as_printed([voice], [_sign(3, 200)], [STAFF], HEADS, [BARS], SPACE)[0]
    assert " 8G@200" in _said(out)


def test_a_whole_rest_is_its_bars_wherever_it_was_read():
    voice = [*_bar(("rest_2.", 90), end=320), *_bar(("rest_2.", 380), end=670)]
    voice += _bar(("note_2.", 700))
    said = "r2.w@200 | r2.w@500 | 2.@700 |"
    assert _mended(voice, _sign(0, 200), _sign(0, 500)) == said


def test_a_whole_rest_is_its_bars_beside_the_notes_of_another_hand():
    voice = _bar(("rest_1", 60))
    voice[1:1] = [
        _symbol("chord"),
        _symbol("note_2", 100, "lower"),
        _symbol("note_2", 400, "lower"),
    ]
    said = "r1w@500&2_@100 2_@400 |"
    assert _mended(voice, _sign(0, 500), bars=((50, 950),)) == said


def test_a_repeat_ends_a_bar_too():
    voice = [_symbol("note_2.", 90), _symbol("repeatEnd", 345)]
    voice += _bar(("note_4", 400), ("note_4", 600))
    assert _mended(voice, _sign(0, 500, 110)) == "2.@90 | 4@400&r1w'@500 4@600 |"
    voice[0] = _symbol("rest_2.", 90)
    assert _mended(voice, _sign(0, 500, 110)) == "r2.@90 | 4@400&r1w'@500 4@600 |"


def test_a_rest_is_put_in_beside_one_that_is_left_out():
    voice = _bar(("note_4", 100), ("rest_4", 160), ("note_4", 220), ("rest_4", 290))
    voice.append(_symbol("note_4", 700))
    said = "4@100 r4@160 4@220 | r8@400 4@700"
    assert _mended(voice, _sign(2, 160), _sign(3, 400)) == said


def test_a_rest_does_not_begin_with_a_sign_that_stands_there():
    voice = [_symbol("note_4", 100), _symbol("clef_G2", 205), _symbol("note_4", 300)]
    assert _mended(voice, _sign(2, 200)) == "4@100 r4@200 | 4@300"


def test_a_rest_that_was_not_read_is_put_where_it_stands():
    voice = [*_bar(("note_4", 100), ("note_4", 300)), *_bar(("note_2", 400))]
    said = "4@100 r4@200 4@300 | 2@400 r8.@600 |"
    assert _mended(voice, _sign(2, 200), _sign(3, 600, dots=1)) == said
    first = [_symbol("clef_G2"), _symbol("note_4", 300)]
    assert _mended(first, _sign(2, 200)) == "| r4@200 4@300"


def test_a_rest_that_was_not_read_begins_with_what_stands_over_or_under_it():
    voice = _bar(("note_4", 100), ("note_4", 300))
    voice[1:1] = [_symbol("chord"), _symbol("note_8", 100, "lower")]
    low = _sign(3, 303, 380)
    assert _mended(voice, low) == "4@100&8_@100 4@300&r8_@303 |"
    assert _mended(voice, _sign(3, 303, 110)) == "4@100&8_@100 4@300&r8'@303 |"  # another voice's


def test_a_whole_rest_that_was_not_read_begins_with_its_bar():
    voice = [*_bar(("note_4", 100), ("note_4", 300)), *_bar(("note_4", 400), ("note_4", 600))]
    assert _mended(voice, _sign(0, 500, 110)) == "4@100 4@300 | 4@400&r1w'@500 4@600 |"
    silent = [*_bar(("note_2", 100)), _symbol("barline")]
    assert _mended(silent, _sign(0, 500)) == "2@100 | r1w@500 |"


def test_a_piece_of_a_notes_head_is_no_rest():
    """The upper half of a whole note's ring is a block as large as a rest."""
    voice = _bar(("note_1", 200))
    heads = {(200, 140): (186, 130, 214, 150)}
    pieces = [Rest((190, 130, 210, 138), 0), Rest((190, 104, 210, 112), 0)]
    for rests, said in ((pieces[:1], "1@200 |"), (pieces, "1@200&r1w'@200 |")):
        (out,) = with_rests_as_printed([voice], rests, [STAFF, LOWER], heads, (BARS,), SPACE)
        assert _said(out) == said


def test_a_sign_far_over_or_under_its_staff_is_put_nowhere():
    """A figure or a letter may look like it; the one that was read as a rest is one."""
    voice = _bar(("note_4", 100), ("rest_8", 200), ("note_4", 300))
    assert _mended(voice[:1] + voice[2:], _sign(3, 200, 60)) == "4@100 4@300 |"
    assert _mended(voice, _sign(3, 200, 60)) == "4@100 r8@200 4@300 |"


def test_a_sign_on_a_staff_of_no_hand_is_put_nowhere():
    voice = _bar(("note_4", 100))
    assert _mended(voice, _sign(3, 200, 380)) == "4@100 |"


def test_a_bar_line_is_where_it_is_printed_between_the_notes_beside_it():
    """homr sees it anywhere, and the one at the start of the line ends no bar."""
    far = _symbol("barline", 200)
    voice = [_symbol("note_4", 100), _symbol("note_4", 250), far, *_bar(("note_4", 400))]
    assert _mended(voice, _sign(2, 300)) == "4@100 4@250 r4@300 | 4@400 |"
    late = _symbol("barline", 420)
    voice = [_symbol("note_4", 100), late, *_bar(("note_4", 460))]
    assert _mended(voice, _sign(2, 400)) == "4@100 | r4@400 4@460 |"


def test_a_bar_line_that_is_not_printed_between_its_notes_is_nowhere():
    """In old music they are between the staves, and only the first of a line is found."""
    voice = _bar(("note_4", 100), ("rest_4", 210), ("note_4", 300))
    voice[-1].image_coordinates = (260, 140)
    rests = _sign(2, 200), _sign(3, 400)
    for bars in ((50,),), ():
        assert _mended(voice, *rests, bars=bars) == "4@100 r4@200 4@300 r8@400 |"
        more = [*voice, _symbol("note_4", 500)]  # the rest may be on either side of the bar line
        assert _mended(more, *rests, bars=bars) == "4@100 r4@200 4@300 | 4@500"


def test_a_bar_line_printed_past_the_next_note_is_not_the_one_before_it():
    voice = [_symbol("note_4", 100), _symbol("barline", 640), _symbol("note_4", 300)]
    assert _mended(voice, _sign(2, 200), bars=((650,),)) == "4@100 | 4@300"


def test_where_a_rest_was_seen_does_not_say_where_a_bar_line_is():
    """homr sees the rest of a silent bar anywhere."""
    voice = [*_bar(("rest_2.", 400), end=330), *_bar(("rest_2.", 500), end=670)]
    voice += _bar(("note_2.", 700))
    said = "r2.w@200 | r2.w@500 | 2.@700 |"
    for bars in (BARS,), ():
        assert _mended(voice, _sign(0, 200), _sign(0, 500), bars=bars) == said
    voice = [*_bar(("rest_4", 400), end=330), _symbol("note_4", 700)]
    assert _mended(voice, _sign(2, 200), _sign(3, 500), bars=()) == "r4@200 | r8@500 4@700"
    assert _mended(voice, _sign(2, 500), bars=()) == "r4@400 | r4@500 4@700"


def test_a_rest_is_put_in_the_part_that_has_most_notes_on_its_staff():
    """homr gives a note to the other part now and then."""
    one = _bar(("note_4", 100), ("note_4", 200), ("rest_4", 300))
    two = [_symbol(kind, x, "upper", 380) for kind, x in (("note_4", 100), ("note_4", 200))]
    two.append(_symbol("note_4", 210, "lower", 140))
    heads = {(x, y): None for y in (140, 380) for x in (100, 200)} | {(210, 140): None}
    rests = [_sign(2, 300), _sign(2, 400), _sign(2, 400, 380)]
    out = with_rests_as_printed([one, two], rests, [STAFF, LOWER], heads, [BARS], SPACE)
    assert _said(out[0]) == "4@100 4@200 r4@300 | r4@400"
    assert _said(out[1]) == "4@100 4@200 4_@210 r4@400"


def test_each_line_of_music_has_its_own_bar_lines_and_rests():
    voice = [*_bar(("note_4", 100)), _symbol("newline"), *_bar(("note_4", 100))]
    voice[-2].image_coordinates = (100, 380)
    voice[-2].position = "upper"
    said = "4@100 | | 4@100 r4@200 |"
    assert _mended(voice, _sign(2, 200, 380), bars=(BARS, BARS)) == said


def test_a_whole_rest_is_one_for_its_tuplets_and_then_as_long_as_its_bar():
    voice = [_symbol("timeSignature/8"), *_bar(("rest_4", 200)), *_bar(("rest_2", 500))]
    for rest in (voice[1], voice[3]):
        rest.whole_bar, rest.read_as = True, rest.rhythm
    assert [s.rhythm for s in as_whole_rests(voice)][1::2] == ["rest_1", "rest_1"]
    assert [s.rhythm for s in as_long_as_their_bars(voice)][1::2] == ["rest_4", "rest_2"]
    voice[0].printed = Fraction(7, 8)
    assert [s.rhythm for s in as_long_as_their_bars(voice)][1::2] == ["rest_2..", "rest_2.."]
    voice[0].printed = Fraction(5, 8)  # no one rest is as long
    assert [s.rhythm for s in as_long_as_their_bars(voice)][1::2] == ["rest_4", "rest_2"]


def test_before_the_metre_of_a_page_a_whole_rest_is_a_bar_of_the_page_before():
    voice = [*_bar(("rest_1", 200)), _symbol("timeSignature/4"), *_bar(("rest_1", 500))]
    for rest in (voice[0], voice[3]):
        rest.whole_bar, rest.read_as = True, rest.rhythm
    voice[2].printed = Fraction(1, 2)
    out = as_long_as_their_bars(voice, Fraction(3, 4))
    assert [s.rhythm for s in out][::3] == ["rest_2.", "rest_2"]


NOTE = chr(0xE0A4)
SIGNS = {rhythm: chr(0xE4E3 + at) for at, rhythm in enumerate(("1", "2", "4", "8", "16"))}
"""Signs of the music font: a note's head, and the rests."""


def _read(
    folder,
    *printed: tuple[str, int, int],
    words=(),
    figures=None,
    before=None,
    found=None,
    frame=None,
    block=None,
) -> str:
    """Two bars of 3/4 read as a note and two crotchet rests, and as a bar of rest.

    The rests ``printed`` are drawn with the music font. The metre is that of the page ``before``
    if that is given, and else the page's own. What is seen is told to ``found``. There may be a
    ``frame`` too, a sign as large as a clef about something, and a black ``block``.
    """
    image, drawing = pytest.importorskip("PIL.Image"), pytest.importorskip("PIL.ImageDraw")
    fonts = pytest.importorskip("PIL.ImageFont")
    page = image.new("L", (1000, 500), 235)
    draw = drawing.Draw(page)
    for line in range(200, 281, SPACE):
        draw.rectangle((50, line - 1, 950, line + 1), fill=20)
    for x in BARS:
        draw.rectangle((x - 1, 200, x + 1, 280), fill=20)
    music = fonts.truetype(str(resource_path("fonts", "Bravura.otf")), 4 * SPACE)
    draw.text((150, 240), NOTE, font=music, fill=20, anchor="ms")
    draw.rectangle((160, 180, 162, 238), fill=20)
    for rhythm, x, y in printed:
        draw.text((x, y), SIGNS[rhythm], font=music, fill=20, anchor="ms")
    if frame is not None:
        draw.rectangle(frame, outline=20, width=8)
    if block is not None:
        draw.rectangle(block, fill=20)
    page.save(folder / "page.png")
    voice = [_symbol("timeSignature/4"), _symbol("clef_G2", 70, "upper", 240)]
    voice[0].printed = Fraction(3, 4)
    if before is not None:
        del voice[0]
    voice += _bar(("note_4", 150), ("rest_4", 230), ("rest_4", 300))
    voice += [_symbol("rest_2", 420), _symbol("barline")]
    for symbol in voice:
        if symbol.rhythm.startswith(("note", "rest")):
            symbol.pitch = "B4" if symbol.rhythm.startswith("note") else "_"
            symbol.image_coordinates = (symbol.image_coordinates[0], 240)
    found = defaultdict(omr_worker.PageFound) if found is None else found
    found[0].metre, page = before, found[1]
    page.lines, page.space, page.signs = [[Staff(50, 200, 950, 280)]], float(SPACE), list(words)
    page.barlines = [[BarLine(x - 1, 200, x + 1, 280, "|") for x in BARS[:3]]]
    page.figures = figures
    log = io.StringIO()
    mend = omr_worker._mending({"page": 1}, found, ["", str(folder / "page.png")], log)
    (mended,) = mend([voice])
    assert not log.getvalue()
    return " ".join(s.rhythm for s in mended if s.rhythm.startswith(("note", "rest")))


@pytest.mark.parametrize("before", [None, Fraction(3, 4)])
@pytest.mark.parametrize("figures", [None, []])
def test_the_rests_of_a_page_are_as_printed(tmp_path, figures, before):
    printed = ("8", 230, 240), ("8", 300, 240), ("1", 500, 220)
    said = _read(tmp_path, *printed, figures=figures, before=before)
    assert said == "note_4 rest_8 rest_8 rest_2."


def test_how_high_each_rest_stands_is_said_in_the_score(tmp_path):
    """Set as the notes over it would have it: one on its usual place needs no telling after."""
    found = defaultdict(omr_worker.PageFound)
    _read(tmp_path, ("8", 230, 220), ("8", 300, 240), ("1", 500, 220), found=found)
    assert sorted(found[1].rests.values()) == [0, 0, 2]
    notes = "".join(
        f"<note><!-- imgpos: {x}, {y} --><rest/><duration>1</duration></note>"
        for x, y in found[1].rests
    )
    score = ElementTree.fromstring(
        "<score-partwise><part id='P1'><measure>"
        f"<attributes><clef><sign>G</sign><line>2</line></clef></attributes>{notes}"
        "</measure></part></score-partwise>",
        ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True)),
    )
    for _name, change in omr_worker._staff_changes(found[1]):
        change(score)
    said = [(rest.findtext("display-step"), rest.findtext("display-octave")) for rest in _of(score)]
    assert sorted(said) == [("B", "4"), ("B", "4"), ("D", "5")]


def test_the_step_is_given_each_rest_once_and_the_bar_lines_and_whole_rests_are_timed_as_such(
    tmp_path, monkeypatch
):
    given, timed = [], []
    step, tuplets = omr_worker.with_rests_as_printed, omr_worker.with_tuplets_as_printed

    def spied(voices, rests, staves, heads, bars, space):
        given.append((rests, bars))
        return step(voices, rests, staves, heads, bars, space)

    def timing(voices, *others):
        timed.extend(s.rhythm for s in voices[0] if s.rhythm.startswith("rest"))
        return tuplets(voices, *others)

    monkeypatch.setattr(omr_worker, "with_rests_as_printed", spied)
    monkeypatch.setattr(omr_worker, "with_tuplets_as_printed", timing)
    printed = ("8", 230, 240), ("8", 300, 240), ("1", 500, 220), ("4", 600, 540)
    assert _read(tmp_path, *printed, figures=[]) == "note_4 rest_8 rest_8 rest_2."
    ((rests, bars),) = given
    assert sorted(rest.value for rest in rests) == [0, 3, 3]  # not the one far from the music
    assert bars == [list(BARS[:3])]
    assert timed == ["rest_8", "rest_8", "rest_1"]


def test_a_letter_or_ink_far_from_the_music_is_no_rest_of_it(tmp_path):
    rests = ("4", 230, 240), ("4", 300, 240), ("1", 500, 220)
    said = "note_4 rest_4 rest_4 rest_2."
    assert _read(tmp_path, *rests, ("8", 600, 240)) == f"{said} rest_8"
    word = Line("je", 580, 200, 640, 280, 0.9)
    assert _read(tmp_path, *rests, ("8", 600, 240), words=[word]) == said
    assert _read(tmp_path, *rests, ("8", 600, 540)) == said


@pytest.mark.parametrize(("right", "is_one"), [(178, True), (131, False)])
def test_a_piece_of_a_beam_is_no_rest_for_the_beam_goes_on_beside_it(right, is_one):
    """What a staff line cuts off it is a block as large as a half rest."""
    page = _page()
    _block(page, 40, 138, width=300, height=3)  # the line it is on
    _block(page, 100, 128, width=right - 100, height=12)
    rest = Rest((100, 128, 130, 140), 1)
    assert is_of_a_beam(rest, page > 0, SPACE) == is_one
    assert is_of_a_beam(Rest((48, 128, 100, 140), 1), page > 0, SPACE)  # that on its right
    assert not is_of_a_beam(Rest((100, 128, 130, 140), 2), page > 0, SPACE)


def test_a_piece_of_a_beam_or_of_the_clef_is_not_read_as_a_rest_of_the_page(tmp_path):
    rests = ("4", 230, 240), ("4", 300, 240), ("1", 500, 220)
    said = "note_4 rest_4 rest_4 rest_2."
    clef = (66, 180, 106, 300)
    assert _read(tmp_path, *rests, ("8", 86, 240)) == f"rest_8 {said}"
    assert _read(tmp_path, *rests, ("8", 86, 240), frame=clef) == said
    assert _read(tmp_path, *rests, ("2", 620, 240)) == f"{said} rest_2"
    assert _read(tmp_path, *rests, ("2", 620, 240), block=(633, 228, 700, 240)) == said
