"""The practice service over a real player, with a fake clock and a recording synthesiser."""

from fractions import Fraction

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.looping import LoopRegion, Ramp
from euterpes.core.practice import Verdict
from euterpes.services.player import LIVE_CHANNEL, Player
from euterpes.services.practice import Practice, PracticeMode, PracticeOptions
from tests.builders import melody, score, staff
from tests.fakes import FakeClock, RecordingSynth

# Two staves at 120 crotchets a minute: every crotchet lasts half a second.
RIGHT = "C4:1/4 D4:1/4 E4:1/4 F4:1/4"
LEFT = "C3:1/4 C3:1/4 C3:1/4 C3:1/4"


@pytest.fixture
def clock():
    return FakeClock(10.0)


@pytest.fixture
def synth():
    return RecordingSynth()


@pytest.fixture
def player(clock, synth):
    playing = Player(clock, synth, lookahead=0.1)
    playing.load(score(staff(melody(RIGHT)), staff(melody(LEFT)), tempo=120))
    return playing


@pytest.fixture
def practice(player):
    return Practice(player)


def run(player, practice, clock, seconds, step=1 / 60):
    found = []
    for _ in range(round(seconds / step)):
        found += practice.tick()
        player.tick()
        clock.advance(step)
    return found


def right_hand(mode=PracticeMode.WAIT, **options):
    return PracticeOptions(frozenset({0}), mode, **options)


def test_the_pedal_holds_a_key_let_go_until_it_lifts(clock, synth):
    playing = Player(clock, synth, lookahead=0.1)
    playing.load(score(staff(melody("C4:1/2 D4:1/2")), tempo=60))  # notes of two seconds
    practice = Practice(playing)
    practice.start(right_hand(PracticeMode.TEMPO, lengths=True))
    practice.pedal(True)
    practice.note(60, 90)
    run(playing, practice, clock, 0.5)
    practice.note(60, 0)  # let go early, but the pedal holds it
    judged = run(playing, practice, clock, 1.3)
    practice.pedal(False)  # lifted near the note's end
    judged += run(playing, practice, clock, 0.3)
    assert Verdict.SHORT not in [item.verdict for item in judged]
    practice.note(62, 90)
    run(playing, practice, clock, 0.4)
    practice.note(62, 0)  # without the pedal: short
    judged = run(playing, practice, clock, 0.2)
    assert [item.verdict for item in judged] == [Verdict.SHORT]
    assert practice.summary().short == 1


def test_a_key_struck_again_under_the_pedal_ends_the_sound_it_held(clock, synth):
    playing = Player(clock, synth, lookahead=0.1)
    playing.load(score(staff(melody("C4:1/2 C4:1/8 r:3/8")), tempo=60))
    practice = Practice(playing)
    practice.start(right_hand(PracticeMode.TEMPO, lengths=True))
    practice.pedal(True)
    practice.note(60, 90)
    run(playing, practice, clock, 1.8)
    practice.note(60, 0)  # held by the pedal
    run(playing, practice, clock, 0.2)
    practice.note(60, 90)  # the same key again, on the eighth note
    judged = run(playing, practice, clock, 0.4)
    practice.pedal(False)
    practice.note(60, 0)
    judged += run(playing, practice, clock, 1.0)
    assert [item.verdict for item in judged] == [Verdict.CORRECT]


def reading(clock, synth, text):
    """Practice on the only staff of a LilyPond text, a half note a second."""
    playing = Player(clock, synth, lookahead=0.1)
    playing.load(parse(r"{ \tempo 4 = 120 " + text + " }").score)
    return playing, Practice(playing)


@pytest.mark.parametrize(
    "ornamented",
    [r"c'2\trill", r"c'2\mordent", r"c'2\turn", "c'2:16", r"c'2\startTrillSpan"],
)
def test_the_music_waits_once_for_a_note_with_an_ornament(clock, synth, ornamented):
    playing, practice = reading(clock, synth, ornamented + r" g'2\stopTrillSpan")
    practice.start(right_hand())
    assert practice.hints == {60}
    practice.note(60, 90)
    run(playing, practice, clock, 1.1)
    assert practice.hints == {67}
    practice.note(67, 90)
    run(playing, practice, clock, 1.2)
    assert (practice.summary().expected, practice.summary().correct) == (2, 2)


