"""A bar that holds as homr read it stays so; the mending is taken where homr's does not hold."""

from __future__ import annotations

import io
from types import SimpleNamespace
from typing import Any
from xml.etree import ElementTree

import pytest

from euterpes import omr_worker
from euterpes.core.importers.musicxml import TIMED
from euterpes.omr_guard import in_doubt, put_back, staying
from euterpes.omr_guard_signs import at_heads
from euterpes.omr_guard_voices import voices_apart
from euterpes.omr_tuplet_figures import write_tuplets_read
from euterpes.omr_tuplets import Figured
from euterpes.omr_words import Line

HEAD = (
    '<score-partwise version="3.1"><part-list><score-part id="P1"><part-name/></score-part>'
    '</part-list><part id="P1">'
)
FIRST = (
    "<attributes><divisions>{divisions}</divisions><key><fifths>0</fifths></key>{time}"
    "<clef><sign>G</sign><line>2</line></clef></attributes>"
)
TIME = "<time><beats>4</beats><beat-type>4</beat-type></time>"
FULL, SHORT, OVER, NONE = "CDEF", "CDE", "CDEFG", ""
"""A bar of quarter notes in four-four time: just its bar's worth, too little, too much, nothing."""


def _page(
    *bars: str, divisions: int = 1, numbers: tuple[str, ...] = (), time: str = TIME
) -> ElementTree.Element:
    """A page of one staff, each bar the quarter notes named, seen 100 apart from the left."""
    written = HEAD
    for at, bar in enumerate(bars):
        number = numbers[at] if numbers else str(at + 1)
        written += f'<measure number="{number}">'
        written += "" if at else FIRST.format(divisions=divisions, time=time)
        for place, step in enumerate(bar):
            written += (
                f"<note><!--imgpos: {1000 * at + 100 * place}, 50-->"
                f"<pitch><step>{step}</step><octave>4</octave></pitch>"
                f"<duration>{divisions}</duration><voice>1</voice><type>quarter</type></note>"
            )
        written += "</measure>"
    comments = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    return ElementTree.fromstring(written + "</part></score-partwise>", comments)


def _steps(page: ElementTree.Element) -> list[str]:
    """The notes of each bar of a page, by name."""
    return [
        "".join(note.findtext("pitch/step", "") for note in bar.iter("note"))
        for bar in page.iter("measure")
    ]


def _mark(page: ElementTree.Element, bar: int, note: int, kind: str, end: str) -> None:
    """Begin or end a slur or a tie (``kind``) at a note of a page."""
    at = page.findall("part/measure")[bar].findall("note")[note]
    notations = at.find("notations")
    if notations is None:
        notations = ElementTree.SubElement(at, "notations")
    ElementTree.SubElement(notations, kind, type=end, number="1")


def _marks(page: ElementTree.Element, kind: str) -> list[tuple[int, int, str | None]]:
    """Where the slurs or ties of a page begin and end: the bar, the note and which end."""
    return [
        (at, place, mark.get("type"))
        for at, bar in enumerate(page.findall("part/measure"))
        for place, note in enumerate(bar.findall("note"))
        for mark in note.iterfind(f"notations/{kind}")
    ]


@pytest.mark.parametrize(
    ("bars", "doubts"),
    [
        ((FULL, FULL, FULL), [False, False, False]),
        ((FULL, SHORT, FULL), [False, True, False]),
        ((FULL, OVER, FULL), [False, True, False]),
        ((FULL, NONE, FULL), [False, True, False]),
        ((FULL, FULL, SHORT), [False, False, True]),
        (("C", FULL, FULL), [True, False, False]),
    ],
    ids=["all full", "too little", "too much", "nothing", "a short last bar", "a pickup"],
)
def test_a_bar_is_in_doubt_that_does_not_hold_its_bars_worth(bars, doubts):
    assert in_doubt(_page(*bars)) == doubts


def _sounds(quarters: int, staff: int = 1, kind: str = "") -> str:
    """A note of so many quarters on a staff: ``kind`` makes it one of a chord or a grace."""
    lasts = "" if kind == "grace" else f"<duration>{quarters}</duration>"
    return (
        f"<note>{f'<{kind}/>' if kind else ''}<pitch><step>C</step><octave>4</octave></pitch>"
        f"{lasts}<staff>{staff}</staff></note>"
    )


