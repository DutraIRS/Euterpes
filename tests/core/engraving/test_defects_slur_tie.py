"""Recorded slur and tie faults (group slur-tie): which still hold.

Each test states what LilyPond draws for the file ``tests/fixtures/defects/<id>.ly``. A test
marked ``xfail(strict=True)`` fails today; when the fault is fixed the mark must go.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, layout_score
from euterpes.core.engraving.canvas import ink_box
from euterpes.core.engraving.primitives import Curve, Glyph
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.syntax import Severity

FOLDER = Path(__file__).parents[2] / "fixtures" / "defects"


def _layout(fault: str):
    score = parse((FOLDER / f"{fault}.ly").read_text(encoding="utf-8")).score
    return layout_score(score, LayoutOptions(width=90))


def _items(layout, kind):
    return [item for system in layout.systems for item in system.items if isinstance(item, kind)]


def _heads(system):
    return [i for i in system.items if isinstance(i, Glyph) and i.name.startswith("notehead")]


def _fingers(layout):
    return [g for g in _items(layout, Glyph) if g.name.startswith("fingering")]


def _y_at(curve: Curve, x: float) -> float:
    """The curve's y where it crosses x, by sampling."""
    best = None
    for step in range(201):
        t = step / 200
        u = 1 - t
        w = (u**3, 3 * u * u * t, 3 * u * t * t, t**3)
        pts = (curve.start, curve.control1, curve.control2, curve.end)
        px = sum(a * p[0] for a, p in zip(w, pts, strict=True))
        py = sum(a * p[1] for a, p in zip(w, pts, strict=True))
        if best is None or abs(px - x) < best[0]:
            best = (abs(px - x), py)
    assert best is not None
    return best[1]


def _passes_through(curve: Curve, box) -> bool:
    for step in range(1, 100):
        t = step / 100
        u = 1 - t
        w = (u**3, 3 * u * u * t, 3 * u * t * t, t**3)
        pts = (curve.start, curve.control1, curve.control2, curve.end)
        px = sum(a * p[0] for a, p in zip(w, pts, strict=True))
        py = sum(a * p[1] for a, p in zip(w, pts, strict=True))
        if box[0] < px < box[1] and box[2] < py < box[3]:
            return True
    return False


def test_f121_each_note_of_a_chord_has_its_own_tie_between_the_chords():
    layout = _layout("F121")
    heads = _heads(layout.systems[0])
    ties = _items(layout, Curve)
    assert len(ties) == 3
    first_x = min(h.x for h in heads)
    second_x = max(h.x for h in heads)
    assert all(first_x < t.start[0] < t.end[0] < second_x + 0.5 for t in ties)


def test_f220_a_slur_across_a_break_has_a_part_on_each_line():
    layout = _layout("F220")
    assert len(layout.systems) == 2
    second = layout.systems[1]
    curves = [i for i in second.items if isinstance(i, Curve)]
    assert len(curves) == 1
    first_head = min(h.x for h in _heads(second))
    assert curves[0].start[0] <= first_head


def test_f232_a_slur_clears_the_higher_notes_under_it():
    layout = _layout("F232")
    (slur,) = _items(layout, Curve)
    for head in _heads(layout.systems[0])[1:-1]:
        centre = head.x + 0.6
        assert _y_at(slur, centre) < head.y - 0.5


def test_f245_a_slur_does_not_run_through_fingerings():
    layout = _layout("F245")
    boxes = [ink_box(f) for f in _fingers(layout)]
    assert boxes
    assert not any(_passes_through(c, b) for c in _items(layout, Curve) for b in boxes)


def test_f261_a_slur_stays_near_its_end_notes_and_clears_fingerings():
    layout = _layout("F261")
    heads = _heads(layout.systems[0])
    first = _items(layout, Curve)[0]
    last = heads[3]
    assert abs(first.start[1] - heads[0].y) < 1.5
    assert abs(first.end[1] - last.y) < 1.5
    boxes = [ink_box(f) for f in _fingers(layout)]
    assert not any(_passes_through(c, b) for c in _items(layout, Curve) for b in boxes)


