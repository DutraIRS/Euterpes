"""Triplets homr makes up over plain notes, told by the length of the bars around them."""

from __future__ import annotations

import itertools
from fractions import Fraction
from types import SimpleNamespace
from typing import Any

import pytest

from euterpes.omr_made_up import (
    with_bars_ended_once,
    with_chords_of_one_length,
    without,
    without_made_up_triplets,
)


class _Symbol:
    """As much of homr's symbol as the rule asks for: ``note_24`` is a triplet semiquaver."""

    def __init__(self, rhythm: str) -> None:
        self.rhythm = rhythm

    def get_duration(self) -> Any:
        return SimpleNamespace(fraction=Fraction(1, int(self.rhythm.split("_")[1])))

    def remove_tuplet(self) -> _Symbol:
        value = int(self.rhythm.split("_")[1])
        return _Symbol(f"note_{value // 3 * 2}") if value % 3 == 0 else self


def _read(*bars: list[str]) -> list[str]:
    """What is left of bars of one voice, a bar line after each."""
    voice = [_Symbol(rhythm) for bar in bars for rhythm in [*bar, "barline"]]
    return [symbol.rhythm for symbol in without_made_up_triplets(voice, [[s] for s in voice])]


def _written(*bars: list[str]) -> list[str]:
    return [rhythm for bar in bars for rhythm in [*bar, "barline"]]


PLAIN = ["note_16"] * 16
MADE_UP = ["note_24"] * 16


def test_notes_that_stood_together_still_do_when_one_between_them_goes():
    line = "a chord b chord c d chord e"
    voice = [SimpleNamespace(rhythm=each) for each in line.split()]
    said = {
        gone: " ".join(each.rhythm for each in without(voice, gone))
        for gone in ((2,), (0,), (4,), (0, 2), (2, 4), (5, 7), ())
    }
    assert said == {
        (2,): "a chord c d chord e",
        (0,): "b chord c d chord e",
        (4,): "a chord b d chord e",
        (0, 2): "c d chord e",
        (2, 4): "a d chord e",
        (5, 7): "a chord b chord c",
        (): "a chord b chord c d chord e",
    }


def test_sixteen_triplet_semiquavers_among_plain_bars_are_plain():
    assert _read(PLAIN, PLAIN, PLAIN, MADE_UP, MADE_UP) == _written(*[PLAIN] * 5)


def test_bars_that_keep_a_third_in_their_length_speak_for_the_length_they_are_drawn_as():
    """More bars are misread than read, and none of them is a bar of triplets."""
    assert _read(PLAIN, MADE_UP, MADE_UP, MADE_UP) == _written(*[PLAIN] * 4)


def test_a_bar_with_only_some_of_its_notes_made_triplets_is_plain():
    part = ["note_16"] * 12 + ["note_24"] * 4
    assert _read(PLAIN, PLAIN, PLAIN, part) == _written(*[PLAIN] * 4)


def test_triplets_that_fill_their_bar_stay():
    triplets = ["note_12"] * 6 + ["note_2"]
    halves = ["note_2"] * 2
    assert _read(halves, halves, halves, triplets) == _written(halves, halves, halves, triplets)


def test_a_page_of_triplets_stays():
    triplets = ["note_12"] * 12
    assert _read(*[triplets] * 4) == _written(*[triplets] * 4)


def test_a_triplet_bar_a_note_short_is_not_made_plain():
    """As plain notes it would not fill the bar either: nothing says it has no triplets."""
    short = ["note_12"] * 11
    full = ["note_12"] * 12
    assert _read(full, full, full, short) == _written(full, full, full, short)


def test_two_bars_do_not_say_how_long_the_others_are():
    assert _read(PLAIN, MADE_UP) == _written(PLAIN, MADE_UP)


def test_a_bar_is_told_by_the_bars_near_it_not_by_the_piece_before_on_the_page():
    waltz = ["note_4"] * 3
    before, after = [waltz] * 12, [PLAIN] * 4
    assert _read(*before, *after, MADE_UP, PLAIN) == _written(*before, *after, PLAIN, PLAIN)


SIX_EIGHT = "timeSignature/8"
FOUR_QUAVERS = ["note_24"] * 12
"""Twelve semiquavers read as triplets: four quavers so, and six as they are drawn."""


def test_where_every_bar_is_misread_a_metre_that_counts_quavers_tells():
    read = _read([SIX_EIGHT, *FOUR_QUAVERS], *[FOUR_QUAVERS] * 3)
    assert read == _written([SIX_EIGHT, *["note_16"] * 12], *[["note_16"] * 12] * 3)


def test_the_same_bars_stay_in_a_metre_that_counts_crotchets():
    bars = [["timeSignature/4", *FOUR_QUAVERS], *[FOUR_QUAVERS] * 3]
    assert _read(*bars) == _written(*bars)


def test_triplets_among_plain_bars_of_four_quavers_stay():
    plain = ["note_16"] * 8
    bars = [[SIX_EIGHT, *plain], plain, plain, FOUR_QUAVERS, FOUR_QUAVERS]
    assert _read(*bars) == _written(*bars)


def test_triplets_that_make_threes_of_quavers_stay():
    """Nine triplet quavers fill 6/8 as they are."""
    nine = ["note_12"] * 9
    bars = [[SIX_EIGHT, *nine], nine, nine, nine]
    assert _read(*bars) == _written(*bars)


