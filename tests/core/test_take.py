"""A take: where the music was, how notes had gone, and what was held, at any moment."""

from dataclasses import replace

import pytest

from euterpes.core.practice import Verdict
from euterpes.core.take import (
    Mark,
    PlayedKey,
    SoundEvent,
    Take,
    from_data,
    keys_until,
    marks_between,
    mistakes,
    position_at,
    time_at,
    times_at,
    to_data,
    verdicts_until,
)

TAKE = Take(
    title="Minuet",
    created="2026-11-26 18:00:00",
    score="{ c'4 d' }",
    staves=(0,),
    mode="tempo",
    duration=3.0,
    track=((0.0, -1.0), (1.0, 0.0), (2.0, 1.0)),
    sounds=(SoundEvent(1.0, "on", 60, 90, 0),),
    keys=(PlayedKey(1.1, 60, 80), PlayedKey(1.4, 60, 0), PlayedKey(2.0, 64, 80)),
    marks=(
        Mark(1.1, Verdict.CORRECT, 60, 0.1, 7),
        Mark(1.5, Verdict.LATE, 62, 0.5, 8),
        Mark(1.9, Verdict.WRONG, 61, 0.9, 7),
    ),
    microphone=0.2,
)


def test_the_music_moves_evenly_between_samples_and_holds_outside_them():
    assert position_at(TAKE, -5.0) == -1.0
    assert position_at(TAKE, 0.5) == pytest.approx(-0.5)
    assert position_at(TAKE, 2.5) == 1.0
    assert time_at(TAKE, 0.0) == 1.0
    assert time_at(TAKE, 99.0) == TAKE.duration


def test_a_place_is_found_once_for_every_time_the_run_came_to_it():
    assert times_at(TAKE, 0.25) == (pytest.approx(1.25),)
    assert times_at(TAKE, 1.5) == (), "the run ended before it"
    # bars from 2 to 4 seconds twice, after waiting at 3; each pass is first seen a little late
    track = ((0.0, 2.05), (1.0, 3.0), (2.0, 3.0), (3.0, 4.0), (3.1, 2.05), (5.0, 4.0))
    looped = replace(TAKE, track=track, duration=5.0)
    assert times_at(looped, 2.0) == (0.0, 3.1)
    assert times_at(looped, 3.0) == (1.0, pytest.approx(4.026, abs=1e-3))
    assert times_at(looped, 1.0) == (), "the run began after it"


def test_the_colours_at_a_moment_are_the_worst_verdicts_so_far():
    assert verdicts_until(TAKE, 1.2) == {7: Verdict.CORRECT}
    assert verdicts_until(TAKE, 3.0) == {7: Verdict.WRONG, 8: Verdict.LATE}
    assert [m.pitch for m in marks_between(TAKE, 1.1, 1.5)] == [62]
    assert [m.verdict for m in mistakes(TAKE)] == [Verdict.LATE, Verdict.WRONG]


def test_a_key_is_held_until_released():
    assert keys_until(TAKE, 1.2) == ((60, 1.1, None),)
    assert keys_until(TAKE, 2.5) == ((60, 1.1, 1.4), (64, 2.0, None))


def test_a_take_is_read_back_as_written_and_nonsense_is_refused():
    assert from_data(to_data(TAKE)) == TAKE
    with pytest.raises(ValueError):
        from_data({"format": 1})
    with pytest.raises(ValueError):
        from_data({**to_data(TAKE), "format": 99})
