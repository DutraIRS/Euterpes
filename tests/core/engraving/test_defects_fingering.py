"""The recorded fingering faults (E0-5): one test for each, marked while the fault holds.

Each fixture is ``tests/fixtures/defects/F###.ly``; ``status-fingering.json`` says what was seen
and what LilyPond draws. A test marked ``xfail(strict=True)`` fails today; when the fault is
fixed it starts to pass and the file complains until the mark is removed.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.canvas import TEXT_SIZE, ink_box
from euterpes.core.engraving.primitives import Glyph, Polygon, Primitive, Text
from euterpes.core.lilypond import parse

DEFECTS = Path(__file__).resolve().parents[2] / "fixtures" / "defects"


def _drawn(fault: str) -> tuple[list[Primitive], tuple[float, ...]]:
    """Everything drawn for a fault's file, and the tops of its staves."""
    document = parse((DEFECTS / f"{fault}.ly").read_text(encoding="utf-8"))
    layout = layout_score(document.score, LayoutOptions(width=120.0, title=False), None)
    system = layout.systems[0]
    return list(system.items), tuple(system.staff_tops)


def _heads(items: list[Primitive]) -> list[Glyph]:
    found = [i for i in items if isinstance(i, Glyph) and i.name.startswith("notehead")]
    return sorted(found, key=lambda glyph: (glyph.x, glyph.y))


def _digits(items: list[Primitive], event: int | None = None) -> list[Glyph]:
    return [
        i
        for i in items
        if isinstance(i, Glyph)
        and i.name.startswith("fingering")
        and (event is None or i.event_id == event)
    ]


@pytest.mark.xfail(strict=True, reason="F038")
def test_f038_a_tweaked_fingering_direction_down_puts_the_digit_below_its_head():
    items, _tops = _drawn("F038")
    head = _heads(items)[1]
    (digit,) = _digits(items, head.event_id)
    assert digit.name == "fingering5"
    assert digit.y > head.y


@pytest.mark.xfail(strict=True, reason="F064")
def test_f064_without_stem_support_the_digits_over_a_beamed_chord_share_one_row():
    items, _tops = _drawn("F064")
    rows = [d.y for d in _digits(items) if d.name == "fingering3"]
    assert len(rows) == 4
    assert max(rows) - min(rows) < 0.05


def test_f132_a_digit_over_a_stem_down_note_stands_above_its_head_and_over_it():
    items, _tops = _drawn("F132")
    for head in _heads(items):
        (digit,) = _digits(items, head.event_id)
        assert digit.y < head.y
        assert abs(digit.x - head.x) < head.scale * 1.0


def test_f171_a_cross_staff_chords_digits_stand_next_to_its_heads_not_by_the_other_staff():
    items, tops = _drawn("F171")
    first = _heads(items)[0].event_id
    heads = [h for h in _heads(items) if h.event_id == first]
    below = next(d for d in _digits(items, first) if d.name == "fingering1")
    above = next(d for d in _digits(items, first) if d.name == "fingering3")
    assert below.y > max(h.y for h in heads)
    assert below.y < tops[1]
    assert above.y < min(h.y for h in heads)


def test_f178_stacks_of_digits_between_two_staves_do_not_overlap_each_other():
    items, _tops = _drawn("F178")
    boxes = [ink_box(d) for d in _digits(items)]
    assert len(boxes) == 5
    for at, one in enumerate(boxes):
        for two in boxes[at + 1 :]:
            assert one is not None
            assert two is not None
            apart = one[1] <= two[0] or two[1] <= one[0] or one[3] <= two[2] or two[3] <= one[2]
            assert apart


def test_f287_two_fingerings_on_one_note_are_both_drawn_the_first_written_lowest():
    items, _tops = _drawn("F287")
    for head in _heads(items):
        names = {d.name: d.y for d in _digits(items, head.event_id)}
        assert set(names) == {"fingering0", "fingering1"}
        assert names["fingering0"] < names["fingering1"]


def test_f292_a_finger_markup_is_drawn_and_fontsize_minus_two_shrinks_it_by_a_third_of_an_octave():
    items, _tops = _drawn("F292")
    assert {digit.name for digit in _digits(items)} == {"fingering2", "fingering3"}  # as ``-3``
    (small,) = (i for i in items if isinstance(i, Text))
    assert small.text == "3"
    assert small.size == pytest.approx(TEXT_SIZE * 2 ** (-2 / 6), rel=0.02)


def test_f293_a_fingering_under_a_beamed_stem_down_note_stands_below_the_beam():
    items, _tops = _drawn("F293")
    beams = [i for i in items if isinstance(i, Polygon)]
    assert beams
    for head in _heads(items):
        (digit,) = _digits(items, head.event_id)
        own = [max(y for _x, y in b.points) for b in beams if b.event_id == head.event_id]
        assert own
        assert digit.y - 1.0 >= min(own)


@pytest.mark.xfail(strict=True, reason="F335")
def test_f335_fingerings_below_a_chord_stack_in_the_order_written_the_first_nearest():
    items, _tops = _drawn("F335")
    digits = {d.name: d.y for d in _digits(items)}
    assert digits["fingering2"] < digits["fingering4"]