BACK, ON = "<backup><duration>{}</duration></backup>", "<forward><duration>{}</duration></forward>"
BOTH = BACK.format(4) + _sounds(4, staff=2)
"""The other staff, full, after a staff that is at the end of its bar."""


@pytest.mark.parametrize(
    ("written", "doubt"),
    [
        (_sounds(4) + BACK.format(4) + _sounds(4, staff=2), False),
        (_sounds(4), True),
        (_sounds(4) + BACK.format(4) + _sounds(2, staff=2), True),
        (_sounds(4) + BACK.format(4) + _sounds(2, staff=2) + ON.format(1) + _sounds(1, 2), True),
        (_sounds(4) + BACK.format(2) + _sounds(2) + BACK.format(4) + _sounds(4, staff=2), False),
        (_sounds(2) + ON.format(2) + BACK.format(2) + _sounds(2) + BOTH, False),
        (_sounds(4) + _sounds(4, kind="chord") + BACK.format(4) + _sounds(4, staff=2), False),
        (_sounds(0, kind="grace") + _sounds(4) + BACK.format(4) + _sounds(4, staff=2), False),
        (_sounds(4) + BACK.format(4) + _sounds(4, staff=2) + _sounds(1, staff=2), True),
    ],
    ids=[
        "both staves full",
        "a staff with nothing",
        "a staff that ends early",
        "a staff silent for a while",
        "a voice that begins late beside one that is full",
        "two voices that fill the bar between them",
        "a chord",
        "a grace note",
        "a staff with too much",
    ],
)
def test_a_bar_holds_when_each_of_its_staves_sounds_from_its_beginning_to_its_end(written, doubt):
    first = FIRST.format(divisions=1, time=TIME).replace("<clef>", "<staves>2</staves><clef>")
    bar = f'<measure number="1">{first}{written}</measure>'
    page = ElementTree.fromstring(f"{HEAD}{bar}</part></score-partwise>")
    assert in_doubt(page) == [doubt]


def _standing(page: ElementTree.Element, *across: int) -> ElementTree.Element:
    """The page with the notes of its first bar seen so far from the left, in the order written."""
    for note, x in zip(page.findall("part/measure")[0].findall("note"), across, strict=True):
        note[0].text = f"imgpos: {x}, 50"
    return page


def _voiced(*notes: tuple[str, int, int] | int) -> ElementTree.Element:
    """A measure of notes, each its name, its staff and its voice; a number is a step back."""
    written = "<measure>"
    for note in notes:
        if isinstance(note, int):
            written += BACK.format(note)
            continue
        step, staff, voice = note
        written += (
            f"<note><pitch><step>{step}</step><octave>4</octave></pitch><duration>2</duration>"
            f"<voice>{voice}</voice><staff>{staff}</staff></note>"
        )
    return ElementTree.fromstring(written + "</measure>")


def test_what_one_voice_holds_twice_at_a_moment_is_told_apart_into_two():
    """homr writes the notes of the lower staff into the upper one's voice, and steps back."""
    measure = _voiced(("C", 1, 1), ("G", 2, 1), 2, ("D", 1, 1), ("E", 1, 1), 6, ("A", 2, 5))
    voices_apart(measure)
    assert [n.findtext("voice") for n in measure.iter("note")] == ["1", "6", "1", "1", "5"]


def test_voices_that_each_go_one_note_after_another_are_left_as_written():
    measure = _voiced(("C", 1, 1), ("D", 1, 1), 4, ("E", 1, 2), ("F", 1, 2), 4, ("G", 2, 5))
    voices_apart(measure)
    assert [n.findtext("voice") for n in measure.iter("note")] == ["1", "1", "2", "2", "5"]


def test_a_bar_put_back_is_one_whose_notes_are_timed_and_told_apart():
    mended, as_read = _page(FULL, FULL), _page(FULL, "CDEF")
    bar = as_read.findall("part/measure")[1]
    bar.insert(2, ElementTree.fromstring(BACK.format(1)))
    bar.remove(bar.findall("note")[-1])  # C, D, a step back, E over the D, in one voice
    put_back(mended, as_read, [1])
    first, second = mended.findall("part/measure")
    assert (first.get(TIMED), second.get(TIMED)) == (None, "yes")
    assert [note.findtext("voice") for note in second.iter("note")] == ["1", "2", "1"]


def test_a_page_without_a_time_signature_is_judged_in_the_metre_it_goes_on_in():
    page = _page(FULL, SHORT, SHORT, FULL, time="")
    assert in_doubt(page, [("4", "4")]) == [False, True, True, False]
    assert in_doubt(page, [("3", "4")]) == [True, False, False, True]
    assert page.find("part/measure/attributes/time") is None, "the page itself is not written on"


