"""Spacing along the line (E4-1): notes stand as far apart as LilyPond 2.26 sets them.

``tests/fixtures/spacing/lilypond.json`` holds, for each probe score, the distances between the
heads of one line that LilyPond does not stretch (``tools/fidelity/spacing_curve.py`` makes it).
A score laid out wide, so that its one line keeps its natural spacing, must show the same.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from bisect import bisect_right
from fractions import Fraction
from itertools import pairwise
from pathlib import Path

import pytest

from euterpes.core.engraving import LayoutOptions, Spacing, layout_score
from euterpes.core.engraving.analysis import common_shortest, space
from euterpes.core.lilypond import parse
from euterpes.core.timing import Timeline
from euterpes.paths import resource_path

PROBES = json.loads(
    (Path(__file__).resolve().parents[2] / "fixtures" / "spacing" / "lilypond.json").read_text(
        encoding="utf-8"
    )
)
TOLERANCE = 0.15
"""How far, in staff spaces, a distance may stand from LilyPond's."""


def _steps(text: str) -> list[list[float]]:
    """The distances between neighbouring heads, bar by bar, of a score laid out wide."""
    score = parse(text).score
    layout = layout_score(score, LayoutOptions(width=1000, title=False))
    events = {event.id: event for event in score.events()}
    starts = [bar.start for bar in score.bars]
    heads = sorted(
        {
            (box.left, bisect_right(starts, events[event_id].onset) - 1)
            for box, event_id, note in layout.targets
            if note is not None
        }
    )
    bars: list[list[float]] = [[] for _ in score.bars]
    for (before, bar), (after, later) in pairwise(heads):
        if bar == later:
            bars[bar].append(after - before)
    return bars


@pytest.mark.parametrize("name", sorted(PROBES))
def test_notes_in_a_bar_stand_as_far_apart_as_lilypond_sets_them(name):
    drawn = _steps(PROBES[name]["ly"])
    for ours, theirs in zip(drawn, PROBES[name]["bars"], strict=True):
        assert len(ours) == len(theirs)
        for got, want in zip(ours, theirs, strict=True):
            assert got == pytest.approx(want, abs=TOLERANCE)


def test_sixteenths_beside_a_long_note_are_as_far_apart_as_in_a_bar_of_sixteenths():
    beside = PROBES["long-note-and-sixteenths"]["bars"][0][-1]
    alone = PROBES["sixteenths"]["bars"][0][0]
    assert beside == pytest.approx(alone, abs=TOLERANCE)
    drawn = _steps(PROBES["long-note-and-sixteenths"]["ly"])[0][-1]
    assert drawn == pytest.approx(alone, abs=TOLERANCE)


def test_no_two_whole_notes_of_a_staff_overlap():
    score = parse(PROBES["whole"]["ly"]).score
    layout = layout_score(score, LayoutOptions(width=1000, title=False))
    boxes = sorted((box.left, box.right) for box, _, note in layout.targets if note is not None)
    for (_, right), (left, _) in pairwise(boxes):
        assert right <= left


def test_the_common_shortest_note_is_the_shortest_of_most_bars():
    from euterpes.core.engraving.analysis import analyse

    score = parse(PROBES["quarters-then-eighths"]["ly"]).score
    assert common_shortest(analyse(score)) == Fraction(1, 4)
    tied = parse(PROBES["two-quarter-bars-two-eighth-bars"]["ly"]).score
    assert common_shortest(analyse(tied)) == Fraction(1, 8)


def test_a_longer_time_never_asks_for_less_room():
    times = [Fraction(1, 32), Fraction(1, 16), Fraction(1, 8), Fraction(1, 4), Fraction(1, 2)]
    for shortest in (Fraction(1, 16), Fraction(1, 4)):
        rooms = [space(time, shortest) for time in [*times, Fraction(1), Fraction(2)]]
        assert rooms == sorted(rooms)


CONSTANT_SPEED_DIGESTS = {
    "minuet": "215e859f3abcecef",
    "mozart-menuet-kv-2": "d129d2ec4db0d294",
}
"""The digests of the constant-speed display lists: every place along the line is as before E4-1.

The minuet's is that of 2026-12-24: its tempo mark is drawn larger and its staff stands higher, and
no ``x`` of it moved.
"""


@pytest.mark.parametrize("name", sorted(CONSTANT_SPEED_DIGESTS))
def test_constant_speed_layouts_are_those_of_before_the_engraved_spacing_changed(name):
    if name == "minuet":
        path = Path(__file__).resolve().parents[2] / "fixtures" / "scores" / "minuet.ly"
    else:
        path = Path(resource_path("library_seed")) / name / f"{name}.ly"
    score = parse(path.read_text(encoding="utf-8")).score
    laid = layout_score(
        score,
        LayoutOptions(width=120, spacing=Spacing.CONSTANT_SPEED),
        Timeline(score).written_seconds,
    )
    lines = [
        item.__class__.__name__
        + repr(
            sorted(
                (key, round(value, 6) if isinstance(value, float) else str(value))
                for key, value in dataclasses.asdict(item).items()
            )
        )
        for system in laid.systems
        for item in system.items
    ]
    assert (
        hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:16]
        == (CONSTANT_SPEED_DIGESTS[name])
    )


def test_the_default_spacing_is_the_engraved_one():
    assert LayoutOptions().spacing is Spacing.ENGRAVED
