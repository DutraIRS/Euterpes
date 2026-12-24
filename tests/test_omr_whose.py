"""Which line of music a mark printed between two of them belongs to: the one it is close to."""

from __future__ import annotations

from typing import Any
from xml.etree import ElementTree

import pytest

from euterpes import omr_worker
from euterpes.omr_bars import BarLine
from euterpes.omr_dynamics import place_dynamics
from euterpes.omr_wedges import Wedge, place_wedges
from euterpes.omr_whose import on_its_own_line
from euterpes.omr_words import Line, Staff, place

numpy = pytest.importorskip("numpy")

SPACE = 20.0
FIRST = [Staff(50, 100, 950, 180), Staff(50, 260, 950, 340)]
SECOND = [Staff(50, 600, 950, 680)]
BOX = (300, 500, 380, 530)
"""A mark nearer to the second line's staff than to the first's."""


def _page(*rows: int) -> Any:
    """The page's ink, with a note at each of these heights where the mark stands."""
    ink = numpy.zeros((900, 1000), bool)
    for staff in (*FIRST, *SECOND):
        for y in range(int(staff.top), int(staff.bottom) + 1, 20):
            ink[y : y + 2, 50:950] = True
    ink[BOX[1] : BOX[3], BOX[0] : BOX[2]] = True
    for y in rows:
        ink[y : y + 16, 310:334] = True
    return ink


def _own(ink: Any, box: tuple[float, float, float, float] = BOX) -> list[list[Staff]]:
    return on_its_own_line(box, [FIRST, SECOND], ink, SPACE)


def test_a_mark_is_of_the_line_whose_ink_it_stands_close_to():
    assert _own(_page(540)) == [[], SECOND]
    assert _own(_page(470)) == [FIRST, []]
    assert _own(_page(470, 535)) == [[], SECOND]


def test_a_mark_against_the_ink_of_neither_line_may_be_of_either():
    assert _own(_page()) == [FIRST, SECOND]
    assert _own(_page(450)) == [FIRST, SECOND]


def test_a_note_beside_the_mark_tells_nothing():
    ink = _page(540)
    ink[470:486, 400:424] = True
    assert _own(ink) == [[], SECOND]


def test_what_sticks_out_of_the_box_is_the_marks_own():
    ink = _page(470)
    ink[525:540, 320:326] = True  # the tail of a letter
    assert _own(ink) == [FIRST, []]


def test_a_note_that_touches_a_hairpin_is_of_its_line():
    """A hairpin's box is close around it, so that what goes on past it is no part of it."""
    ink = _page(470)
    ink[525:560, 320:326] = True  # the stem of a note under it
    assert on_its_own_line(BOX, [FIRST, SECOND], ink, SPACE, close=True) == [[], SECOND]
    ink = _page(470)
    ink[525:535, 320:326] = True  # the thickness of its own line
    assert on_its_own_line(BOX, [FIRST, SECOND], ink, SPACE, close=True) == [FIRST, []]


def test_a_mark_as_near_to_one_as_to_the_other_may_be_of_either():
    assert _own(_page(470, 545)) == [FIRST, SECOND]


@pytest.mark.parametrize("top", [30, 210, 120, 720])
def test_a_mark_over_all_under_all_within_a_line_or_on_a_staff_may_be_of_any(top):
    assert _own(_page(470), (300, top, 380, top + 20)) == [FIRST, SECOND]


def test_a_mark_past_a_line_with_no_staff_is_left_as_it_is():
    assert on_its_own_line(BOX, [FIRST, [], SECOND], _page(470), SPACE) == [FIRST, [], SECOND]


# Each kind of mark is placed on that line


NOTES = [(320.0, 300.0), (600.0, 300.0), (320.0, 640.0), (600.0, 640.0)]


def _whose(box: tuple[float, float, float, float]) -> list[list[Staff]]:
    return _own(_page(470), box)