def _beamed(bars: list[list[str]], *sizes: int) -> list[str]:
    """What is left of bars whose notes stand under beams of these sizes, one after the other."""
    voice = [_Symbol(rhythm) for bar in bars for rhythm in [*bar, "barline"]]
    beams: dict[int, tuple[int, int]] = {}
    notes = [symbol for symbol in voice if symbol.rhythm != "barline"]
    for size in itertools.cycle(sizes):
        if not notes:
            break
        beams |= {id(note): (at, size) for at, note in enumerate(notes[:size])}
        notes = notes[size:]
    left = without_made_up_triplets(voice, [[symbol] for symbol in voice], beams)
    return [symbol.rhythm for symbol in left]


def test_where_every_bar_is_misread_beams_of_four_tell():
    """Twelve semiquavers of 3/4, read as triplets that make two crotchets."""
    bars = [["note_24"] * 12] * 4
    assert _beamed(bars, 4) == _written(*[["note_16"] * 12] * 4)


def test_triplets_beamed_in_threes_or_sixes_stay():
    bars = [["note_24"] * 12] * 4
    assert _beamed(bars, 6) == _written(*bars)
    assert _beamed(bars, 3) == _written(*bars)


def test_a_triplet_of_unlike_notes_may_have_four_under_its_beam():
    bars = [["note_12", "note_24", "note_24", "note_12"] * 4] * 4
    assert _beamed(bars, 4) == _written(*bars)


@pytest.mark.parametrize(
    ("read", "once"),
    [
        (
            "note_4 repeatEnd voltaStop barline newline note_4",
            "note_4 repeatEnd voltaStop newline note_4",
        ),
        ("note_4 bolddoublebarline barline newline", "note_4 bolddoublebarline newline"),
        ("note_4 barline newline repeatStart note_4", "note_4 repeatStart newline note_4"),
        ("note_4 repeatEnd barline chord note_4", "note_4 repeatEnd note_4"),
        ("note_4 repeatEnd newline repeatStart note_4", "note_4 repeatEndStart newline note_4"),
        ("repeatStart note_4 repeatEnd", "repeatStart note_4 repeatEnd"),
        ("note_4 repeatEnd rest_4 barline", "note_4 repeatEnd rest_4 barline"),
        ("note_4 barline barline note_4", "note_4 barline barline note_4"),
    ],
    ids=[
        "a repeat's end and a bar line",
        "a double bar and a bar line",
        "a bar line and a repeat's start",
        "a bar line joined to the note after it",
        "a repeat's end and another's start",
        "each its own",
        "a rest between",
        "a bar that may have been missed",
    ],
)
def test_one_bar_line_read_as_two_signs_ends_one_bar(read: str, once: str) -> None:
    voice = [_Symbol(rhythm) for rhythm in read.split()]
    assert [symbol.rhythm for symbol in with_bars_ended_once(voice)] == once.split()
    assert [symbol.rhythm for symbol in voice] == read.split()  # what homr gave is left as it was


def test_a_bar_line_read_as_two_signs_in_one_part_leaves_the_parts_in_step() -> None:
    generator = pytest.importorskip("homr.music_xml_generator")
    vocabulary = pytest.importorskip("homr.transformer.vocabulary")

    def bars(rhythms: str) -> int:
        voice = [
            vocabulary.EncodedSymbol(each, *(("C5",) if each.startswith("note") else ()))
            for each in rhythms.split()
        ]
        voice = with_bars_ended_once(voice)
        score = generator.generate_xml(generator.XmlGeneratorArguments(), [voice], "")
        return len(score.findall("part/measure"))

    plain = "clef_G2 note_4 barline note_4 repeatEnd note_4 barline"
    assert bars(plain.replace("repeatEnd", "repeatEnd barline")) == bars(plain)


@pytest.mark.parametrize(
    ("read", "meant"),
    [
        (["note_6. upper", "note_4. upper"], ["note_6.", "note_6."]),
        (["note_4 upper", "note_6 upper", "note_6 upper"], ["note_6", "note_6", "note_6"]),
        (["note_6. upper", "note_4. upper2"], ["note_6.", "note_4."]),
        (["note_6. upper", "note_4. lower"], ["note_6.", "note_4."]),
        (["note_6 upper", "note_2 upper"], ["note_6", "note_2"]),
        (["note_4 upper", "note_6G upper"], ["note_4", "note_6G"]),
        (["note_4 upper", "note_4 upper"], ["note_4", "note_4"]),
    ],
    ids=["dotted", "of three", "two voices", "two staves", "unlike", "a grace note", "plain"],
)
def test_the_notes_of_one_chord_printed_alike_have_one_length(read, meant) -> None:
    vocabulary = pytest.importorskip("homr.transformer.vocabulary")
    chord = []
    for each in read:
        rhythm, staff = each.split()
        chord.append(vocabulary.EncodedSymbol(rhythm, "C5", position=staff))
        chord[-1].get_duration()  # homr keeps it, and writes the note by it
    found = with_chords_of_one_length(chord, [chord])
    assert [note.rhythm for note in found] == meant
    lengths = [vocabulary.EncodedSymbol(rhythm).get_duration().fraction for rhythm in meant]
    assert [note.get_duration().fraction for note in found] == lengths
    assert [note.rhythm for note in chord] == [each.split()[0] for each in read]
