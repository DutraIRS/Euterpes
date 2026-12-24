"""How long a note is, by the beams at the end of its stem."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy
import pytest

from euterpes.omr_values import with_heads_as_printed, with_lengths_as_beamed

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


def _at_its_head(ink, rhythm: str, *, filled: bool = True) -> str:
    """A note at the first of the page's heads, as that is printed."""
    at = {(float(x), float(LOW)): _head(x, LOW) for x in (100, 160)}
    symbol = _Symbol(rhythm, (100.0, float(LOW)))
    (out,) = with_heads_as_printed([symbol], *((at, {}) if filled else ({}, at)), ink > 0, SPACE)
    return out.rhythm


@pytest.mark.parametrize("filled", [True, False])
def test_a_note_is_dotted_only_where_something_like_a_dot_stands_on_its_right(filled):
    ink = _page(1)
    ink[LOW - 56 : LOW, 109:112] = 1  # its stem, right beside it
    assert _at_its_head(ink, "note_8.", filled=filled) == "note_8"
    assert _at_its_head(ink, "rest_8.", filled=filled) == "rest_8."
    for x, y, rhythm in (
        (124, LOW - 8, "note_8."),
        (145, LOW, "note_8."),  # past a head set aside
        (124, LOW - 20, "note_8"),  # another note's
        (106, LOW - 12, "note_8"),
    ):
        dotted = _page(1)
        cv2.circle(dotted, (x, y), 3, 1, -1)
        assert _at_its_head(dotted, "note_8.", filled=filled) == rhythm


def test_a_filled_head_is_no_whole_note():
    ink = _page()
    assert [_at_its_head(ink, f"note_{n}") for n in (0, 1, 2, 4, 16)] == [
        "note_4",
        "note_4",
        "note_2",
        "note_4",
        "note_16",
    ]
    assert _at_its_head(ink, "note_1", filled=False) == "note_1"


def test_a_note_at_no_head_stays_as_it_was_read():
    (out,) = with_heads_as_printed([_Symbol("note_1.", (5.0, 5.0))], {}, {}, _page() > 0, SPACE)
    assert out.rhythm == "note_1."


def test_a_triplets_note_stays_in_it_and_a_dotted_one_dotted():
    assert _read(_page(2), "note_12", "note_8.") == ["note_24", "note_16."]


def test_what_only_stands_beside_the_stem_is_no_beam():
    """A finger or an accidental as high as the stem's end, a little off it."""
    ink = _page(1)
    ink[LOW - 44 : LOW - 36, 116:123] = 1
    assert _read(ink, "note_8", "note_8") == ["note_8", "note_8"]


def test_a_line_of_the_staff_that_a_coarse_scan_made_thick_is_no_beam():
    ink = _page()
    ink[LOW - 56 : LOW - 51, 20:280] = 1  # at the ends of the stems
    assert _read(ink, "note_4", "note_4") == ["note_4", "note_4"]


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


def test_a_flag_too_faint_to_be_seen_does_not_make_its_note_a_crotchet():
    ink = _page()
    cv2.line(ink, (109, LOW - 54), (119, LOW - 24), 1, 1)
    assert _read(ink, "note_8", "note_4") == ["note_8", "note_4"]


@pytest.mark.parametrize(("up", "rhythm"), [(True, "note_8"), (False, "note_16")])
def test_a_note_whose_stem_goes_up_has_no_more_flags_than_are_seen(up, rhythm):
    """Those of a stem that goes down run together."""
    ink = _page(up=up)
    x, end, on = (109, LOW - 54, LOW - 26) if up else (91, LOW + 54, LOW + 26)
    cv2.line(ink, (x, end), (x + 13, on), 1, 5)
    assert _read(ink, "note_16", "note_4") == [rhythm, "note_4"]


def test_a_note_is_no_shorter_than_it_was_read_for_what_hangs_beside_its_stem():
    ink = _page()
    for end in (LOW - 54, LOW - 38):
        cv2.line(ink, (109, end), (122, end + 28), 1, 4)
    assert _read(ink, "note_8", "note_4") == ["note_8", "note_4"]


def test_a_fingers_number_left_of_a_stem_is_no_flag():
    ink = _page()
    ink[LOW - 36 : LOW - 14, 95:106] = 1
    assert _read(ink, "note_8", "note_4") == ["note_4", "note_4"]


@pytest.mark.parametrize(("first", "second"), [(LOW, LOW - 48), (LOW - 48, LOW)])
def test_a_beam_that_comes_steeply_from_the_left_is_no_fingers_number(first, second):
    ink = numpy.zeros((260, 300), dtype=numpy.uint8)
    heads = [(100, first), (140, second)]
    for x, y in heads:
        cv2.ellipse(ink, (x, y), (10, 7), -20, 0, 360, 1, -1)
        ink[y - 56 : y, x + 8 : x + 10] = 1
    beam = [(109, first - 56), (149, second - 56), (149, second - 48), (109, first - 48)]
    cv2.fillPoly(ink, [numpy.array(beam)], 1)
    assert _read(ink, "note_8", "note_8", heads=heads) == ["note_8", "note_8"]


