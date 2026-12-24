"""Staccato dots found on a scanned page and written into homr's MusicXML."""

import io
from collections.abc import Sequence
from typing import Any
from xml.etree import ElementTree

import cv2
import numpy
import pytest

from euterpes import omr_worker
from euterpes.omr_staccato import staccato_chords
from euterpes.omr_words import Line, Staff, write_articulation

SPACE = 20.0
"""The distance between two lines of the staff here."""
STAFF = Staff(50, 200, 950, 280)
"""A staff, its lines 20 pixels apart."""
HEAD = (300, 250)
"""Where the note of most pages here is: in the second space."""


def _page(line: int = 0, thick: int = 2) -> Any:
    """A page with the staff's five lines, as dark as asked: 0 is black."""
    page = numpy.full((480, 1000), 255, "uint8")
    for y in range(200, 281, 20):
        page[y - thick // 2 : y - thick // 2 + thick, 50:951] = line
    return page


def _note(page: Any, x: int, y: int, stem: int = 0) -> None:
    """A black head, with a stem that ends ``stem`` pixels over it, or under it if negative."""
    cv2.ellipse(page, (x, y), (13, 9), -20, 0, 360, 0, -1)
    if stem:
        side = x + 11 if stem > 0 else x - 11
        cv2.line(page, (side, y), (side, y - stem), 0, 2)


def _dot(page: Any, x: int, y: int, size: int = 4) -> None:
    cv2.circle(page, (x, y), size, 0, -1)


def _found(page: Any, *chords: list[tuple[int, int]], words: Sequence[Line] = ()) -> list[int]:
    return list(staccato_chords(page, list(chords), [], SPACE, words))


@pytest.mark.parametrize("y", [228, 270, 284, 291], ids=["over", "under", "further", "furthest"])
def test_a_dot_over_or_under_a_head_is_a_staccato(y):
    page = _page()
    _note(page, *HEAD)
    _dot(page, 302, y)
    assert _found(page, [HEAD]) == [0]


def test_a_dot_past_the_end_of_a_stem_is_a_staccato():
    page = _page()
    _note(page, *HEAD, stem=70)
    _dot(page, 306, 165)
    assert _found(page, [HEAD]) == [0]


def test_a_dot_as_far_from_a_head_without_a_stem_is_not_its_own():
    page = _page()
    _note(page, *HEAD)
    _dot(page, 306, 165)
    assert _found(page, [HEAD]) == []


def test_a_dot_over_the_space_after_a_note_is_not_its_own():
    page = _page()
    _note(page, *HEAD)
    _dot(page, 320, 228)
    assert _found(page, [HEAD]) == []


def test_a_dot_beside_a_head_lengthens_it():
    page = _page()
    _note(page, *HEAD)
    _dot(page, 325, 250)
    assert _found(page, [HEAD]) == []


def test_the_dots_of_a_repeat_are_no_staccatos():
    page = _page()
    _note(page, 300, 270)
    _dot(page, 303, 230)
    _dot(page, 303, 250)
    assert _found(page, [(300, 270)]) == []


def test_the_two_ends_of_a_worn_3_are_no_staccatos():
    page = _page()
    _note(page, 300, 310)
    _dot(page, 299, 334)
    _dot(page, 301, 348)
    assert _found(page, [(300, 310)]) == []


def test_a_piece_of_a_digit_that_was_read_is_no_dot():
    page = _page()
    _note(page, 300, 310)
    _dot(page, 298, 336)
    digit = Line("3", 308, 326, 318, 350)
    assert list(staccato_chords(page, [[(300, 310)]], [digit], SPACE)) == []
    below = Line("3", 294, 346, 310, 370)  # one under the dot is a fingering of its own
    assert list(staccato_chords(page, [[(300, 310)]], [below], SPACE)) == [0]


def test_a_dot_right_over_a_fingering_is_a_staccato():
    page = _page()
    _note(page, 300, 310)
    _dot(page, 300, 334)
    cv2.putText(page, "4", (292, 356), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 0, 2)
    assert _found(page, [(300, 310)]) == [0]


def _syllable(page, x):
    """An s and an i whose dot stands where a staccato would."""
    cv2.putText(page, "s", (x - 24, 356), cv2.FONT_HERSHEY_SIMPLEX, 0.6, 0, 2)
    _dot(page, x, 334)
    cv2.rectangle(page, (x - 2, 342), (x + 2, 358), 0, -1)


@pytest.mark.parametrize(
    ("text", "box"),
    [("si", (276, 338, 304, 360)), ("s", (276, 338, 294, 360))],
)
def test_the_dot_of_an_i_of_a_syllable_is_no_staccato(text, box):
    """It is over the box of its word, which may be of the letter before it alone."""
    page = _page()
    _note(page, 300, 310)
    _syllable(page, 300)
    read = [Line(text, *box, 0.99)]
    assert _found(page, [(300, 310)], words=read) == []


@pytest.mark.parametrize(
    "line",
    [
        Line("4", 276, 338, 304, 360, 0.99),  # a digit has no dot
        Line("s", 276, 338, 294, 360, 0.5),  # not sure to be one
        Line("s", 246, 338, 264, 360, 0.99),  # of another word
        Line("s", 336, 338, 354, 360, 0.99),  # of the next one
        Line("s", 276, 368, 294, 390, 0.99),  # of a line under it
    ],
)
def test_a_dot_over_a_stroke_that_is_no_letter_is_a_staccato(line):
    page = _page()
    _note(page, 300, 310)
    _syllable(page, 300)
    assert _found(page, [(300, 310)], words=[line]) == [0]


@pytest.mark.parametrize(
    "piece",
    [(320, 342, 324, 358), (290, 342, 310, 358), (298, 354, 302, 370), (298, 342, 302, 350)],
)
def test_a_dot_with_no_i_under_it_is_a_staccato(piece):
    page = _page()
    _note(page, 300, 310)
    _dot(page, 300, 334)
    cv2.rectangle(page, piece[:2], piece[2:], 0, -1)
    read = [Line("s", 276, 338, 330, 375, 0.99)]
    assert _found(page, [(300, 310)], words=read) == [0]


def test_a_dot_that_lengthens_a_note_is_none_of_the_lower_voice_beside_it():
    """Two voices a step apart: the upper one's dot stands over the lower one's note."""
    page = _page()
    _dot(page, 324, 244)
    assert _found(page, [(300, 250)], [(322, 260)]) == []
    assert _found(page, [(300, 230)], [(322, 260)]) == [1], "too low to be the other's"
    assert _found(page, [(280, 250)], [(322, 260)]) == [1], "too far from it"
    assert _found(page, [(312, 250)], [(322, 260)]) == [1], "and too near"


def test_the_end_of_a_worn_2_is_no_staccato():
    page = _page()
    _note(page, 300, 310)
    _dot(page, 299, 334)
    cv2.line(page, (310, 332), (310, 346), 0, 2)  # its back, and the foot worn off
    assert _found(page, [(300, 310)]) == []


def test_a_piece_of_a_broken_digit_is_no_dot():
    page = _page()
    _note(page, 300, 310)
    _dot(page, 300, 338)
    cv2.rectangle(page, (307, 332), (311, 350), 0, -1)  # the rest of the digit
    assert _found(page, [(300, 310)]) == []


def test_a_dot_at_the_end_of_a_slur_is_a_staccato_still():
    page = _page()
    _note(page, 300, 310)
    _dot(page, 300, 336)
    cv2.line(page, (307, 337), (380, 352), 0, 1)
    assert _found(page, [(300, 310)]) == [0]


def test_a_thick_spot_of_a_staff_line_is_no_dot():
    page = _page()
    _note(page, *HEAD)
    _dot(page, 300, 220)
    assert _found(page, [HEAD]) == []


@pytest.mark.parametrize(("left", "right"), [(9, 9), (4, 40), (40, 4)])
def test_a_spot_of_a_broken_staff_line_is_no_dot(left, right):
    page = _page()
    _note(page, *HEAD)
    page[218:223, 300 - left : 300 + right] = 255
    _dot(page, 300, 220)
    assert _found(page, [HEAD]) == []


def test_a_dot_level_with_the_next_notes_ledger_line_is_a_staccato():
    page = _page()
    _note(page, 300, 310)
    _dot(page, 300, 340)
    page[339:341, 312:350] = 0
    assert _found(page, [(300, 310)]) == [0]


def _coarse(line_grey: int) -> Any:
    """A page whose lines are nearly as thick as a dot, one of them broken over the note."""
    page = _page(line=line_grey, thick=6)
    _note(page, *HEAD)
    page[214:226, 200:400] = 255
    return page


def test_a_bit_of_a_pale_broken_line_is_no_dot():
    page = _coarse(110)
    page[217:223, 297:303] = 110
    assert _found(page, [HEAD]) == []


def test_a_dot_as_small_but_darker_than_the_lines_is_a_staccato():
    page = _coarse(110)
    page[217:223, 297:303] = 0
    assert _found(page, [HEAD]) == [0]


def test_a_bit_of_a_worn_stem_is_no_dot():
    page = _page(line=110, thick=6)
    _note(page, *HEAD, stem=60)
    page[178:182, 305:315] = 255
    page[172:178, 308:314] = 0
    page[166:172, 305:315] = 255
    assert _found(page, [HEAD]) == []


def test_a_dot_belongs_to_the_nearest_chord_and_to_its_outer_note():
    page = _page()
    chord = [(300, 310), (300, 270)]  # as homr writes them, in whichever order
    for place in chord:
        _note(page, *place)
    _note(page, 300, 370)
    _dot(page, 300, 334)  # 1.2 spaces under the chord, 1.8 over the note
    assert _found(page, [(300, 370)], chord) == [1]


def test_a_dot_at_a_head_is_not_that_of_the_stem_ending_by_it():
    page = _page()
    _note(page, 296, 310)
    _note(page, 311, 240, stem=-80)  # down past the other head, to 0.8 spaces over the dot
    _dot(page, 296, 336)
    assert _found(page, [(311, 240)], [(296, 310)]) == [1]


@pytest.mark.parametrize("way", [-1, 1], ids=["over", "under"])
def test_the_dot_of_a_fermata_is_no_staccato(way):
    page = _page()
    note = (300, 240 + way * 60)
    _note(page, *note)
    middle = (300, note[1] + way * 24)
    cv2.ellipse(page, middle, (26, 28), 0, *((180, 360) if way < 0 else (0, 180)), 0, 2)
    _dot(page, middle[0], middle[1] + way * 5)
    assert _found(page, [note]) == []


def _small_dot(page: Any, x: int, y: int) -> None:
    page[y - 2 : y + 3, x - 2 : x + 3] = 0


def test_a_dot_as_small_as_those_of_a_dotted_line_is_a_staccato():
    page = _page()
    _note(page, *HEAD)
    _small_dot(page, 302, 228)
    assert _found(page, [HEAD]) == [0]


@pytest.mark.parametrize("slope", [0, 3], ids=["level", "sloping"])
def test_the_dots_of_an_octave_signs_line_are_no_staccatos(slope):
    page = _page()
    _note(page, *HEAD)
    for number in range(-6, 7):
        _small_dot(page, 302 + 14 * number, 228 + slope * number)
    assert _found(page, [HEAD]) == []


def test_the_last_dot_of_such_a_line_is_none_either():
    page = _page()
    _note(page, *HEAD)
    for number in range(-6, 1):
        _small_dot(page, 302 + 14 * number, 228)
    assert _found(page, [HEAD]) == []


def test_the_dots_of_notes_as_close_as_they_are_printed_are_staccatos():
    page = _page()
    heads = [(300 + 28 * number, 250) for number in range(4)]
    for x, y in heads:
        _note(page, x, y)
        _dot(page, x, 270)
    assert _found(page, *([head] for head in heads)) == [0, 1, 2, 3]


def test_a_dot_at_the_end_of_a_slur_as_short_as_a_fermata_is_a_staccato():
    page = _page()
    for x in (300, 345):
        _note(page, x, 310)
    cv2.ellipse(page, (322, 334), (26, 18), 0, 0, 180, 0, 2)
    _dot(page, 340, 336)
    assert _found(page, [(300, 310)], [(345, 310)]) == [1]


def test_the_dot_of_an_i_is_no_staccato():
    page = _page()
    _note(page, 300, 310)
    _dot(page, 300, 336)
    sung = Line("prian", 270, 328, 340, 356, 0.99)
    assert list(staccato_chords(page, [[(300, 310)]], [], SPACE, [sung])) == []
    for text, score in (
        ("-S", 0.99),
        ("ひo", 0.99),
        ("ofae", 0.4),
    ):  # what stands by a dot, misread
        misread = Line(text, 270, 328, 340, 356, score)
        assert list(staccato_chords(page, [[(300, 310)]], [], SPACE, [misread])) == [0]


def test_a_chord_whose_notes_were_not_seen_gets_no_dot():
    page = _page()
    _note(page, *HEAD)
    _dot(page, 300, 228)
    assert _found(page, [], [HEAD]) == [1]


def test_the_reader_writes_the_dots_homr_missed(tmp_path):
    page = _page()
    for x in (300, 400, 500):
        _note(page, x, 250)
    for x in (300, 500):
        _dot(page, x, 228)
    picture, written = tmp_path / "page.png", tmp_path / "page.musicxml"
    cv2.imwrite(str(picture), page)
    mark = "<notations><articulations><staccato/></articulations></notations>"
    notes = "".join(
        f"<note><!--imgpos: {x}, 250--><pitch><step>A</step><octave>4</octave></pitch>{has}</note>"
        for x, has in ((300, mark), (400, ""), (500, ""))
    )
    written.write_text(
        f"<score-partwise><part id='P1'><measure>{notes}</measure></part></score-partwise>",
        encoding="utf-8",
    )
    found = omr_worker.PageFound(beams=(SPACE, str(picture)), lines=[[STAFF]])
    omr_worker._write_found(found, written, io.StringIO())
    dotted = [len(note.findall(".//staccato")) for note in ElementTree.parse(written).iter("note")]
    assert dotted == [1, 0, 1]


@pytest.mark.parametrize(
    ("printed", "dotted", "slurred", "left"),
    [
        ([], [400], [400], []),  # alone at a slur's end, and not on the page: the slur's end
        (None, [400], [400], []),  # the page could not be looked at: more often than not so
        ([400], [400], [400], [400]),  # printed there
        ([], [400], [], [400]),  # no slur: homr saw a dot
        ([], [400, 500], [400, 500], [400, 500]),  # two together under a slur
    ],
)
def test_a_slur_end_homr_read_as_a_dot_goes(tmp_path, printed, dotted, slurred, left):
    page, places = _page(), (300, 400, 500)
    for x in places:
        _note(page, x, 250)
    for x in printed or []:
        _dot(page, x, 228)
    picture, written = tmp_path / "page.png", tmp_path / "page.musicxml"
    cv2.imwrite(str(picture), page)
    dot, slur = "<articulations><staccato/></articulations>", "<slur type='stop'/>"
    notes = "".join(
        f"<note><!--imgpos: {x}, 250--><pitch><step>A</step><octave>4</octave></pitch>"
        f"<notations>{slur * (x in slurred)}{dot * (x in dotted)}</notations></note>"
        for x in places
    )
    written.write_text(
        f"<score-partwise><part id='P1'><measure>{notes}</measure></part></score-partwise>",
        encoding="utf-8",
    )
    found = omr_worker.PageFound(beams=None if printed is None else (SPACE, str(picture)))
    omr_worker._write_found(found, written, io.StringIO())
    has = [n.find(".//staccato") is not None for n in ElementTree.parse(written).iter("note")]
    assert [x for x, own in zip(places, has, strict=True) if own] == left


CHORD = """<score-partwise><part id="P1"><measure number="1">
  <note><pitch><step>C</step><octave>5</octave></pitch>{first}</note>
  <note><chord/><pitch><step>E</step><octave>5</octave></pitch>{second}</note>
</measure></part></score-partwise>"""


@pytest.mark.parametrize("has", ["staccato", "staccatissimo"])
def test_a_dot_is_written_once_on_its_chord(has):
    mark = f"<notations><articulations><{has}/></articulations></notations>"
    unless = ("staccato", "staccatissimo")
    for first, second, written in (("", "", 1), (mark, "", 0), ("", mark, 0)):
        score = ElementTree.fromstring(CHORD.format(first=first, second=second))
        before = len(score.findall(".//articulations/*"))
        write_articulation("staccato", list(score.iter("note")), score, unless)
        assert len(score.findall(".//articulations/*")) == before + written
