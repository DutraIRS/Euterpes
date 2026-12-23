"""What was not read, put among the symbols of a page where it stands."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from euterpes.omr_lines import Lines
from euterpes.omr_put_in import Music, staff_at
from euterpes.omr_words import Staff

SPACE = 20
STAVES = [Lines(Staff(20, top, 980, top + 80), (20,), (top,), SPACE) for top in (100, 400)]
HAND = 0, 0, "upper"


@dataclass
class _Symbol:
    rhythm: str
    image_coordinates: tuple[float, float] | None = None
    position: str = "."


def _notes(*places: float | str, y: float = 140) -> list[_Symbol]:
    """A voice: a note at each place along the line, and the bar lines and the like by name."""
    return [
        _Symbol(each) if isinstance(each, str) else _Symbol("note_4", (each, y), "upper")
        for each in places
    ]


def _music(voice: list[_Symbol], *bars: float) -> Music:
    heads = {each.image_coordinates: None for each in voice if "note" in each.rhythm}
    return Music([voice], STAVES, heads, [bars], SPACE)


def _with(voice: list[_Symbol], x: float, *bars: float, position: str = "upper") -> str:
    """The symbols with one more note, each by its place, those of one time joined by &."""
    music = _music(voice, *bars)
    music.put_in(_Symbol("note_4", (x, 140)), (0, 0, position))
    said = ""
    for each in music.voices()[0]:
        name = "&" if each.rhythm == "chord" else " |"
        if each.image_coordinates:
            name = f" {each.image_coordinates[0]}{each.position[5:]}"
        said += name
    return said.replace("& ", "&").strip()


def test_what_is_put_in_stands_between_its_neighbours():
    assert _with(_notes(100, 200, 300), 250) == "100 200 250 300"
    assert _with(_notes(100, 200), 50) == "50 100 200"
    assert _with(_notes(100, 200), 250) == "100 200 250"


def test_what_is_put_in_begins_with_what_is_right_over_or_under_it():
    assert _with(_notes(100, 200), 190) == "100 200&1902"  # a second voice of that hand
    other = [*_notes(100), _Symbol("note_4", (200, 440), "lower")]
    assert _with(other, 190) == "100 200&190"
    assert _with(_notes(100, 200, 214), 210) == "100 200 214&2102"  # with the nearest of two


def test_what_is_put_in_is_on_its_side_of_a_printed_bar_line():
    voice = _notes(100, "barline", 300)
    assert _with(voice, 150, 200) == "100 150 | 300"
    assert _with(voice, 250, 200) == "100 | 250 300"


def test_what_may_be_in_either_of_two_bars_is_put_nowhere():
    voice = _notes(100, "barline", 300)
    assert _with(voice, 200) == "100 | 300"
    assert _with(voice, 200, 400) == "100 | 300"  # the bar line is not between its notes


def test_a_bar_line_is_the_printed_one_between_the_notes_it_was_read_between():
    voice = _notes(100, "barline", 300, "barline", 500)
    voice[1].image_coordinates = (320, 140)  # homr sees one a space off or more
    assert _music(voice, 200, 400, 600).places(0, 0) == [100, 200, 300, 400, 500]
    assert _music(_notes(100, "repeatEnd", 300), 40, 200, 400).places(0, 0) == [100, 200, 300]


def test_the_hand_on_a_staff_is_the_one_with_most_notes_there():
    voice = [
        _Symbol("note_4", (50, 140), "lower2"),
        *_notes(100, 200),
        _Symbol("note_4", (300, 440), "lower"),
    ]
    music = _music(voice)
    assert (music.hand_on(0), music.hand_on(1)) == (HAND, (0, 0, "lower"))
    assert _music(_notes(100)).hand_on(1) is None


def test_the_lines_of_music_are_told_apart():
    voice = [*_notes(100, "newline"), *_notes(100, y=440)]
    assert _music(voice).hand_on(1) == (0, 1, "upper")


def test_the_symbols_come_out_as_they_went_in():
    voice = _notes(100, "chord", 100, "chord", 100, "barline", 200, "newline", 100)
    out = _music(voice).voices()[0]
    assert [(each.rhythm, each.image_coordinates) for each in out] == [
        (each.rhythm, each.image_coordinates) for each in voice
    ]


@pytest.mark.parametrize(("place", "staff"), [((50, 230), 0), ((50, 300), 1), ((990, 140), -1)])
def test_a_place_is_on_the_staff_least_far_from_it(place, staff):
    assert staff_at(place, STAVES) == staff
