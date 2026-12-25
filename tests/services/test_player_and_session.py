"""The player and the session services, with a fake clock and a recording synthesiser."""

from fractions import Fraction
from itertools import pairwise

import pytest

from euterpes.core.looping import LoopRegion, Ramp
from euterpes.core.transport import TransportState
from euterpes.services.player import Player
from euterpes.services.session import Session, keep_copy, spare_name
from tests.builders import simple_score
from tests.fakes import FakeClock, RecordingSynth

SIXTEEN = " ".join(["C4:1/4"] * 16)  # four bars of two seconds at 120 crotchets a minute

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


def test_the_metronome_follows_a_new_tempo_percentage_while_the_music_plays(player, clock, synth):
    player.set_metronome(True)
    player.play()
    run(player, clock, 1.2)
    slow_from = clock.now()
    player.set_rate(0.5)
    run(player, clock, 5.0)
    clicks = [call[2] for call in synth.of("click") if call[2] > slow_from + 0.2]
    gaps = {round(b - a, 2) for a, b in pairwise(clicks)}
    assert len(clicks) >= 3
    assert gaps == {1.0}, "after the change the clicks are twice as far apart"


def test_a_count_in_plays_a_bar_of_clicks_before_the_music(player, clock, synth):
    player.set_count_in(1)
    player.play()
    run(player, clock, 2.05)
    assert [call[2] for call in synth.of("click")] == [50.0, 50.5, 51.0, 51.5]
    assert synth.of("on")[0][4] == 52.0


@pytest.mark.parametrize(("asked", "bars"), [(100_000, 4), (-1, 0)])
def test_a_count_in_from_a_damaged_preference_is_kept_within_reason(player, synth, asked, bars):
    player.set_count_in(asked)
    player.play()
    player.tick()
    assert player.position() == pytest.approx(-2.0 * bars, abs=0.1)


def test_with_no_count_in_play_starts_straight_with_the_music(player, clock, synth):
    player.play()
    run(player, clock, 0.1)
    assert synth.of("on")[0][4] == 50.0, "the first note sounds at once"
    assert not synth.of("click")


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


def test_a_loop_wraps_and_each_pass_is_faster_up_to_the_written_tempo(clock, synth):
    looping = Player(clock, synth, lookahead=0.1)
    looping.load(simple_score(SIXTEEN, tempo=120))
    looping.set_loop(LoopRegion(Fraction(1), Fraction(3)), Ramp(start=50, step=25))
    assert looping.loop_seconds == (2.0, 6.0)
    assert looping.rate == 0.5
    looping.seek(Fraction(1))
    looping.play()
    rates = {}
    for _ in range(round(30 / 0.05)):
        looping.tick()
        rates.setdefault(looping.laps, looping.rate)
        clock.advance(0.05)
    assert [rates[lap] for lap in range(4)] == [0.5, 0.75, 1.0, 1.0]
    assert 2.0 <= looping.position() < 6.0


def test_play_outside_the_loop_starts_at_the_loop(clock, synth):
    """B6: with a loop on, only its bars are heard, even when stopped at the very start."""
    looping = Player(clock, synth, lookahead=0.1)
    looping.load(simple_score(SIXTEEN, tempo=120))
    looping.set_loop(LoopRegion(Fraction(1), Fraction(3)))
    assert looping.position() == 0
    looping.play()
    looping.tick()
    assert looping.position() == pytest.approx(2.0)
    looping.pause()
    looping.set_loop(None)
    looping.play()  # no loop: playing resumes where it was
    assert looping.position() == pytest.approx(2.0)


def test_clearing_the_loop_gives_back_the_chosen_tempo(clock, synth):
    looping = Player(clock, synth)
    looping.load(simple_score(SIXTEEN, tempo=120))
    looping.set_rate(0.8)
    looping.set_loop(LoopRegion(Fraction(0), Fraction(1)), Ramp(start=40, step=10))
    assert looping.rate == 0.4
    looping.set_loop(None)
    assert looping.rate == 0.8
    assert looping.loop is None


def test_a_session_reads_its_text_and_knows_when_it_changed():
    session = Session(SCALE)
    assert session.document.score.staves
    assert not session.dirty
    assert session.name == "Untitled"
    session.set_text(SCALE + " % a comment")
    assert session.dirty


def test_an_unsaved_score_is_named_by_its_title_before_it_is_called_untitled():
    session = Session('\\header { title = "The Epitaph of Seikilos" } { c4 }')
    assert session.name == "The Epitaph of Seikilos"
    session.title = "Seikilos Epitaph"
    assert session.name == "Seikilos Epitaph"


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


