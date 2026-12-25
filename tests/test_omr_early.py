"""Bar lines between the staves of old music, and the short staff before its first line."""

from dataclasses import dataclass
from types import SimpleNamespace

import cv2
import numpy
import pytest

from euterpes.omr_early import (
    find_between,
    from_the_clef,
    with_bars_between,
    without_preface,
)
from euterpes.omr_words import Staff

SPACE = 20
TOPS = (100, 300, 500)
STAVES = [Staff(50.0, float(top), 1150.0, float(top + 4 * SPACE)) for top in TOPS]


def _page(left=50, right=1150):
    page = numpy.full((700, 1300), 255, numpy.uint8)
    for top in TOPS:
        for line in range(5):
            page[top + line * SPACE - 1 : top + line * SPACE + 1, left:right] = 0
    return page


def _open_bars(page, *places, gaps=(0, 1), lean=0):
    for x in places:
        for gap in gaps:
            cv2.line(page, (x, TOPS[gap] + 80), (x + lean, TOPS[gap + 1]), 0, 3)
    return page


@pytest.mark.parametrize("lean", [0, 3])
def test_bar_lines_that_stand_between_the_staves_only_are_found(lean):
    (found,) = find_between(_open_bars(_page(), 400, 800, lean=lean), [STAVES], SPACE)
    assert found == pytest.approx([400 + lean / 2, 800 + lean / 2], abs=3)


def test_a_bar_line_through_the_staves_is_none_of_them():
    page = _page()
    page[TOPS[0] : TOPS[2] + 80, 400:403] = 0
    assert find_between(page, [STAVES], SPACE) == [[]]


def test_one_line_printed_faintly_among_those_through_the_staves_is_none_of_them():
    page = _open_bars(_page(), 400)
    for x in (600, 800, 1000):
        page[TOPS[0] : TOPS[2] + 80, x : x + 3] = 0
    assert find_between(page, [STAVES], SPACE) == [[]]


def test_the_line_that_begins_the_staves_does_not_count_against_one_between_them():
    page = _open_bars(_page(), 400)
    page[TOPS[0] : TOPS[2] + 80, 50:53] = 0
    assert len(find_between(page, [STAVES], SPACE)[0]) == 1


def test_a_stem_from_staff_to_staff_is_none_of_them():
    page = _page()
    page[TOPS[0] + 80 : TOPS[1] + 50, 400:403] = 0
    page[TOPS[1] + 80 : TOPS[2] + 50, 400:403] = 0
    assert find_between(page, [STAVES], SPACE) == [[]]


def test_a_word_in_one_gap_of_three_hides_no_bar_line():
    page = _open_bars(_page(), 400, gaps=(0,))
    assert len(find_between(page, [STAVES], SPACE)[0]) == 1
    staves = [*STAVES, Staff(50.0, 700.0, 1150.0, 780.0)]
    page = numpy.vstack([page, numpy.full((200, 1300), 255, numpy.uint8)])
    assert find_between(page, [staves], SPACE) == [[]]


@dataclass
class _Symbol:
    rhythm: str
    image_coordinates: tuple[float, float] | None = None


def _voice(*symbols):
    """Symbols, each a rhythm with where it was seen if it was: ``note_4@120``, ``barline``."""
    out = []
    for each in symbols:
        rhythm, _, x = each.partition("@")
        out.append(_Symbol(rhythm, (float(x), 100.0) if x else None))
    return out


def _parted(symbols, *bars):
    voice = with_bars_between(_voice(*symbols), [(60.0, 140.0)], [list(bars)], 10.0)
    return [each.rhythm for each in voice]


def test_a_bar_line_between_the_staves_parts_the_bars_of_a_part():
    symbols = ["clef_G2", "note_4@100", "chord", "note_4@100", "note_4@200", "note_4@300"]
    assert _parted(symbols, 150, 400) == [
        "clef_G2",
        "note_4",
        "chord",
        "note_4",
        "barline",
        "note_4",
        "note_4",
    ]


