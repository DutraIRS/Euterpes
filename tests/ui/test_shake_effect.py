"""The note you hit grows and shakes as a whole, then returns to normal."""

from fractions import Fraction

import pytest

pytest.importorskip("PySide6.QtWidgets")

from euterpes.core.practice import Judgement, Verdict
from euterpes.ui.practice_display import BURST_SECONDS, PracticeDisplay, shake_at


def test_the_note_grows_and_shakes_then_returns_to_normal():
    assert shake_at(0.0) == (1.0, 0.0)
    grow, _push = shake_at(0.5)
    assert grow > 1.3
    assert {shake_at(p / 100)[1] > 0 for p in range(1, 60)} == {True, False}, "both ways"
    grow, push = shake_at(1.0)
    assert grow == pytest.approx(1.0) and push == pytest.approx(0.0)


def test_only_a_hit_note_shakes_and_only_with_the_effect_on():
    now = [0.0]
    display = PracticeDisplay(clock=lambda: now[0])
    display.effects = {"shake"}
    display.hit([Judgement(Verdict.CORRECT, 60, Fraction(0), 7)])
    now[0] = BURST_SECONDS / 2
    assert [event for event, _grow, _push in display.shaking()] == [7]
    display.effects = {"halo"}
    assert display.shaking() == []
    display.effects = {"shake"}
    now[0] = BURST_SECONDS * 2
    assert display.shaking() == []