def test_f265_a_slur_under_two_stem_up_quarters_stays_close_to_them():
    layout = _layout("F265")
    heads = _heads(layout.systems[0])
    first = _items(layout, Curve)[0]
    assert first.start[1] - heads[0].y < 1.5
    assert first.end[1] - heads[1].y < 1.5


def test_f276_slurs_on_beamed_groups_rise_above_the_group_when_it_is_high():
    layout = _layout("F276")
    heads = _heads(layout.systems[0])
    second = _items(layout, Curve)[1]
    assert min(second.control1[1], second.control2[1]) < min(h.y for h in heads[4:])


def test_f278_slurs_over_mixed_stem_directions_go_below_as_lilypond_puts_them():
    layout = _layout("F278")
    heads = _heads(layout.systems[0])
    for slur, group in zip(_items(layout, Curve), (heads[:4], heads[4:]), strict=True):
        assert slur.control1[1] > max(h.y for h in group)


@pytest.mark.xfail(strict=True, reason="F282")
def test_f282_alter_broken_direction_is_read_without_errors():
    text = (FOLDER / "F282.ly").read_text(encoding="utf-8")
    errors = [d for d in parse(text).diagnostics if d.severity is Severity.ERROR]
    assert errors == []


def test_f289_a_slur_written_after_a_tie_keeps_both():
    layout = _layout("F289")
    curves = _items(layout, Curve)
    heads = _heads(layout.systems[0])
    assert len(curves) == 2
    assert any(c.end[0] - c.start[0] > heads[3].x - heads[0].x - 1 for c in curves)


def test_f291_the_ties_of_a_chord_bend_up_for_the_upper_note_and_down_for_the_lower():
    curves = _items(_layout("F291"), Curve)
    assert len(curves) == 2
    upper = min(curves, key=lambda c: c.start[1])
    lower = max(curves, key=lambda c: c.start[1])
    assert upper.control1[1] < upper.start[1]
    assert lower.control1[1] > lower.start[1]


def test_f291_a_tie_written_with_a_side_keeps_it_on_its_note_and_others_stay_free():
    score = parse("{ <c'_~ e'^~ g'~>4 <c' e' g'> c'^~ c' d'~ d' }").score
    events = score.staves[0].voices[0].events
    first, single, plain = events[0], events[2], events[4]
    assert [note.tie_up for note in first.notes] == [False, True, None]
    assert [note.tie_up for note in single.notes] == [True]
    assert [note.tie_up for note in plain.notes] == [None]


def test_f296_a_slur_opening_on_a_note_with_a_fingering_is_drawn():
    assert len(_items(_layout("F296"), Curve)) == 1


def test_f307_a_slur_is_not_level_and_clears_the_inner_heads():
    layout = _layout("F307")
    (slur,) = _items(layout, Curve)
    assert abs(slur.start[1] - slur.end[1]) > 0.5
    for head in _heads(layout.systems[0])[1:-1]:
        assert _y_at(slur, head.x + 0.6) < head.y - 0.5


def test_f309_a_phrasing_slur_and_a_slur_on_one_note_go_to_different_sides():
    layout = _layout("F309")
    heads = _heads(layout.systems[0])
    curves = _items(layout, Curve)
    assert len(curves) == 3
    longest = max(curves, key=lambda c: c.end[0] - c.start[0])
    assert longest.control1[1] > max(h.y for h in heads)
    assert min(c.control1[1] for c in curves) < min(h.y for h in heads)


def test_f333_a_slur_under_ledger_notes_clears_the_heads_and_accidentals():
    layout = _layout("F333")
    (slur,) = _items(layout, Curve)
    boxes = [
        ink_box(g) for g in _items(layout, Glyph) if g.name.startswith(("notehead", "accidental"))
    ]
    assert not any(_passes_through(slur, b) for b in boxes)


def test_f341_a_slur_over_wide_beamed_intervals_rises_above_its_high_note():
    layout = _layout("F341")
    heads = _heads(layout.systems[0])
    first = _items(layout, Curve)[0]
    assert min(first.control1[1], first.control2[1]) < min(h.y for h in heads[:4]) - 1