@pytest.mark.parametrize("mode", list(PracticeMode))
def test_the_quick_notes_of_an_ornament_are_neither_right_nor_wrong(clock, synth, mode):
    playing, practice = reading(clock, synth, r"c'2\trill g'2")
    practice.start(right_hand(mode, lengths=True))
    judged = []
    for stroke in range(9):  # a slower trill than the program's own
        pitch = 62 if stroke % 2 else 60
        practice.note(pitch, 90)
        judged += run(playing, practice, clock, 0.1)
        practice.note(pitch, 0)
    judged += run(playing, practice, clock, 0.1)
    practice.note(67, 90)
    judged += run(playing, practice, clock, 0.9)
    assert [(item.verdict, item.pitch) for item in judged] == [
        (Verdict.CORRECT, 60),
        (Verdict.CORRECT, 67),
    ]


def test_a_wrong_note_under_a_trill_is_still_wrong(clock, synth):
    playing, practice = reading(clock, synth, r"c'2\trill g'2")
    practice.start(right_hand(PracticeMode.TEMPO))
    practice.note(60, 90)
    run(playing, practice, clock, 0.5)
    practice.note(65, 90)
    assert [item.verdict for item in run(playing, practice, clock, 0.1)] == [Verdict.WRONG]


def test_the_music_waits_for_a_rolled_chord_as_one(clock, synth):
    playing, practice = reading(clock, synth, r"<c' e' g' c''>2\arpeggio g'2")
    practice.start(right_hand())
    assert practice.hints == {60, 64, 67, 72}
    for pitch in (72, 60, 67, 64):  # struck together: the keys come in any order
        practice.note(pitch, 90)
    judged = run(playing, practice, clock, 0.1)
    assert [item.verdict for item in judged] == [Verdict.CORRECT] * 4


def test_wait_mode_holds_the_music_at_the_first_note(player, practice, clock, synth):
    practice.start(right_hand())
    run(player, practice, clock, 1.0)
    assert player.playing
    assert player.position() == 0.0
    assert practice.awaited == {0}
    assert practice.hints == {60}
    assert synth.of("on") == []


def test_playing_the_awaited_note_moves_the_music_on(player, practice, clock, synth):
    practice.start(right_hand())
    run(player, practice, clock, 0.2)
    practice.note(60, 90)
    judged = run(player, practice, clock, 1.0)
    assert [(item.verdict, item.event_id) for item in judged] == [(Verdict.CORRECT, 0)]
    assert player.position() == pytest.approx(0.5)
    assert {call[1] for call in synth.of("on")} == {48}, "the left hand plays, the right does not"


def test_a_wrong_note_is_marked_and_the_music_still_waits(player, practice, clock):
    practice.start(right_hand())
    practice.note(61, 90)
    run(player, practice, clock, 0.5)
    assert practice.marks == {0: Verdict.WRONG}
    assert player.position() == 0.0


def test_a_whole_run_in_wait_mode_ends_with_a_summary(player, practice, clock):
    practice.start(right_hand())
    for pitch in (60, 62, 64, 65):
        practice.note(pitch, 90)
        run(player, practice, clock, 0.6)
    run(player, practice, clock, 1.0)
    assert not practice.active
    summary = practice.summary()
    assert (summary.correct, summary.wrong, summary.missed, summary.expected) == (4, 0, 0, 4)
    assert set(practice.marks.values()) == {Verdict.CORRECT}


def test_tempo_mode_judges_timing_and_calls_unplayed_notes_missed(player, practice, clock):
    practice.start(right_hand(PracticeMode.TEMPO))
    practice.note(60, 90)
    run(player, practice, clock, 0.7)
    practice.note(62, 90)
    run(player, practice, clock, 3.0)
    assert not practice.active
    assert practice.marks == {
        0: Verdict.CORRECT,
        1: Verdict.LATE,
        2: Verdict.MISSED,
        3: Verdict.MISSED,
    }
    assert practice.summary().found == 2


