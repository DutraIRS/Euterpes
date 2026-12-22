"""Which printed head each note homr read is, by the order both come in."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from euterpes.omr_heads import as_high_as_written, at_their_heads, heads_of
from euterpes.omr_words import Staff

SPACE = 20


def _head(x: int, y: int) -> tuple[int, int, int, int]:
    return x - 13, y - 9, x + 13, y + 9


def test_notes_seen_nearer_to_the_next_ones_head_are_put_back_in_their_order():
    """As homr errs over a run of semiquavers: more and more along a beam, then back again."""
    heads = [_head(100 + 28 * at, 100) for at in range(16)]
    seen = [[(100.0 + 28 * at + (at % 8) * 5 - 14, 100.0)] for at in range(16)]
    nearest = [min(heads, key=lambda head: abs(head[0] + 13 - note[0][0])) for note in seen]
    assert nearest != heads
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads]


def test_a_white_note_takes_no_other_notes_head():
    heads = [_head(100, 100), _head(260, 100)]
    seen = [[(100.0, 100.0)], [(180.0, 60.0)], [(260.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [None], [heads[1]]]


def test_the_notes_of_a_chord_take_the_heads_over_each_other():
    low, high = _head(100, 140), _head(102, 80)
    assert heads_of([[(110.0, 82.0), (110.0, 138.0)]], [low, high], SPACE) == [[high, low]]


def test_a_stray_blot_between_two_notes_is_passed_over():
    heads = [_head(100, 100), _head(140, 104), _head(180, 100)]
    seen = [[(100.0, 100.0)], [(180.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [heads[2]]]


@dataclass
class _Symbol:
    rhythm: str
    image_coordinates: tuple[float, float] | None = None
    pitch: str = "."
    position: str = "."


def test_each_note_is_seen_at_a_head_of_its_own_line():
    voice = [_Symbol("note_8", (110, 100)), _Symbol("barline"), _Symbol("note_8", (110, 500))]
    placed = at_their_heads(
        voice,
        [[symbol] for symbol in voice],
        [(60, 140), (460, 540)],
        [_head(100, 104), _head(100, 498)],
        SPACE,
    )
    assert [each.image_coordinates for each in placed] == [(100, 104), None, (100, 498)]
    assert voice[0].image_coordinates == (110, 100)  # what homr read is not changed


def _seen(notes, heads, white):
    """Where the notes of one line of music, each its rhythm and place, are seen at last."""
    voice = [_Symbol(rhythm, place) for rhythm, place in notes]
    chords = [[symbol] for symbol in voice]
    placed = at_their_heads(voice, chords, [(60, 140)], heads, SPACE, white)
    return [each.image_coordinates for each in placed]


def test_a_half_note_is_seen_at_its_own_white_head():
    notes = [("note_4", (102, 100)), ("note_2", (205, 90)), ("note_4", (398, 100))]
    heads = [_head(100, 100), _head(400, 100)]
    assert _seen(notes, heads, [_head(260, 90)]) == [(100, 100), (260, 90), (400, 100)]


def test_a_half_note_takes_no_white_head_beyond_the_notes_beside_it():
    notes = [("note_4", (102, 100)), ("note_2.", (170, 90)), ("note_4", (198, 100))]
    heads = [_head(100, 100), _head(200, 100)]
    assert _seen(notes, heads, [_head(60, 90), _head(240, 90)])[1] == (170, 90)


def test_long_notes_in_a_row_take_the_white_heads_in_their_order():
    notes = [("note_2", (150, 90)), ("note_1", (180, 90)), ("note_2", (330, 90))]
    white = [_head(120, 90), _head(220, 90), _head(320, 90)]
    assert [x for x, _y in _seen(notes, [], white)] == [120, 220, 320]


def test_a_half_note_seen_far_off_takes_the_one_white_head_between_its_neighbours():
    notes = [("note_4", (100, 100)), ("note_2", (165, 90)), ("note_4", (400, 100))]
    heads = [_head(100, 100), _head(400, 100)]
    assert _seen(notes, heads, [_head(260, 90)])[1] == (260, 90)


def test_the_heads_of_another_staff_stand_between_no_two_notes_of_this_one():
    notes = [("note_4", (100, 100)), ("note_4", (120, 90)), ("note_4", (400, 100))]
    heads = [_head(100, 100), _head(260, 90), _head(400, 100), _head(180, 330), _head(330, 330)]
    assert _seen(notes, heads, [])[1] == (260, 90)


def test_a_quarter_note_takes_no_white_head_nor_a_half_note_a_filled_one():
    assert _seen([("note_4", (100, 100))], [], [_head(120, 100)]) == [(100, 100)]
    assert _seen([("note_2", (100, 100))], [_head(120, 100)], []) == [(100, 100)]


def test_a_single_note_seen_far_off_takes_the_one_head_left_between_its_neighbours():
    heads = [_head(x, 100) for x in (100, 180, 260)]
    seen = [[(102.0, 100.0)], [(110.0, 100.0)], [(258.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads]


def test_heights_tell_the_notes_of_a_run_that_was_seen_bunched():
    """A run up a scale, as homr saw one: the third note nearer to the second one's head."""
    heads = [_head(100, 118), _head(159, 108), _head(214, 97), _head(270, 87), _head(328, 77)]
    seen = [[(78.0, 121.0)], [(91.0, 111.0)], [(175.0, 100.0)], [(268.0, 90.0)], [(312.0, 80.0)]]
    assert heads_of(seen, heads, 20.75) == [[head] for head in heads]


