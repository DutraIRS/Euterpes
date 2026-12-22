"""homr's clock, mended: notes printed together wait only for the first free of their layers."""

from fractions import Fraction
from types import SimpleNamespace
from xml.etree import ElementTree

from euterpes.omr_worker import (
    _reach,
    _take_mended_bars,
    _wait_for_none,
    _wait_for_the_first_free,
)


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


def test_the_last_writing_waits_for_no_layer() -> None:
    clock = _clock(lower=Fraction(3, 4))
    assert _wait_for_none(clock, _together("lower")) == 0
    assert clock.time == Fraction(1, 8)


def _part(*reaches: int) -> ElementTree.Element:
    """A part with one note a bar, each as long as given."""
    bars = "".join(
        f"<measure><note><duration>{reach}</duration></note></measure>" for reach in reaches
    )
    return ElementTree.fromstring(f"<score><part>{bars}</part></score>")


def _durations(score: ElementTree.Element) -> list[str]:
    return [found.text or "" for found in score.iter("duration")]


def test_only_a_bar_longer_than_the_rest_is_taken_from_the_mended_writing() -> None:
    score = _part(18, 28, 18, 20)
    # the mended writing also shortens the first bar, which was no longer than bars are here
    _take_mended_bars(score, _part(17, 18, 18, 20))
    assert _durations(score) == ["18", "18", "18", "20"]


def test_a_bar_still_too_long_is_taken_from_the_writing_that_waits_for_nothing() -> None:
    """How long bars are is told by the first mended writing: the other cuts most of them short."""
    score = _part(18, 28, 26, 18)
    _take_mended_bars(score, _part(18, 18, 26, 18), _part(12, 16, 18, 12))
    assert _durations(score) == ["18", "18", "18", "18"]


def test_a_chord_and_a_backup_do_not_lengthen_a_bar() -> None:
    bar = ElementTree.fromstring(
        "<measure><note><duration>4</duration></note>"
        "<note><chord/><duration>4</duration></note>"
        "<backup><duration>4</duration></backup><forward><duration>2</duration></forward>"
        "<note><duration>6</duration></note></measure>"
    )
    assert _reach(bar) == 8
