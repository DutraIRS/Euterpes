"""Notes held over the bar lines of old music, which stand between the staves only."""

import io
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import pytest

from euterpes.core.importers.musicxml import read_musicxml_book
from euterpes.core.importers.writing import write_book

pytest.importorskip("numpy")
pytest.importorskip("cv2")

from euterpes import omr_worker
from euterpes.omr_ringing import open_stretches, say_open, write_ringing

VALUES = {"1": "whole", "2": "half", "4": "quarter", "8": "eighth"}
DIVISIONS = 8


def _note(word: str) -> str:
    """A note or a rest as LilyPond says its value: ``4.``, ``r2``; ``4+`` has two in a chord."""
    value = word.strip("r+")
    lasts = 4 * DIVISIONS // int(value[0]) * 3 // (2 if value.endswith(".") else 3)
    look = f"<voice>1</voice><type>{VALUES[value[0]]}</type>" + "<dot/>" * value.count(".")
    if word.startswith("r"):
        return f"<note><rest/><duration>{lasts}</duration>{look}</note>"
    notes = ""
    for step in "CE" if word.endswith("+") else "C":
        chord = "<chord/>" if notes else ""
        pitch = f"<pitch><step>{step}</step><octave>5</octave></pitch>"
        notes += f"<note>{chord}{pitch}<duration>{lasts}</duration>{look}</note>"
    return notes


def _score(*staves: str, more: str = "") -> ElementTree.Element:
    """A page of these staves, each its bars with a ``|`` between."""
    parts = ""
    for number, staff in enumerate(staves):
        parts += f"<part id='P{number}'>"
        for at, bar in enumerate(staff.split("|"), 1):
            said = f"<attributes><divisions>{DIVISIONS}</divisions></attributes>" if at == 1 else ""
            notes = "".join(map(_note, bar.split()))
            parts += f"<measure number='{at}'>{said}{notes}{more if at == 1 else ''}</measure>"
        parts += "</part>"
    names = "".join(f"<score-part id='P{n}'><part-name/></score-part>" for n in range(len(staves)))
    return ElementTree.fromstring(
        f"<score-partwise><part-list>{names}</part-list>{parts}</score-partwise>"
    )


def _bars(score: ElementTree.Element, staff: int = 0) -> list[list[str]]:
    """The bars of a staff: each note's units of time, ``~`` before one that is held on unseen."""
    return [
        [
            ("~" if note.get("print-object") == "no" else "") + (note.findtext("duration") or "")
            for note in measure.findall("note")
        ]
        for measure in score.findall("part")[staff].findall("measure")
    ]


def _rung(*staves: str) -> ElementTree.Element:
    score = _score(*staves)
    write_ringing(score, [range(1, 99)])
    return score


STEADY = "2 2 | 2 2 | 2 2"


def test_a_note_is_held_over_the_bar_line_and_is_one_note_when_read() -> None:
    score = _rung("4 2 2. | 4 2 | 1", STEADY)
    assert _bars(score) == [["8", "16", "8"], ["~16", "8", "16"], ["32"]]
    assert _bars(score, 1) == _bars(_score(STEADY))
    text = write_book(read_musicxml_book(ElementTree.tostring(score), fit_bars=True))
    assert "c'4 c'2 c'2. c'4 c' |" in " ".join(text.split())


def test_what_is_left_of_a_note_is_not_printed_and_is_tied_to_it_unseen() -> None:
    held, rest = _rung("2 1+ | 2 | 1", STEADY).findall(".//note")[1:4:2]
    assert held.findtext("type") == "whole"
    assert [tie.get("type") for tie in held.findall("tie")] == ["start"]
    assert [tie.get("type") for tie in rest.findall("tie")] == ["stop"]
    assert (rest.findtext("type"), rest.findtext("pitch/step")) == ("half", "C")
    assert held.find("notations") is None


def test_what_is_left_has_the_dot_it_takes() -> None:
    rest = _rung("2. 1 | 4 | 1", STEADY).findall(".//note")[2]
    assert (rest.findtext("type"), len(rest.findall("dot"))) == ("half", 1)


def test_every_note_of_a_chord_is_held() -> None:
    assert _bars(_rung("2 1+ | 2 | 1", STEADY))[:2] == [["16", "16", "16"], ["~16", "~16", "16"]]