def test_a_page_that_prints_its_metre_is_judged_in_it_whatever_the_page_before_ended_in():
    assert in_doubt(_page(FULL, FULL, FULL), [("3", "4")]) == [False, False, False]


def test_a_page_whose_parts_have_not_as_many_bars_each_cannot_be_told_off():
    page = _page(FULL, FULL)
    second = ElementTree.fromstring(ElementTree.tostring(page.find("part")))
    second.remove(second.findall("measure")[1])
    page.append(second)
    assert in_doubt(page) is None


@pytest.mark.parametrize(
    ("mended", "as_read", "stay"),
    [
        ((FULL, SHORT, FULL), (FULL, FULL, FULL), [0, 1, 2]),
        (("GGGG", "AAAA", "BBBB"), (FULL, FULL, FULL), [0, 1, 2]),
        ((FULL, FULL, FULL), (FULL, SHORT, FULL), [0, 2]),
        ((FULL, SHORT, FULL), (FULL, OVER, FULL), [0, 1, 2]),
        ((FULL, SHORT, FULL), (FULL, NONE, FULL), [0, 2]),
        ((FULL, SHORT, FULL), (FULL, FULL), []),
    ],
    ids=[
        "the mending breaks a bar",
        "the mending reads other notes",
        "the mending holds where homr does not",
        "neither holds",
        "homr read nothing",
        "not the same bars",
    ],
)
def test_the_bars_that_hold_as_read_stay_and_the_mended_are_taken_where_they_hold(
    mended, as_read, stay
):
    assert staying(_page(*mended), _page(*as_read)) == stay


def test_bars_numbered_otherwise_are_not_lined_up():
    mended = _page(FULL, SHORT, FULL)
    as_read = _page(FULL, FULL, FULL, numbers=("1", "3", "4"))
    assert staying(mended, as_read) == []


def test_a_bar_put_back_holds_what_was_read_and_the_others_what_was_mended():
    mended, as_read = _page("EEEE", SHORT, "GGGG"), _page(FULL, "DDDD", FULL)
    as_read.findall("part/measure")[1].set("width", "120")
    put_back(mended, as_read, [1])
    assert _steps(mended) == ["EEEE", "DDDD", "GGGG"]
    assert mended.findall("part/measure")[1].get("width") == "120"
    assert in_doubt(mended) == [False, False, False]


def test_each_bar_says_the_divisions_it_is_written_in_where_they_change():
    mended, as_read = _page(FULL, SHORT, FULL, FULL, divisions=4), _page(FULL, FULL, FULL, FULL)
    put_back(mended, as_read, [1])
    said = [bar.findtext("attributes/divisions") for bar in mended.iter("measure")]
    assert said == ["4", "1", "4", None]
    assert in_doubt(mended) == [False, False, False, False]


def test_bars_of_the_same_divisions_say_nothing_new():
    mended, as_read = _page(FULL, SHORT, FULL), _page(FULL, FULL, FULL)
    put_back(mended, as_read, [1])
    said = [bar.find("attributes") is not None for bar in mended.iter("measure")]
    assert said == [True, False, False]


def _with_a_chord(page: ElementTree.Element, bar: int) -> ElementTree.Element:
    """The page, the first note of a bar one of a chord: the bar is as long as it was."""
    measure = page.findall("part/measure")[bar]
    first = measure.find("note")
    other = ElementTree.fromstring(ElementTree.tostring(first))
    other.find("pitch/step").text = "A"
    other.insert(0, ElementTree.Element("chord"))
    measure.insert(list(measure).index(first) + 1, other)
    return page


def test_a_bar_that_holds_with_fewer_notes_than_the_mending_shows_is_taken_as_mended():
    """A note of a chord passed over leaves the bar as long as it was: the law does not see it."""
    mended, as_read = _with_a_chord(_page(FULL, FULL, FULL), 1), _page(FULL, FULL, FULL)
    assert staying(mended, as_read) == [0, 2]
    assert staying(as_read, mended) == [0, 1, 2], "more notes read than mended is no lack"


def test_a_bar_with_fewer_notes_stays_as_read_where_the_mended_one_does_not_hold():
    mended, as_read = _with_a_chord(_page(FULL, OVER, FULL), 1), _page(FULL, FULL, FULL)
    assert staying(mended, as_read) == [0, 1, 2]


