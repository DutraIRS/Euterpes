"""The player and the session services, with a fake clock and a recording synthesiser."""

from fractions import Fraction

import pytest

from euterpes.core.transport import TransportState
from euterpes.services.player import Player
from euterpes.services.session import Session
from tests.fakes import FakeClock, RecordingSynth

SCALE = r"\relative c' { \time 4/4 \tempo 4 = 120 c4 d e f | g1 }"


@pytest.fixture
def clock():
    return FakeClock(50.0)


@pytest.fixture
def synth():
    return RecordingSynth()


@pytest.fixture
def player(clock, synth):
    playing = Player(clock, synth, lookahead=0.1)
    playing.load(Session(SCALE).document.score)
    return playing


def run(player, clock, seconds, step=1 / 60):
    for _ in range(round(seconds / step)):
        player.tick()
        clock.advance(step)


def test_playing_sends_each_note_at_its_time(player, clock, synth):
    player.play()
    run(player, clock, 1.2)
    assert [(call[1], call[4]) for call in synth.of("on")] == [
        (60, 50.0),
        (62, 50.5),
        (64, 51.0),
    ]


def test_the_written_position_follows_playback(player, clock):
    player.play()
    run(player, clock, 1.0)
    assert abs(player.written_position() - Fraction(1, 2)) <= Fraction(1, 64)
    assert player.playing


def test_toggle_pauses_and_resumes(player, clock):
    player.toggle()
    run(player, clock, 0.5)
    player.toggle()
    assert player.state is TransportState.PAUSED
    position = player.position()
    run(player, clock, 1.0)
    assert player.position() == position
    player.toggle()
    assert player.playing


def test_seek_moves_to_a_written_position(player):
    player.seek(Fraction(1, 2))
    assert player.position() == pytest.approx(1.0)


def test_half_the_rate_takes_twice_as_long(player, clock, synth):
    player.set_rate(0.5)
    player.play()
    run(player, clock, 1.2)
    assert [call[4] for call in synth.of("on")] == [50.0, 51.0]
    assert player.rate == 0.5


def test_the_metronome_clicks_with_the_score(player, clock, synth):
    player.set_metronome(True)
    player.play()
    run(player, clock, 1.05)
    assert [(call[1], call[2]) for call in synth.of("click")] == [
        (True, 50.0),
        (False, 50.5),
        (False, 51.0),
    ]


def test_a_count_in_plays_a_bar_of_clicks_before_the_music(player, clock, synth):
    player.set_count_in(1)
    player.play()
    run(player, clock, 2.05)
    assert [call[2] for call in synth.of("click")] == [50.0, 50.5, 51.0, 51.5]
    assert synth.of("on")[0][4] == 52.0


def test_the_stand_alone_metronome_clicks_regularly_and_stops(player, clock, synth):
    player.start_pulse(120, 3)
    assert player.pulse_running
    run(player, clock, 1.6)
    times = [round(call[2] - 50.05, 6) for call in synth.of("click")]
    assert times == [0.0, 0.5, 1.0, 1.5]
    assert [call[1] for call in synth.of("click")] == [True, False, False, True]
    player.stop_pulse()
    count = len(synth.of("click"))
    run(player, clock, 1.0)
    assert len(synth.of("click")) == count


def test_playing_stops_the_stand_alone_metronome(player):
    player.start_pulse(100, 4)
    player.play()
    assert not player.pulse_running


def test_a_player_without_a_score_answers_safely(clock, synth):
    empty = Player(clock, synth)
    assert empty.written_position() == 0
    empty.seek(Fraction(1))
    empty.tick()
    assert empty.timeline is None


def test_a_session_reads_its_text_and_knows_when_it_changed():
    session = Session(SCALE)
    assert session.document.score.staves
    assert not session.dirty
    assert session.name == "Untitled"
    session.set_text(SCALE + " % a comment")
    assert session.dirty


def test_a_session_saves_and_opens_files(tmp_path):
    session = Session(SCALE)
    with pytest.raises(ValueError, match="file name"):
        session.save()
    target = session.save(tmp_path / "scale.ly")
    assert target.read_text(encoding="utf-8") == SCALE
    assert not session.dirty
    assert session.name == "scale.ly"
    other = Session()
    other.open(target)
    assert other.text == SCALE
    other.new("c4")
    assert other.path is None and other.text == "c4" and not other.dirty
