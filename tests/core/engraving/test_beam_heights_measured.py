"""Beams lie where LilyPond 2.26 lays them, to the hundredth of a staff space.

The answers are its own (``tools/probes/beam_heights.py``): random beams of single notes and of
chords, of like and of mixed values, of one to four strokes, at full size, of grace notes, and
over notes of two staves.
"""

import json
from pathlib import Path

import pytest

from euterpes.core.engraving.beam_quanting import BeamedStem, beam_positions

ANSWERS = Path(__file__).parents[2] / "fixtures" / "lilypond" / "beam_heights.json"


def _sort(size, stems):
    if any(stem[5] for stem in stems):
        return "two staves"
    return "full size" if size == 1.0 else "grace notes"


@pytest.mark.parametrize("sort", ["full size", "grace notes", "two staves"])
def test_beams_lie_where_lilypond_lays_them(sort):
    asked, wrong = 0, []
    for size, span, given, left, right in json.loads(ANSWERS.read_text(encoding="utf-8")):
        if _sort(size, given) != sort:
            continue
        asked += 1
        stems = [BeamedStem(x, (low, high), n, up, lift) for x, low, high, n, up, lift in given]
        found = beam_positions(stems, span, 0.48 * size, 0.1, None, size)
        if found != pytest.approx((left, right), abs=0.01):
            wrong.append((given, (left, right), found))
    assert asked == 300
    assert not wrong
