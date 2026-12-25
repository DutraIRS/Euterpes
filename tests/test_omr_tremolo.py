"""Slashed stems: told from accidentals and beams, written into the recogniser's score."""

import xml.etree.ElementTree as ElementTree

import pytest

from euterpes.omr_tremolo import (
    Slashed,
    Trembled,
    beamed_halves,
    find_slashed,
    half_as_long,
    without_half_tremolos,
    without_slashes_as_beams,
    write_trembled,
    write_tremolos,
)

SPACE = 20


def _slash(cv2, page, x: int, y: int) -> None:
    cv2.line(page, (x - 13, y + 4), (x + 13, y - 4), 0, 10)


def test_a_slash_through_a_stem_is_told_from_an_accidental() -> None:
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 500), 255, numpy.uint8)
    for x in (80, 250, 262, 400):  # a slashed stem, the two uprights of a sharp, a bare stem
        page[60:140, x : x + 3] = 0
    for x in (81, 251):
        _slash(cv2, page, x, 90)
    (found,) = find_slashed(page, SPACE)
    assert (round(found.x), found.strokes) == (82, 1)


def test_a_coarse_scans_thick_and_crooked_staff_line_is_no_slash() -> None:
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 500), 255, numpy.uint8)
    page[60:140, 80:83] = 0
    page[91:97, 68:80] = 0  # a line of 6 rows, 0.3 of a space, stepping up past the stem
    page[88:94, 83:95] = 0
    assert find_slashed(page, SPACE) == []


def test_strokes_that_go_on_into_something_thick_are_no_slash() -> None:
    """A double beam merged into one block beside the stem, or the next note's head."""
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 500), 255, numpy.uint8)
    page[60:140, 80:83] = 0
    page[94:103, 66:80] = 0  # beside the stem: a stroke as thick as a slash, higher on the right
    page[89:98, 83:97] = 0
    page[85:115, 40:66] = 0  # and on both sides it runs into far thicker ink
    page[85:115, 97:130] = 0
    assert find_slashed(page, SPACE) == []


def test_a_slash_falls_with_the_beam_over_it() -> None:
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 500), 255, numpy.uint8)
    for x, top in ((80, 60), (150, 74), (220, 88)):  # three stems under a beam that falls
        page[top:170, x : x + 3] = 0
    cv2.line(page, (81, 66), (221, 94), 0, 13)
    for x, top in ((81, 60), (151, 74)):  # the first two are slashed, along the beam
        cv2.line(page, (x - 11, top + 26), (x + 11, top + 30), 0, 9)
    assert [(round(each.x), each.strokes) for each in find_slashed(page, SPACE)] == [
        (82, 1),
        (152, 1),
    ]


def test_a_falling_stroke_through_a_stem_with_no_beam_is_no_slash() -> None:
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 500), 255, numpy.uint8)
    page[60:140, 80:83] = 0
    cv2.line(page, (68, 86), (94, 94), 0, 10)
    assert find_slashed(page, SPACE) == []


def test_a_slashed_chord_is_written_as_a_tremolo() -> None:
    score = ElementTree.fromstring(
        "<score-partwise><part><measure>"
        "<note><pitch><step>C</step></pitch>"
        "<notations><ornaments><tremolo type='start'>3</tremolo></ornaments></notations></note>"
        "<note><chord/><pitch><step>E</step></pitch></note>"
        "<note><pitch><step>G</step></pitch></note>"
        "</measure></part></score-partwise>"
    )
    first, second, third = score.iter("note")
    seen = [(first, (100.0, 200.0)), (second, (100.0, 180.0)), (third, (300.0, 200.0))]
    write_tremolos(score, [Slashed(108, 120, 200, 1)], SPACE, lambda _score: seen)
    marks = [
        [(mark.get("type"), mark.text) for mark in note.findall("notations/ornaments/tremolo")]
        for note in (first, second, third)
    ]
    assert marks == [[("single", "1")], [("single", "1")], []]


def _trembling(*kinds: str) -> list[str]:
    """Which notes of a bar still begin or end a two-note tremolo: "-" is a note without one."""
    mark = "<notations><ornaments><tremolo type='{}'>3</tremolo></ornaments></notations>"
    notes = (
        f"<note><pitch><step>C</step></pitch>{'' if kind == '-' else mark.format(kind)}</note>"
        "<note><chord/><pitch><step>E</step></pitch></note>"
        for kind in kinds
    )
    score = ElementTree.fromstring(
        f"<score><part><measure>{''.join(notes)}</measure></part></score>"
    )
    without_half_tremolos(score)
    marks = [note.find("notations/ornaments/tremolo") for note in list(score.iter("note"))[::2]]
    return ["-" if mark is None else str(mark.get("type")) for mark in marks]