def _signed(page: ElementTree.Element, sign: str, line: int, fifths: int) -> ElementTree.Element:
    """The page under another clef and key signature."""
    attributes = page.find("part/measure/attributes")
    attributes.find("clef/sign").text, attributes.find("clef/line").text = sign, str(line)
    attributes.find("key/fifths").text = str(fifths)
    return page


def test_a_clef_within_a_bar_holds_from_where_it_stands_not_from_where_it_is_written():
    """homr writes the upper staff first: the lower one's notes left of the clef come after it."""

    def note(x: int, staff: int) -> str:
        return (
            f"<note><!--imgpos: {x}, {50 * staff}--><pitch><step>E</step><octave>4</octave>"
            f"</pitch><duration>1</duration><staff>{staff}</staff></note>"
        )

    clefs = "".join(
        f'<clef number="{staff}"><sign>G</sign><line>2</line></clef>' for staff in (1, 2)
    )
    change = '<attributes><clef number="2"><sign>F</sign><line>4</line></clef></attributes>'
    written = (
        f"{HEAD}<measure><attributes><divisions>1</divisions>{TIME}<staves>2</staves>{clefs}"
        f"</attributes>{note(0, 1)}{note(100, 1)}{change}{note(200, 1)}{note(300, 1)}"
        f"{BACK.format(4)}{''.join(note(x, 2) for x in (0, 100, 200, 300))}"
        "</measure></part></score-partwise>"
    )
    comments = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    mended = ElementTree.fromstring(written, comments)
    comments = ElementTree.XMLParser(target=ElementTree.TreeBuilder(insert_comments=True))
    put_back(mended, ElementTree.fromstring(written, comments), [0])
    assert _names(mended) == [["E4"] * 8], "read under the clefs that are printed, as it was"


def _names(page: ElementTree.Element) -> list[list[str]]:
    """The notes of each bar of a page, each with its sharp or flat and its octave."""
    return [
        [
            note.findtext("pitch/step", "")
            + {"1": "#", "-1": "b"}.get(note.findtext("pitch/alter", ""), "")
            + note.findtext("pitch/octave", "")
            for note in bar.iter("note")
        ]
        for bar in page.iter("measure")
    ]


def test_a_bar_that_stays_is_spelt_in_the_clef_and_key_the_mending_settled():
    """The lengths of a bar read under a clef that is not printed hold as well as any."""
    mended, as_read = _signed(_page(SHORT, SHORT), "F", 4, 1), _page(FULL, FULL)
    put_back(mended, as_read, [0, 1])
    assert _names(mended) == [["E2", "F#2", "G2", "A2"]] * 2, "each as high as homr saw it"
    signs = mended.findall("part/measure/attributes/clef")
    assert [(sign.findtext("sign"), sign.findtext("line")) for sign in signs] == [("F", "4")]
    assert [key.findtext("fifths") for key in mended.iter("key")] == ["1"]


def test_the_signs_of_a_bar_that_stays_come_before_the_wait_of_a_voice_that_begins_late():
    mended, as_read = _signed(_page(FULL, FULL), "F", 4, 1), _page("DEF", FULL)
    bar = as_read.find("part/measure")
    bar.insert(1, ElementTree.fromstring(ON.format(1)))
    put_back(mended, as_read, [0, 1])
    kept = mended.find("part/measure")
    order = [child.tag for child in kept]
    assert order.index("forward") > max(at for at, tag in enumerate(order) if tag == "attributes")
    assert kept.find("attributes/key") is not None


def test_a_sharp_written_at_a_note_stays_with_it_and_holds_to_the_end_of_its_bar():
    mended, as_read = _signed(_page(SHORT, SHORT), "F", 4, 0), _page("DDDD", "DDDD")
    second = as_read.findall("part/measure")[0].findall("note")[1]
    ElementTree.SubElement(second.find("pitch"), "alter").text = "1"
    ElementTree.SubElement(second, "accidental").text = "sharp"
    put_back(mended, as_read, [0, 1])
    assert _names(mended) == [["F2", "F#2", "F#2", "F#2"], ["F2"] * 4]


def test_a_bar_read_under_the_clef_that_is_printed_keeps_its_notes_as_they_were_read():
    mended, as_read = _page(SHORT, SHORT), _page(FULL, FULL)
    put_back(mended, as_read, [0, 1])
    assert _names(mended) == [["C4", "D4", "E4", "F4"]] * 2