def test_a_wrong_note_where_one_was_due_counts_once(player, practice, clock):
    practice.start(right_hand(PracticeMode.TEMPO))
    practice.note(61, 90)
    run(player, practice, clock, 3.0)
    assert not practice.active
    summary = practice.summary()
    assert (summary.wrong, summary.missed, summary.stood_in) == (1, 3, 1)
    assert summary.accuracy == 0.0
    assert practice.marks[0] is Verdict.WRONG


def test_the_input_delay_is_taken_off_every_note(player, practice, clock):
    practice.start(right_hand(PracticeMode.TEMPO, delay=0.2))
    run(player, practice, clock, 0.7)
    practice.note(62, 90)
    run(player, practice, clock, 0.1)
    assert practice.marks[1] is Verdict.CORRECT


def test_releases_are_ignored(player, practice, clock):
    practice.start(right_hand())
    practice.note(60, 0)
    run(player, practice, clock, 0.3)
    assert practice.marks == {}


def test_stopping_gives_the_whole_score_back_and_keeps_the_marks(player, practice, clock, synth):
    practice.start(right_hand())
    practice.note(61, 90)
    run(player, practice, clock, 0.2)
    practice.stop()
    assert not practice.active and practice.awaited == frozenset()
    assert practice.marks == {0: Verdict.WRONG}
    synth.calls.clear()
    player.play()
    run(player, practice, clock, 0.3)
    assert {call[1] for call in synth.of("on")} == {48, 60}


def test_hearing_your_part_plays_it_too(player, practice, clock, synth):
    practice.start(right_hand(hear_part=True))
    practice.note(60, 90)
    run(player, practice, clock, 0.3)
    assert {call[1] for call in synth.of("on")} == {48, 60}


def test_notes_played_without_a_run_are_dropped(player, practice, clock):
    practice.note(60, 90)
    assert practice.tick() == []
    practice.start(right_hand())
    run(player, practice, clock, 0.2)
    assert practice.marks == {}


def looped(clock, synth, mode, ramp=None):
    """A player and practice over two bars of the right hand, looping the first bar."""
    playing = Player(clock, synth, lookahead=0.1)
    playing.load(score(staff(melody(RIGHT + " " + RIGHT)), tempo=120))
    playing.set_loop(LoopRegion(Fraction(0), Fraction(1)), ramp)
    return playing, Practice(playing), right_hand(mode)


def test_wait_mode_starts_the_loop_again_when_its_last_note_is_played(clock, synth):
    player, practice, options = looped(clock, synth, PracticeMode.WAIT)
    practice.start(options)
    for pitch in (60, 62, 64, 65):
        run(player, practice, clock, 0.6)  # the music is at the note when it is played
        practice.note(pitch, 90)
    run(player, practice, clock, 3.0)
    assert practice.hints == {60}, "the loop begins again and waits for its first note"
    assert 0.0 <= player.position() < 2.0
    assert player.laps >= 1
    practice.note(60, 90)
    run(player, practice, clock, 0.3)
    assert practice.summary().expected == 8
    assert practice.summary().correct == 5


def test_tempo_mode_judges_every_pass_of_the_loop(clock, synth):
    player, practice, options = looped(clock, synth, PracticeMode.TEMPO)
    practice.start(options)
    run(player, practice, clock, 4.3)
    assert player.laps == 2
    assert 0.0 <= player.position() < 2.0
    summary = practice.summary()
    assert summary.expected == 12
    assert summary.missed >= 8
    assert practice.marks == {}, "the marks show the pass in progress only"