def test_a_tremolo_between_two_chords_keeps_both_its_halves() -> None:
    assert _trembling("-", "start", "stop", "-") == ["-", "start", "stop", "-"]


@pytest.mark.parametrize(
    "kinds",
    [("start",), ("stop", "-"), ("start", "-", "stop"), ("start", "single", "stop")],
)
def test_half_a_tremolo_opens_no_repeat(kinds: tuple[str, ...]) -> None:
    left = _trembling(*kinds)
    assert left == ["single" if kind == "single" else "-" for kind in kinds]


def test_a_chord_of_two_notes_a_step_apart_is_no_beam_with_a_slash() -> None:
    """One head stands on each side of the stem, the right one higher, as a slash would."""
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 500), 255, numpy.uint8)
    for x in (80, 160):
        page[60:140, x : x + 3] = 0
        cv2.ellipse(page, (x - 11, 126), (13, 9), -25, 0, 360, 0, -1)
        cv2.ellipse(page, (x + 13, 118), (13, 9), -25, 0, 360, 0, -1)
    assert find_slashed(page, SPACE) == []


class _Read:
    """As much of homr's note as the rule asks for."""

    def __init__(self, rhythm: str, x: float | None) -> None:
        self.rhythm = rhythm
        self.image_coordinates = None if x is None else (x, 100.0)

    def remove_tuplet(self) -> "_Read":
        return self


def _lengths(notes: list[_Read], slashed: list[Slashed]) -> list[str]:
    return [note.rhythm for note in without_slashes_as_beams(notes, slashed, SPACE)]


def test_a_slash_homr_took_for_a_second_beam_does_not_shorten_its_note() -> None:
    slashed = [Slashed(x, 40, 100, 1, beams=1) for x in (100, 160)]
    notes = [_Read("note_16", 95), _Read("note_16", 155), _Read("note_4", 300)]
    assert _lengths(notes, slashed) == ["note_8", "note_8", "note_4"]


def test_a_slashed_note_read_as_long_as_its_beams_say_keeps_its_length() -> None:
    slashed = [Slashed(100, 40, 100, 1, beams=1), Slashed(160, 40, 100, 1, beams=2)]
    assert _lengths([_Read("note_8", 95), _Read("note_16", 155)], slashed) == ["note_8", "note_16"]


def test_the_rest_of_a_run_goes_with_most_of_it() -> None:
    slashed = [Slashed(x, 40, 100, 1, beams=1) for x in (100, 160, 220)]
    run = [_Read("note_16", 95), _Read("note_16", 155), _Read("note_16", 215)]
    assert _lengths([*run, _Read("note_16", None)], slashed) == ["note_8"] * 4


def test_one_slash_alone_under_a_beam_is_a_worn_double_beam() -> None:
    cv2 = pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    page = numpy.full((300, 500), 255, numpy.uint8)
    for x in (80, 150, 220):
        page[60:140, x : x + 3] = 0
    page[60:73, 80:223] = 0
    cv2.line(page, (70, 88), (92, 88), 0, 9)
    assert find_slashed(page, SPACE) == []


class _Half:
    """A symbol as homr reads it, as far as the length of a note goes."""

    def __init__(self, rhythm: str, where: tuple[float, float], position: str = "upper") -> None:
        self.rhythm = rhythm
        self.image_coordinates = where
        self.position = position
        self._duration = None


def _halves(numpy, beams: int, apart: int = 100):
    """Two white heads at (60, 150) and beside it, with stems up and the beams that join them."""
    ink = numpy.zeros((220, 400), bool)
    heads = {}
    for x in (60, 60 + apart):
        ink[142:158, x - 12 : x + 12] = True
        ink[146:154, x - 7 : x + 7] = False
        ink[70:150, x + 10 : x + 12] = True
        heads[(float(x), 150.0)] = (x - 12, 142, x + 12, 158)
    for beam in range(beams):
        ink[70 + 15 * beam : 80 + 15 * beam, 70 : 72 + apart] = True
    return ink, heads