def test_a_measure_of_two_bars_on_every_staff_is_parted() -> None:
    score = _rung("1 | 2. 2 2. | 1", "1 | 2 1 2 | 1")
    assert _bars(score) == [["32"], ["24", "8"], ["~8", "24"], ["32"]]
    assert _bars(score, 1) == [["32"], ["16", "16"], ["~16", "16"], ["32"]]
    numbers = [measure.get("number") for measure in score.findall("part/measure")]
    assert numbers == ["1", "2", "3", "4"] * 2


def _placed(score: ElementTree.Element, *widths: str, apart: int = 40) -> ElementTree.Element:
    """The page with its measures so wide, and each note so many tenths from the one before."""
    for part in score.findall("part"):
        for measure, width in zip(part.findall("measure"), widths, strict=True):
            if width:
                measure.set("width", width)
            for at, note in enumerate(measure.findall("note")):
                note.set("default-x", str(20 + apart * at))
    write_ringing(score, [range(1, 99)])
    return score


def _shares(score: ElementTree.Element) -> list[tuple[str | None, list[str | None]]]:
    return [
        (measure.get("width"), [note.get("default-x") for note in measure.iter("note")])
        for measure in score.findall("part")[-1].findall("measure")
    ]


def test_the_bars_of_a_measure_that_is_parted_share_its_width_and_its_notes_places() -> None:
    """The second begins 15 tenths before its first printed note; the note held on has no place."""
    score = _placed(_score("1 | 2 1 2 | 1", "1 | 2 1 2 | 1"), "50", "150", "60")
    assert _shares(score) == [
        ("50", ["20"]),
        ("85.00", ["20", "60"]),
        ("65.00", [None, "15.00"]),
        ("60", ["20"]),
    ]


def test_the_bars_of_a_measure_parted_twice_share_its_width_from_its_left() -> None:
    score = _placed(_score("1 | 2 1 1 2 | 1", "1 | 2 1 1 2 | 1"), "50", "190", "60")
    assert _shares(score)[1:4] == [
        ("85.00", ["20", "60"]),
        ("40.00", [None, "15.00"]),
        ("65.00", [None, "15.00"]),
    ]


def test_between_notes_near_one_another_a_bar_begins_halfway() -> None:
    page = _score("1 | 2 1 1 2 | 1", "1 | 2 1 1 2 | 1")
    score = _placed(page, "50", "110", "60", apart=20)
    assert _shares(score)[1:4] == [
        ("50.00", ["20", "40"]),
        ("20.00", [None, "10.00"]),
        ("40.00", [None, "10.00"]),
    ]


def test_a_measure_without_a_width_has_none_to_share() -> None:
    """The next line of music begins in it: the width of the bar before is of another line."""
    score = _score("1 | 2 1 2 | 1", "1 | 2 1 2 | 1")
    for part in score.findall("part"):
        part.findall("measure")[1].insert(0, ElementTree.Element("print"))
    _placed(score, "50", "", "")
    assert [width for width, _notes in _shares(score)] == ["50", None, None, None]


def test_what_ends_a_measure_that_is_parted_ends_its_last_bar() -> None:
    score = _score("2. 2 2. | 1 | 1", "2 1 2 | 1 | 1", more="<barline><repeat/></barline>")
    write_ringing(score, [range(1, 99)])
    ends = [measure.find("barline") is not None for measure in score.findall("part/measure")]
    assert ends == [False, True, False, False] * 2


def test_a_note_over_two_lines_not_drawn_is_held_twice() -> None:
    score = _rung("1 | 2. 1. 2. | 1", "1 | 2 1 1 2 | 1")
    assert _bars(score)[1:4] == [["24", "8"], ["~32"], ["~8", "24"]]


def test_a_measure_too_long_on_one_staff_only_is_not_parted() -> None:
    assert _bars(_rung("1 | 2 1 2 | 1", "1 | 4 4 4 4 1 4 | 1")) == [
        ["32"],
        ["16", "32", "16"],
        ["32"],
    ]


def test_a_note_may_last_over_a_whole_bar() -> None:
    assert _bars(_rung("2. 2 2. | 4 2. | 1", "2 1 2 | 2 2 | 1"))[1] == ["~8", "24"]
    assert _bars(_rung("2 2 | 2 1 | 2", STEADY))[1:] == [["16", "16"], ["~16", "16"]]


def test_a_bar_with_nothing_in_it_has_the_note_that_rings_all_through_it() -> None:
    score = _rung("2 1. |  | 2 2", STEADY)
    assert _bars(score) == [["16", "16"], ["~32"], ["16", "16"]]
    assert _bars(_rung("2 2. |  | 2 2", STEADY)) == [["16", "24"], [], ["16", "16"]]  # too short
    assert _bars(_rung("1 | 2 2 |  | 1", "1 | 2 2 | 1 | 1"))[2] == []  # nothing left for it