def test_a_small_note_and_a_half_are_left_alone():
    assert _read(_page(2), "note_8G", "note_2") == ["note_8G", "note_2"]


def test_the_notes_of_a_chord_have_one_stem_and_one_length():
    ink = _page(2)
    cv2.ellipse(ink, (100, LOW - 16), (10, 7), -20, 0, 360, 1, -1)
    heads = [(100, LOW), (100, LOW - 16), (160, LOW)]
    assert _read(ink, "note_8", "note_4", "note_8", heads=heads) == ["note_16"] * 3


def _on_one_head(ink, *notes: tuple[str, str]) -> list[tuple[str, bool | None]]:
    """The rhythms of notes on one head, each of a rhythm and a voice, and which way each goes."""
    at = (100.0, float(LOW))
    voice = [_Symbol(rhythm, at, position) for rhythm, position in notes]
    out = with_lengths_as_beamed(voice, [voice], {at: _head(100, LOW)}, ink > 0, SPACE)
    return [(each.rhythm, getattr(each, "turned", None)) for each in out]


def test_each_of_two_voices_on_one_head_has_the_stem_that_goes_with_its_length():
    """An eighth's stem up and a sixteenth's down, longer and so seen first; homr may err."""
    ink = numpy.maximum(_page(1), _page(2, up=False))
    for read in ("note_16", "note_32"):
        assert _on_one_head(ink, (read, "upper"), ("note_8", "upper2")) == [
            ("note_16", False),
            ("note_8", True),
        ]
    assert _on_one_head(ink, ("note_4", "upper"), ("note_4", "upper2")) == [
        ("note_8", True),
        ("note_16", False),
    ]


def test_of_two_voices_as_short_as_each_other_on_one_head_the_second_ones_stem_goes_down():
    ink = numpy.maximum(_page(1), _page(1, up=False))
    first, second = ("note_8", "upper"), ("note_8", "upper2")
    assert _on_one_head(ink, first, second) == [("note_8", True), ("note_8", False)]
    assert _on_one_head(ink, second, first) == [("note_8", False), ("note_8", True)]


def test_two_notes_on_a_head_with_one_stem_stay_as_they_were_read():
    notes = ("note_4", "upper"), ("note_16", "upper2")
    assert _on_one_head(_page(1), *notes) == [("note_4", None), ("note_16", None)]


def _of_two_voices(ink, *notes: tuple[str, str, int, int]) -> list[str]:
    """The rhythms of the notes of one chord: each of a rhythm, a voice and a place."""
    voice = [_Symbol(rhythm, (float(x), float(y)), of) for rhythm, of, x, y in notes]
    boxes = {each.image_coordinates: _head(*map(int, each.image_coordinates)) for each in voice}
    out = with_lengths_as_beamed(voice, [voice], boxes, ink > 0, SPACE)
    return [each.rhythm for each in out]


def _over_another() -> numpy.ndarray:
    """A chord whose stem goes up bare, and right under it another voice's head with a flag."""
    ink = _page(0)
    for y in (LOW - 16, LOW - 32):
        cv2.ellipse(ink, (100, y), (10, 7), -20, 0, 360, 1, -1)
    ink[LOW - 100 : LOW - 40, 108:110] = 1
    ink[LOW : LOW + 56, 90:92] = 1
    cv2.line(ink, (92, LOW + 52), (104, LOW + 40), 1, 7)
    return ink


def test_a_stem_that_touches_a_head_of_the_other_voice_is_still_its_chords():
    chord = ("note_8", "upper", 100, LOW - 16), ("note_8", "upper", 100, LOW - 32)
    read = _of_two_voices(_over_another(), *chord, ("note_8", "upper2", 100, LOW))
    assert read == ["note_4", "note_4", "note_8"]


def test_the_stem_that_starts_at_a_head_is_its_own_whatever_hangs_under_it():
    """The other voice's stem goes down from the head right under it, and touches both."""
    ink = _page(1)
    cv2.ellipse(ink, (102, LOW + 16), (10, 7), -20, 0, 360, 1, -1)
    ink[LOW : LOW + 50, 90:92] = 1
    notes = ("note_16", "upper", 100, LOW), ("note_4", "upper2", 102, LOW + 16)
    assert _of_two_voices(ink, *notes) == ["note_8", "note_4"]


