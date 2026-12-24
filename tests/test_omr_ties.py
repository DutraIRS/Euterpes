"""Ties found on a scanned page and written into homr's MusicXML."""

from typing import Any
from xml.etree import ElementTree

import cv2
import numpy
import pytest

from euterpes import omr_ties, omr_worker
from euterpes.omr_ties import pairs_among, tie_together, tied, write_ties
from euterpes.omr_words import notations_of

SPACE = 20.0
"""The distance between two lines of the staff here."""
LINES = range(200, 281, 20)
"""Where the lines are: the E of the treble clef at 280, the F over it at 200."""
TRACED = [[(50.0, float(y)), (950.0, float(y))] for y in LINES]
"""The same lines as homr traces them."""
STEPS = "CDEFGAB"
BACK = "<backup><duration>1</duration></backup>"


def _page() -> Any:
    page = numpy.full((480, 1000), 255, "uint8")
    for y in LINES:
        page[y - 1 : y + 1, 50:951] = 0
    return page


def _height(pitch: str) -> int:
    """How high a pitch as ``E4`` is on the page."""
    return 280 - 10 * (STEPS.index(pitch[0]) - 2 + 7 * (int(pitch[-1]) - 4))


def _curve(page: Any, x0: float, x1: float, y: float, bend: float, full: float = 2) -> None:
    """A curve from one place to another as high, bent down, or up if ``bend`` is negative."""
    xs = numpy.linspace(x0, x1, 80)
    ys = y + bend * (1 - abs(2 * (xs - x0) / (x1 - x0) - 1) ** full)
    points = numpy.stack([xs, ys], 1).round().astype("int32")
    cv2.polylines(page, [points], False, 0, 3)


def _head(page: Any, x: int, y: int) -> None:
    cv2.ellipse(page, (x, y), (13, 9), -20, 0, 360, 0, -1)
    for line in (*range(180, y - 1, -20), *range(300, y + 1, 20)):
        page[line - 1 : line + 2, x - 20 : x + 21] = 0


class Score:
    """A page and what homr read of it: chords of pitches at places along the line."""

    def __init__(
        self,
        *chords: tuple[int, str],
        bars: tuple[int, ...] = (),
        voices: str = "",
        fifths: int = 0,
        traced: list[list[tuple[float, float]]] = TRACED,
    ):
        self.page = _page()
        self.traced = traced
        self.xml = ElementTree.Element("score-partwise")
        self.part = ElementTree.SubElement(self.xml, "part", id="P1")
        self.places: list[tuple[ElementTree.Element, tuple[float, float]]] = []
        self.chords: list[dict[str, ElementTree.Element]] = []
        measure = ElementTree.SubElement(self.part, "measure", number="1")
        attributes = ElementTree.SubElement(measure, "attributes")
        ElementTree.SubElement(ElementTree.SubElement(attributes, "key"), "fifths").text = str(
            fifths
        )
        for number, (x, pitches) in enumerate(chords):
            if number in bars:
                measure = ElementTree.SubElement(self.part, "measure", number="2")
            self.chords.append({})
            for pitch in pitches.split():
                note = self._note(measure, x, pitch)
                if voices:
                    ElementTree.SubElement(note, "voice").text = voices[number]

    def _note(self, measure: ElementTree.Element, x: int, name: str) -> ElementTree.Element:
        note = ElementTree.SubElement(measure, "note")
        if self.chords[-1]:
            ElementTree.SubElement(note, "chord")
        pitch = ElementTree.SubElement(note, "pitch")
        ElementTree.SubElement(pitch, "step").text = name[0]
        if len(name) > 2:
            ElementTree.SubElement(pitch, "alter").text = {"#": "1", "b": "-1", "n": "0"}[name[1]]
        ElementTree.SubElement(pitch, "octave").text = name[-1]
        ElementTree.SubElement(note, "duration").text = "1"
        self.chords[-1][name] = note
        _head(self.page, x, _height(name))
        self.places.append((note, (float(x), float(_height(name)))))
        return note

    def slur(self, chord: int, kind: str) -> None:
        """homr read a slur's beginning or end at a chord: at its first note."""
        note = next(iter(self.chords[chord].values()))
        notations = note.find("notations")
        if notations is None:
            notations = ElementTree.SubElement(note, "notations")
        ElementTree.SubElement(notations, "slur", type=kind, number="1")

    def dot(self, chord: int) -> None:
        note = next(iter(self.chords[chord].values()))
        notations = ElementTree.SubElement(note, "notations")
        ElementTree.SubElement(ElementTree.SubElement(notations, "articulations"), "staccato")

    def tie(self, chord: int, kind: str) -> None:
        note = next(iter(self.chords[chord].values()))
        ElementTree.SubElement(note, "tie", type=kind)
        ElementTree.SubElement(notations_of(note), "tied", type=kind)

    def read(self) -> list[str]:
        """The ties after the page is looked at: the pitch each begins at."""
        pairs = pairs_among(self.places, self.xml, SPACE)
        write_ties(
            self.xml, pairs, tied(self.page, [pair for *_, pair in pairs], self.traced, SPACE)
        )
        begun = [
            name
            for chord in self.chords
            for name, note in chord.items()
            if note.find("tie[@type='start']") is not None
        ]
        ends = self.xml.findall(".//tie[@type='stop']")
        assert len(begun) == len(ends) == len(self.xml.findall(".//tied[@type='start']"))
        return begun

    def slurs(self) -> list[tuple[int, str]]:
        return [
            (number, slur.get("type", ""))
            for number, chord in enumerate(self.chords)
            for note in chord.values()
            for slur in note.findall("notations/slur")
        ]


