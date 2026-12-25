"""The brackets of a repeat's endings, found on a scanned page and written into homr's MusicXML."""

from __future__ import annotations

import copy
import io
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from xml.etree import ElementTree

import pytest

from euterpes import omr_worker
from euterpes.core.importers import read_musicxml
from euterpes.omr_bars import BarLine
from euterpes.omr_endings import (
    Ending,
    find_endings,
    without_endings_read,
    without_numbers,
    write_endings,
)
from euterpes.omr_words import Line, Staff

cv2 = pytest.importorskip("cv2")
numpy = pytest.importorskip("numpy")

SPACE = 20.0
STAVES = [Staff(100, 300, 1700, 380), Staff(100, 700, 1700, 780)]
LINES = [[staff] for staff in STAVES]
TOP = 200
"""Where the brackets over the first line of music are drawn, unless told otherwise."""


def _page() -> Any:
    page = numpy.full((900, 1800), 255, "uint8")
    for staff in STAVES:
        for line in range(5):
            y = round(staff.top + line * SPACE)
            cv2.line(page, (round(staff.left), y), (round(staff.right), y), 0, 2)
    return page


def _bracket(page: Any, left: int, right: int, y: int = TOP, ends: str = "[]", thick: int = 3):
    cv2.rectangle(page, (left, y), (right, y + thick - 1), 0, -1)
    for sign, x in (("[", left), ("]", right - 2)):
        if sign in ends:
            cv2.rectangle(page, (x, y), (x + 2, y + 40), 0, -1)


def _bars(*places: tuple[float, str], line: int = 0) -> list[list[BarLine]]:
    bars: list[list[BarLine]] = [[], []]
    staff = STAVES[line]
    bars[line] = [BarLine(x - 2, staff.top, x + 2, staff.bottom, kind) for x, kind in places]
    return bars


def _word(text: str, left: float, top: float = TOP + 12) -> Line:
    return Line(text, left, top, left + 25, top + 25)


def _found(page: Any, bars: list[list[BarLine]], *words: Line) -> list[tuple[Any, ...]]:
    return [
        (each.line, round(each.left, -1), round(each.right, -1), each.label, each.closed)
        for each in find_endings(page, LINES, bars, words, SPACE)
    ]


REPEAT = _bars((700, "|"), (1000, ":|."), (1300, "|."))


def test_two_endings_side_by_side_are_two_with_their_numbers() -> None:
    page = _page()
    _bracket(page, 700, 995)
    _bracket(page, 1005, 1300, ends="[")
    words = _word("1.", 715), _word("2.", 1020), _word("4", 720, 270)
    expected = [(0, 700, 1000, "1.", True), (0, 1000, 1300, "2.", False)]  # from 1005
    assert _found(page, REPEAT, *words) == expected


@pytest.mark.parametrize(
    ("words", "labels"),
    [
        ([], ["1.", "2."]),
        ([_word("4.", 1020)], ["1.–3.", "4."]),
        ([_word("1.-2.", 715)], ["1.–2.", "3."]),
        ([_word("1, 3", 715)], ["1, 3", "4."]),
    ],
)
def test_a_number_that_was_not_read_is_told_by_the_other(words, labels) -> None:
    page = _page()
    _bracket(page, 700, 995)
    _bracket(page, 1005, 1300)
    assert [each[3] for each in _found(page, REPEAT, *words)] == labels


def test_an_endings_number_is_no_fingering() -> None:
    """The finger under it is one, whether the number was read as a digit or as a word."""
    endings = [Ending(0, 700, 1100, "1.", True), Ending(1, 100, 500, "", True)]
    number, finger, other = _word("1", 712), _word("1", 712, 260), _word("1", 900)
    goes_on = _word("3", 112, 640)  # over the line that an ending goes on to, unnumbered
    assert without_numbers([number, other, goes_on], [], endings, LINES) == [other, goes_on]
    assert without_numbers([number, finger], [], endings, LINES) == [finger]
    assert without_numbers([finger], [_word("1.", 712)], endings, LINES) == [finger]


@pytest.mark.parametrize(("label", "fingers"), [("1.", 0), ("", 1)])
def test_the_number_is_not_written_as_a_fingering(tmp_path: Path, label: str, fingers: int) -> None:
    page = tmp_path / "page.musicxml"
    page.write_text(
        "<score-partwise><part id='P1'><measure><note><!-- imgpos: 722, 340 -->"
        "<pitch><step>C</step></pitch></note></measure></part></score-partwise>",
        "utf-8",
    )
    number = _word("1", 712)
    found = omr_worker.PageFound(
        fingerings=([number], STAVES), endings=[Ending(0, 700, 1100, label, True)], lines=LINES
    )
    omr_worker._write_found(found, page, io.StringIO())
    assert len(ElementTree.parse(page).findall(".//fingering")) == fingers


