"""Bars written as their columns time them: each note when it begins, in the voice it is in."""

from __future__ import annotations

import io
from fractions import Fraction
from xml.etree import ElementTree

import pytest

from euterpes import omr_worker
from euterpes.core.importers.musicxml import TIMED
from euterpes.core.reading.lanes import Gap, Lane
from euterpes.core.reading.notes import Chord
from euterpes.core.reading.page import Box, Glyph
from euterpes.core.reading.timing import Bar
from euterpes.omr_timing import TimedBar, TimedChord, as_timed, write_timed

HALF, QUARTER, EIGHTH, THIRTY_SECOND = 1, 2, 3, 5


def _chord(
    value: int, *, rest: bool = False, dots: int = 0, stem: int = 0, ratio=None, opens=False
) -> Chord:
    sign = Glyph("rests", Box(0.0, 0.0, 1.0, 1.0), 0.0, 0.0, 20.0, "")
    return Chord(0.0, 0, (), sign if rest else None, value, dots, stem, ratio=ratio, opens=opens)


def _timed(onset: str, chord: Chord, *places: tuple[int, int]) -> TimedChord:
    return TimedChord(places, Fraction(onset), chord.length, chord)


def _note(x: int, y: int, *more: str, duration: int = 4) -> str:
    """A note of homr's at a place, a quarter in its first voice as far as homr can tell."""
    return (
        f'<note default-x="{x}" default-y="{y}">{"".join(more)}<pitch><step>C</step>'
        f"<octave>4</octave></pitch><duration>{duration}</duration><voice>1</voice>"
        "<type>quarter</type></note>"
    )


def _score(*measures: str) -> ElementTree.Element:
    """A part of these measures, four divisions to the quarter."""
    first = "<attributes><divisions>4</divisions></attributes>"
    inside = "".join(
        f"<measure>{'' if at else first}{measure}</measure>" for at, measure in enumerate(measures)
    )
    return ElementTree.fromstring(f"<score><part>{inside}</part></score>")


def _seen(score: ElementTree.Element) -> list[tuple[ElementTree.Element, tuple[float, float]]]:
    return [
        (note, (float(note.get("default-x", 0)), float(note.get("default-y", 0))))
        for note in score.iter("note")
        if note.get("default-x")
    ]


def _told(score: ElementTree.Element, measure: int = 0) -> list[str]:
    """A measure in order: each note by its place, voice, length and type; each other by name."""
    told = []
    for child in score.findall("part/measure")[measure]:
        if child.tag == "note":
            plus = "+" if child.find("chord") is not None else ""
            dots = "." * len(child.findall("dot"))
            told.append(
                f"{plus}{child.get('default-x')} v{child.findtext('voice')}"
                f" {child.findtext('duration')} {child.findtext('type')}{dots}"
            )
        elif child.tag in ("backup", "forward"):
            told.append(f"{child.tag} {child.findtext('duration')}")
        else:
            told.append(child.tag)
    return told


def test_each_voice_is_written_by_itself_each_note_when_it_begins():
    """A third voice too, that begins late, and one of the lower staff."""
    score = _score(_note(10, 1), _note(10, 2) + _note(30, 3) + _note(20, 1) + _note(10, 9))
    quarter, half = _chord(QUARTER), _chord(HALF)
    bar = TimedBar(
        (
            (0, (_timed("0", quarter, (10, 1)), _timed("1/4", quarter, (20, 1)))),
            (0, (_timed("0", half, (10, 2)),)),
            (0, (_timed("3/8", _chord(EIGHTH), (30, 3)),)),
            (1, (_timed("0", half, (10, 9)),)),
        )
    )
    measure = _score("".join(_note(*at) for at in ((10, 1), (10, 2), (30, 3), (20, 1), (10, 9))))
    write_timed(measure, [bar], _seen)
    assert _told(measure) == [
        "attributes",
        *("10 v1 4 quarter", "20 v1 4 quarter", "backup 8"),
        *("10 v2 8 half", "backup 2"),
        *("30 v3 2 eighth", "backup 8"),
        "10 v5 8 half",
    ]
    before = _told(score, 1)
    write_timed(score, [bar], _seen)
    assert _told(score)[1:] == ["10 v1 4 quarter"]  # not all of the bar is there
    assert _told(score, 1) == before  # nor there


def test_the_divisions_are_made_fine_enough_in_the_whole_part():
    score = _score(_note(10, 1), _note(10, 5))
    third = _chord(EIGHTH, ratio=(3, 2), opens=True)
    write_timed(score, [TimedBar(((0, (_timed("0", third, (10, 5)),)),))], _seen)
    assert score.findtext("part/measure/attributes/divisions") == "12"
    assert _told(score)[1:] == ["10 v1 12 quarter"]
    assert _told(score, 1) == ["10 v1 4 eighth"]
    note = score.findall("part/measure")[1].find("note")
    assert note.findtext("time-modification/actual-notes") == "3"
    assert [each.get("type") for each in note.iter("tuplet")] == ["start"]


def test_a_note_has_its_type_dots_and_stem_as_timed_where_musicxml_wants_them():
    score = _score(_note(10, 1, duration=9))
    chord = _chord(THIRTY_SECOND, dots=1, stem=-1)
    write_timed(score, [TimedBar(((0, (_timed("0", chord, (10, 1)),)),))], _seen)
    (note,) = score.iter("note")
    assert [child.tag for child in note] == [*("pitch", "duration", "voice", "type", "dot", "stem")]
    assert (note.findtext("type"), note.findtext("stem")) == ("32nd", "down")