def test_a_flat_arch_between_two_notes_of_a_pitch_is_a_tie():
    score = Score((300, "A4"), (400, "A4"))
    _curve(score.page, 318, 382, 265, 9)
    assert score.read() == ["A4"]


def test_without_a_curve_there_is_no_tie():
    assert Score((300, "A4"), (400, "A4")).read() == []


def test_two_pitches_are_not_tied():
    score = Score((300, "A4"), (400, "B4"))
    _curve(score.page, 318, 382, 265, 9)
    assert score.read() == []


def test_a_slur_that_goes_on_over_more_notes_is_no_tie():
    score = Score((300, "A4"), (400, "A4"), (500, "B4"))
    _curve(score.page, 305, 495, 270, 24)
    assert score.read() == []


def test_a_line_of_a_hairpin_under_two_notes_is_no_tie():
    score = Score((300, "E4"), (400, "E4"))
    for foot in (300, 330):  # it opens from one point at the left
        cv2.line(score.page, (150, 300), (600, foot), 0, 3)
    assert score.read() == []


def test_the_middle_of_a_long_slur_under_two_notes_is_no_tie():
    score = Score((200, "E4"), (300, "E4"), (400, "E4"), (500, "E4"))
    _curve(score.page, 200, 500, 292, 16, full=4)
    assert score.read() == []


@pytest.mark.parametrize("y", [287, 262], ids=["under the staff", "across it"])
def test_a_long_tie_is_level_but_for_its_ends_and_yet_no_staff_line(y):
    score = Score((300, "F4" if y > 280 else "A4"), (560, "F4" if y > 280 else "A4"))
    _curve(score.page, 318, 542, y, 9, full=6)
    assert len(score.read()) == 1


def test_a_tie_from_one_end_of_a_long_bar_to_the_other_is_found():
    score = Score((100, "B4"), (700, "B4"))
    _curve(score.page, 116, 684, _height("B4") - 14, -14, full=4)
    assert score.read() == ["B4"]


def test_all_the_notes_of_a_chord_are_tied():
    score = Score((300, "F4 A4 C5"), (400, "F4 A4 C5"))
    _curve(score.page, 318, 382, _height("C5") - 13, -9)
    _curve(score.page, 318, 382, _height("A4") + 4, 7)
    _curve(score.page, 318, 382, _height("F4") + 13, 9)
    assert score.read() == ["F4", "A4", "C5"]


def test_a_curve_inside_a_chord_is_of_the_nearest_note():
    score = Score((300, "G4 B4"), (400, "G4 B4"))
    _curve(score.page, 318, 382, _height("B4") + 4, 7)
    assert score.read() == ["B4"]


def test_a_curve_level_with_the_next_note_of_a_chord_is_of_that():
    score = Score((300, "D4 G4"), (400, "D4 G4"))
    _curve(score.page, 318, 382, _height("D4") + 1, 13)
    assert score.read() == ["D4"]