def test_the_number_of_another_repeats_ending_tells_nothing() -> None:
    page = _page()
    _bracket(page, 200, 400)
    _bracket(page, 1005, 1300)
    bars = _bars((400, ":|."), (1000, ":|."))
    assert [each[3] for each in _found(page, bars, _word("4.", 1020))] == ["1.", "4."]


def test_a_line_worn_or_crossed_by_a_stem_is_one_bracket() -> None:
    page = _page()
    _bracket(page, 700, 995)
    page[TOP - 5 : TOP + 8, 800:808] = 255
    assert _found(page, REPEAT) == [(0, 700, 1000, "1.", True)]


def test_a_line_at_another_height_is_no_piece_of_a_bracket() -> None:
    page = _page()
    _bracket(page, 700, 990, ends="[")
    _bracket(page, 996, 1290, y=TOP + 30, ends="")
    assert _found(page, REPEAT) == [(0, 700, 990, "1.", False)]


@pytest.mark.parametrize(
    "drawn",
    [
        {"left": 700, "right": 995, "ends": "]"},
        {"left": 700, "right": 995, "thick": 12},
        {"left": 1005, "right": 1045},
        {"left": 780, "right": 995},
        {"left": 700, "right": 900},
    ],
    ids=["no corner", "a beam", "short", "from no bar line", "to no repeat"],
)
def test_other_lines_over_the_music_are_no_endings(drawn: dict[str, Any]) -> None:
    page = _page()
    _bracket(page, **drawn)
    assert _found(page, REPEAT, _word("1.", drawn["left"] + 15)) == []


@pytest.mark.parametrize(("rise", "labels"), [(5, ["1.", "2."]), (12, ["1."])])
def test_a_slanted_bracket_is_a_triplets_unless_the_page_lies_askew(
    rise: int, labels: list[str]
) -> None:
    page = _page()
    _bracket(page, 700, 995)
    corners = [(1005, TOP + 40), (1005, TOP), (1305, TOP - rise)]
    cv2.polylines(page, [numpy.array(corners)], False, 0, 3)
    assert [each[3] for each in _found(page, REPEAT)] == labels


def test_an_upright_that_stands_on_a_line_is_no_corner() -> None:
    page = _page()
    _bracket(page, 700, 995, ends="]")
    cv2.rectangle(page, (700, TOP - 40), (702, TOP + 40), 0, -1)
    assert _found(page, REPEAT) == []


def test_an_ending_goes_on_over_the_next_line_of_music() -> None:
    page = _page()
    _bracket(page, 1300, 1700, ends="[")
    _bracket(page, 200, 600, y=600, ends="]")
    bars = [*_bars((1300, "|"))[:1], *_bars((600, ":|."), line=1)[1:]]
    expected = [(0, 1300, 1700, "1.", False), (1, 200, 600, "", True)]
    assert _found(page, bars, _word("1.", 1315)) == expected
    page = _page()  # nothing goes on where the line of music before has none
    _bracket(page, 200, 600, y=600, ends="]")
    assert _found(page, bars) == []


@pytest.mark.parametrize(("number", "found"), [("2.", 1), ("1.", 0), ("", 0)])
def test_a_page_may_begin_with_the_second_ending(number: str, found: int) -> None:
    page = _page()
    _bracket(page, 180, 600)
    words = [_word(number, 195)] if number else []
    assert len(_found(page, _bars((600, "|")), *words)) == found


@pytest.mark.parametrize(("number", "found"), [("1.", 1), ("", 0)])
def test_a_page_may_end_within_the_first_ending(number: str, found: int) -> None:
    page = _page()
    _bracket(page, 1300, 1700, y=600, ends="[")
    words = [_word(number, 1315, 612)] if number else []
    assert len(_found(page, _bars((1300, "|"), line=1), *words)) == found


PLACES = {"1": 300.0, "2": 850.0, "3": 1150.0, "4": 1500.0, "5": 400.0}
"""Where the note of each measure of the score below stands along its line of music."""


def _score() -> ElementTree.Element:
    """Five measures, the last on the second line; homr's repeat, and an ending it made up."""
    note = "<note><pitch><step>C</step><octave>5</octave></pitch><duration>4</duration></note>"
    time = "<attributes><divisions>1</divisions></attributes>"
    made_up = '<barline location="left"><ending number="1" type="start"/></barline>'
    repeat = '<barline location="right"><repeat direction="backward"/></barline>'
    measures = [f'<measure number="{number}">' for number in PLACES]
    inside = [time + made_up + note, note + repeat, note, note, note]
    music = "".join(a + b + "</measure>" for a, b in zip(measures, inside, strict=True))
    return ElementTree.fromstring(
        '<score-partwise><part-list><score-part id="P1"/></part-list>'
        f'<part id="P1">{music}</part></score-partwise>'
    )