def test_the_notes_of_a_chord_stay_one_and_a_rest_a_rest():
    score = _score(_note(10, 1) + _note(10, 2) + _note(20, 1).replace("pitch", "rest"))
    bar = TimedBar(
        (
            (
                0,
                (
                    _timed("0", _chord(QUARTER), (10, 2), (10, 1)),
                    _timed("1/4", _chord(QUARTER, rest=True), (20, 1)),
                ),
            ),
        )
    )
    write_timed(score, [bar], _seen)
    assert _told(score)[1:] == ["10 v1 4 quarter", "+10 v1 4 quarter", "20 v1 4 quarter"]


def test_a_rest_and_a_note_seen_at_one_place_are_each_what_they_are():
    score = _score(_note(10, 1).replace("pitch", "rest") + _note(10, 1))
    note, rest = _chord(QUARTER), _chord(EIGHTH, rest=True)
    bar = TimedBar(((0, (_timed("0", note, (10, 1)),)), (0, (_timed("1/4", rest, (10, 1)),))))
    write_timed(score, [bar], _seen)
    assert _told(score)[1:] == ["10 v1 4 quarter", "10 v2 2 eighth"]
    assert [each.find("rest") is None for each in score.iter("note")] == [True, False]


def test_a_measure_is_the_timed_bar_that_most_of_its_notes_are_of():
    """The recogniser sees a note of one bar where one of another stands now and then."""
    score = _score(_note(20, 1) + _note(30, 1))
    quarter, half = _chord(QUARTER), _chord(HALF)
    other = _timed("0", quarter, (10, 1)), _timed("1/4", quarter, (20, 1))
    own = _timed("0", half, (20, 1)), _timed("1/2", half, (30, 1))
    write_timed(score, [TimedBar(((0, other),)), TimedBar(((0, own),))], _seen)
    assert _told(score)[1:] == ["20 v1 8 half", "30 v1 8 half"]


def test_a_timed_measure_says_so():
    score = _score(_note(10, 1), _note(20, 1))
    write_timed(score, [TimedBar(((0, (_timed("0", _chord(QUARTER), (20, 1)),)),))], _seen)
    assert [each.get(TIMED) for each in score.iter("measure")] == [None, "yes"]


def test_what_stands_before_a_note_goes_with_it():
    """A clef, a word and a grace note; what tells of the measure stays first."""
    grace = '<note default-x="25"><grace/></note>'
    measure = (
        _note(10, 1) + "<direction/>" + grace + _note(30, 1) + "<backup/>" + _note(10, 2) + "<bar/>"
    )
    score = _score(measure)
    quarter = _chord(QUARTER)
    bar = TimedBar(
        (
            (0, (_timed("0", _chord(HALF), (10, 2)),)),
            (0, (_timed("0", quarter, (10, 1)), _timed("1/4", quarter, (30, 1)))),
        )
    )
    write_timed(score, [bar], _seen)
    assert _told(score) == [
        *("attributes", "10 v1 8 half", "backup 8", "10 v2 4 quarter"),
        *("direction", "25 vNone None None", "30 v2 4 quarter", "bar"),
    ]


@pytest.mark.parametrize("other", ["<note><rest/><duration>4</duration></note>", _note(30, 1)])
def test_a_measure_with_a_note_that_is_not_of_the_timed_bar_is_left_alone(other):
    """One not seen on the page, or one seen where the bar has none."""
    score = _score(_note(10, 1) + other)
    before = _told(score)
    write_timed(score, [TimedBar(((0, (_timed("0", _chord(HALF), (10, 1)),)),))], _seen)
    assert _told(score) == before


def test_a_voice_goes_on_after_what_is_not_printed_and_a_bars_rest_lasts_as_long_as_the_bar():
    eighth, rest = _chord(EIGHTH), _chord(0, rest=True)
    gap = Gap(Fraction(1, 8))
    lanes = [
        Lane([(0, eighth), (1, eighth)], [[gap], [gap, gap], []]),
        Lane([(2, rest)], [[], []]),
    ]
    timed = as_timed(Bar([[], lanes], Fraction(3, 4), 0.0), [((1, 1),), ((2, 1),), ((3, 1),)])
    assert [
        (staff, [(chord.places[0][0], str(chord.onset), str(chord.length)) for chord in voice])
        for staff, voice in timed.voices
    ] == [(1, [(1, "1/8", "1/8"), (2, "1/2", "1/8")]), (1, [(3, "0", "3/4")])]


@pytest.mark.parametrize(("open_staves", "written"), [(False, "8"), (True, "4")])
def test_no_bar_is_by_itself_where_notes_ring_over_the_bar_lines(
    monkeypatch, tmp_path, open_staves, written
):
    monkeypatch.setattr(omr_worker, "_notes_seen", _seen)
    page = tmp_path / "page.musicxml"
    page.write_text(ElementTree.tostring(_score(_note(10, 1)), encoding="unicode"), "utf-8")
    bars = [TimedBar(((0, (_timed("0", _chord(HALF), (10, 1)),)),))]
    omr_worker._write_found(omr_worker.PageFound(timed=bars, open=open_staves), page, io.StringIO())
    assert ElementTree.parse(page).findtext("part/measure/note/duration") == written