def test_a_head_of_the_other_staff_is_not_among_those_a_stem_may_start_at():
    chord = ("note_8", "upper", 100, LOW - 16), ("note_8", "upper", 100, LOW - 32)
    others = ("note_8", "upper2", 100, LOW), ("note_4", "lower", 100, LOW + 100)
    assert _of_two_voices(_over_another(), *chord, *others)[:2] == ["note_4", "note_4"]


def test_heads_that_touch_are_no_stem():
    """A chord in thirds is as dark from its first head to its last as a stem is."""
    ink = _page(1)
    chord = [("note_32", "upper", 100, LOW - 16 * at) for at in range(4)]
    for *_note, x, y in chord:
        cv2.ellipse(ink, (x, y), (10, 9), -20, 0, 360, 1, -1)
    ink[LOW - 100 : LOW - 40, 108:110] = 1
    ink[LOW - 100 : LOW - 92, 108:170] = 1
    ink[LOW - 56 : LOW - 48, 112:170] = 0  # the beam of the page's first note, now under it
    assert _of_two_voices(ink, *chord) == ["note_8"] * 4


def test_heads_of_two_chords_that_homr_has_in_one_are_not_on_one_stem():
    ink = _page(1)
    cv2.ellipse(ink, (74, LOW), (10, 7), -20, 0, 360, 1, -1)
    ink[LOW - 56 : LOW, 82:84] = 1
    read = _of_two_voices(ink, ("note_16", "upper", 100, LOW), ("note_16", "upper", 74, LOW))
    assert read == ["note_8", "note_4"]


@pytest.mark.parametrize("x", [74, 94])
def test_heads_of_one_voice_on_two_stems_have_each_its_own_length(x):
    """The lower one stands beside the chord or at its stem, and has beams of its own under it."""
    ink = _page(1)
    cv2.ellipse(ink, (x, LOW - 8), (10, 7), -20, 0, 360, 1, -1)
    ink[LOW - 8 : LOW + 48, x - 10 : x - 8] = 1
    for middle in (LOW + 44, LOW + 32):
        ink[middle - 4 : middle + 4, x - 10 : x + 46] = 1
    read = _of_two_voices(ink, ("note_8", "upper2", 100, LOW), ("note_16", "upper2", x, LOW - 8))
    assert read == ["note_8", "note_16"]


def test_an_accidental_that_hangs_from_a_beam_hides_no_more_than_that_one():
    """There are at least as many as over it: a sixteenth stays one, and a quarter is none."""
    ink = _page(2)
    ink[LOW - 44 : LOW - 20, 114:117] = 1
    assert _read(ink, "note_16", "note_16") == ["note_16", "note_16"]
    assert _read(ink, "note_4", "note_16") == ["note_8", "note_16"]


def test_a_beam_close_to_the_head_counts_and_a_ledger_line_there_is_none():
    ink = _page(3)
    ink[LOW - 21 : LOW - 13, 109:169] = 1  # a fourth, as near the head as they come
    assert _read(ink, "note_8", "note_8") == ["note_64", "note_64"]
    ink = _page()
    ink[LOW - 18 : LOW - 14, 88:118] = 1
    assert _read(ink, "note_8", "note_4") == ["note_4", "note_4"]


def _leaning(*, up: bool) -> numpy.ndarray:
    """Two notes under one beam; the stem of the first is long and leans over to it."""
    ink = numpy.zeros((400, 300), dtype=numpy.uint8)
    for x, y in ((100, 250), (160, 250)):
        cv2.ellipse(ink, (x, y), (10, 7), -20, 0, 360, 1, -1)
    for row in range(200):
        ink[250 - row, 109 + row // 20 : 111 + row // 20] = 1
    ink[50:250, 168:170] = 1
    ink[50:58, 118:170] = 1
    return ink if up else ink[::-1, ::-1].copy()


@pytest.mark.parametrize("up", [True, False])
def test_the_beams_of_a_stem_that_leans_are_where_it_ends(up):
    heads = [(100, 250), (160, 250)] if up else [(139, 149), (199, 149)]
    assert _read(_leaning(up=up), "note_4", "note_4", heads=heads) == ["note_8", "note_8"]


def test_the_flags_of_a_stem_that_leans_are_where_it_ends():
    ink = _leaning(up=True)
    ink[50:58, 121:] = 0  # no beam
    for end in (53, 69):
        cv2.line(ink, (119, end), (132, end + 28), 1, 4)
    heads = [(100, 250), (160, 250)]
    assert _read(ink, "note_32", "note_4", heads=heads) == ["note_16", "note_4"]
    ink = _leaning(up=True)
    ink[50:58, 121:] = 0
    ink[66:88, 82:92] = 1  # a finger's number to its left, too near its foot to be a beam's end
    assert _read(ink, "note_8", "note_4", heads=heads) == ["note_4", "note_4"]