def _places(measure: ElementTree.Element) -> list[tuple[float, float]]:
    number = measure.get("number", "")
    return [(PLACES[number], 750.0 if number == "5" else 340.0)]


def _voltas(*endings: Ending) -> list[tuple[int, int, str]]:
    """The endings of the score as Euterpes reads them: first and last bar, and the label."""
    score = _score()
    write_endings(score, endings, LINES, _places)
    read = read_musicxml(ElementTree.tostring(score))
    return [(int(each.start) + 1, int(each.end), each.label) for each in read.voltas]


def test_the_endings_found_are_written_over_their_bars_and_homrs_own_are_not() -> None:
    first, second = Ending(0, 700, 1000, "1.", True), Ending(0, 1005, 1300, "2.", False)
    assert _voltas(first, second) == [(2, 2, "1."), (3, 3, "2.")]
    assert _voltas() == []
    # A bar of the line of music above stands as far along it.
    assert _voltas(Ending(1, 180, 600, "1.", True)) == [(5, 5, "1.")]


def test_a_part_short_of_a_bar_does_not_say_where_the_endings_are() -> None:
    score = _score()
    short = copy.deepcopy(score.find("part"))
    assert short is not None
    short.remove(short.findall("measure")[0])
    score.insert(1, short)
    write_endings(score, [Ending(0, 700, 1000, "1.", True)], LINES, _places)
    assert [len(list(part.iter("ending"))) for part in score.findall("part")] == [0, 2]


def test_an_ending_cut_by_the_end_of_a_line_of_music_is_written_as_one() -> None:
    start, rest = Ending(0, 1000, 1700, "1.–3.", False), Ending(1, 180, 600, "", True)
    assert _voltas(start, rest) == [(3, 5, "1.–3.")]


def test_an_ending_stands_before_the_repeat_in_its_bar_line() -> None:
    score = _score()
    write_endings(score, [Ending(0, 700, 1000, "1.", True)], LINES, _places)
    ends = score.findall("part/measure/barline[@location='right']")
    assert [[(each.tag, each.get("type")) for each in end] for end in ends] == [
        [("ending", "stop"), ("repeat", None)]
    ]
    assert score.find("part/measure[@number='1']/barline") is None  # homr's held nothing else


def test_an_ending_homr_reads_after_the_last_bar_line_makes_no_bar() -> None:
    generator = pytest.importorskip("homr.music_xml_generator")
    vocabulary = pytest.importorskip("homr.transformer.vocabulary")
    rhythms = ["voltaStart", "note_4", "bolddoublebarline", "voltaStop", "newline"]
    voice = [vocabulary.EncodedSymbol(each, *(["C5"] * (each == "note_4"))) for each in rhythms]
    voice = without_endings_read(voice)
    score = generator.generate_xml(generator.XmlGeneratorArguments(), [voice], "")
    assert len(score.findall("part/measure")) == 1


def test_the_bar_lines_go_with_the_lines_of_music_that_have_a_staff() -> None:
    signs = _bars((700, "|"))[0]
    found = omr_worker.PageFound(lines=[[], [STAVES[0]]], barlines=[[], signs])
    assert omr_worker._bars_of_lines(found) == [signs]


def test_the_bar_lines_of_old_music_are_those_between_its_staves_too() -> None:
    """Each of the lines that have a staff has its own, from the left."""
    signs = _bars((300, "|"), (700, "|"))[0]
    lines, bars = [[], [STAVES[0]], [STAVES[0]]], [[], signs, signs[:1]]
    found = omr_worker.PageFound(lines=lines, barlines=bars, open=[[200.0, 500.0], []])
    first, second = (sign.x for sign in signs)
    assert omr_worker._bar_places(found) == [[], [200.0, first, 500.0, second], [first]]
    unread = omr_worker.PageFound(lines=[[STAVES[0]]], open=[[200.0]])
    assert omr_worker._bar_places(unread) == [[200.0]]


def test_a_note_homr_joins_to_an_ending_stands_alone() -> None:
    read = [
        "note_8",
        "barline",
        "voltaStart",
        "chord",
        "note_2.",
        "chord",
        "note_4",
        "chord",
        "voltaStop",
        "barline",
    ]
    voice = [SimpleNamespace(rhythm=each) for each in read]
    left = " ".join(symbol.rhythm for symbol in without_endings_read(voice))
    assert left == "note_8 barline note_2. chord note_4 barline"
