"""Automatic beaming follows the groups LilyPond 2.26 makes in each metre.

The expected sizes were read from LilyPond 2.26 by printing the number of stems of every beam
of a run of equal notes (two bars' worth) in each metre.
"""

from __future__ import annotations

import pytest

from euterpes.core.engraving.notation import beam_groups
from euterpes.core.lilypond import parse

CASES = [
    ("3/8", 8, 12, [3, 3, 3, 3]),
    ("6/8", 8, 12, [3, 3, 3, 3]),
    ("9/8", 8, 18, [3, 3, 3, 3, 3, 3]),
    ("12/8", 8, 24, [3] * 8),
    ("5/8", 8, 10, [3, 2, 3, 2]),
    ("2/8", 8, 8, [2, 2, 2, 2]),
    ("4/8", 8, 16, [2] * 8),
    ("7/8", 8, 14, []),
    ("2/4", 8, 8, [2, 2, 2, 2]),
    ("3/4", 8, 12, [6, 6]),
    ("4/4", 8, 16, [4, 4, 4, 4]),
    ("3/8", 16, 24, [6, 6, 6, 6]),
    ("6/8", 16, 24, [6, 6, 6, 6]),
    ("5/8", 16, 20, [6, 4, 6, 4]),
    ("2/8", 16, 16, [4, 4, 4, 4]),
    ("5/8", 32, 40, [12, 8, 12, 8]),
    ("6/16", 16, 12, [3, 3, 3, 3]),
    ("3/16", 16, 12, []),
]


@pytest.mark.parametrize(("metre", "kind", "count", "sizes"), CASES)
def test_a_run_of_equal_notes_is_beamed_in_the_groups_lilypond_makes(metre, kind, count, sizes):
    score = parse(f"{{ \\time {metre} \\repeat unfold {count} {{ c''{kind} }} }}").score
    groups = beam_groups(list(score.events()), score)
    assert [len(group) for group in groups] == sizes