def test_a_curve_nearer_to_the_next_note_of_a_chord_is_left_to_its_own():
    """Both notes have theirs over them: the upper could have either, the lower but one."""
    score = Score((300, "B4 D5"), (420, "B4 D5"))
    for pitch in ("B4", "D5"):
        _curve(score.page, 334, 403, _height(pitch) - 16, -9)
    assert score.read() == ["B4", "D5"]


def test_a_staff_line_runs_straight_on_where_homr_took_a_curve_beside_it_for_it():
    """The curve would be rubbed out with it, and the line be left."""
    page = _page()
    for x in range(318, 383):
        page[245 + (x - 350) ** 2 // 200 :, x][:3] = 0  # as thin as the line, all but touching it
    traced = [(50.0, 240.0), (306.0, 240.0), (322.0, 246.0)]
    traced += [(378.0, 246.0), (394.0, 240.0), (950.0, 240.0)]
    lines = omr_ties._staff_lines(255 - page, [traced], SPACE)
    assert lines[239:241, 60:940].all()
    assert not lines[243:, :].any()


def test_what_is_left_of_a_curve_is_no_tie_of_the_next_note():
    score = Score((300, "G4 B4"), (400, "G4 B4"))
    _curve(score.page, 318, 382, _height("B4") - 13, -9)
    assert score.read() == ["B4"]


def test_the_edges_of_a_chords_heads_are_no_curve():
    score = Score((300, "C4 E4 G4"), (350, "C4 E4 G4"))
    _curve(score.page, 304, 346, _height("E4") + 5, 5)
    assert score.read() == ["E4"]


def test_ledger_lines_that_nearly_meet_are_no_tie():
    score = Score((300, "C4"), (346, "C4"), (392, "C4"))
    assert score.read() == []


def test_long_ledger_lines_that_nearly_meet_are_no_tie():
    score = Score((300, "C4"), (350, "C4"))
    for x in (300, 350):
        score.page[299:302, x - 24 : x + 25] = 0
    assert score.read() == []


@pytest.mark.parametrize("thick", [3, 5])
def test_the_ledger_line_of_two_heads_a_step_apart_is_no_tie(thick):
    """It goes on before the first of them, over the middle of the way from the note before."""
    score = Score((300, "C4"), (376, "B3 C4"))
    score.page[300 - thick // 2 : 301 + thick // 2, 328:400] = 0
    assert score.read() == []


def test_a_level_line_with_bits_of_stems_at_its_ends_is_no_tie():
    """Only its ends are bent, where a tie is bent all along."""
    score = Score((300, "E4"), (346, "E4"))
    _curve(score.page, 306, 340, _height("E4") + 12, 5, 30)
    assert score.read() == []


def test_a_tie_that_is_level_in_its_middle_is_one():
    """A small one in a coarse scan goes down by a dot or two at either end."""
    score = Score((300, "E4"), (346, "E4"))
    for x0, x1, y in ((306, 310, 0), (310, 314, 1), (314, 332, 2), (332, 336, 1), (336, 341, 0)):
        score.page[_height("E4") + 12 + y : _height("E4") + 15 + y, x0:x1] = 0
    assert score.read() == ["E4"]


def test_a_tie_by_a_ledger_line_is_found_past_it():
    """The line has more of the arch it is taken for than the curve has of its own."""
    score = Score((300, "A3"), (346, "A3"))
    score.page[319:322, 300:346] = 0
    _curve(score.page, 304, 342, _height("A3") + 12, 8)
    assert score.read() == ["A3"]


@pytest.mark.parametrize(("note", "off", "bend"), [("A4", -8, -4), ("B4", 14, 6)])
def test_a_tie_that_lies_on_a_staff_line_for_most_of_its_way_is_found(note, off, bend):
    score = Score((300, note), (360, note))
    _curve(score.page, 306, 354, _height(note) + off, bend)
    assert score.read() == [note]


def test_a_staff_line_homr_did_not_trace_is_no_tie():
    score = Score((300, "D4"), (380, "D4"), traced=TRACED[:4])
    assert score.read() == []


@pytest.mark.parametrize("step", [1, 3])
def test_a_staff_line_that_a_scan_has_in_steps_is_no_tie(step):
    score = Score((300, "A4"), (346, "A4"))
    score.page[238:266, 50:951] = 255  # the line under the two heads, printed again
    for x in range(50, 951, 23):
        up = step * (x // 23 % 2)
        score.page[259 - up : 262 - up, x : x + 23] = 0
    for x in (300, 346):
        _head(score.page, x, _height("A4"))
    assert score.read() == []


@pytest.mark.parametrize("off", [-5, 0, 5])
def test_a_staff_line_thicker_in_places_and_traced_beside_it_is_no_tie(off):
    traced = [[(x, y + off) for x, y in line] for line in TRACED]
    score = Score((300, "A4"), (346, "A4"), traced=traced)
    for x in range(72, 951, 60):
        for y in LINES:
            score.page[y - 1 : y + 5, x : x + 24] = 0  # as a small picture made larger has them
    assert score.read() == []


def test_a_slanted_staff_line_is_no_tie_and_a_curve_along_it_is_one():
    lines = [[(50.0, y - 10.0), (950.0, y + 10.0)] for y in LINES]
    notes = [(300, "A4"), (346, "A4"), (500, "A4"), (600, "A4")]
    score = Score(*notes, traced=lines)
    score.page[:] = 255
    for (x0, y0), (x1, y1) in lines:
        cv2.line(score.page, (int(x0), int(y0)), (int(x1), int(y1)), 0, 3)
    for at, (x, name) in enumerate(notes):
        y = _height(name) + (x - 500) / 45
        cv2.ellipse(score.page, (x, round(y)), (13, 9), -20, 0, 360, 0, -1)
        score.places[at] = score.places[at][0], (float(x), y)
    _curve(score.page, 518, 582, _height("A4") + 13, 9)
    assert len(score.read()) == 1


def test_a_small_curve_by_one_of_two_notes_is_no_tie():
    score = Score((300, "A4"), (360, "A4"))
    _curve(score.page, 302, 324, 230, -7)
    assert score.read() == []


def test_dashes_over_two_notes_are_no_tie():
    score = Score((300, "E5"), (346, "E5"))
    for x in (300, 346):
        score.page[190:194, x - 8 : x + 20] = 0
    assert score.read() == []


def _scrap(page: Any, x: int, y: int, wide: int, bend: float, thick: int = 3) -> None:
    """A small curve with its ends at a height, bent down, or up if ``bend`` is negative."""
    xs = numpy.arange(x, x + wide + 1)
    ys = y + bend * (1 - (2 * (xs - x) / wide - 1) ** 2)
    cv2.polylines(page, [numpy.stack([xs, ys], 1).round().astype("int32")], False, 0, thick)


@pytest.mark.parametrize("wide", [8, 14, 20])
def test_a_tie_hardly_wider_than_a_dot_joins_two_notes_that_all_but_touch(wide):
    score = Score((300, "D4"), (344, "D4"))
    _scrap(score.page, 322 - wide // 2, 299, wide, 4)
    assert score.read() == ["D4"]


@pytest.mark.parametrize("pushed", [-12, 12])
def test_a_stem_or_a_flag_may_push_a_small_tie_aside(pushed):
    score = Score((300, "D4"), (348, "D4"))
    _scrap(score.page, 317 + pushed, 306, 14, 4)
    assert score.read() == ["D4"]


def test_each_note_of_two_close_chords_has_its_small_tie():
    score = Score((300, "D4 G5"), (346, "D4 G5"))
    _scrap(score.page, 315, _height("D4") + 11, 16, 5)
    _scrap(score.page, 318, _height("G5") - 9, 10, -4)
    assert score.read() == ["D4", "G5"]


def test_one_small_tie_under_two_notes_of_a_chord_is_of_one_of_them(monkeypatch):
    score = Score((300, "D4 E4"), (346, "D4 E4"))
    _scrap(score.page, 315, 303, 16, 5)
    looks, offered = [], omr_ties._of

    def few(*pair: Any) -> Any:  # the note it is not of would be offered it again for ever
        looks.append(pair)
        assert len(looks) < 10
        return offered(*pair)

    monkeypatch.setattr(omr_ties, "_of", few)
    assert score.read() == ["D4"]


def test_small_ink_that_is_no_curve_between_two_close_notes_is_no_tie():
    def dot(page: Any) -> None:
        cv2.circle(page, (322, 301), 4, 0, -1)

    def dash(page: Any) -> None:
        page[300:303, 317:328] = 0

    def stroke(page: Any) -> None:  # one end of it is higher than its middle, the other lower
        cv2.line(page, (317, 300), (327, 306), 0, 3)

    def bar(page: Any) -> None:  # hardly bent
        _scrap(page, 317, 306, 10, 1)

    def crescent(page: Any) -> None:  # as thick as a head
        cv2.ellipse(page, (322, 306), (12, 12), 0, 0, 180, 0, -1)

    for scrap in (dot, dash, stroke, bar, crescent):
        score = Score((300, "D4"), (344, "D4"))
        scrap(score.page)
        assert score.read() == [], scrap.__name__


@pytest.mark.parametrize(
    ("x", "y", "bend"),
    [(284, 306, 4), (350, 306, 4), (317, 322, 4), (317, 306, -4)],
    ids=["left of midway", "right of it", "far under them", "bent towards them"],
)
def test_a_small_curve_that_is_not_beside_two_notes_is_not_their_tie(x, y, bend):
    score = Score((300, "D4"), (344, "D4"))
    _scrap(score.page, x, y, 10, bend)
    assert score.read() == []


def test_a_small_curve_cut_off_by_a_staff_line_is_a_piece_of_something_else():
    score = Score((300, "E4"), (344, "E4"))
    _scrap(score.page, 317, 282, 10, 6)
    assert score.read() == []


def test_a_slur_deep_under_two_close_notes_and_past_them_is_not_their_tie():
    score = Score((300, "D4"), (364, "D4"))
    _scrap(score.page, 292, 314, 80, 21)
    assert score.read() == []


@pytest.mark.parametrize(
    ("chord", "y", "bend", "nearest"), [("E4 D4", 302, 5, "D4"), ("D4 E4", 268, -5, "E4")]
)
def test_a_small_tie_is_of_the_note_of_a_chord_it_is_nearest(chord, y, bend, nearest):
    score = Score((300, chord), (346, chord))
    _scrap(score.page, 318, y, 9, bend)
    assert score.read() == [nearest]


def test_two_notes_of_a_pitch_printed_at_two_heights_are_not_tied():
    score = Score((300, "A4"), (400, "A4"))  # under an octave sign, or in another clef
    _curve(score.page, 318, 382, 265, 9)
    note, (x, _y) = score.places[1]
    score.places[1] = note, (x, 240.0)
    assert score.read() == []


@pytest.mark.parametrize(("dotted", "ties"), [((0, 1), []), ((1,), ["A4"])])
def test_two_notes_that_each_have_a_dot_are_struck_not_tied(dotted, ties):
    score = Score((300, "A4"), (400, "A4"))
    _curve(score.page, 318, 382, 265, 9)
    for chord in dotted:
        score.dot(chord)
    assert score.read() == ties


def test_what_homr_has_for_a_tie_to_a_dotted_note_is_a_slur():
    score = Score((300, "A4"), (400, "A4"))
    score.dot(0)
    score.dot(1)
    score.tie(0, "start")
    score.tie(1, "stop")
    assert score.read() == []
    assert score.slurs() == [(0, "start"), (1, "stop")]


@pytest.mark.parametrize(
    ("chords", "bars", "voices", "found"),
    [
        (((300, "A4"), (400, "A4")), (1,), "12", ["A4"]),
        (((300, "A4"), (400, "A4")), (), "12", ["A4"]),
        (((300, "A4"), (340, "C5"), (400, "A4")), (2,), "112", []),  # A4 ended before
    ],
)
def test_a_tie_joins_two_voices_where_the_one_begins_as_the_other_ends(chords, bars, voices, found):
    """What voice a note is in is read a bar at a time."""
    score = Score(*chords, bars=bars, voices=voices)
    _curve(score.page, 318, 382, 265, 9)
    assert score.read() == found


def test_nor_are_two_dotted_notes_of_two_voices_tied():
    score = Score((300, "A4"), (400, "A4"), bars=(1,), voices="12")
    score.dot(0)
    score.dot(1)
    _curve(score.page, 318, 382, 265, 9)
    assert score.read() == []


def test_a_note_tied_in_its_own_voice_is_tied_to_none_of_another():
    score = Score((300, "A4"), (400, "A4"), (402, "A4"), bars=(1,), voices="112")
    score.xml.findall(".//measure")[1].insert(1, ElementTree.fromstring(BACK))
    _curve(score.page, 318, 382, 265, 9)
    _curve(score.page, 318, 382, 239, -9)
    assert score.read() == ["A4"]


def test_a_tie_over_a_bar_line_keeps_the_sharp_that_is_not_printed_again():
    score = Score((300, "F#4"), (400, "F4"), bars=(1,))
    _curve(score.page, 318, 382, 285, 9)
    assert score.read() == ["F#4"]
    pitch = score.chords[1]["F4"].find("pitch")
    assert pitch is not None
    assert [part.text for part in pitch] == ["F", "1", "4"]


@pytest.mark.parametrize(
    ("second", "bars"), [("Fn4", (1,)), ("F4", ()), ("F#4", (1,))], ids=["natural", "bar", "sharp"]
)
def test_a_note_with_a_sign_of_its_own_is_another(second, bars):
    score = Score((300, "F4" if second == "F#4" else "F#4"), (400, second), bars=bars)
    _curve(score.page, 318, 382, 285, 9)
    assert score.read() == []


def test_a_flat_of_the_key_after_a_natural_held_over_the_bar_line_is_the_natural():
    score = Score((300, "Bn4"), (400, "Bb4"), bars=(1,), fifths=-1)
    _curve(score.page, 318, 382, 246, 9)
    assert score.read() == ["Bn4"]
    assert score.chords[1]["Bb4"].findtext("pitch/alter") == "0"


def test_the_slur_homr_read_for_a_tie_is_taken_out():
    score = Score((300, "F4 A4"), (400, "F4 A4"))
    _curve(score.page, 318, 382, _height("F4") + 13, 9)
    score.slur(0, "start")
    score.slur(1, "stop")
    assert score.read() == ["F4"]
    assert score.slurs() == []


@pytest.mark.parametrize(
    ("read", "left"),
    [
        ([(0, "start"), (2, "stop"), (3, "stop")], [(0, "start"), (3, "stop")]),
        ([(1, "start"), (2, "stop"), (3, "stop")], [(1, "start"), (3, "stop")]),
        ([(0, "start"), (1, "start"), (2, "stop")], [(0, "start"), (2, "stop")]),
        ([(0, "start"), (2, "stop")], [(0, "start"), (2, "stop")]),
        ([(1, "start"), (3, "stop")], [(1, "start"), (3, "stop")]),
        ([(2, "stop")], []),
        ([(0, "start"), (1, "stop"), (1, "start")], [(0, "start"), (1, "stop")]),
        ([(1, "start"), (2, "stop"), (2, "start"), (3, "stop")], [(2, "start"), (3, "stop")]),
        ([(0, "start"), (1, "stop"), (1, "start"), (2, "stop")], [(0, "start"), (1, "stop")]),
        ([(0, "start"), (1, "stop"), (1, "start"), (3, "stop")],) * 2,
    ],
)
def test_the_slurs_over_more_notes_are_left(read, left):
    score = Score((200, "G4"), (300, "A4"), (400, "A4"), (500, "B4"))
    _curve(score.page, 318, 382, 265, 9)
    for chord, kind in read:
        score.slur(chord, kind)
    assert score.read() == ["A4"]
    assert score.slurs() == left


def test_the_slur_of_small_notes_is_not_one_over_the_tie():
    score = Score((200, "G4"), (300, "A4"), (400, "A4"), (460, "G4"), (500, "B4"))
    for small in (0, 3):
        next(iter(score.chords[small].values())).insert(0, ElementTree.Element("grace"))
    _curve(score.page, 318, 382, 265, 9)
    for chord, kind in ((0, "start"), (1, "stop"), (1, "start"), (3, "start"), (4, "stop")):
        score.slur(chord, kind)
    assert score.read() == ["A4"]
    assert score.slurs() == [(0, "start"), (1, "stop"), (3, "start"), (4, "stop")]


def test_a_tie_reaches_over_small_notes():
    score = Score((300, "A4"), (360, "G4"), (420, "A4"))
    next(iter(score.chords[1].values())).insert(0, ElementTree.Element("grace"))
    _curve(score.page, 318, 402, 240, -14)
    assert score.read() == ["A4"]


def test_the_one_curve_of_two_chords_that_share_a_note_is_their_slur():
    score = Score((300, "D5 A4"), (400, "C5 A4"))
    _curve(score.page, 318, 382, 265, 9)
    score.slur(0, "start")
    score.slur(1, "stop")
    assert score.read() == []
    assert score.slurs() == [(0, "start"), (1, "stop")]


def test_with_a_curve_on_the_other_side_there_is_a_slur_and_a_tie():
    score = Score((300, "D5 A4"), (400, "C5 A4"))
    _curve(score.page, 318, 382, 265, 9)
    _curve(score.page, 300, 410, 185, -14)
    score.slur(0, "start")
    score.slur(1, "stop")
    assert score.read() == ["A4"]
    assert score.slurs() == [(0, "start"), (1, "stop")]


def test_the_ties_are_looked_for_after_the_dots():
    found = omr_worker.PageFound(page=1)
    found.beams = (SPACE, "page.png")
    changes = [name for name, _change in omr_worker._picture_changes(found)]
    assert changes.index("ties") > changes.index("staccato")


DOWN = 480
"""How far under the first line of music the second is."""


def _two_lines(first: list[tuple[int, str]], second: list[tuple[int, str]]) -> Score:
    """Two lines of music, one voice from the first into the second."""
    score, lower = Score(*first), Score(*second)
    score.page = numpy.vstack([score.page, lower.page])
    score.traced = [*TRACED, *([(x, y + DOWN) for x, y in line] for line in TRACED)]
    score.part.extend(lower.part.findall("measure"))
    score.places += [(note, (x, y + DOWN)) for note, (x, y) in lower.places]
    score.chords += lower.chords
    return score


def test_a_tie_over_the_end_of_a_line_is_printed_in_two_pieces():
    score = _two_lines([(500, "A4"), (860, "B4")], [(200, "B4"), (400, "A4")])
    _curve(score.page, 872, 940, _height("B4") + 12, 8)
    _curve(score.page, 150, 192, _height("B4") + 12 + DOWN, 8)
    assert score.read() == ["B4"]


def test_a_note_held_in_a_chord_over_the_end_of_a_line_is_the_one_with_the_pieces():
    score = _two_lines([(860, "A3 E4")], [(200, "A3 E4")])
    _curve(score.page, 872, 940, _height("A3") + 12, 8)
    _curve(score.page, 140, 192, _height("A3") + 12 + DOWN, 8)
    assert score.read() == ["A3"]


@pytest.mark.parametrize("piece", ["first", "second", "none"])
def test_one_piece_alone_is_no_tie(piece):
    """A slur from the last note of a line goes over more than the first of the next."""
    score = _two_lines([(860, "B4")], [(200, "B4"), (300, "A4")])
    if piece == "first":
        _curve(score.page, 872, 940, _height("B4") + 12, 8)
        _curve(score.page, 150, 300, _height("B4") + 16 + DOWN, 12)
    if piece == "second":
        _curve(score.page, 150, 192, _height("B4") + 12 + DOWN, 8)
    assert score.read() == []


def test_a_note_as_far_from_every_staff_line_traced_as_another_staff_has_no_end_of_line():
    score = _two_lines([(860, "B4")], [(200, "B4")])
    _curve(score.page, 872, 940, _height("B4") + 12, 8)
    _curve(score.page, 150, 192, _height("B4") + 12 + DOWN, 8)
    score.traced = score.traced[5:]
    assert score.read() == []


def test_two_notes_tied_together_have_one_sharp():
    """The second is written without it: the tie carries the first's."""
    first, second = (
        ElementTree.fromstring(
            f"<note><pitch><step>F</step>{alter}<octave>4</octave></pitch><duration>1</duration></note>"
        )
        for alter in ("<alter>1</alter>", "")
    )
    tie_together(first, second)
    assert [second.findtext("pitch/alter"), second.find("tie").get("type")] == ["1", "stop"]


@pytest.mark.parametrize(("away", "bend", "side"), [(12, 9, "below"), (-12, -9, "above")])
@pytest.mark.parametrize("known", [False, True])
def test_a_tie_is_told_the_side_it_is_bent_to(away, bend, side, known):
    """Also one that homr has already."""
    score = Score((300, "A4"), (400, "A4"))
    if known:
        score.tie(0, "start")
        score.tie(1, "stop")
    _curve(score.page, 318, 382, _height("A4") + away, bend)
    assert score.read() == ["A4"]
    begun, ended = score.xml.iter("tied")
    assert (begun.get("placement"), ended.get("placement")) == (side, None)
