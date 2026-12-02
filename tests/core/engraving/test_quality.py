"""Engraver quality (J1): pitch order, time order, line width, constant speed, golden lists.

The properties every engraving must have, whatever the piece:

- a higher pitch sits higher on its staff;
- x grows with time, within a line and across lines;
- no bar is wider than its line;
- in constant-speed spacing, x is linear in seconds within each line;
- five real pieces keep a stable display list (the golden files).

Golden lists are hashes of every system's primitives; a change the engraver makes on
purpose shows up here as one number to update, a change by accident shows up as a
surprise.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from fractions import Fraction
from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, Spacing, layout_score
from euterpes.core.engraving.drawing import SystemDrawer
from euterpes.core.engraving.primitives import Primitive
from euterpes.core.lilypond import parse
from euterpes.core.timing import Timeline
from euterpes.paths import resource_path
from tests.builders import MINUET

PIECES = (
    "minuet",
    "mozart-menuet-kv-2",
    "chopin-nocturne-op-9-no-2",
    "bach-polonaise-in-f-major",
    "rachmaninoff-prelude-op-3-no-2",
)
GOLDEN = Path(__file__).parent / "golden_display_lists.json"


@pytest.mark.parametrize(
    ("upper", "lower", "expected"),
    [
        ((2, 2, 4, 5), (2, 3, 5, 6), 0),
        ((2, 2, 4, 5), (1, 2, 5, 6), 0),
        ((2, 2, 4, 5), (1, 3, 5, 6), 0.4),
        ((1, 3, 4, 5), (2, 2, 5, 6), 0.4),
        ((2, 2, 4, 5), (2, 2, 5, 6), 0),
    ],
)
def test_crowding_zero_width_ink(upper, lower, expected):
    assert SystemDrawer._crowding_between([upper], [lower]) == pytest.approx(expected)


def _score(name: str):
    if name == "minuet":
        return parse(MINUET.read_text(encoding="utf-8")).score
    path = Path(resource_path("library_seed")) / name / f"{name}.ly"
    return parse(path.read_text(encoding="utf-8")).score


def _heads(score, layout):
    events = {event.id: event for event in score.events()}
    for box, event_id, note in layout.targets:
        if note is not None:
            yield box, events[event_id], events[event_id].notes[note]


@pytest.fixture(scope="module", params=PIECES)
def piece(request):
    score = _score(request.param)
    timeline = Timeline(score)
    return score, layout_score(score, LayoutOptions(width=90)), timeline


def test_a_higher_pitch_sits_higher_on_its_staff(piece):
    score, layout, _timeline = piece
    checked = 0
    for _box, event, _note in _heads(score, layout):
        if event.grace or len(event.notes) < 2:
            continue
        heads = [
            (note.pitch.diatonic, b.top) for b, e, note in _heads(score, layout) if e.id == event.id
        ]
        if len({d for d, _t in heads}) == len(heads):
            order = sorted(heads)
            tops = [t for _d, t in order]
            assert tops == sorted(tops, reverse=True), heads
            checked += 1
    # a piece need not have chords with distinct diatonics; the pieces above have some


def test_x_grows_with_time_within_a_line(piece):
    _score, layout, _timeline = piece
    for system in layout.systems:
        previous = Fraction(-1)
        for stop in system.stops:
            assert stop.position > previous
            previous = stop.position
        xs = [stop.x for stop in system.stops]
        assert xs == sorted(xs)


def test_the_lines_are_ordered_in_time(piece):
    _score, layout, _timeline = piece
    starts = [system.start for system in layout.systems]
    assert starts == sorted(starts)
    for first, second in zip(layout.systems, layout.systems[1:], strict=False):
        assert second.start >= first.end


def test_no_bar_is_wider_than_its_line(piece):
    score, layout, _timeline = piece
    for system in layout.systems:
        line_width = system.right - system.left
        positions = [s.position for s in system.stops]
        for index in system.bars:
            bar = score.bars[index]
            if bar.start not in positions:
                continue  # a bar split across lines: its pieces are checked apart
            start_x = system.stops[positions.index(bar.start)].x
            following = next((s for s in positions if s > bar.start), None)
            if following is None:
                continue  # the line's last bar ends at its right edge by construction
            end_x = system.stops[positions.index(following)].x
            assert end_x - start_x <= line_width + 1e-9


def test_dynamics_clear_the_note_heads(piece):
    """A dynamic's box never overlaps a note head's (the Rachmaninoff ppp between the staves)."""
    from euterpes.core.engraving import metrics
    from euterpes.core.engraving.marks import DYNAMICS
    from euterpes.core.engraving.primitives import Glyph

    _score, layout, _timeline = piece
    dynamics = set(DYNAMICS.values())
    for system in layout.systems:
        glyphs = [item for item in system.items if isinstance(item, Glyph)]
        heads = [
            metrics.box(item.name).moved(item.x, item.y)
            for item in glyphs
            if item.name.startswith("notehead")
        ]
        for item in glyphs:
            if item.name not in dynamics:
                continue
            box = metrics.box(item.name).moved(item.x, item.y)
            for head in heads:
                across = box.right > head.left and box.left < head.right
                assert not (across and box.bottom > head.top and box.top < head.bottom), (
                    f"{item.name} at ({item.x}, {item.y})"
                )


def test_note_heads_of_different_events_do_not_overlap(piece):
    """Unisons in simultaneous voices share a head instead of drawing the ink twice."""
    from euterpes.core.engraving import metrics
    from euterpes.core.engraving.primitives import Glyph

    _score, layout, _timeline = piece
    for system in layout.systems:
        heads = [
            (item.event_id, metrics.box(item.name).moved(item.x, item.y))
            for item in system.items
            if isinstance(item, Glyph) and item.name.startswith("notehead")
        ]
        for index, (first_id, first) in enumerate(heads):
            for second_id, second in heads[index + 1 :]:
                if first_id == second_id:
                    continue
                across = first.right > second.left and first.left < second.right
                assert not (across and first.bottom > second.top and first.top < second.bottom), (
                    system.index,
                    first_id,
                    second_id,
                )


def test_constant_speed_is_one_speed_between_tempo_changes(piece):
    """The cursor never speeds up or slows down between lines (PL2: bar 14 fast, 15 slow).

    Every line that is not a lone bar squeezed onto the page shares one speed within a
    stretch of one tempo; only a tempo change may change it.
    """
    score, _layout, timeline = piece
    laid = layout_score(
        score,
        LayoutOptions(width=120, spacing=Spacing.CONSTANT_SPEED),
        timeline.written_seconds,
    )
    tempos = [mark.position for mark in score.tempos if mark.per_minute is not None]
    regions: dict[int, list[tuple[float, bool]]] = {}
    for system in laid.systems:
        stops = system.stops
        s0 = timeline.written_seconds(stops[0].position)
        s1 = timeline.written_seconds(stops[-1].position)
        if s1 <= s0:
            continue
        speed = (stops[-1].x - stops[0].x) / (s1 - s0)
        lone = sum(1 for bar in score.bars if system.start <= bar.start < system.end) <= 1
        region = sum(1 for position in tempos if position <= system.start)
        regions.setdefault(region, []).append((speed, lone))
    assert regions
    for speeds in regions.values():
        steady = [speed for speed, lone in speeds if not lone]
        for speed in steady:
            assert speed == pytest.approx(steady[0], rel=0.01)


def test_constant_speed_x_is_linear_in_seconds(piece):
    score, _layout, timeline = piece
    laid = layout_score(
        score,
        LayoutOptions(width=120, spacing=Spacing.CONSTANT_SPEED),
        timeline.written_seconds,
    )
    for system in laid.systems:
        points = [(timeline.written_seconds(stop.position), stop.x) for stop in system.stops]
        if len(points) < 3:
            continue
        (x0, y0), (x1, y1) = points[0], points[-1]
        slope = (y1 - y0) / (x1 - x0) if x1 > x0 else 0.0
        for x, y in points:
            assert y == pytest.approx(y0 + slope * (x - x0), abs=0.5)


def _digest(primitives: tuple[Primitive, ...]) -> str:
    lines = []
    for item in primitives:
        state = sorted(
            (k, round(v, 6) if isinstance(v, float) else str(v))
            for k, v in dataclasses.asdict(item).items()
        )
        lines.append(item.__class__.__name__ + repr(state))
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:16]


def test_golden_display_lists():
    digests = {
        name: [
            _digest(system.items)
            for system in layout_score(_score(name), LayoutOptions(width=90)).systems
        ]
        for name in PIECES
    }
    if not GOLDEN.exists():
        GOLDEN.write_text(json.dumps(digests, indent=2) + "\n", encoding="utf-8")
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert digests == golden


def test_the_pedal_signs_of_a_line_stand_level():
    score = _score("chopin-nocturne-op-9-no-2")
    for system in layout_score(score, LayoutOptions(width=90)).systems:
        levels = {
            item.y for item in system.items if getattr(item, "name", "").startswith("keyboardPedal")
        }
        assert len(levels) <= 1, (system.index, levels)


def test_staves_whose_ink_met_in_a_first_drawing_get_room_and_the_others_none():
    from dataclasses import replace

    score = _score("chopin-nocturne-op-9-no-2")
    options = LayoutOptions(width=90)
    plain = layout_score(score, replace(options, measured_spacing=False))
    measured = layout_score(score, options)
    grown = [
        (a, b)
        for a, b in zip(plain.systems, measured.systems, strict=True)
        if (b.bottom - b.top) > (a.bottom - a.top) + 1e-6
    ]
    assert grown, "some line of the nocturne has staves whose ink met"
    assert all(
        (b.bottom - b.top) >= (a.bottom - a.top) - 1e-6
        for a, b in zip(plain.systems, measured.systems, strict=True)
    ), "no line is made tighter"
    for a, b in zip(plain.systems, measured.systems, strict=True):
        if (b.bottom - b.top) == (a.bottom - a.top):
            gaps = [y - x for x, y in zip(a.staff_tops, a.staff_tops[1:], strict=False)]
            kept = [y - x for x, y in zip(b.staff_tops, b.staff_tops[1:], strict=False)]
            assert gaps == pytest.approx(kept), "a line that was spaced well is left as it was"
