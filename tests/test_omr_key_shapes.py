"""The key a line of music begins with, told by the sharps or flats printed after its clef."""

from __future__ import annotations

from dataclasses import dataclass

import numpy
import pytest

from euterpes.omr_accidentals import Accidental
from euterpes.omr_key_shapes import Row, key_of, keys_by_shape, length_of, with_keys_as_printed
from euterpes.omr_lines import Lines
from euterpes.omr_words import Staff

SPACE = 20
STAFF = Lines(Staff(50, 100, 950, 180), (50,), (100,), SPACE)
RIGHT = 120
FLATS, SHARPS = (0, -3, 1, -2, 2), (-4, -1, -5)
"""Where the signs of five flats and of three sharps stand under a treble clef."""


@dataclass
class _Symbol:
    rhythm: str
    pitch: str = "."
    lift: str = "."
    position: str = "."
    articulation: str = "."
    slur: str = "."
    image_coordinates: tuple[float, float] | None = None


def _row(kind: str | None, downs: tuple[float, ...], first: int = RIGHT + 25, apart: int = 22):
    """Signs behind a clef, each one's box, kind and height."""
    row = []
    for at, down in enumerate(downs):
        x, y = first + at * apart, STAFF.height(0, down)
        row.append(((x, round(y - 30), x + 18, round(y + 20)), kind, y))
    return row


@pytest.mark.parametrize(
    ("clef", "row", "key"),
    [
        ("clef_G2", _row("b", FLATS), -5),
        ("clef_G2", _row("#", SHARPS), 3),
        ("clef_F4", _row("#", (-2, 1, -3)), 3),
        ("clef_C3", _row("b", (1, -2)), -2),
        ("clef_C4", _row("#", (2, -2)), 2),
        ("clef_G2", [], 0),
        ("clef_G2", _row("#", (-4,), first=RIGHT + 80), 0),  # too far off to be of the key
        ("clef_G2", _row("b", FLATS) + _row("#", (3,), first=RIGHT + 200), -5),
        ("clef_G2", _row("b", (0, -3, 1, 4)), None),  # one off its place
        ("clef_G2", _row("b", FLATS[:3]) + _row(None, (-2,), RIGHT + 91), None),  # one not known
        ("clef_G2", _row("b", (0,)) + _row("#", (-1,), RIGHT + 47), None),
        ("clef_C1", _row("b", (0, -3)), None),  # no key is known to stand so under this clef
    ],
    ids=[
        "five flats",
        "three sharps",
        "under a bass clef",
        "under an alto clef",
        "under a tenor clef",
        "none",
        "an accidental farther on",
        "a key and an accidental",
        "off its place",
        "something else in the row",
        "two kinds",
        "another clef",
    ],
)
def test_a_key_is_a_row_of_signs_each_at_its_own_place(clef, row, key):
    assert key_of(clef, RIGHT, row, STAFF) == key


def test_the_accidental_of_a_lines_first_note_is_no_key():
    row = _row("#", (-4,))
    x, y = row[0][0][2] + 5, round(row[0][2])
    assert key_of("clef_G2", RIGHT, row, STAFF, [(x, y - 9, x + 24, y + 9)]) is None
    assert key_of("clef_G2", RIGHT, row, STAFF, [(x, y + 31, x + 24, y + 49)]) == 1
    assert key_of("clef_G2", RIGHT, row, STAFF, [(x + 40, y - 9, x + 64, y + 9)]) == 1


def _page(*tops: int) -> numpy.ndarray:
    """Staves so high up, each with a treble clef and two flats."""
    ink = numpy.zeros((900, 1000), bool)
    for top in tops:
        ink[[*range(top, top + 81, SPACE)], 50:950] = True
        ink[top - 33 : top + 113, 70:RIGHT] = True
        for (left, first, right, last), _kind, _y in _row("b", (0, -3)):
            ink[first + top - 100 : last + top - 100, left:right] = True
    return ink


def _signs(*tops: int) -> list[Accidental]:
    return [
        Accidental((left, first + top - 100, right, last + top - 100), "b", y + top - 100, None)
        for top in tops
        for (left, first, right, last), _kind, y in _row("b", (0, -3))
    ]


def test_a_part_is_told_the_key_all_its_staves_have():
    staves = [Lines(Staff(50, top, 950, top + 80), (50,), (top,), SPACE) for top in (100, 400)]
    ink = _page(100, 400)
    piano = [
        _Symbol("clef_G2", position="upper", image_coordinates=(90, 140)),
        _Symbol("clef_G2", position="lower", image_coordinates=(90, 440)),
    ]

    def key(*tops: int, line: int = 0) -> int | None:
        row = keys_by_shape(ink, staves, [2], _signs(*tops), [])(piano)(line)
        return row and row.key

    assert key(100, 400) == -2
    # what stands behind the lower clef is not known there: the upper staff says it alone
    assert key(100) == -2
    assert key() is None
    assert key(100, 400, line=1) is None  # no such line
    ink[340:510, RIGHT:300] = False  # and here the lower staff has no key at all
    ink[[*range(400, 481, SPACE)], 50:950] = True
    assert key(100) is None


