"""The Android app's recording into notation: keys and the microphone, timed on the app's clock."""

from __future__ import annotations

import json

import pytest

from euterpes import mobile
from euterpes.core.lilypond import parse
from euterpes.core.recording import MAX_SECONDS

C4, D4 = 261.63, 293.66


@pytest.fixture(autouse=True)
def fresh(monkeypatch: pytest.MonkeyPatch):
    """No score open and nothing being recorded."""
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())


def start(**chosen):
    options = {
        "tempo": 60,
        "time": [4, 4],
        "count_in": 1,
        "metronome": True,
        "microphone": False,
        "grid": 16,
        "title": "Recording",
        "now": 0.0,
    } | chosen
    return json.loads(mobile.record_start(json.dumps(options)))


def tick(played=(), frames=(), now=0.0):
    return json.loads(mobile.record_tick(json.dumps(list(played)), json.dumps(list(frames)), now))


def stop(played=(), frames=(), now=0.0):
    return json.loads(mobile.record_stop(json.dumps(list(played)), json.dumps(list(frames)), now))


def music(text: str) -> str:
    """The notes of a one-staff score, after its time, clef, key and tempo."""
    line = next(line for line in text.splitlines() if "\\tempo" in line)
    return line.split("= 60 ")[1].rstrip(" |")


def test_the_app_clicks_from_the_origin_as_many_a_minute_as_the_beat_says():
    begun = start(tempo=90, time=[6, 8])
    assert begun["origin"] == pytest.approx(0.05)
    assert begun["per_minute"] == pytest.approx(180)  # quavers, at 90 crotchets a minute
    assert start(tempo=81, time=[2, 2])["per_minute"] == pytest.approx(40.5)


def test_the_count_in_then_bars_and_beats():
    origin = start()["origin"]
    assert tick(now=origin + 1.0) == {"active": True, "counting_in": True, "bar": 0, "beat": 1}
    assert tick(now=origin + 4.0 + 5.5) == {
        "active": True,
        "counting_in": False,
        "bar": 2,
        "beat": 2,
    }


def test_keys_played_after_the_count_in_become_the_score_shown():
    first = start()["origin"] + 4.0  # a bar of 4/4 at 60
    played = [
        [60, 96, first],
        [60, 0, first + 0.9],
        [62, 96, first + 1.0],
        [62, 0, first + 1.9],
        [64, 96, first + 2.0],
    ]
    tick(played, now=first + 2.5)
    made = stop([[64, 0, first + 3.9]], now=first + 4.5)
    opened = made["opened"]
    assert (opened["title"], opened["problems"]) == ("Recording", 0)
    assert music(opened["text"]) == "c4 d e2"
    assert not made["truncated"]
    assert made["minutes"] == MAX_SECONDS // 60
    assert mobile._state.opened is not None
    assert mobile._state.opened.text == opened["text"]  # the score shown, to edit and save
    assert mobile._state.recording is None


def test_keys_during_the_count_in_are_not_written():
    first = start()["origin"] + 4.0
    made = stop(
        [[72, 96, first - 2.0], [72, 0, first - 1.5], [60, 96, first], [60, 0, first + 4.0]]
    )
    assert music(made["opened"]["text"]) == "c1"


def test_without_the_metronome_the_first_note_starts_the_first_bar():
    begun = start(metronome=False, now=10.0)
    assert begun["origin"] == 10.0
    played = [[67, 96, 12.0], [67, 0, 12.45], [65, 96, 12.5], [65, 0, 12.95], [64, 96, 13.0]]
    made = stop(played, now=14.0)
    assert music(made["opened"]["text"]) == "g8 f e4 r2"


def test_the_microphone_s_notes_each_end_the_one_before():
    first = start(microphone=True)["origin"] + 4.0
    frames = [[first + step * 0.023, C4, 0.2] for step in range(40)]
    frames += [[first + 1.0 + step * 0.023, D4, 0.2] for step in range(40)]
    tick(frames=frames, now=first + 2.0)
    made = stop(now=first + 3.0)
    assert music(made["opened"]["text"]) == "c4 d2 r4"


def test_keys_and_heard_notes_are_taken_in_the_order_they_were_played():
    first = start(microphone=True)["origin"] + 4.0
    frames = [[first + 1.0 + step * 0.023, D4, 0.2] for step in range(10)]
    # The key came first, though the frames are given first: it is ended by the note heard.
    made = stop([[60, 96, first]], frames, now=first + 2.0)
    assert music(made["opened"]["text"]) == "c4 d r2"


def test_nothing_played_makes_no_score():
    start()
    made = stop(now=10.0)
    assert made["opened"] is None
    assert mobile._state.opened is None
    with pytest.raises(RuntimeError):
        tick(now=11.0)


def test_a_take_stops_at_its_limit_and_says_so():
    first = start()["origin"] + 4.0
    tick([[60, 96, first], [60, 0, first + 1.0]], now=first + 1.0)
    assert not tick(now=MAX_SECONDS + 1.0)["active"]
    made = stop([[62, 96, MAX_SECONDS + 2.0]], now=MAX_SECONDS + 3.0)
    assert made["truncated"]
    assert parse(made["opened"]["text"]).score.staves  # what came before the limit is kept


def test_cancelling_throws_the_take_away():
    start()
    mobile.record_cancel()
    assert mobile._state.recording is None
    with pytest.raises(RuntimeError):
        stop(now=1.0)
    mobile.record_cancel()  # nothing to throw away: nothing happens


def test_starting_again_throws_the_first_take_away():
    first = start()["origin"] + 4.0
    tick([[60, 96, first]], now=first + 0.5)
    start(now=100.0)
    assert stop(now=110.0)["opened"] is None


@pytest.mark.parametrize(
    "chosen",
    [{"grid": 4}, {"tempo": 0}, {"time": [0, 4]}],
)
def test_choices_a_recording_cannot_have_are_refused(chosen):
    with pytest.raises(ValueError):
        start(**chosen)
    assert mobile._state.recording is None
