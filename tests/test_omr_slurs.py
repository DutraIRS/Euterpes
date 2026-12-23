"""Slurs followed on a scanned page and written into homr's MusicXML."""

from dataclasses import replace
from typing import Any
from xml.etree import ElementTree

import cv2
import numpy
import pytest

from euterpes import omr_ties, omr_worker
from euterpes.omr_slurs import find_curves
from euterpes.omr_words import Line, Staff

SPACE = 20.0
"""The distance between two lines of a staff here."""
UNDER = 500
"""How far the second line of music is under the first."""
STAVES = [range(top, top + 81, 20) for top in (200, 200 + UNDER)]
"""Where their lines are: the F over the treble clef's staff at the top."""
BOXES = [Staff(50.0, lines[0] - 4.0, 950.0, lines[-1] + 4.0) for lines in STAVES]
"""The boxes homr has them in, a little too tall."""


class Score:
    """A page and what homr read of it: chords of heads at places, in bars and lines of music."""

    def __init__(self) -> None:
        self.page = numpy.full((980, 1000), 255, "uint8")
        for lines in STAVES:
            for y in lines:
                self.page[y - 1 : y + 1, 50:951] = 0
        self.xml = ElementTree.Element("score-partwise")
        self.part = ElementTree.SubElement(self.xml, "part", id="P1")
        self.chords: list[list[ElementTree.Element]] = []
        self.figures: list[Line] = []
        self.bar()

    def bar(self) -> None:
        self.measure = ElementTree.SubElement(self.part, "measure")

    def chord(self, x: int, *heights: int, stem: int = 0, small: bool = False) -> int:
        """Black heads one over the other, on a stem of so many pixels, up if that is negative."""
        for y in heights:
            cv2.ellipse(self.page, (x, y), (13, 9), -20, 0, 360, 0, -1)
        if stem:
            side = x + 12 if stem < 0 else x - 12
            cv2.line(self.page, (side, heights[0]), (side, heights[0] + stem), 0, 2)
        self.chords.append([])
        for y in heights:
            note = ElementTree.SubElement(self.measure, "note")
            if self.chords[-1]:
                ElementTree.SubElement(note, "chord")
            if small:
                ElementTree.SubElement(note, "grace")
            pitch = ElementTree.SubElement(note, "pitch")
            ElementTree.SubElement(pitch, "step").text = "CDEFGAB"[y // 10 % 7]
            ElementTree.SubElement(pitch, "octave").text = str(y // 70)
            ElementTree.SubElement(note, "staff").text = "1"
            note.insert(0, ElementTree.Comment(f"imgpos: {x}.0, {y}.0"))
            self.chords[-1].append(note)
        return len(self.chords) - 1

    def curve(
        self, left: tuple[int, int], right: tuple[int, int], bend: float, thick: int = 4
    ) -> None:
        """A curve from one place to another, its middle bent down, or up if that is negative."""
        along = numpy.linspace(0, 1, 200)
        xs = left[0] + along * (right[0] - left[0])
        ys = left[1] + along * (right[1] - left[1]) + bend * (1 - (2 * along - 1) ** 2)
        points = numpy.stack([xs, ys], 1).round().astype("int32")
        cv2.polylines(self.page, [points], False, 0, thick)

    def mark(self, chord: int, tag: str, kind: str) -> None:
        """What is written at a chord already: a tie's or a slur's beginning or end."""
        note = self.chords[chord][0]
        if tag == "tie":
            ElementTree.SubElement(note, "tie", type=kind)
        else:
            notations = ElementTree.SubElement(note, "notations")
            ElementTree.SubElement(notations, "slur", type=kind, number="1")

    def read(self) -> list[tuple[int, str, int]]:
        """The ends of the slurs then written: at which chord, which end, and its number."""
        page: Any = self.page
        omr_worker._write_slurs(self.xml, page, BOXES, [], self.figures, SPACE)
        return [
            (at, slur.get("type", ""), int(slur.get("number", "0")))
            for at, chord in enumerate(self.chords)
            for note in chord
            for slur in note.findall("notations/slur")
        ]


def _four() -> Score:
    """Four notes over the staff."""
    score = Score()
    for x in (200, 300, 400, 500):
        score.chord(x, 170)
    return score


@pytest.mark.parametrize(("left", "right"), [(0, 3), (0, 1), (1, 3)])
def test_a_slur_goes_from_the_note_under_its_one_end_to_that_under_the_other(left, right):
    score = _four()
    score.curve((200 + 100 * left, 145), (200 + 100 * right, 145), -30)
    assert score.read() == [(left, "start", 1), (right, "stop", 1)]


def test_one_under_the_notes_is_bent_down():
    score = Score()
    for x in (200, 300, 400):
        score.chord(x, 290)
    score.curve((200, 315), (400, 315), 40)
    assert score.read() == [(0, "start", 1), (2, "stop", 1)]


@pytest.mark.parametrize("bend", [-20, -45, -80])
@pytest.mark.parametrize("fall", [0, 25, 60])
def test_the_lines_of_the_staff_do_not_cut_a_slur(bend, fall):
    score = Score()
    score.chord(200, 280)
    score.chord(500, 280 + fall)
    score.curve((200, 255), (500, 255 + fall), bend)
    assert score.read() == [(0, "start", 1), (1, "stop", 1)]


@pytest.mark.parametrize("known", [True, False])
def test_nor_does_the_bracket_of_a_tuplet_that_begins_on_it(known):
    """The slur goes on as the bracket does; it is lost where nobody knows of the bracket."""
    score = Score()
    for x in (200, 700):
        score.chord(x, 170)
    score.curve((200, 145), (700, 145), -18)
    y = round(145 - 18 * (1 - ((255 - 450) / 250) ** 2)) + 4
    for left, right in ((255, 414), (442, 600)):
        cv2.line(score.page, (left, y), (right, y), 0, 3)
    for x in (255, 600):
        cv2.line(score.page, (x, y), (x, y + 14), 0, 3)
    score.figures = [Line("3", 421, y - 10, 435, y + 10)] if known else []
    assert (score.read() == [(0, "start", 1), (1, "stop", 1)]) == known


def test_a_slur_along_a_staff_line_is_not_taken_for_it():
    """For most of its way it is nearer to the line than the line is thick."""
    score = Score()
    score.chord(200, 230)
    score.chord(500, 230)
    score.curve((200, 207), (500, 207), -13)
    assert score.read() == [(0, "start", 1), (1, "stop", 1)]


def test_a_slur_as_wide_as_a_large_page_is_flat():
    """Bent by a staff space over a hundred: a staff line sags that much, but not one so far."""
    page = numpy.full((300, 2100), 255, "uint8")
    points = [(x, round(150 - 25 * (1 - ((x - 1050) / 1000) ** 2))) for x in range(50, 2051)]
    cv2.polylines(page, [numpy.array(points, "int32")], False, 0, 3)
    assert len(find_curves(page, [], SPACE)) == 1


def test_a_bow_between_two_notes_that_touch_is_none():
    """It is narrower than a slur is ever drawn: a comma, or a piece of a sign."""
    score = Score()
    for x in (200, 220):
        score.chord(x, 170)
    points = [(x, round(145 - 5 * (1 - ((x - 210) / 8) ** 2))) for x in range(202, 219)]
    cv2.polylines(score.page, [numpy.array(points, "int32")], False, 0, 3)
    assert score.read() == []


def test_nor_do_stems_and_bar_lines():
    score = _four()
    score.curve((200, 145), (500, 145), -30)
    for x in (270, 350, 430):
        score.page[90:280, x : x + 4] = 0
    assert score.read() == [(0, "start", 1), (3, "stop", 1)]


def test_a_slur_near_a_staff_line_is_not_taken_for_the_line():
    """The box is a little too high, so that the slur is nearer to where it has the line."""
    score = Score()
    score.chord(200, 220)
    score.chord(800, 230)
    score.curve((200, 196), (800, 206), -16)
    boxes = [replace(box, top=box.top - 4, bottom=box.bottom - 4) for box in BOXES]
    curves = find_curves(score.page, boxes, SPACE)
    assert [(round(curve.xs[0], -1), round(curve.xs[-1], -1)) for curve in curves] == [(200, 800)]


def test_a_slur_over_stems_ends_at_their_ends():
    score = Score()
    for x in (200, 240, 280):
        score.chord(x, 270, stem=-70)
    score.curve((212, 190), (292, 190), -25)
    assert score.read() == [(0, "start", 1), (2, "stop", 1)]


def test_of_two_chords_on_the_same_place_a_slur_is_that_on_its_side():
    score = Score()
    for x in (200, 400):
        score.chord(x, 230)
        score.chord(x, 290)
    score.curve((200, 315), (400, 315), 30)
    score.curve((200, 205), (400, 205), -30)
    assert score.read() == [
        (0, "start", 1),
        (1, "start", 2),
        (2, "stop", 1),
        (3, "stop", 2),
    ] or score.read() == [(0, "start", 2), (1, "start", 1), (2, "stop", 2), (3, "stop", 1)]


def test_slurs_open_together_have_numbers_of_their_own():
    score = _four()
    score.curve((200, 140), (500, 140), -60)
    score.curve((300, 145), (400, 145), -20)
    assert score.read() == [
        (0, "start", 1),
        (1, "start", 2),
        (2, "stop", 2),
        (3, "stop", 1),
    ]


def test_one_that_begins_where_another_ends_may_have_its_number():
    score = _four()
    score.curve((200, 145), (298, 145), -20)
    score.curve((304, 145), (500, 145), -30)
    assert score.read() == [
        (0, "start", 1),
        (1, "stop", 1),
        (1, "start", 1),
        (3, "stop", 1),
    ]


def test_what_homr_read_goes():
    score = _four()
    score.mark(1, "slur", "start")
    score.mark(2, "slur", "stop")
    score.curve((200, 145), (500, 145), -30)
    assert score.read() == [(0, "start", 1), (3, "stop", 1)]


def _two_lines(bars: int = 2) -> Score:
    """Two notes to a line of music, in as many bars to a line."""
    score = Score()
    for down in (0, UNDER):
        for x in (200, 700):
            if len(score.chords) and (x == 200 or bars == 2):
                score.bar()
            score.chord(x, 170 + down)
    return score


@pytest.mark.parametrize("bars", [1, 2])
def test_a_slur_over_the_end_of_a_line_is_one(bars):
    score = _two_lines(bars)
    score.curve((700, 145), (950, 135), -20)
    score.curve((80, 135 + UNDER), (200, 145 + UNDER), -20)
    assert score.read() == [(1, "start", 1), (2, "stop", 1)]


def test_a_short_one_begins_at_the_head_on_its_side():
    """The chord has a head on each side of its stem, the farther one over the slur's middle."""
    score = Score()
    score.chord(824, 240, 250)
    head = score.chords[0][1]
    head[0] = ElementTree.Comment("imgpos: 800.0, 250.0")
    score.curve((800, 275), (850, 268), 10)
    assert score.read() == [(0, "start", 9)]


def test_the_slurs_of_two_staves_over_the_end_of_a_line_are_not_mixed_up():
    score = Score()
    for down in (0, UNDER):
        if down:
            score.bar()
        for x in (200, 700):
            for staff, y in enumerate((170, 330), 1):
                chord = score.chord(x, y + down)
                score.chords[chord][0].findall("staff")[0].text = str(staff)
    score.curve((700, 145), (950, 135), -20)
    score.curve((700, 355), (950, 365), 20)
    score.curve((80, 135 + UNDER), (200, 145 + UNDER), -20)
    score.curve((60, 365 + UNDER), (200, 355 + UNDER), 20)
    read = sorted(score.read(), key=lambda end: end[2])
    assert [at for at, _kind, number in read if number == read[0][2]] in ([2, 4], [3, 5])


def test_a_slur_over_the_end_of_a_page_is_open_with_the_same_number_on_both():
    score = _two_lines()
    score.curve((80, 135), (200, 145), -20)
    score.curve((700, 145 + UNDER), (950, 135 + UNDER), -20)
    assert score.read() == [(0, "stop", 9), (3, "start", 9)]


def test_the_curve_of_a_tie_is_no_slur():
    score = Score()
    for x in (200, 400):
        score.chord(x, 290)
    score.mark(0, "tie", "start")
    score.mark(1, "tie", "stop")
    score.curve((215, 305), (385, 305), 25)
    assert score.read() == []


def test_a_slur_over_a_tie_is_one():
    score = Score()
    for x in (200, 400):
        score.chord(x, 170)
    score.mark(0, "tie", "start")
    score.mark(1, "tie", "stop")
    score.curve((215, 155), (385, 155), -15)
    score.curve((200, 125), (400, 125), -30)
    assert score.read() == [(0, "start", 1), (1, "stop", 1)]


def _ties(score: Score) -> list[tuple[int, str]]:
    """The ends of the ties written: at which chord, and which end."""
    return [
        (at, tie.get("type", ""))
        for at, chord in enumerate(score.chords)
        for note in chord
        for tie in note.findall("tie")
    ]


def test_a_curve_between_two_heads_of_one_pitch_is_a_tie():
    score = Score()
    for x in (200, 400):
        score.chord(x, 290)
    score.curve((215, 303), (385, 303), 18)
    assert score.read() == []
    assert _ties(score) == [(0, "start"), (1, "stop")]


def test_in_a_chord_it_ties_the_head_it_is_beside():
    score = Score()
    for x in (200, 400):
        score.chord(x, 230, 290)
    score.curve((215, 303), (385, 303), 18)
    assert score.read() == []
    ends = [
        [tie.get("type") for tie in note.findall("tie")] for chord in score.chords for note in chord
    ]
    assert ends == [[], ["start"], [], ["stop"]]


def test_one_over_the_middles_of_two_heads_of_one_pitch_is_a_slur():
    score = Score()
    for x in (200, 400):
        score.chord(x, 290)
    score.curve((200, 315), (400, 315), 20)
    assert score.read() == [(0, "start", 1), (1, "stop", 1)]
    assert _ties(score) == []


def test_a_slur_over_two_heads_of_one_pitch_is_none_of_their_ties():
    """homr, and a look for a tie alone, have one for the other: the slur is over the middles."""
    score = Score()
    for x in (200, 400):
        score.chord(x, 290)
    omr_ties.tie_together(score.chords[0][0], score.chords[1][0])
    score.curve((200, 311), (400, 311), 20)
    assert score.read() == [(0, "start", 1), (1, "stop", 1)]
    assert _ties(score) == []


def test_be_there_a_note_of_another_voice_between_them():
    score = Score()
    for x, y in ((200, 290), (300, 240), (400, 290)):
        score.chord(x, y)
    omr_ties.tie_together(score.chords[0][0], score.chords[2][0])
    score.curve((200, 311), (400, 311), 20)
    assert score.read() == [(0, "start", 1), (2, "stop", 1)]
    assert _ties(score) == []


def test_a_tie_over_two_heads_stays_one():
    score = Score()
    for x in (200, 400):
        score.chord(x, 290)
    omr_ties.tie_together(score.chords[0][0], score.chords[1][0])
    score.curve((204, 311), (396, 311), 20)
    assert score.read() == []
    assert _ties(score) == [(0, "start"), (1, "stop")]


def test_a_tie_right_over_the_middles_of_two_heads_stays_one():
    """It is too near to them for a slur."""
    score = Score()
    for x in (200, 400):
        score.chord(x, 290)
    omr_ties.tie_together(score.chords[0][0], score.chords[1][0])
    score.curve((200, 305), (400, 305), 20)
    assert score.read() == []
    assert _ties(score) == [(0, "start"), (1, "stop")]


def test_a_slur_over_two_pairs_of_tied_notes_leaves_them_tied():
    score = _four()
    for first, last in ((0, 1), (2, 3)):
        omr_ties.tie_together(score.chords[first][0], score.chords[last][0])
    score.curve((200, 149), (500, 149), -25)
    assert score.read() == [(0, "start", 1), (3, "stop", 1)]
    assert _ties(score) == [(0, "start"), (1, "stop"), (2, "start"), (3, "stop")]


def test_a_slur_from_a_tied_note_to_one_of_another_pitch_leaves_the_tie():
    """The tie goes on in another voice, whose note is not under the slur."""
    score = Score()
    score.chord(200, 290)
    score.chord(400, 280)
    omr_ties.tie_together(score.chords[0][0], None)
    score.curve((200, 311), (400, 301), 20)
    assert score.read() == [(0, "start", 1), (1, "stop", 1)]
    assert _ties(score) == [(0, "start")]


def test_a_curve_beside_heads_of_two_pitches_is_no_tie():
    score = Score()
    score.chord(200, 290)
    score.chord(400, 284)
    score.curve((215, 301), (385, 301), 18)
    assert score.read() == [(0, "start", 1), (1, "stop", 1)]
    assert _ties(score) == []


def test_a_slur_far_over_tied_notes_leaves_them_tied():
    score = Score()
    for x in (200, 400):
        score.chord(x, 290)
    omr_ties.tie_together(score.chords[0][0], score.chords[1][0])
    score.curve((200, 325), (400, 325), 20)
    assert score.read() == [(0, "start", 1), (1, "stop", 1)]
    assert _ties(score) == [(0, "start"), (1, "stop")]


@pytest.mark.parametrize("halves", [(0,), (1,), (0, 1)])
def test_a_tie_over_the_end_of_a_line_joins_its_two_notes(halves):
    """Be it both of its halves that are found or one."""
    score = _two_lines()
    if 0 in halves:
        score.curve((715, 157), (950, 157), -18)
    if 1 in halves:
        score.curve((80, 157 + UNDER), (185, 157 + UNDER), -18)
    for chord, y in ((1, 170), (2, 170)):  # the score helper's pitches go by the height on the page
        pitch = score.chords[chord][0].find("pitch")
        assert pitch is not None
        pitch[0].text, pitch[1].text = "A", str(y // 34)
    assert score.read() == []
    assert _ties(score) == [(1, "start"), (2, "stop")]


def test_a_tie_over_the_end_of_a_line_goes_to_no_later_note_than_the_first():
    """Where the first is read on another line of the staff, the tie has its one end."""
    score = _two_lines()
    for chord in (1, 3):
        pitch = score.chords[chord][0].find("pitch")
        assert pitch is not None
        pitch[0].text, pitch[1].text = "A", "5"
    score.curve((715, 157), (950, 157), -18)
    assert score.read() == []
    assert _ties(score) == [(1, "start")]


def test_a_slur_over_the_end_of_a_line_is_none_of_the_ties_there():
    score = _two_lines()
    first, last = score.chords[1][0], score.chords[2][0]
    for note in (first, last):
        pitch = note.find("pitch")
        assert pitch is not None
        pitch[0].text, pitch[1].text = "A", "5"
    omr_ties.tie_together(first, last)
    score.curve((700, 149), (950, 149), -18)
    score.curve((80, 149 + UNDER), (200, 149 + UNDER), -18)
    assert score.read() == [(1, "start", 1), (2, "stop", 1)]
    assert _ties(score) == []


def test_a_slur_from_the_line_before_to_a_tied_note_goes_past_the_tie():
    score = _two_lines()
    omr_ties.tie_together(score.chords[2][0], score.chords[3][0])
    score.curve((80, 149 + UNDER), (700, 149 + UNDER), -25)
    assert score.read() == [(3, "stop", 9)]
    assert _ties(score) == [(2, "start"), (3, "stop")]


def test_one_over_the_end_of_a_page_is_written_on_both():
    score = _two_lines()
    score.curve((80, 157), (185, 157), -18)
    score.curve((715, 157 + UNDER), (950, 157 + UNDER), -18)
    assert score.read() == []
    assert _ties(score) == [(0, "stop"), (3, "start")]


def test_two_slurs_that_touch_are_two():
    score = _four()
    score.curve((200, 145), (350, 145), -25)
    score.curve((350, 145), (500, 145), -25)
    curves = find_curves(score.page, BOXES, SPACE)
    assert sorted((round(curve.xs[0], -1), round(curve.xs[-1], -1)) for curve in curves) == [
        (200, 350),
        (350, 500),
    ]


def test_what_touches_the_end_of_a_slur_is_no_part_of_it():
    """A figure's tail, that turns off."""
    score = _four()
    score.curve((200, 145), (500, 145), -30)
    cv2.line(score.page, (500, 145), (506, 137), 0, 4)
    assert score.read() == [(0, "start", 1), (3, "stop", 1)]


def test_a_staff_found_for_a_part_of_its_way_does_not_cut_a_slur():
    score = Score()
    score.chord(600, 280)
    score.chord(900, 290)
    score.curve((600, 255), (900, 265), -45)
    curves = find_curves(score.page, [replace(box, right=400.0) for box in BOXES], SPACE)
    assert [(round(curve.xs[0], -1), round(curve.xs[-1], -1)) for curve in curves] == [(600, 900)]


def _beams(page: Any) -> None:
    """Two that go down towards one another, with a staff line between them."""
    cv2.line(page, (200, 210), (330, 222), 0, 10)
    cv2.line(page, (370, 222), (500, 210), 0, 10)


def _hairpin(page: Any) -> None:
    cv2.line(page, (200, 130), (500, 115), 0, 3)
    cv2.line(page, (200, 130), (500, 145), 0, 3)


def _angle(page: Any) -> None:
    """The upper lines of two hairpins, one that opens and one that closes."""
    cv2.line(page, (200, 145), (350, 105), 0, 3)
    cv2.line(page, (350, 105), (500, 145), 0, 3)


def _level(page: Any) -> None:
    """The line of an ending, a little bent by the scanner."""
    points = [(x, round(130 - 4 * (1 - ((x - 350) / 150) ** 2))) for x in range(200, 501)]
    cv2.polylines(page, [numpy.array(points, "int32")], False, 0, 3)


def _arch(page: Any, wide: int, high: int, thick: int) -> None:
    """A bow over the first two notes, evenly between them."""
    points = [
        (250 + x, round(148 - high * (1 - (2 * x / wide) ** 2)))
        for x in range(-wide // 2, wide // 2 + 1)
    ]
    cv2.polylines(page, [numpy.array(points, "int32")], False, 0, thick)


def _dashes(page: Any) -> None:
    """A bow of dashes, as an editor adds one."""
    _arch(page, 96, 16, 3)
    for x in range(214, 300, 24):
        page[100:150, x : x + 8] = 255


def _band(page: Any) -> None:
    """A thick one, like a beam that a bad scan has bent."""
    _arch(page, 100, 18, 9)


def _half_circle(page: Any) -> None:
    _arch(page, 60, 28, 3)


def _dash(page: Any) -> None:
    """A short line a little bent by the scanner."""
    _arch(page, 80, 2, 3)


def _behind_blots(page: Any) -> None:
    """Of what may be a bow only the three ends of it are to be seen."""
    _arch(page, 96, 16, 3)
    for x in (212, 256):
        page[118:160, x : x + 34] = 0


@pytest.mark.parametrize(
    "draw",
    [
        _beams,
        _hairpin,
        _angle,
        _level,
        _dashes,
        _band,
        _half_circle,
        _dash,
        _behind_blots,
    ],
)
def test_what_is_no_slur(draw):
    score = _four()
    draw(score.page)
    assert score.read() == []


@pytest.mark.parametrize("over", [200, 300, 500])
@pytest.mark.parametrize("high", [18, 24])
def test_a_bow_over_one_note_is_none(over, high):
    """A fermata, be the note the first or the last of its line."""
    score = _four()
    points = [
        (x, round(145 - high * (1 - ((x - over) / 24) ** 2))) for x in range(over - 24, over + 25)
    ]
    cv2.polylines(score.page, [numpy.array(points, "int32")], False, 0, 3)
    assert score.read() == []


def test_a_ledger_line_through_heads_is_none():
    score = Score()
    for x in (200, 236):
        score.chord(x, 182)
        score.page[179:182, x - 22 : x + 23] = 0
    assert score.read() == []


def test_an_even_bow_has_no_corner():
    """A round one is no slur, and neither is each half of it."""
    page = numpy.full((300, 400), 255, "uint8")
    _arch(page, 60, 28, 3)
    assert find_curves(page, [], SPACE) == []


def test_what_goes_on_from_the_end_of_a_slur_is_no_part_of_it():
    """A line that begins at a stem, where the slur ends: the way goes on with a bend."""
    score = _four()
    score.curve((200, 145), (400, 145), -30)
    cv2.line(score.page, (404, 145), (470, 125), 0, 3)
    score.page[100:180, 400:404] = 0
    assert score.read() == [(0, "start", 1), (2, "stop", 1)]


def test_a_flat_bow_over_one_note_is_none():
    """Both of its ends are at the one chord."""
    score = _four()
    points = [(x, round(145 - 7 * (1 - ((x - 300) / 18) ** 2))) for x in range(282, 319)]
    cv2.polylines(score.page, [numpy.array(points, "int32")], False, 0, 3)
    assert score.read() == []


@pytest.mark.parametrize(("left", "right"), [(200, 350), (350, 500)])
def test_one_with_an_end_between_two_notes_is_none(left, right):
    score = _four()
    score.curve((left, 145), (right, 145), -25)
    assert score.read() == []


def test_a_slur_bends_away_from_its_notes():
    """One bent up under two notes is of others, that are lower and were passed over."""
    score = Score()
    for x in (200, 400):
        score.chord(x, 230)
    score.curve((200, 320), (400, 320), -25)
    assert score.read() == []


def test_a_curve_far_from_any_note_is_none():
    score = Score()
    score.chord(200, 280)
    score.chord(500, 280)
    score.curve((200, 105), (500, 105), -30)
    assert score.read() == []


def test_a_curve_between_words_is_none():
    score = _four()
    score.curve((205, 145), (495, 145), -30)
    page: Any = score.page
    words = [Line("cantabile", 190, 90, 510, 160)]
    omr_worker._write_slurs(score.xml, page, BOXES, words, [], SPACE)
    assert score.xml.find(".//slur") is None