def test_a_row_is_as_long_as_from_its_first_sign_to_its_last_one():
    five, note = [box for box, _kind, _y in _row("b", FLATS)], (400, 100, 424, 180)
    assert length_of([*five, note], RIGHT, SPACE) == (4 * 22 + 18) / SPACE
    assert length_of([(145, 90, 251, 160), note], RIGHT, SPACE) == 106 / SPACE  # run together
    assert length_of([note], RIGHT, SPACE) == 0


def _voice(text: str) -> list[_Symbol]:
    """A part: ``|`` a new line of music, a number a key, else a note and how it is altered."""
    out = [_Symbol("clef_G2", position="upper")]
    for word in text.split():
        if word == "|":
            out += [_Symbol("barline"), _Symbol("newline")]
        elif word.lstrip("-").isdigit():
            out.append(_Symbol(f"keySignature_{word}"))
        else:
            out.append(_Symbol("note_4", word[:2], word[2:], "upper"))
    return out


def _said(voice: list[_Symbol]) -> str:
    """The same written back, without what is no line, key or note."""
    words = []
    for each in voice:
        if each.rhythm.startswith("note"):
            words.append(each.pitch + each.lift)
        elif each.rhythm.startswith("key"):
            words.append(each.rhythm.removeprefix("keySignature_"))
        elif each.rhythm == "newline":
            words.append("|")
    return " ".join(words)


@pytest.mark.parametrize(
    ("read", "keys", "said"),
    [
        ("-5 D4b G4b | -3 D4_ B4b", (-5, -5), "-5 D4b G4b | D4b B4b"),
        ("-5 D4b | D4b", (-5, -3), "-5 D4b | -3 D4_"),
        ("-5 D4b | -3 D4_", (-5, None), "-5 D4b | -3 D4_"),
        ("-5 D4b | D4b", (-5, -5), "-5 D4b | D4b"),
        ("-5 D4b | -3 D4N D4N", (-5, -5), "-5 D4b | D4N D4N"),
        ("0 F4# F4# | F4_", (0, 0), "0 F4# F4# | F4_"),
        ("-5 D4b -3 D4_ | D4_", (-5, -3), "-5 D4b -3 D4_ | D4_"),
        ("-5 D4b | -3 D4_", (-5, 4.1), "-5 D4b | D4b"),
        ("-5 D4b | -3 D4_", (-5, 2.8), "-5 D4b | -3 D4_"),
        ("-5 D4b | -4 D4b", (-5, 4.2), "-5 D4b | -4 D4b"),
        ("-3 D4_", (4.6,), "-3 D4_"),
    ],
    ids=[
        "a line whose key was taken for another",
        "a change that was not read",
        "a line whose key is not told",
        "a line that goes on as before",
        "a note with an accidental of its own",
        "nothing to mend",
        "a key that changes within a line",
        "a row too long for the change homr says",
        "a row as long as the change makes it",
        "a row between the two",
        "the first key, which is no change",
    ],
)
def test_a_line_begins_with_the_key_printed_there_and_its_notes_go_by_it(read, keys, said):
    """A key printed at a line is a whole number here; a length alone is none."""
    rows = [
        Row(None, key) if isinstance(key, float) else key if key is None else Row(key, 0.0)
        for key in keys
    ]
    voice = with_keys_as_printed(_voice(read), lambda line: rows[line])
    assert _said(voice) == said


def test_a_key_put_in_stands_behind_the_clef_and_before_the_metre():
    voice = [_Symbol("clef_G2"), _Symbol("timeSignature4/4"), _Symbol("note_4", "B4", "_", "upper")]
    out = with_keys_as_printed(voice, lambda _line: Row(-1, 0.93))
    assert [each.rhythm for each in out] == [
        "clef_G2",
        "keySignature_-1",
        "timeSignature4/4",
        "note_4",
    ]
    assert out[-1].lift == "b"


def test_a_key_put_in_does_not_part_the_two_clefs_of_a_piano():
    clefs = _Symbol("clef_G2", position="upper"), _Symbol("clef_F4", position="lower")
    note = _Symbol("note_4", "B4", "_", "upper")
    voice = [clefs[0], _Symbol("chord"), clefs[1], note]
    out = with_keys_as_printed(voice, lambda _line: Row(-1, 0.93))
    assert [each.rhythm for each in out] == [
        "clef_G2",
        "chord",
        "clef_F4",
        "keySignature_-1",
        "note_4",
    ]


@pytest.mark.parametrize("printed", [-3, -5])
def test_a_key_that_homr_read_stays_where_it_saw_it(printed):
    voice = [_Symbol("clef_G2"), _Symbol("keySignature_-3", image_coordinates=(18, 60))]
    out = with_keys_as_printed([*voice, _Symbol("rest_1")], lambda _line: Row(printed, 2.8))
    assert out[1].rhythm == f"keySignature_{printed}"
    assert out[1].image_coordinates == (18, 60)