@pytest.mark.parametrize(
    "data",
    [
        b"{ c'4 }\r\n% x\r\n",
        b"\xef\xbb\xbf{ c'4 }\n",
        b"\xef\xbb\xbf{ c'4 }\r\n% x\r\n",
        b"{ c'4 }\r% x\r",
    ],
)
def test_saving_keeps_the_line_endings_and_the_byte_order_mark_of_a_file(tmp_path, data):
    path = tmp_path / "score.ly"
    path.write_bytes(data)
    session = Session()
    session.open(path)
    assert "\r" not in session.text and "﻿" not in session.text
    assert not session.dirty
    session.save()
    assert path.read_bytes() == data
    session.save(tmp_path / "copy.ly")
    assert (tmp_path / "copy.ly").read_bytes() == data


def test_a_new_score_is_not_given_the_endings_of_the_file_open_before(tmp_path):
    path = tmp_path / "windows.ly"
    path.write_bytes(b"\xef\xbb\xbf{ c'4 }\r\n")
    session = Session()
    session.open(path)
    session.new("﻿{ d'4 }\n")  # a library piece read with its mark
    assert session.text == "{ d'4 }\n" and not session.dirty
    session.save(tmp_path / "new.ly")
    assert (tmp_path / "new.ly").read_bytes() == b"{ d'4 }\n"


def test_a_file_that_cannot_be_read_leaves_the_session_as_it_was(tmp_path, monkeypatch):
    first = tmp_path / "first.ly"
    first.write_text("{ c'4 }", encoding="utf-8")
    other = tmp_path / "other.ly"
    other.write_text("{ d'4 }", encoding="utf-8")
    session = Session()
    session.open(first)

    def fail(text):
        raise IndexError(text)

    monkeypatch.setattr("euterpes.services.session.parse", fail)
    with pytest.raises(IndexError):
        session.open(other)
    with pytest.raises(IndexError):
        session.new("{ e'4 }")
    assert session.path == first and session.text == "{ c'4 }" and session.serial == 1
    session.save()  # must not write the first score's text over the other file
    assert other.read_text(encoding="utf-8") == "{ d'4 }"


def test_a_session_knows_when_another_program_changed_its_file(tmp_path):
    path = tmp_path / "score.ly"
    path.write_bytes(b"\xef\xbb\xbf{ c'4 }\r\n")
    session = Session()
    session.open(path)
    assert not session.changed_outside(path)
    path.write_bytes(b"\xef\xbb\xbf{ d'4 }\r\n")
    assert session.changed_outside(path)
    assert not session.changed_outside(tmp_path / "other.ly")  # the save dialog asks for those
    session.set_text("{ d'4 }\n")
    assert not session.changed_outside(path)  # it holds what would be written already
    session.save()
    session.set_text("{ e'4 }\n")
    assert not session.changed_outside(path)
    session.new("{ e'4 }")
    assert not session.changed_outside(path)
    spare = spare_name(path)
    keep_copy(path, spare)
    assert spare.name == "score (2).ly" and spare.read_bytes() == path.read_bytes()
    with pytest.raises(FileExistsError):
        keep_copy(path, spare)


def test_a_header_cut_short_at_the_end_of_a_file_is_reported_not_fatal():
    session = Session("\\header { title")
    assert [d.message for d in session.document.diagnostics] == ["Unexpected {text}"]


def test_the_picture_waits_for_the_sound_by_its_delay(player, clock):
    player.set_picture_delay(0.25)
    player.play()
    run(player, clock, 1.0)

    assert player.position() == pytest.approx(1.0, abs=0.02)
    assert player.shown_position() == pytest.approx(0.75, abs=0.02)
    assert player.shown_written_position() < player.written_position()
    player.pause()
    assert player.shown_position() == player.position()  # paused, nothing is on its way


def test_the_picture_does_not_run_back_before_playing_began(player, clock):
    player.set_picture_delay(0.5)
    player.play()
    clock.advance(0.1)
    assert player.shown_position() == pytest.approx(0.0)


def test_the_pendulum_swings_late_with_the_music_and_the_stand_alone_metronome(player, clock):
    player.set_metronome(True)
    player.play()
    run(player, clock, 1.25)
    on_time = player.swing().beats
    player.set_picture_delay(0.25)
    assert player.swing().beats == pytest.approx(on_time - 0.5, abs=0.05)  # half a beat at 120

    player.start_pulse(60, 4)
    clock.advance(0.05 + 2.0)  # two beats after the first click
    assert player.swing().beats == pytest.approx(1.75, abs=0.01)
    player.set_picture_delay(-1.0)  # never ahead of the clock
    assert player.picture_delay == 0.0


def test_the_tempo_percentage_leaves_the_stand_alone_metronome_alone(player, clock, synth):
    player.start_pulse(120, 4)
    run(player, clock, 1.0)
    before = synth.of("click")
    player.set_rate(0.5)
    run(player, clock, 2.0)
    gaps = {round(b[2] - a[2], 2) for a, b in pairwise(synth.of("click"))}
    assert before and gaps == {0.5}, "nothing plays, so the metronome keeps its own tempo"