@pytest.mark.parametrize("beams", [1, 2, 3])
def test_two_half_notes_under_beams_are_one_tremolo(beams: int) -> None:
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    ink, white = _halves(numpy, beams)
    notes = [_Half("note_2.", where) for where in white]
    (pair,) = beamed_halves([[note] for note in notes], white, ink, SPACE)
    assert (pair.first, pair.second, pair.strokes) == ((notes[0],), (notes[1],), beams)
    assert [each.rhythm for each in half_as_long(notes, [pair])] == ["note_4.", "note_4."]


@pytest.mark.parametrize(
    ("beams", "rhythms"),
    [
        (0, ("note_2", "note_2")),
        (2, ("note_2", "note_4")),
        (2, ("note_2", "note_2.")),
        (2, ("note_8", "note_8")),  # a coarse scan's black heads can look white
    ],
)
def test_half_notes_that_no_beam_joins_are_two_notes(beams, rhythms) -> None:
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    ink, white = _halves(numpy, beams)
    notes = [_Half(rhythm, where) for rhythm, where in zip(rhythms, white, strict=True)]
    assert beamed_halves([[note] for note in notes], white, ink, SPACE) == []


def test_a_tremolo_can_hang_from_its_heads() -> None:
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    ink, white = _halves(numpy, 3)
    heads = {
        (400 - x, 70.0): (400 - c, 220 - d, 400 - a, 220 - b)
        for (x, _), (a, b, c, d) in reversed(white.items())
    }
    notes = [_Half("note_2", where) for where in heads]
    (pair,) = beamed_halves([[note] for note in notes], heads, ink[::-1, ::-1], SPACE)
    assert pair.strokes == 3


def test_black_heads_under_beams_are_no_tremolo_whatever_homr_calls_them() -> None:
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    ink, places = _halves(numpy, 1)
    chords = [[_Half("note_2", where)] for where in places]
    assert beamed_halves(chords, {}, ink, SPACE) == []


def test_what_stands_between_two_stems_and_joins_neither_is_no_beam() -> None:
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    ink, white = _halves(numpy, 0)
    ink[70:80, 112:130] = True  # a dash, or a letter
    notes = [_Half("note_2", where) for where in white]
    assert beamed_halves([[note] for note in notes], white, ink, SPACE) == []


def test_a_note_of_the_other_staff_does_not_part_a_tremolo() -> None:
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    ink, white = _halves(numpy, 2)
    first, second = (_Half("note_2", where) for where in white)
    between = _Half("note_8", (100.0, 200.0), "lower")
    (pair,) = beamed_halves([[first], [between], [second]], white, ink, SPACE)
    assert (pair.first, pair.second) == ((first,), (second,))


def test_a_third_half_note_begins_another_tremolo() -> None:
    pytest.importorskip("cv2")
    numpy = pytest.importorskip("numpy")
    ink, white = _halves(numpy, 2)
    more, others = _halves(numpy, 2)
    ink = numpy.hstack([ink, more])
    white |= {(x + 400, y): (a + 400, b, c + 400, d) for (x, y), (a, b, c, d) in others.items()}
    ink[70:80, 170:472] = True  # a worn page: the beams of the two run into one
    ink[85:95, 170:472] = True
    notes = [_Half("note_2", where) for where in white]
    pairs = beamed_halves([[note] for note in notes], white, ink, SPACE)
    assert [(pair.first, pair.second) for pair in pairs] == [
        ((notes[0],), (notes[1],)),
        ((notes[2],), (notes[3],)),
    ]


def test_a_tremolo_between_two_notes_begins_at_one_and_ends_at_the_other() -> None:
    score = ElementTree.fromstring("<score>" + "<note/>" * 3 + "</score>")
    places = [(60.0, 150.0), (161.0, 150.0), (260.0, 150.0)]  # homr writes whole pixels
    first, second = (_Half("note_4", where) for where in ((60.5, 150.0), (160.6, 149.8)))
    seen = list(zip(score, places, strict=True))
    write_trembled(score, [Trembled((first,), (second,), 2)], lambda _score: seen)
    marks = [note.find("notations/ornaments/tremolo") for note in score]
    assert [(mark.get("type"), mark.text) if mark is not None else None for mark in marks] == [
        ("start", "2"),
        ("stop", "2"),
        None,
    ]
