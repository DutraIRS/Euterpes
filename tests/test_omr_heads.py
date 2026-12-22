"""Which printed head each note homr read is, by the order both come in."""

from __future__ import annotations

from dataclasses import dataclass

from euterpes.omr_heads import at_their_heads, heads_of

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


def test_a_single_note_seen_far_off_takes_the_one_head_left_between_its_neighbours():
    heads = [_head(x, 100) for x in (100, 180, 260)]
    seen = [[(102.0, 100.0)], [(110.0, 100.0)], [(258.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[head] for head in heads]


def test_a_note_whose_head_was_missed_takes_no_other():
    """Two notes and one head between two that are sure: which of them it is, nothing says."""
    heads = [_head(x, 100) for x in (100, 210, 300)]
    seen = [[(100.0, 100.0)], [(150.0, 100.0)], [(152.0, 100.0)], [(300.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [None], [None], [heads[2]]]


def test_a_white_note_takes_no_blot_at_another_height():
    heads = [_head(100, 100), _head(180, 160), _head(260, 100)]
    seen = [[(100.0, 100.0)], [(182.0, 100.0)], [(260.0, 100.0)]]
    assert heads_of(seen, heads, SPACE) == [[heads[0]], [None], [heads[2]]]
