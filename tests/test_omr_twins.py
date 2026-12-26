"""homr's own notes take the places that the mending found for them."""

from __future__ import annotations

import copy
from types import SimpleNamespace

from euterpes.omr_twins import set_at_their_twins, tell_apart


def _voice(*places: tuple[float, float] | None, rhythm: str = "note_4") -> list[SimpleNamespace]:
    return [SimpleNamespace(rhythm=rhythm, image_coordinates=place) for place in places]


def _read(*voices: list[SimpleNamespace]) -> tuple[list, list]:
    """The symbols as homr read them, and those to be mended."""
    tell_apart(voices)
    return copy.deepcopy(list(voices)), [[copy.copy(each) for each in voice] for voice in voices]


def _places(voices: list) -> list[tuple[float, float] | None]:
    return [symbol.image_coordinates for voice in voices for symbol in voice]


def test_a_note_stands_where_the_mending_found_its_head_however_far_homr_saw_it():
    as_read, mended = _read(_voice((100, 50), (160, 50)), _voice((100, 300)))
    for symbol, place in zip(
        (*mended[0], *mended[1]), [(90, 55), (240, 50), (92, 310)], strict=True
    ):
        symbol.image_coordinates = place
    mended[0].reverse()  # the order it writes them in says nothing
    set_at_their_twins(as_read, mended)
    assert _places(as_read) == [(90, 55), (240, 50), (92, 310)]


def test_a_note_the_mending_took_out_stays_where_homr_saw_it():
    as_read, mended = _read(_voice((100, 50), (160, 50)))
    del mended[0][0]
    set_at_their_twins(as_read, mended)
    assert _places(as_read) == [(100, 50), (160, 50)]


def test_of_a_note_and_what_was_put_in_beside_it_the_nearer_is_its_twin():
    as_read, mended = _read(_voice((100, 50)))
    put_in = copy.copy(mended[0][0])
    put_in.image_coordinates = (300, 50)
    mended[0][0].image_coordinates = (110, 52)
    mended[0].insert(0, put_in)
    set_at_their_twins(as_read, mended)
    assert _places(as_read) == [(110, 52)]


def test_only_notes_and_rests_are_moved():
    as_read, mended = _read(_voice((100, 50), rhythm="clef_G2"), _voice(None))
    mended[0][0].image_coordinates = mended[1][0].image_coordinates = (10, 10)
    set_at_their_twins(as_read, mended)
    assert _places(as_read) == [(100, 50), None]