def test_a_time_signature_is_not_brought_back_by_a_bar_that_stays():
    mended, as_read = _page(FULL, FULL, time=""), _page(FULL, FULL)
    put_back(mended, as_read, [0, 1])
    assert mended.find(".//time") is None


@pytest.mark.parametrize("kind", ["slur", "tied"])
def test_what_homr_drew_out_of_a_bar_that_stays_ends_where_it_saw_it_in_the_mended_one(kind):
    """The mended bar has a note less: the end is on the note standing where homr saw it."""
    mended, as_read = _page(FULL, "DEF"), _page(FULL, "FDEF")
    notes = mended.findall("part/measure")[1].findall("note")
    for note, place in zip(notes, (100, 200, 300), strict=True):
        note[0].text = f"imgpos: {1000 + place}, 50"
    _mark(as_read, 0, 3, kind, "start")
    _mark(as_read, 1, 3, kind, "stop")
    put_back(mended, as_read, [0])
    assert _marks(mended, kind) == [(0, 3, "start"), (1, 2, "stop")]
    assert (notes[2].find("tie") is not None) == (kind == "tied")


def test_a_tie_out_of_a_bar_that_stays_is_dropped_where_the_mended_bar_has_no_such_note():
    mended, as_read = _page(FULL, "GGGG"), _page(FULL, "FDEF")
    _mark(as_read, 0, 3, "tied", "start")
    _mark(as_read, 1, 0, "tied", "stop")
    put_back(mended, as_read, [0])
    assert _marks(mended, "tied") == []


@pytest.mark.parametrize("kind", ["slur", "tied"])
def test_what_the_mending_alone_draws_into_a_bar_that_stays_is_not_begun_in_its_own(kind):
    mended, as_read = _page("FDEF", "FDEF", FULL), _page("FDEF", FULL, FULL)
    _mark(mended, 0, 3, kind, "start")
    _mark(mended, 1, 0, kind, "stop")
    _mark(mended, 0, 1, kind, "start")
    _mark(mended, 0, 2, kind, "stop")
    put_back(mended, as_read, [1])
    assert _marks(mended, kind) == [(0, 1, "start"), (0, 2, "stop")]


def _written(page: ElementTree.Element, tmp_path: Any) -> Any:
    file = tmp_path / "page.musicxml"
    file.write_bytes(ElementTree.tostring(page, encoding="utf-8"))
    return file


def test_a_page_written_keeps_the_bar_that_holds_as_read(tmp_path):
    file = _written(_page(FULL, SHORT, FULL), tmp_path)
    found = omr_worker.PageFound(as_read=_page(FULL, "DDDD", FULL))
    omr_worker._write_found(found, file, io.StringIO())
    assert _steps(ElementTree.parse(file).getroot()) == [FULL, "DDDD", FULL]
    assert found.as_read is None, "a page is asked once"


def test_a_page_written_goes_on_in_the_metre_of_the_page_before(tmp_path):
    file = _written(_page(SHORT, SHORT, SHORT, SHORT, time=""), tmp_path)
    as_read = _page("GABC", "GAB", "GAB", "GABC", time="")
    found = omr_worker.PageFound(as_read=as_read, began_in=[("3", "4")])
    omr_worker._write_found(found, file, io.StringIO())
    assert _steps(ElementTree.parse(file).getroot()) == [SHORT, "GAB", "GAB", SHORT]


def test_a_metre_homr_worked_out_from_a_bar_does_not_say_that_it_holds(tmp_path):
    worked_out = '<time print-object="no"><beats>{}</beats><beat-type>4</beat-type></time>'
    file = _written(_page(SHORT, SHORT, SHORT, time=worked_out.format(3)), tmp_path)
    as_read = _page("GABC", SHORT, SHORT, time=worked_out.format(4))
    found = omr_worker.PageFound(as_read=as_read, began_in=[("3", "4")])
    omr_worker._write_found(found, file, io.StringIO())
    assert _steps(ElementTree.parse(file).getroot()) == [SHORT, SHORT, SHORT]


def test_without_the_page_as_read_the_bars_stay_as_mended(tmp_path):
    file = _written(_page(FULL, SHORT, FULL), tmp_path)
    omr_worker._write_found(omr_worker.PageFound(), file, io.StringIO())
    assert _steps(ElementTree.parse(file).getroot()) == [FULL, SHORT, FULL]


