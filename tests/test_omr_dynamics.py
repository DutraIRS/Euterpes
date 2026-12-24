"""The dynamics of a scanned page, each read by itself where its letters are printed."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from xml.etree import ElementTree

import pytest

from euterpes.omr_dynamics import (
    dynamics_among,
    place_dynamics,
    with_dynamics_apart,
    without_dynamics_read,
    write_dynamics,
)
from euterpes.omr_words import Line, Staff, dynamic_of

SPACE = 20.0
UPPER, LOWER = Staff(50, 100, 950, 180), Staff(50, 300, 950, 380)


def _read(text: str, x: float, y: float, score: float = 1.0) -> Line:
    """A text read around a place, as wide as its letters are many."""
    half = 8 * len(text)
    return Line(text, x - half, y - 15, x + half, y + 15, score)


# What is read


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("f", "f"),
        ("mf", "mf"),
        ("sfz7", "sfz"),
        ("p.", "p"),
        ("p>", "p"),
        (" ff ", "ff"),
        ("P", None),  # a quarter rest is read so
        ("sfsf", None),
        ("fine", None),
        ("dolce", None),
        ("5", None),
        ("", None),
    ],
)
def test_a_text_that_is_a_dynamic_and_what_stands_beside_it_says_it(text, said):
    assert dynamic_of(text) == said


def test_only_what_the_reader_is_sure_of_is_a_dynamic():
    read = [_read("f", 100, 240, 0.79), _read("p", 200, 240, 0.8), _read("dolce", 300, 240)]
    assert [line.text for line in dynamics_among(read, SPACE)] == ["p"]


def test_a_dynamic_read_twice_is_there_once_as_it_was_read_surest():
    read = [_read("f", 100, 240, 0.9), _read("mf", 95, 242, 1.0), _read("f", 100, 280)]
    assert [(line.text, line.top) for line in dynamics_among(read, SPACE)] == [
        ("mf", 227),
        ("f", 265),
    ]


@pytest.mark.parametrize(
    ("text", "parts"),
    [
        ("f marcato.", ["f", "marcato."]),
        ("ff pizz.", ["ff", "pizz."]),
        ("sempre pp", ["sempre", "pp"]),
        ("dim. p", ["dim.", "p"]),  # its stop is the word's
        ("Ped. f", ["Ped.", "f"]),
        ("dolce, p", ["dolce", "p"]),
        ("f", ["f"]),
        ("fine", ["fine"]),
        ("a f", ["a f"]),  # no word
        ("first play it all p", ["first play it all p"]),  # a sentence
    ],
)
def test_a_dynamic_beside_a_word_or_two_is_a_line_of_its_own(text, parts):
    assert [line.text for line in with_dynamics_apart([_read(text, 200, 240)])] == parts


@pytest.mark.parametrize(
    ("text", "parts"),
    [
        ("sfzpp", ["sfz", "pp"]),
        ("fmf", ["f", "mf"]),
        ("<sfsf", ["<sf", "sf"]),
        ("ppp", ["ppp"]),
        ("sfp", ["sfp"]),
        ("pmo", ["pmo"]),
    ],
)
def test_two_dynamics_read_as_one_are_two(text, parts):
    line = _read(text, 200, 240)
    assert [each.text for each in with_dynamics_apart([line])] == parts
    if text != "pmo":
        assert len(dynamics_among([line], 8.0)) == len(parts)


@pytest.mark.parametrize(("apart", "parts"), [((12, 0), ["f", "fp"]), ((0, 12), ["ff", "p"])])
def test_letters_that_may_be_two_dynamics_in_two_ways_are_cut_at_the_wider_gap(apart, parts):
    begun = 100, 128 + apart[0], 156 + sum(apart)
    line = Line("ffp", 98, 225, 200, 255, 0.9, places=tuple((x, x + 28) for x in begun))
    assert [each.text for each in with_dynamics_apart([line])] == parts


def test_the_parts_of_a_line_stand_where_their_letters_do():
    places = ((100.0, 110.0), (115.0, 125.0), (150.0, 160.0), (160.0, 170.0), (170.0, 180.0))
    line = Line("ff con", 98, 225, 182, 255, 0.9, places=places)
    first, second = with_dynamics_apart([line])
    assert (first.left, first.right, first.places) == (98, 125, places[:2])
    assert (second.left, second.right, second.places) == (150, 182, places[2:])


# What homr made of it


def _symbol(rhythm: str, *place: float) -> Any:
    return SimpleNamespace(rhythm=rhythm, image_coordinates=place or None)


def test_what_homr_read_beside_a_dynamic_gives_way_to_it():
    voice = [
        _symbol("dynamic_f", 90, 250),
        _symbol("note_4", 100, 240),
        _symbol("dynamic_ff", 130, 230),
        _symbol("dynamic_p", 500, 240),
        _symbol("dynamic_p", 100, 440),
        _symbol("dynamic_mp"),
    ]
    out = without_dynamics_read(voice, [_read("mf", 100, 240)], SPACE)
    assert [each.rhythm for each in out] == ["note_4", "dynamic_p", "dynamic_p", "dynamic_mp"]


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("note_8 dynamic note_4", "note_8 note_4"),
        ("note_8 chord dynamic note_4", "note_8 note_4"),
        ("note_8 dynamic chord note_4", "note_8 note_4"),
        ("note_8 chord dynamic chord note_4", "note_8 chord note_4"),
        ("barline dynamic chord dynamic note_4 chord rest_4", "barline note_4 chord rest_4"),
    ],
)
def test_the_notes_about_a_dynamic_given_up_begin_as_they_did(before, after):
    voice = [_symbol(each, 100, 240) for each in before.split()]
    out = without_dynamics_read(voice, [_read("mf", 100, 240)], SPACE)
    assert " ".join(each.rhythm for each in out) == after


# Where it is written


def _placed(
    *dynamics: Line, notes: list[tuple[float, float]]
) -> list[tuple[str, tuple[float, float], bool]]:
    placed = place_dynamics(dynamics, [[UPPER, LOWER]], notes, SPACE)
    return [(line.text, notes[at], above) for line, at, above in placed]


def test_a_dynamic_is_at_the_note_it_is_printed_under_or_over():
    notes = [(100.0, 140.0), (200.0, 140.0), (100.0, 340.0), (200.0, 340.0)]
    assert _placed(_read("f", 190, 220), notes=notes) == [("f", (200, 140), False)]
    assert _placed(_read("p", 104, 70), notes=notes) == [("p", (100, 140), True)]
    assert _placed(_read("p", 104, 420), notes=notes) == [("p", (100, 340), False)]


def test_between_two_staves_it_may_be_at_a_note_of_the_lower_one():
    notes = [(100.0, 140.0), (300.0, 140.0), (200.0, 340.0)]
    assert _placed(_read("f", 195, 240), notes=notes) == [("f", (200, 340), True)]
    notes[2] = (190.0, 340.0)  # nearer by less than a space than the upper one's
    assert _placed(_read("f", 150, 240), notes=[*notes, (105.0, 140.0)])[0][1] == (105, 140)


def test_two_dynamics_are_not_at_one_note():
    notes = [(100.0, 140.0), (200.0, 140.0)]
    placed = _placed(_read("f", 100, 240), _read("p", 145, 240), notes=notes)
    assert placed == [("f", (100, 140), False), ("p", (200, 140), False)]


def test_a_dynamic_on_a_page_with_no_note_or_no_staff_is_left_out():
    assert _placed(_read("f", 100, 240), notes=[]) == []
    assert place_dynamics([_read("f", 100, 240)], [], [(100, 140)], SPACE) == []


def test_a_dynamic_is_written_just_before_its_note():
    score = ElementTree.fromstring(
        "<score-partwise><part><measure><note/><note><staff>1</staff></note></measure></part>"
        "</score-partwise>"
    )
    write_dynamics([(list(score.iter("note"))[1], "sfz", True)], score)
    _note, direction, _second = score.find("part/measure")
    assert direction.get("placement") == "above"
    assert direction.findtext("direction-type/dynamics/other-dynamics") == "sfz"


def test_a_dynamic_says_where_it_stands_when_it_is_known():
    score = ElementTree.fromstring(
        "<score-partwise><part><measure><note/><note/></measure></part></score-partwise>"
    )
    placed = [(note, "p", False) for note in score.iter("note")]
    write_dynamics(placed, score, [None, {"default-y": "-62.5"}])
    assert [each.attrib for each in score.iter("dynamics")] == [{}, {"default-y": "-62.5"}]