def test_no_note_rings_all_through_a_bar_of_two_voices() -> None:
    score = _score("2 1. | 1 | 2 2", STEADY)
    ElementTree.SubElement(score.findall("part/measure")[1], "backup")
    write_ringing(score, [range(1, 99)])
    assert _bars(score) == [["16", "48"], ["32"], ["16", "16"]]


def test_what_rings_through_an_empty_bar_comes_after_its_signs() -> None:
    score = _score("2 1. |  | 1", "1 | 1 | 1")
    empty = score.findall("part/measure")[1]
    ElementTree.SubElement(empty, "print")
    ElementTree.SubElement(empty, "barline", location="right")
    write_ringing(score, [range(1, 99)])
    assert [child.tag for child in empty] == ["print", "note", "barline"]


def test_a_note_may_last_through_the_first_bar_of_a_measure_that_is_parted() -> None:
    score = _rung("2 1. | 1 | 1", *["1 | 1 1 | 1"] * 2)
    assert _bars(score) == [["16", "16"], ["~32"], ["32"], ["32"]]


def test_notes_off_the_beat_run_on_through_a_full_bar() -> None:
    score = _rung("4 2 2 | 2 2 | 2 4 | 1", STEADY + "| 1")
    assert _bars(score)[:3] == [["8", "16", "8"], ["~8", "16", "8"], ["~8", "16", "8"]]


def test_a_value_misread_and_one_that_makes_up_for_it_far_on_hold_nothing() -> None:
    staff = "2 2 4 | 2 2 | 2 2 | 2 2 | 2 2 | 2 4 | 1"
    assert _bars(_rung(staff, "2 2 | " * 6 + "1")) == _bars(_score(staff))


def test_a_note_too_long_with_nothing_missing_after_it_stays() -> None:
    staff = "2 2. | 2 2 | 1"
    assert _bars(_rung(staff, STEADY)) == _bars(_score(staff))
    assert _bars(_rung("1 | 1 | 2 2.", STEADY)) == [["32"], ["32"], ["16", "24"]]


@pytest.mark.parametrize(
    "staff",
    [
        "2 2. | 2 2 | 2. 4 | 1",  # what is too much in the first would go on into the third
        "1 | 2 | 2 1. | 2 | 1",  # a bar too short before one too long
        "2 1 | r4 | 1 | 1",  # what is left of the note and the rest are no bar
    ],
)
def test_bars_that_do_not_come_out_hold_nothing(staff: str) -> None:
    lower = " | ".join(["2 2"] * len(staff.split("|")))
    assert _bars(_rung(staff, lower)) == _bars(_score(staff))


def test_a_rest_is_held_over_no_bar_line() -> None:
    staff = "2. r2 | 2. | 1"
    assert _bars(_rung(staff, STEADY)) == _bars(_score(staff))


@pytest.mark.parametrize(
    ("staff", "bar"),
    [
        ("2 1 | r1 | 1", ["~16", "16"]),  # after a note held over
        ("1 | 2 r1 | 1", ["16", "16"]),  # after a note of its own bar
        ("2 1 | r2 | 1", ["~16", "16"]),
        ("1 | r1 | 1", ["32"]),
    ],
)
def test_a_whole_rest_is_a_half_one_where_the_bar_has_room_for_that(staff, bar) -> None:
    score = _rung(staff, STEADY)
    assert _bars(score)[1] == bar
    kind = score.findall("part/measure")[1].findall("note")[-1].findtext("type")
    assert kind == ("half" if len(bar) == 2 else "whole")


def test_a_bar_of_two_voices_is_left_as_it_was_read() -> None:
    score = _score("4 2 2. | 4 2 | 1", STEADY)
    second = score.findall("part/measure")[1]
    second.append(ElementTree.fromstring("<backup><duration>24</duration></backup>"))
    before = _bars(score)
    write_ringing(score, [range(1, 99)])
    assert _bars(score) == before


def test_staves_with_other_numbers_of_bars_are_left_as_they_were_read() -> None:
    assert _bars(_rung("2 1 | 2 | 1", "1 | 1"))[0] == ["16", "32"]