def test_a_note_played_as_the_loop_comes_round_counts_for_the_next_pass(clock, synth):
    player, practice, options = looped(clock, synth, PracticeMode.TEMPO)
    practice.start(options)
    begun = clock.now()
    for pitch in (60, 62, 64, 65):
        practice.note(pitch, 90)
        run(player, practice, clock, 0.5)
    while player.laps == 0:  # up to the tick where the music wraps, unseen by the practice
        practice.tick()
        player.tick()
        clock.advance(1 / 60)
    practice.note(60, 90, at=begun + 2.02)  # the first note again, just after the wrap
    judged = practice.tick()
    assert [j.verdict for j in judged if j.pitch == 60] == [Verdict.CORRECT]
    assert practice.summary().wrong == 0


def test_a_loop_with_a_ramp_slows_the_music_for_practice(clock, synth):
    player, practice, options = looped(clock, synth, PracticeMode.TEMPO, Ramp(50, 25))
    practice.start(options)
    run(player, practice, clock, 1.0)
    assert player.rate == 0.5
    assert player.position() == pytest.approx(0.5)
    run(player, practice, clock, 3.5)
    assert player.laps == 1
    assert player.rate == 0.75


def test_a_loop_without_notes_of_your_part_just_plays_round(clock, synth):
    player, practice, _options = looped(clock, synth, PracticeMode.WAIT)
    practice.start(PracticeOptions(frozenset({5})))
    run(player, practice, clock, 5.0)
    assert player.laps >= 2


def test_the_player_tells_the_synthesiser_each_staffs_sound(clock, synth):
    text = r"""<< \new Staff \with { midiInstrument = "violin" } { c'1 }
      \new Staff { c1 } >>"""
    Player(clock, synth).load(parse(text).score)
    assert synth.sounds == {0: 40}  # the first staff's channel; the other keeps the chosen sound


def test_a_live_note_sounds_at_once_on_its_own_channel(player, clock, synth):
    player.sound(60, 100)
    player.sound(60, 0)
    assert synth.of("on") == [("on", 60, 100, LIVE_CHANNEL, 10.0)]
    assert synth.of("off") == [("off", 60, LIVE_CHANNEL, 10.0)]


def test_the_pendulum_swings_with_the_music_and_the_stand_alone_metronome(player, clock):
    assert player.swing() is None
    player.play()
    clock.advance(0.25)
    assert player.swing().beats == pytest.approx(0.5)
    player.stop()
    player.start_pulse(60, 4)
    clock.advance(1.05)
    assert player.swing().beats == pytest.approx(1.0)


def test_a_played_note_keeps_where_it_was_let_go(player, practice, clock):
    """Keep tempo: a key pressed on the first beat and held a crotchet leaves a crotchet shadow."""
    practice.start(right_hand(PracticeMode.TEMPO))
    practice.note(60, 90)
    run(player, practice, clock, 0.5)
    held = practice.played
    assert len(held) == 1 and held[0].pitch == 60 and held[0].end is None
    practice.note(60, 0)
    run(player, practice, clock, 0.1)
    note = practice.played[0]
    assert note.start == 0
    assert float(note.end) == pytest.approx(0.25, abs=1 / 32)


def test_a_key_pressed_during_the_count_in_leaves_no_shadow(clock, synth):
    playing = Player(clock, synth, lookahead=0.1)
    playing.load(score(staff(melody(RIGHT)), tempo=120))
    playing.set_count_in(1)
    practice = Practice(playing)
    practice.start(right_hand(PracticeMode.TEMPO))
    practice.note(64, 90)  # before the music starts
    run(playing, practice, clock, 0.2)
    assert practice.played == ()


def test_wait_mode_ignores_a_run_of_notes_struck_before_the_music_gets_there(
    player, practice, clock
):
    """The first note is played, then a smash of keys: the music still waits at the second note."""
    practice.start(right_hand())
    run(player, practice, clock, 0.2)
    practice.note(60, 90)
    run(player, practice, clock, 0.05)
    for pitch in (62, 64, 65, 50, 51, 62, 64):  # right and wrong, while the music is on its way
        practice.note(pitch, 90)
    run(player, practice, clock, 3.0)
    assert practice.hints == {62}, "it waits for the second note, as if none was struck"
    assert player.position() == pytest.approx(0.5)
    assert practice.marks == {0: Verdict.CORRECT}, "nothing ahead was failed"