def test_where_notes_ring_over_the_bar_lines_every_bar_is_as_mended(tmp_path):
    file = _written(_page(FULL, SHORT, FULL), tmp_path)
    found = omr_worker.PageFound(as_read=_page(FULL, "DDDD", FULL), open=[[1.0]])
    omr_worker._write_found(found, file, io.StringIO())
    assert _steps(ElementTree.parse(file).getroot()) == [FULL, SHORT, FULL]


def test_a_bar_that_stays_keeps_what_homr_does_not_read_and_nothing_that_mends(
    monkeypatch, tmp_path
):
    def changes(_score: Any, _found: Any) -> Any:
        def say(word: str) -> Any:
            def write(score: ElementTree.Element) -> None:
                for bar in score.iter("measure"):
                    ElementTree.SubElement(bar, "direction").text = word

            return write

        return [(what, say(what)) for what in ("words", "beams", "bars as timed", *FOLLOWED)]

    monkeypatch.setattr(omr_worker, "_changes_in", changes)
    file = _written(_page(FULL, SHORT, FULL), tmp_path)
    found = omr_worker.PageFound(as_read=_page(FULL, "DDDD", FULL))
    omr_worker._write_found(found, file, io.StringIO())
    page = ElementTree.parse(file).getroot()
    assert _steps(page) == [FULL, "DDDD", FULL]
    said = [[each.text for each in bar.iter("direction")] for bar in page.iter("measure")]
    assert said == [["words"]] * 3


def test_a_note_homr_read_says_the_place_of_the_head_found_within_a_staff_space_of_it():
    mended, as_read = _page(FULL), _page(FULL)
    _standing(as_read, 4, 93, 215, 300)
    rest = as_read.findall("part/measure/note")[3]
    rest.remove(rest.find("pitch"))
    ElementTree.SubElement(rest, "rest")
    rest[0].text = "imgpos: 296, 50"
    at_heads(as_read, mended, 10.0)
    seen = [place for _note, place in omr_worker._notes_seen(as_read)]
    assert seen == [(0.0, 50.0), (100.0, 50.0), (215.0, 50.0), (296.0, 50.0)]


def test_what_is_added_to_the_page_as_read_is_placed_by_the_heads_of_its_notes(
    monkeypatch, tmp_path
):
    places = []

    def changes(_score: Any, _found: Any) -> Any:
        return [("fingerings", lambda score: places.append(omr_worker._notes_seen(score)[0][1]))]

    monkeypatch.setattr(omr_worker, "_changes_in", changes)
    file = _written(_page(FULL), tmp_path)
    as_read = _standing(_page(FULL), 6, 100, 200, 300)
    omr_worker._write_found(omr_worker.PageFound(as_read=as_read, space=10.0), file, io.StringIO())
    assert places == [(0.0, 50.0), (0.0, 50.0)], "the mended page's, then the page's as read"


FOLLOWED = ("articulations", "staccato", "ties", "slurs")
"""Signs and curves, which homr reads itself: ours mend its own, and a bar that stays has its."""


def _curved(page: ElementTree.Element, kind: str, *ends: tuple[int, int]) -> ElementTree.Element:
    """The page with a slur or a tie from one note to another, each its bar and its place."""
    for (bar, note), end in zip(ends, ("start", "stop"), strict=True):
        _mark(page, bar, note, kind, end)
    return page


def test_a_tie_found_on_the_page_is_written_in_a_bar_that_stays_for_the_slur_homr_read():
    mended = _curved(_page("CCEF", FULL), "tied", (0, 0), (0, 1))
    as_read = _curved(_page("CCEF", FULL), "slur", (0, 0), (0, 1))
    put_back(mended, as_read, [0, 1])
    assert _marks(mended, "slur") == []
    assert _marks(mended, "tied") == [(0, 0, "start"), (0, 1, "stop")]


def test_a_slur_that_goes_on_from_two_tied_notes_stays_beside_their_tie():
    mended = _curved(_page("CCEF", FULL), "tied", (0, 0), (0, 1))
    as_read = _curved(_page("CCEF", FULL), "slur", (0, 0), (0, 3))
    put_back(mended, as_read, [0, 1])
    assert _marks(mended, "slur") == [(0, 0, "start"), (0, 3, "stop")]
    assert _marks(mended, "tied") == [(0, 0, "start"), (0, 1, "stop")]


