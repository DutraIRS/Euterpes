"""How long a note is, by the beams at the end of its stem."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy
import pytest

from euterpes.omr_values import with_lengths_as_beamed

SPACE = 16.0
LOW = 142
"""How low the heads stand, on the lowest line of the staff."""


@dataclass
class _Symbol:
    rhythm: str
    image_coordinates: tuple[float, float]
    position: str = "upper"


def _head(x: int, y: int) -> tuple[int, int, int, int]:
    return (x - 10, y - 7, x + 10, y + 7)


def _page(beams: int = 0, *, up: bool = True, over: tuple[int, int] = (100, 160)):
    """Two notes on one staff, the stems 56 pixels long, under some beams from ``over``."""
    ink = numpy.zeros((260, 300), dtype=numpy.uint8)
    for line in range(5):
        ink[LOW - 16 * line : LOW - 16 * line + 2, 20:280] = 1
    away = 1 if up else -1
    for x in (100, 160):
        cv2.ellipse(ink, (x, LOW), (10, 7), -20, 0, 360, 1, -1)
        top, bottom = sorted((LOW, LOW - away * 56))
        ink[top:bottom, x + away * 9 - 1 : x + away * 9 + 1] = 1
    for beam in range(beams):
        middle = LOW - away * (52 - 12 * beam)
        ink[middle - 4 : middle + 4, over[0] + away * 9 : over[1] + away * 9] = 1
    return ink


def _read(ink, *rhythms: str, heads: list[tuple[int, int]] | None = None) -> list[str]:
    """The notes at last, all in one chord where they stand over each other."""
    places = heads or [(100, LOW), (160, LOW)]
    boxes = {(float(x), float(y)): _head(x, y) for x, y in places}
    voice = [_Symbol(rhythm, at) for rhythm, at in zip(rhythms, boxes, strict=True)]
    chords = [
        [each for each in voice if each.image_coordinates[0] == x]
        for x in sorted({x for x, _y in places})
    ]
    out = with_lengths_as_beamed(voice, chords, boxes, ink > 0, SPACE)
    return [each.rhythm for each in out]


@pytest.mark.parametrize("up", [True, False])
@pytest.mark.parametrize(
    ("beams", "rhythm"), [(0, "note_4"), (1, "note_8"), (2, "note_16"), (3, "note_32")]
)
def test_a_note_is_as_short_as_its_beams_are_many(beams, rhythm, up):
    for homr in ("note_4", "note_8", "note_32"):
        assert _read(_page(beams, up=up), homr, homr) == [rhythm] * 2


def test_the_beams_of_one_side_are_a_notes_own_too():
    """An eighth and two sixteenths: the middle one shares its second beam with the last."""
    ink = _page(1)
    ink[LOW - 44 : LOW - 36, 145:169] = 1  # a stub at the second note alone
    assert _read(ink, "note_8", "note_8") == ["note_8", "note_16"]


def test_a_triplets_note_stays_in_it_and_a_dotted_one_dotted():
    assert _read(_page(2), "note_12", "note_8.") == ["note_24", "note_16."]


def test_what_only_stands_beside_the_stem_is_no_beam():
    """A finger or an accidental as high as the stem's end, a little off it."""
    ink = _page(1)
    ink[LOW - 44 : LOW - 36, 116:123] = 1
    assert _read(ink, "note_8", "note_8") == ["note_8", "note_8"]


def test_the_strokes_of_a_tremolo_are_no_beams():
    ink = _page()
    ink[LOW - 34 : LOW - 27, 97:121] = 1
    assert _read(ink, "note_4", "note_4") == ["note_4", "note_4"]
    assert _read(ink, "note_8", "note_4")[0] == "note_8"  # the ink there tells neither


def test_a_thick_clot_of_ink_at_the_stems_end_tells_nothing():
    ink = _page()
    ink[LOW - 56 : LOW - 40, 97:121] = 1
    assert _read(ink, "note_16", "note_4") == ["note_16", "note_4"]


def test_a_flagged_note_is_left_as_homr_read_it():
    ink = _page()
    cv2.line(ink, (109, LOW - 54), (122, LOW - 26), 1, 5)
    assert _read(ink, "note_8", "note_4") == ["note_8", "note_4"]


def test_a_small_note_and_a_half_are_left_alone():
    assert _read(_page(2), "note_8G", "note_2") == ["note_8G", "note_2"]


def test_the_notes_of_a_chord_have_one_stem_and_one_length():
    ink = _page(2)
    cv2.ellipse(ink, (100, LOW - 16), (10, 7), -20, 0, 360, 1, -1)
    heads = [(100, LOW), (100, LOW - 16), (160, LOW)]
    assert _read(ink, "note_8", "note_4", "note_8", heads=heads) == ["note_16"] * 3