def test_a_note_seen_near_the_head_before_its_own_takes_the_one_at_its_height():
    """The last of a run, seen three spaces from its head, with a rest's blot after it."""
    heads = [_head(100, 122), _head(153, 113), _head(206, 102), _head(263, 379)]
    seen = [[(83.0, 124.0)], [(138.0, 114.0)], [(148.0, 103.0)]]
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads[:3]]


def test_a_note_whose_head_was_missed_takes_no_other():
    """Two notes and one head between two that are sure: which of them it is, nothing says."""
    heads = [_head(x, 100) for x in (100, 210, 300)]
    seen = [[(100.0, 100.0)], [(150.0, 100.0)], [(152.0, 100.0)], [(300.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [None], [None], [heads[2]]]


def test_a_step_up_or_down_tells_more_than_a_space_along():
    heads = [_head(100, 100), _head(130, 90)]
    assert heads_of([[(104.0, 90.0)]], heads, SPACE) == [[heads[1]]]


def test_the_last_note_seen_at_the_head_before_its_own_takes_the_one_left():
    heads = [_head(100, 100), _head(160, 100)]
    assert heads_of([[(100.0, 100.0)], [(102.0, 100.0)]], heads, SPACE) == [[heads[0]], [heads[1]]]


def test_a_white_note_at_another_height_leaves_a_far_head_to_the_note_beside_it():
    heads = [_head(x, 100) for x in (100, 210, 300)]
    seen = [[(100.0, 100.0)], [(150.0, 80.0)], [(152.0, 100.0)], [(300.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [None], [heads[1]], [heads[2]]]


def test_a_white_note_takes_no_blot_at_another_height():
    heads = [_head(100, 100), _head(180, 160), _head(260, 100)]
    seen = [[(100.0, 100.0)], [(182.0, 100.0)], [(260.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [None], [heads[2]]]


UPPER, LOWER = Staff(50, 100, 950, 180), Staff(50, 340, 950, 420)
"""The two staves of a piano, their lines 20 pixels apart."""


def _hand(clef: str, position: str, *notes: tuple[str, float, float]) -> list[_Symbol]:
    return [
        _Symbol(clef, (60, 140), "_", position.rstrip("2")),  # a clef is both voices'
        *(_Symbol("note_8", (x, y), pitch, position) for pitch, x, y in notes),
    ]


@pytest.mark.parametrize(
    ("clef", "position", "pitch", "seen", "height"),
    [
        ("clef_G2", "upper", "G4", 175, 160),  # on the clef's own line, the second from below
        ("clef_G2", "upper", "C4", 230, 200),  # a ledger line under the staff
        ("clef_G2", "upper2", "A5", 60, 80),  # a second voice's, over it
        ("clef_F4", "lower", "F3", 395, 360),
        ("clef_F4", "lower", "C4", 300, 320),  # nearer the other hand's notes than its own
        ("clef_C3", "upper", "C4", 175, 140),
    ],
)
def test_a_note_is_as_high_as_its_pitch_is_on_its_staff(clef, position, pitch, seen, height):
    voice = _hand(clef, position, (pitch, 300, seen))
    placed = as_high_as_written(voice, [UPPER, LOWER], SPACE)
    assert placed[1].image_coordinates == (300, height)
    assert voice[1].image_coordinates == (300, seen)  # what homr read is not changed


def test_the_height_follows_a_change_of_clef_in_the_same_hand():
    voice = [
        *_hand("clef_F4", "lower", ("C3", 200, 390)),
        *_hand("clef_G2", "lower", ("G4", 400, 390)),
    ]
    placed = as_high_as_written(voice, [UPPER, LOWER], SPACE)
    assert [each.image_coordinates for each in placed[1::2]] == [(200, 390), (400, 400)]


def test_a_note_seen_far_from_where_its_pitch_is_stays_where_it_was_seen():
    """homr has the pitch wrong, or the clef: an octave is three and a half spaces."""
    voice = _hand("clef_G2", "upper", ("G5", 300, 160))
    assert as_high_as_written(voice, [UPPER, LOWER], SPACE) == voice


def test_a_rest_and_a_note_before_any_clef_stay_where_they_were_seen():
    voice = [_Symbol("note_8", (200, 150), "G4", "upper"), _Symbol("rest_8", (300, 150), "_")]
    assert as_high_as_written(voice, [UPPER, LOWER], SPACE) == voice


def test_a_note_seen_far_from_its_pitch_is_on_the_staff_of_the_notes_beside_it():
    """homr is surer of the pitch: seen anywhere, a low note of the left hand is one."""
    voice = _hand("clef_F4", "lower", ("F3", 200, 362), ("D2", 300, 300), ("G2", 400, 418))
    placed = as_high_as_written(voice, [UPPER, LOWER], SPACE)
    assert [each.image_coordinates for each in placed[1:]] == [(200, 360), (300, 450), (400, 420)]


def test_the_notes_of_another_line_do_not_say_which_staff_a_note_is_on():
    voice = _hand("clef_F4", "lower", ("F3", 200, 362))
    voice += [_Symbol("newline"), *_hand("clef_F4", "lower", ("D2", 300, 290))]
    assert as_high_as_written(voice, [UPPER, LOWER], SPACE)[-1].image_coordinates == (300, 290)


def _hands(*notes: tuple[str, str, tuple[float, float]]) -> list[tuple[float, float] | None]:
    """Where notes are seen at last that homr has begin one by one, each with its hand."""
    heads = [_head(x, 100) for x in (100, 160, 220, 280)] + [_head(x, 300) for x in (100, 190, 280)]
    voice = [_Symbol(rhythm, place, position=hand) for hand, rhythm, place in notes]
    chords = [[symbol] for symbol in voice]
    placed = at_their_heads(voice, chords, [(60, 420)], heads, SPACE)
    return [each.image_coordinates for each in placed]


def test_a_note_out_of_step_with_the_other_hand_takes_the_head_left_in_its_own():
    """homr has the lower note before the upper two, where the page has it between them."""
    seen = _hands(
        ("upper", "note_8", (100, 100)),
        ("lower", "note_4", (100, 300)),
        ("lower", "note_4", (150, 300)),
        ("upper", "note_8", (200, 100)),
        ("upper", "note_8", (225, 100)),
        ("upper", "note_8", (280, 100)),
        ("lower", "note_4", (280, 300)),
    )
    assert seen == [
        (100, 100),
        (100, 300),
        (190, 300),
        (160, 100),
        (220, 100),
        (280, 100),
        (280, 300),
    ]


def test_a_note_takes_no_head_beyond_its_own_voice_or_at_another_height():
    before = ("upper", "note_8", (160, 100))
    assert _hands(before, ("upper", "note_8", (170, 180)))[1] == (170, 180)
    assert _hands(("lower", "note_4", (190, 300)), ("lower", "note_4", (194, 300)))[0] != (280, 300)