@pytest.mark.parametrize("stay", [[0], [1], [0, 1]])
def test_a_tie_found_over_a_bar_line_is_written_whichever_of_its_bars_stay(stay):
    """The note tied to sounds as the first: its sharp is not printed again."""
    mended, as_read = (_page("CDEF", "FDEC") for _ in range(2))
    for page in (mended, as_read):
        ElementTree.SubElement(page.findall(".//pitch")[3], "alter").text = "1"
    ElementTree.SubElement(mended.findall(".//pitch")[4], "alter").text = "1"
    put_back(_curved(mended, "tied", (0, 3), (1, 0)), as_read, stay)
    assert _marks(mended, "tied") == [(0, 3, "start"), (1, 0, "stop")]
    assert [pitch.findtext("alter") for pitch in mended.iter("pitch")][3:5] == ["1", "1"]


def test_a_slur_followed_on_the_page_where_homr_read_none_is_drawn_in_a_bar_that_stays():
    mended = _curved(_curved(_page(FULL, FULL), "slur", (0, 0), (0, 1)), "slur", (1, 1), (1, 3))
    as_read = _curved(_page(FULL, FULL), "slur", (0, 1), (0, 3))
    put_back(mended, as_read, [0, 1])
    marks = _marks(mended, "slur")
    assert marks == [(0, 1, "start"), (0, 3, "stop"), (1, 1, "start"), (1, 3, "stop")]
    numbers = [mark.get("number") for mark in mended.iter("slur")]
    assert numbers == ["1", "1", "1", "1"], "one after another, they may share a number"


def test_a_slur_drawn_under_one_homr_read_has_a_number_of_its_own():
    mended = _curved(_page(FULL, FULL), "slur", (0, 1), (0, 2))
    as_read = _curved(_page(FULL, FULL), "slur", (0, 0), (0, 3))
    put_back(mended, as_read, [0, 1])
    numbers = [mark.get("number") for mark in mended.findall("part/measure")[0].iter("slur")]
    assert numbers == ["1", "2", "2", "1"]


def _dotted(page: ElementTree.Element, bar: int, note: int, sign: str) -> ElementTree.Element:
    """The page with a sign over a note."""
    at = page.findall("part/measure")[bar].findall("note")[note]
    notations = ElementTree.SubElement(at, "notations")
    ElementTree.SubElement(ElementTree.SubElement(notations, "articulations"), sign)
    return page


def test_the_signs_over_the_notes_of_a_bar_that_stays_are_those_homr_read():
    mended = _dotted(_dotted(_page(FULL, FULL), 0, 0, "staccato"), 0, 2, "staccato")
    as_read = _dotted(_page(FULL, FULL), 0, 2, "accent")
    put_back(mended, as_read, [0, 1])
    signs = [
        [sign.tag for sign in note.iterfind("notations/articulations/*")]
        for note in mended.findall("part/measure")[0].iter("note")
    ]
    assert signs == [[], [], ["accent"], []]


def test_a_tuplet_of_a_bar_that_stays_is_marked_where_the_page_prints_its_figure(
    monkeypatch, tmp_path
):
    asked = []

    def mark(score: ElementTree.Element, figured: Any, digits: Any, space: float, seen: Any):
        asked.append((figured, digits, space))
        for note, _where in seen(score):
            ElementTree.SubElement(note, "looked-at")

    monkeypatch.setattr(omr_worker, "write_tuplets_read", mark)
    file = _written(_page(FULL, SHORT), tmp_path)
    digits = [Line("3", 90.0, 10.0, 110.0, 30.0, 1.0)]
    figured = [Figured(3, frozenset({(0, 50)}), (100.0, 20.0))]
    found = omr_worker.PageFound(
        as_read=_page("GGGG", "GGGG"), figures=digits, figured=figured, space=10.0
    )
    omr_worker._write_found(found, file, io.StringIO())
    page = ElementTree.parse(file).getroot()
    assert _steps(page) == ["GGGG", "GGGG"]
    assert all(note.find("looked-at") is not None for note in page.iter("note"))
    assert asked == [(figured, digits, 10.0)]


def _triplet(page: ElementTree.Element, first: int = 0) -> ElementTree.Element:
    """The page, three notes of its first bar a triplet with its figure shown, as homr writes."""
    notes = page.findall("part/measure")[0].findall("note")[first : first + 3]
    for note in notes:
        modification = ElementTree.SubElement(note, "time-modification")
        ElementTree.SubElement(modification, "actual-notes").text = "3"
        ElementTree.SubElement(modification, "normal-notes").text = "2"
    for note, end in ((notes[0], "start"), (notes[2], "stop")):
        ElementTree.SubElement(ElementTree.SubElement(note, "notations"), "tuplet", type=end)
    return page