def test_words_dynamics_and_hairpins_go_to_a_note_of_their_own_line():
    word = Line("dolce", 300, 500, 380, 530)
    staves = [*FIRST, *SECOND]
    assert place([word], staves, NOTES, [FIRST, SECOND]) == [(word, 2, True)]
    assert place([word], staves, NOTES, [FIRST, SECOND], _whose) == [(word, 0, False)]
    dynamic = Line("f", 310, 500, 330, 530)
    assert place_dynamics([dynamic], [FIRST, SECOND], NOTES, SPACE)[0][1:] == (2, True)
    assert place_dynamics([dynamic], [FIRST, SECOND], NOTES, SPACE, _whose)[0][1:] == (0, False)
    wedge = Wedge(310, 505, 590, 525, True)
    [placed] = place_wedges([wedge], [FIRST, SECOND], NOTES)
    assert (placed.start, placed.end) == (2, 3)
    [placed] = place_wedges([wedge], [FIRST, SECOND], NOTES, _whose)
    assert (placed.start, placed.end) == (0, 1)


def _score(*measures: list[tuple[float, float]]) -> ElementTree.Element:
    """A score of one part, with where each note of its measures was seen."""
    written = "".join(
        "<measure>"
        + "".join(f"<note><!-- imgpos: {x:.0f}, {y:.0f} --><pitch/></note>" for x, y in notes)
        + "</measure>"
        for notes in measures
    )
    return ElementTree.fromstring(
        f"<score-partwise><part>{written}</part></score-partwise>",
        ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True)),
    )


def test_a_word_after_a_bar_line_is_of_that_bar_though_a_note_before_it_is_nearer():
    score = _score([(300, 140), (480, 140)], [(600, 140), (800, 140)])
    word = Line("dolce", 510, 60, 590, 90)
    found = omr_worker.PageFound(
        lines=[FIRST], space=SPACE, barlines=[[BarLine(498, 100, 502, 340, "|")]]
    )
    omr_worker._write_between(score, ([word], FIRST), found)
    measures = [[each.tag for each in measure] for measure in score.iter("measure")]
    assert measures == [["note", "note"], ["direction", "note", "note"]]


def test_the_marks_of_a_page_are_written_on_the_line_its_own_picture_tells(tmp_path):
    cv2 = pytest.importorskip("cv2")
    picture = tmp_path / "page.png"
    cv2.imwrite(str(picture), numpy.where(_page(470), 0, 255).astype("uint8"))
    score = _score(NOTES)
    found = omr_worker.PageFound(
        lines=[FIRST, SECOND],
        space=SPACE,
        beams=(SPACE, str(picture)),
        between=([Line("dolce", 300, 500, 380, 530)], [*FIRST, *SECOND]),
        dynamics=[Line("f", 310, 500, 330, 530)],
        hairpins=([Wedge(310, 505, 590, 525, True)], [FIRST, SECOND]),
    )
    wanted = {"words", "dynamics", "hairpins"}
    for name, write in omr_worker._changes(found):
        if name in wanted:
            write(score)
    order = " ".join(each.tag for each in score.find("part/measure"))
    assert order == "direction direction direction note direction note note note"


def test_a_words_line_is_told_by_the_paper_about_its_letters_not_about_its_box(tmp_path):
    """The finder of words left most of the paper under it in its box."""
    cv2 = pytest.importorskip("cv2")
    picture = tmp_path / "page.png"
    cv2.imwrite(str(picture), numpy.where(_page(470, 555), 0, 255).astype("uint8"))
    found = omr_worker.PageFound(
        lines=[FIRST, SECOND],
        space=SPACE,
        beams=(SPACE, str(picture)),
        between=([Line("dolce", 300, 492, 380, 548)], [*FIRST, *SECOND]),
    )
    score = _score(NOTES)
    dict(omr_worker._changes(found))["words"](score)
    order = " ".join(each.tag for each in score.find("part/measure"))
    assert order == "direction note note note note"


def test_a_hairpin_that_a_note_touches_is_written_on_that_notes_line(tmp_path):
    cv2 = pytest.importorskip("cv2")
    ink = _page(470)
    ink[525:560, 320:326] = True
    picture = tmp_path / "page.png"
    cv2.imwrite(str(picture), numpy.where(ink, 0, 255).astype("uint8"))
    score = _score(NOTES)
    found = omr_worker.PageFound(
        lines=[FIRST, SECOND],
        space=SPACE,
        beams=(SPACE, str(picture)),
        hairpins=([Wedge(300, 500, 590, 530, True)], [FIRST, SECOND]),
    )
    for name, write in omr_worker._changes(found):
        if name == "hairpins":
            write(score)
    order = " ".join(each.tag for each in score.find("part/measure"))
    assert order == "note note direction note direction note"
