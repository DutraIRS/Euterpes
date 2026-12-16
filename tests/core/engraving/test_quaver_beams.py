"""Which notes share a beam in 3/4 and 4/4, as LilyPond beams them."""

import pytest

from euterpes.core.engraving.notation import beam_groups
from euterpes.core.lilypond import parse


def _beamed(metre, music):
    """How many notes each beam of the voice joins."""
    score = parse(f"\\relative c'' {{ \\time {metre} {music} }}").score
    return [len(group) for group in beam_groups(score.staves[0].voices[0].events, score)]


@pytest.mark.parametrize(
    ("music", "beams"),
    [
        ("c8 c c c c c", [6]),
        ("r8 c8 c c c c", [5]),
        ("c4 c8 c c c", [4]),
        ("c8 c c c r4", [4]),
        ("c8 c r c c c", [2, 3]),  # a rest ends a beam
        ("c8 c c16 c c8 c c", [2, 3, 2]),  # the beat with semiquavers stands alone
        ("c8 c c c c c c c c c c c", [6, 6]),  # never over a bar line
        ("\\tuplet 3/2 { c8 c c } c8 c c c", [3, 4]),
    ],
)
def test_three_four(music, beams):
    assert _beamed("3/4", music) == beams


@pytest.mark.parametrize(
    ("music", "beams"),
    [
        ("c8 c c c c c c c", [4, 4]),
        ("r8 c8 c c c4 c", [3]),
        ("c8 c c16 c c8 c4 c", [2, 3]),
    ],
)
def test_four_four_joins_quavers_by_halves(music, beams):
    assert _beamed("4/4", music) == beams


def test_other_metres_beam_beat_by_beat():
    assert _beamed("2/4", "c8 c c c") == [2, 2]
    assert _beamed("6/8", "c8 c c c c c") == [3, 3]


def test_a_beam_written_by_hand_wins():
    assert _beamed("3/4", "c8[ c] c[ c c c]") == [2, 4]


@pytest.mark.parametrize(
    "music",
    [
        "c8[ r16 c16] r4 r4",
        "c8[ \\slashedGrace d8 c c] r4 r8",
        "c8[ r8 c8 r8] r4",  # and closed on a rest
    ],
)
def test_a_beam_written_by_hand_runs_over_rests_and_grace_notes(music):
    assert len(_beamed("3/4", music)) == 1