def _figures(page: ElementTree.Element) -> list[tuple[str, bool]]:
    """The tuplets of a page: the number of each and whether its figure is to be seen."""
    return [
        (note.findtext("time-modification/actual-notes", ""), mark.get("show-number") != "none")
        for note in page.iter("note")
        for mark in note.iterfind("notations/tuplet")
        if mark.get("type") == "start"
    ]


def test_the_notes_under_a_figure_are_one_tuplet_of_its_number_in_a_bar_as_homr_read_it():
    """Six under a 6 are two of three to homr; and it sees a note a little beside its head."""
    page = _triplet(_triplet(_page("CDEFGA", FULL)), first=3)
    heads = frozenset({(3, 52), (98, 47), (200, 50), (304, 55), (400, 50), (495, 50)})
    write_tuplets_read(page, [Figured(6, heads, (250.0, 20.0))], [], 10.0, omr_worker._notes_seen)
    assert _figures(page) == [("6", True)]


def test_a_head_farther_than_a_staff_space_from_a_note_is_not_that_note():
    page = _triplet(_page(FULL, FULL))
    heads = frozenset({(0, 65), (100, 65), (200, 65)})
    write_tuplets_read(page, [Figured(3, heads, (100.0, 90.0))], [], 10.0, omr_worker._notes_seen)
    assert _figures(page) == [("3", False)]


@pytest.mark.parametrize(
    ("digit", "shown"),
    [
        (Line("3", 90.0, 10.0, 110.0, 30.0, 1.0), True),
        (Line("3", 90.0, 70.0, 110.0, 90.0, 1.0), True),
        (Line("2", 90.0, 10.0, 110.0, 30.0, 1.0), False),
        (Line("3", 390.0, 10.0, 410.0, 30.0, 1.0), False),
        (Line("3", 90.0, 300.0, 110.0, 320.0, 1.0), False),
    ],
    ids=["over it", "under it", "another number", "beside it", "on another line of music"],
)
def test_a_tuplet_homr_read_shows_its_figure_only_where_the_page_prints_one_by_it(digit, shown):
    page = _triplet(_page(FULL, FULL))
    write_tuplets_read(page, [], [digit], 10.0, omr_worker._notes_seen)
    assert _figures(page) == [("3", shown)]
    assert len(list(page.iter("time-modification"))) == 3, "the notes are as they were read"


def test_what_breaks_in_keeping_a_bar_is_told_and_the_page_stays_as_mended(monkeypatch, tmp_path):
    def breaks(*_whatever: Any) -> Any:
        raise ValueError("no")

    monkeypatch.setattr(omr_worker, "staying", breaks)
    file = _written(_page(FULL, SHORT, FULL), tmp_path)
    told = io.StringIO()
    omr_worker._write_found(omr_worker.PageFound(as_read=_page(FULL, FULL, FULL)), file, told)
    assert _steps(ElementTree.parse(file).getroot()) == [FULL, SHORT, FULL]
    assert told.getvalue() == "left out : bars not kept as read: no\n"


def test_the_page_is_kept_as_homr_writes_it_from_the_symbols_it_read():
    generator = pytest.importorskip("homr.music_xml_generator")
    vocabulary = pytest.importorskip("homr.transformer.vocabulary")
    writer = SimpleNamespace(generate_xml=generator.generate_xml)
    bar = ["note_4"] * 4 + ["barline"]
    voice = [
        vocabulary.EncodedSymbol(rhythm, "F4", position="upper")
        for rhythm in ["clef_G2", "timeSignature4/4", *bar, *bar, *bar]
    ]
    found = {0: omr_worker.PageFound()}

    def mend(voices: Any) -> Any:
        found[0].as_read = [list(each) for each in voices]
        return [each[:7] + each[8:] for each in voices]  # the second bar loses a note

    with omr_worker._patched(*omr_worker._writing_patches(writer, mend, {"page": 0}, found)):
        score = writer.generate_xml(generator.XmlGeneratorArguments(), [voice], "")
    as_read = found[0].as_read
    assert [len(bar.findall("note")) for bar in score.iter("measure")] == [4, 3, 4]
    assert [len(bar.findall("note")) for bar in as_read.iter("measure")] == [4, 4, 4]
    assert staying(score, as_read) == [0, 1, 2]