def test_a_new_metre_comes_after_the_bar_line_put_in():
    parted = _parted(["note_4@100", "timeSignature/4", "note_4@200"], 150)
    assert parted == ["note_4", "barline", "timeSignature/4", "note_4"]


def test_a_bar_line_homr_read_is_kept_where_one_stands_and_left_out_where_none_does():
    symbols = ["note_4@100", "barline", "note_4@200", "barline", "note_4@300", "doublebarline"]
    assert _parted([*symbols, "note_4@400"], 150) == [
        "note_4",
        "barline",
        "note_4",
        "note_4",
        "doublebarline",
        "note_4",
    ]


def test_a_note_that_rings_through_a_whole_bar_leaves_it_empty_between_its_two_lines():
    symbols = ["note_1.@100", "barline", "note_4@400"]
    parted = _parted(symbols, 200, 300)
    assert parted == ["note_1.", "barline", "barline", "note_4"]


def test_the_two_lines_of_a_double_bar_line_are_one():
    assert _parted(["note_4@100", "note_4@400"], 200, 208) == ["note_4", "barline", "note_4"]


def test_where_the_bars_go_through_the_staves_homrs_are_left_as_they_are():
    symbols = ["note_4@100", "barline", "note_4@200", "note_4@300"]
    assert _parted(symbols) == ["note_4", "barline", "note_4", "note_4"]


def test_the_last_bar_line_of_a_line_of_music_parts_its_notes_from_the_next_ones():
    voice = [_Symbol("note_4", (900.0, 100.0)), _Symbol("note_4", (100.0, 500.0))]
    lines = [(60.0, 140.0), (460.0, 540.0)]
    assert len(with_bars_between(voice, lines, [[1000.0], [300.0]], 10.0)) == 3
    assert len(with_bars_between(voice, lines, [[500.0], [300.0]], 10.0)) == 2


def _system(left=50, right=1150):
    staffs = []
    for top in TOPS:
        grid = [
            SimpleNamespace(x=float(x), y=[float(top + line * SPACE) for line in range(5)])
            for x in range(left, right, 25)
        ]
        staffs.append(SimpleNamespace(grid=grid, min_x=left, max_x=right))
    return SimpleNamespace(staffs=staffs)


def test_the_short_staff_before_the_bracket_is_taken_off_the_staves():
    page = _page()
    page[:, 296:318] = 255
    page[TOPS[0] - 10 : TOPS[2] + 90, 300:308] = 0
    system = _system()
    without_preface(page, system)
    assert {staff.min_x for staff in system.staffs} == {325.0}
    assert all(staff.grid[0].x == 325.0 for staff in system.staffs)


def test_staves_whose_lines_go_on_have_no_short_staff_before_them():
    page = _page()
    page[TOPS[0] - 10 : TOPS[2] + 90, 300:308] = 0  # a bar line, however thick
    page[TOPS[0] - 5 : TOPS[0] + 90, 400:410] = 255  # one staff alone is worn
    system = _system()
    without_preface(page, system)
    assert {staff.min_x for staff in system.staffs} == {50}


def test_staves_that_break_off_far_along_the_line_are_left_whole():
    page = _page()
    page[:, 700:730] = 255  # the end of a piece, and its coda
    system = _system()
    without_preface(page, system)
    assert {staff.min_x for staff in system.staffs} == {50}


def test_the_range_of_a_voice_before_its_clef_is_none_of_its_notes():
    voice = _voice("note_4@60", "chord", "note_4@60", "clef_G2", "note_2@100")
    assert [each.rhythm for each in from_the_clef(voice)] == ["clef_G2", "note_2"]
    kept = _voice("note_4@60", "barline", "clef_G2", "note_2@100")
    assert from_the_clef(kept) == kept
    assert from_the_clef(_voice("note_4@60")) == _voice("note_4@60")
