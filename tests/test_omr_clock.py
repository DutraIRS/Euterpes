"""homr's clock, mended: notes printed together wait only for the first free of their layers."""

from fractions import Fraction
from types import SimpleNamespace

from euterpes.omr_worker import _wait_for_the_first_free


def _clock(**free: Fraction) -> SimpleNamespace:
    return SimpleNamespace(
        time=Fraction(1, 8),
        sounding=[Fraction(1, 8), Fraction(3, 4)],
        voice_free=dict(free),
        _timed=lambda group: group,
    )


def _together(*positions: str) -> list[SimpleNamespace]:
    return [SimpleNamespace(position=position) for position in positions]


def test_a_free_hand_is_not_held_back_by_a_layer_still_sounding() -> None:
    clock = _clock(upper=Fraction(1, 8), lower=Fraction(3, 4))
    assert _wait_for_the_first_free(clock, _together("upper", "lower", "lower2")) == 0
    assert clock.time == Fraction(1, 8)


def test_notes_of_busy_layers_wait_for_the_first_to_end() -> None:
    clock = _clock(lower=Fraction(3, 4))
    assert _wait_for_the_first_free(clock, _together("lower")) == Fraction(5, 8)
    assert (clock.time, clock.sounding) == (Fraction(3, 4), [])
