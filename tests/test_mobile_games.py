"""The Android app's games: bars made, shown, heard and judged, apart from the open piece."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from euterpes import mobile, paths
from euterpes.core.importers.midi import parse_midi
from euterpes.core.playback import performance
from euterpes.mobile_games import TAP_PITCH, _Games
from euterpes.services import app_practice


class _Clock:
    def __init__(self) -> None:
        self.time = 100.0

    def now(self) -> float:
        return self.time


@pytest.fixture
def clock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The app's folder in a temporary place, no score open, and the games on a clock the test
    moves."""
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    mobile.bootstrap(str(tmp_path))
    moved = _Clock()
    session = app_practice.Session(tmp_path, tmp_path / "takes", moved, history=False)
    monkeypatch.setattr(mobile._state, "game", _Games(session))
    yield moved
    paths.set_android_home(None)


def _notes():
    opened = mobile._state.game.opened
    return [
        (note.start, note.end, note.pitch) for note in performance(opened.score, opened.timeline)
    ]


def _play(clock, wrong=None, held=0.9):
    """Play the bars shown in time after the count-in, each note held for ``held`` of it."""
    begun = json.loads(mobile.game_start('{"keys": true}'))
    assert begun["active"] and "result" not in begun
    lead, start = -begun["position"], clock.time
    for at, end, pitch in _notes():
        clock.time = start + lead + at
        mobile.game_tick(json.dumps([[wrong or pitch, 90, 0]]))
        clock.time += (end - at) * held
        mobile.game_tick(json.dumps([[wrong or pitch, 0, 0]]))
    clock.time += 6
    return json.loads(mobile.game_tick())


def test_each_game_offers_six_levels_with_their_tempos_and_sight_reading_its_clefs(clock):
    rhythm = json.loads(mobile.game_choices("rhythm"))
    sight = json.loads(mobile.game_choices("sight"))
    assert [level for level, _name in rhythm["levels"]] == [1, 2, 3, 4, 5, 6]
    assert rhythm["levels"][0][1] == "Level 1: quarter notes and half notes"
    assert len(rhythm["tempos"]) == 6 and rhythm["clefs"] == []
    assert [name for name, _words in sight["clefs"]] == ["treble", "bass", "alto"]
    assert sight["clefs"][1][1] == "bass clef"
    assert rhythm["words"]["sight"] == "Sight-reading" and rhythm["words"]["tap"] == "Tap"


def test_the_games_words_are_the_desktops_already_translated(clock):
    from euterpes.mobile_games import GAME_WORDS

    german = json.loads(paths.resource_path("locales", "de.json").read_text("utf-8"))
    assert all(german.get(word) for word in GAME_WORDS.values()), "every word in every language"


def test_a_game_is_shown_apart_and_leaves_the_open_piece_alone(clock):
    mobile.open_text(r"\relative c' { c4 d e f }")
    piece = mobile._state.opened
    made = json.loads(mobile.game_new("sight", 1, 2, 60, "bass"))
    assert made == {"kind": "sight", "tempo": 60}
    engraved = json.loads(mobile.game_engrave(80, 160, 4))
    assert engraved["pages"] and engraved["cursor"]
    assert mobile._state.opened is piece and mobile._state.game.laid is not None
    assert r"\clef bass" in mobile._state.game.opened.text
    with pytest.raises(ValueError):
        mobile.game_new("chess", 1, 2, 60)


def test_the_rhythm_tapped_in_time_on_any_key_is_perfect(clock):
    mobile.game_new("rhythm", 1, 2, 80)
    mobile.game_engrave(80, 160, 4)
    shown = _play(clock, wrong=TAP_PITCH + 5)  # any pitch counts
    assert not shown["active"]
    assert shown["result"] == {"accuracy": 100, "perfect": True}
    assert shown["summary"]["correct"] == shown["summary"]["expected"] == len(_notes())
    assert "result" not in json.loads(mobile.game_tick()), "the result is told once"


def test_the_rhythm_tapped_on_any_key_is_drawn_on_the_rhythms_line(clock):
    mobile.game_new("rhythm", 1, 2, 80)
    mobile.game_engrave(80, 160, 4)
    tapped = _play(clock)["shadow"]
    low = _play(clock, wrong=40)["shadow"]
    assert tapped and low == tapped, "an E2 is drawn where the Tap's B4 is"
    assert all(ledger == 0 for *_place, ledger in low)


def test_sight_reading_hears_the_microphone_at_the_tuners_a4(clock):
    mobile.game_new("sight", 1, 2, 60)
    mobile.game_start('{"keys": false, "reference": 415}')
    assert mobile._state.game.session._ears._reference == 415.0
    mobile.game_start('{"keys": false}')
    assert mobile._state.game.session._ears._reference == 440.0


def test_leaving_a_game_ends_its_run_and_keeps_its_bars(clock):
    mobile.game_new("rhythm", 1, 2, 80)
    bars = mobile._state.game.opened
    assert json.loads(mobile.game_start("{}"))["active"]
    assert mobile.game_leave() == ""
    assert not mobile._state.game.running and mobile._state.game.opened is bars
    assert not json.loads(mobile.game_tick())["active"]
    mobile._state.game = None
    assert mobile.game_leave() == "" and mobile._state.game is None, "no game is made to leave"


def test_the_games_own_session_neither_reads_nor_keeps_the_practice_history(tmp_path, monkeypatch):
    monkeypatch.setattr(mobile, "_state", mobile._MobileState())
    mobile.bootstrap(str(tmp_path))
    try:
        assert mobile._state.game is None
        mobile.game_new("sight", 1, 1, 60)
        session = mobile._state.game.session
        assert session._progress is None, "the history is not loaded"
        mobile.game_start('{"keys": true}')
        mobile.game_stop()
        assert session.suggestions(mobile._state.game.opened.score) == []
        assert not list(tmp_path.rglob("practice-progress.json"))
    finally:
        paths.set_android_home(None)


def test_sight_reading_wants_the_written_pitch_and_is_not_remembered(clock, tmp_path):
    mobile.game_new("sight", 1, 2, 60)
    shown = _play(clock, wrong=30)
    assert shown["summary"]["wrong"] == len(_notes()) and shown["result"]["accuracy"] == 0
    assert shown["suggestions"] == [], "a game's bars are not practice to suggest"
    right = _play(clock)
    assert right["result"]["perfect"], "the same bars, played right"


def test_a_run_stopped_has_no_result_and_new_bars_end_it(clock):
    mobile.game_new("rhythm", 1, 2, 80)
    mobile.game_start("{}")
    stopped = json.loads(mobile.game_stop())
    assert not stopped["active"] and "result" not in stopped
    mobile.game_start("{}")
    mobile.game_new("rhythm", 2, 2, 80)
    assert "result" not in json.loads(mobile.game_tick())
    mobile.game_tempo(100)
    assert r"\tempo 4 = 100" in mobile._state.game.opened.text


def test_the_bars_are_heard_after_a_bar_of_clicks_and_a_run_hears_the_clicks_only(clock, tmp_path):
    mobile.game_new("sight", 1, 2, 60)
    heard = tmp_path / "heard.mid"
    about = json.loads(mobile.game_midi(str(heard)))
    assert about["lead"] > 0 and about["clicks"]
    sounded = parse_midi(heard.read_bytes()).notes
    assert any(note.channel != 9 for note in sounded), "the bars are heard"
    assert any(note.channel == 9 for note in sounded), "after the clicks"
    clicks = tmp_path / "clicks.mid"
    mobile.game_midi(str(clicks), True, False)
    assert all(note.channel == 9 for note in parse_midi(clicks.read_bytes()).notes)