def test_grace_notes_take_no_time() -> None:
    score = _score("4 2 2. | 4 2 | 1", STEADY)
    first = score.findall("part/measure")[0]
    grace = "<note><grace/><pitch><step>C</step><octave>5</octave></pitch></note>"
    first.append(ElementTree.fromstring(grace))
    write_ringing(score, [range(1, 99)])
    assert _bars(score)[:2] == [["8", "16", "8", ""], ["~16", "8", "16"]]


def test_what_is_held_comes_after_the_signs_of_the_bar() -> None:
    score = _score("4 2 2. | 4 2 | 1", STEADY)
    second = score.findall("part/measure")[1]
    second.insert(0, ElementTree.Element("print"))
    second.insert(1, ElementTree.fromstring("<direction><direction-type/></direction>"))
    write_ringing(score, [range(1, 99)])
    assert [child.tag for child in second] == ["print", "note", "direction", "note", "note"]


def test_only_the_bars_of_open_pages_hold_notes_over() -> None:
    pages = [_score(STEADY, STEADY) for _ in range(4)]
    for page in (pages[0], pages[2], pages[3]):
        say_open(page)
    assert open_stretches(pages) == [range(1, 4), range(7, 13)]
    score = _score("2 1 | 2 | 2 1 | 2", "1 | 1 | 1 | 1")
    write_ringing(score, [range(3, 5)])
    assert _bars(score) == [["16", "32"], ["16"], ["16", "16"], ["~16", "16"]]


def test_a_note_is_held_from_one_page_to_the_next(tmp_path: Path) -> None:
    written = []
    for number, staff in enumerate(("1 | 1 | 2 1", "2 | 1 | 1")):
        page = _score(staff, STEADY)
        say_open(page)
        file = tmp_path / f"page{number}.musicxml"
        ElementTree.ElementTree(page).write(file)
        written.append(str(file))
    omr_worker._join(written, tmp_path / "all.musicxml")
    joined = ElementTree.parse(tmp_path / "all.musicxml").getroot()
    assert _bars(joined)[2:4] == [["16", "16"], ["~16", "16"]]
    omr_worker._join(written[:1], tmp_path / "one.musicxml")
    assert _bars(ElementTree.parse(tmp_path / "one.musicxml").getroot())[2] == ["16", "32"]


@pytest.mark.parametrize("open_staves", [True, False])
def test_a_page_says_that_its_staves_are_open(tmp_path: Path, open_staves: bool) -> None:
    file = tmp_path / "page.musicxml"
    ElementTree.ElementTree(_score("2 1 | 2 | 1", STEADY)).write(file)
    found = omr_worker.PageFound(open=[[90.0]] if open_staves else [])
    omr_worker._write_found(found, file, io.StringIO())
    page = ElementTree.parse(file).getroot()
    assert open_stretches([page]) == ([range(1, 4)] if open_staves else [])
    omr_worker._join([str(file)], file)
    assert (_bars(ElementTree.parse(file).getroot())[0] == ["16", "16"]) is open_staves


def _begins_line(score: ElementTree.Element, *bars: tuple[int, ...]) -> ElementTree.Element:
    """The score with a new line of music at these bars of each staff, counted from 0."""
    for part, begins in zip(score.findall("part"), bars, strict=True):
        measures = part.findall("measure")
        for at in begins:
            measures[at].insert(0, ElementTree.Element("print", {"new-system": "yes"}))
    return score


def test_a_staff_with_another_number_of_bars_is_left_out_on_its_line_only() -> None:
    held = "4 2 2 | 2 4 | 4 2 2 | 2 4"
    score = _score(held, "2 2 | 2 2 | 2 2 | 2 2", "2 2 | 1 | 1 | 4 2 2 | 2 4")
    write_ringing(_begins_line(score, (2,), (2,), (3,)), [range(1, 99)])
    rung = ["8", "16", "8"], ["~8", "16", "8"]
    assert _bars(score) == [*rung, *rung]
    assert _bars(score, 2) == [["16", "16"], ["32"], ["32"], *rung]


def test_of_two_staves_with_other_numbers_of_bars_neither_is_taken_for_right() -> None:
    score = _score("4 2 2 | 2 4 | 4 2 2 | 2 4", "2 2 | 2 2 | 1 | 2 2 | 2 2")
    write_ringing(_begins_line(score, (2,), (3,)), [range(1, 99)])
    assert _bars(score)[:2] == [["8", "16", "16"], ["16", "8"]]
    assert _bars(score)[2:] == [["8", "16", "8"], ["~8", "16", "8"]]
