"""Expected notes, the two followers and the judging of a practice run."""

import math

import pytest

from euterpes.core.playback import PlayedNote
from euterpes.core.practice import (
    Attempt,
    Chord,
    Expected,
    Judgement,
    Summary,
    TempoFollower,
    Verdict,
    WaitFollower,
    chords,
    expected_notes,
    marks,
    summarise,
    worse,
)


def played(start, pitch, staff=0, event_id=0):
    return PlayedNote(start, start + 0.5, pitch, 80, staff, 0, event_id)


def test_expected_notes_come_from_the_chosen_staves_in_order():
    notes = [played(1.0, 64, 0, 1), played(0.0, 48, 1, 2), played(0.0, 60, 0, 3)]
    assert expected_notes(notes, {0}) == (Expected(0.0, 60, 3, 0.5), Expected(1.0, 64, 1, 1.5))
    assert len(expected_notes(notes, {0, 1})) == 3


def test_notes_due_together_make_a_chord():
    expected = [Expected(0.0, 60, 1), Expected(0.01, 64, 2), Expected(0.5, 67, 3)]
    found = chords(expected)
    assert [chord.pitches for chord in found] == [frozenset({60, 64}), frozenset({67})]
    assert found[0].event_ids == frozenset({1, 2})
    assert found[0].start == 0.0


# Waiting -----------------------------------------------------------------------------------


def two_chords():
    return [
        Chord(0.0, (Expected(0.0, 60, 1), Expected(0.0, 64, 2))),
        Chord(1.0, (Expected(1.0, 67, 3),)),
    ]


def test_the_wait_follower_holds_at_the_first_chord():
    follower = WaitFollower(two_chords())
    assert follower.gate() == 0.0
    assert follower.awaited().pitches == {60, 64}
    assert not follower.finished


def test_a_chord_is_done_when_all_its_notes_are_played_in_any_order():
    follower = WaitFollower(two_chords())
    assert follower.play(Attempt(64, 0.0)) == [Judgement(Verdict.CORRECT, 64, 0.0, 2)]
    assert follower.gate() == 0.0
    follower.play(Attempt(60, 0.0))
    assert follower.gate() == 1.0
    follower.play(Attempt(67, 1.0))
    assert follower.finished and follower.gate() is None and follower.awaited() is None


def test_a_wrong_note_is_reported_and_does_not_advance():
    follower = WaitFollower(two_chords())
    assert follower.play(Attempt(61, 0.0)) == [Judgement(Verdict.WRONG, 61, 0.0, 1)]
    assert follower.gate() == 0.0


def test_a_note_of_the_chord_played_again_does_no_harm():
    follower = WaitFollower(two_chords())
    follower.play(Attempt(60, 0.0))
    assert follower.play(Attempt(60, 0.0)) == []
    assert follower.gate() == 0.0


def test_nothing_is_missed_while_the_music_waits():
    follower = WaitFollower(two_chords())
    assert follower.reach(100.0) == []
    assert follower.play(Attempt(60, 0.0))


def test_any_octave_counts_when_asked():
    follower = WaitFollower([Chord(0.0, (Expected(0.0, 60, 1),))], octave_free=True)
    assert follower.play(Attempt(72, 0.0))[0].verdict is Verdict.CORRECT
    assert follower.finished


def test_after_the_last_chord_nothing_more_is_judged():
    follower = WaitFollower([])
    assert follower.finished
    assert follower.play(Attempt(60, 0.0)) == []


# Keeping tempo -----------------------------------------------------------------------------


def line():
    return [Expected(1.0, 60, 1), Expected(2.0, 62, 2), Expected(3.0, 64, 3)]


def test_a_note_on_time_is_correct():
    follower = TempoFollower(line())
    (judgement,) = follower.play(Attempt(60, 1.05))
    assert judgement.verdict is Verdict.CORRECT
    assert judgement.event_id == 1
    assert math.isclose(judgement.offset, 0.05)


def test_notes_off_time_are_early_or_late():
    follower = TempoFollower(line())
    assert follower.play(Attempt(60, 0.8))[0].verdict is Verdict.EARLY
    assert follower.play(Attempt(62, 2.2))[0].verdict is Verdict.LATE


def test_a_note_that_matches_nothing_is_wrong_and_names_the_nearest_event():
    follower = TempoFollower(line())
    assert follower.play(Attempt(61, 1.1)) == [Judgement(Verdict.WRONG, 61, 1.1, 1)]
    assert follower.play(Attempt(70, 10.0)) == [Judgement(Verdict.WRONG, 70, 10.0, None)]


def test_an_expected_note_is_matched_once():
    follower = TempoFollower(line())
    follower.play(Attempt(60, 1.0))
    assert follower.play(Attempt(60, 1.05))[0].verdict is Verdict.WRONG


def test_one_press_plays_a_note_two_voices_share():
    """A unison is one key on the instrument: both written notes are played by it."""
    shared = [Expected(1.0, 60, 1), Expected(1.0, 60, 2), Expected(2.0, 60, 3)]
    follower = TempoFollower(shared)
    found = follower.play(Attempt(60, 1.0))
    assert [(item.verdict, item.event_id) for item in found] == [
        (Verdict.CORRECT, 1),
        (Verdict.CORRECT, 2),
    ]
    found += follower.reach(1.9)
    found += follower.play(Attempt(60, 2.0))
    found += follower.reach(math.inf)
    summary = summarise(found, len(shared))
    assert (summary.accuracy, summary.missed, summary.wrong) == (1.0, 0, 0)


def test_notes_the_music_passes_are_missed():
    follower = TempoFollower(line())
    follower.play(Attempt(60, 1.0))
    assert follower.reach(2.2) == []
    assert follower.reach(2.4) == [Judgement(Verdict.MISSED, 62, 2.0, 2)]
    assert not follower.finished
    assert [item.event_id for item in follower.reach(math.inf)] == [3]
    assert follower.finished


def test_a_wrong_note_in_place_of_one_is_one_mistake_not_also_a_miss():
    follower = TempoFollower(line())
    found = follower.play(Attempt(61, 1.0))  # the wrong key where 60 was due
    found += follower.play(Attempt(62, 2.0))
    found += follower.play(Attempt(63, 3.0))  # where 64 was due: wrong,
    found += follower.play(Attempt(65, 3.05))  # and wrong again: one too many
    found += follower.reach(math.inf)
    assert [item.verdict for item in found].count(Verdict.MISSED) == 0
    assert marks(found) == {1: Verdict.WRONG, 2: Verdict.CORRECT, 3: Verdict.WRONG}
    assert follower.stood_in == 2
    summary = summarise(found, 3, follower.stood_in)
    assert (summary.wrong, summary.missed) == (3, 0)
    assert summary.accuracy == 1 / 4  # three notes due and one wrong note beyond them


def test_a_wrong_note_put_right_in_time_leaves_the_note_found():
    follower = TempoFollower(line())
    follower.play(Attempt(61, 1.0))
    assert follower.play(Attempt(60, 1.05))[0].verdict is Verdict.CORRECT
    follower.play(Attempt(62, 2.0))
    follower.play(Attempt(64, 3.0))
    follower.reach(math.inf)
    assert follower.stood_in == 0


def test_windows_are_in_real_time_and_scale_with_the_rate():
    follower = TempoFollower(line())
    follower.rate = 0.5
    (judgement,) = follower.play(Attempt(60, 1.04))
    assert judgement.verdict is Verdict.CORRECT
    assert math.isclose(judgement.offset, 0.08)
    assert follower.play(Attempt(62, 2.1))[0].verdict is Verdict.LATE
    assert follower.play(Attempt(64, 3.2))[0].verdict is Verdict.WRONG


def test_the_tempo_follower_never_holds_the_music():
    follower = TempoFollower(line())
    assert follower.gate() is None and follower.awaited() is None


def test_with_any_pitch_only_the_timing_is_judged():
    """The rhythm game: any key or note counts for the note due then."""
    follower = TempoFollower(line(), any_pitch=True)
    assert follower.play(Attempt(70, 1.02))[0].verdict is Verdict.CORRECT
    late = follower.play(Attempt(30, 2.2))[0]
    assert (late.verdict, late.event_id) == (Verdict.LATE, 2)
    assert follower.play(Attempt(64, 5.0))[0].verdict is Verdict.WRONG  # near no note


# Figures -----------------------------------------------------------------------------------


def test_wrong_is_worse_than_missed_which_is_worse_than_late():
    assert worse(Verdict.CORRECT, Verdict.LATE) is Verdict.LATE
    assert worse(Verdict.MISSED, Verdict.EARLY) is Verdict.MISSED
    assert worse(Verdict.MISSED, Verdict.WRONG) is Verdict.WRONG


def test_marks_keep_the_worst_verdict_of_each_event():
    judgements = [
        Judgement(Verdict.WRONG, 61, 0.0, 1),
        Judgement(Verdict.CORRECT, 60, 0.0, 1),
        Judgement(Verdict.LATE, 62, 1.0, 2),
        Judgement(Verdict.WRONG, 70, 9.0, None),
    ]
    assert marks(judgements) == {1: Verdict.WRONG, 2: Verdict.LATE}


def test_a_summary_counts_the_verdicts():
    judgements = [
        Judgement(Verdict.CORRECT, 60, 0.0, 1),
        Judgement(Verdict.LATE, 62, 1.0, 2),
        Judgement(Verdict.WRONG, 61, 1.5, None),
        Judgement(Verdict.MISSED, 64, 2.0, 3),
    ]
    summary = summarise(judgements, expected=3)
    assert summary == Summary(correct=1, late=1, wrong=1, missed=1, expected=3)
    assert summary.found == 2
    assert summary.accuracy == 2 / 4
    assert summary.on_time == 1 / 2


def test_a_note_held_too_short_or_too_long_counts_half_in_the_figure():
    summary = Summary(correct=4, short=1, long=1, expected=4)
    assert summary.accuracy == 3 / 4
    assert not summary.perfect


def test_an_empty_summary_has_no_figures():
    assert Summary().accuracy == 0.0
    assert Summary().on_time == 0.0


def test_notes_struck_while_the_music_is_still_on_its_way_are_ignored():
    """Keys smashed ahead neither play the chords after this one nor fail them (2026-12-01)."""
    follower = WaitFollower(two_chords())
    follower.play(Attempt(60, 0.0))
    follower.play(Attempt(64, 0.0))
    assert follower.gate() == 1.0
    for pitch in (67, 61, 62, 67):  # right and wrong ones, struck well before the chord is due
        assert follower.play(Attempt(pitch, 0.1)) == []
    assert follower.gate() == 1.0 and not follower.finished
    assert follower.play(Attempt(67, 1.0))[0].verdict is Verdict.CORRECT
    assert follower.finished


def test_a_note_just_before_the_chord_still_counts():
    follower = WaitFollower(two_chords())
    follower.play(Attempt(60, 0.0))
    follower.play(Attempt(64, 0.0))
    assert follower.play(Attempt(67, 0.85))[0].verdict is Verdict.CORRECT


def test_the_window_before_a_chord_widens_with_the_music_speed():
    follower = WaitFollower(two_chords())
    follower.rate = 2.0
    follower.play(Attempt(60, 0.0))
    follower.play(Attempt(64, 0.0))
    assert follower.play(Attempt(67, 0.45))[0].verdict is Verdict.CORRECT


# How long a note is held ---------------------------------------------------------------------

HALF_NOTES = [Expected(0.0, 60, 1, 1.0), Expected(1.0, 62, 2, 2.0), Expected(2.0, 64, 3, 2.2)]
"""Two notes of a second, then a short one: at 60 crotchets a minute, two half notes and an
eighth note."""


def lengths_follower():
    return TempoFollower(HALF_NOTES, lengths=True)


def test_a_note_let_go_near_its_end_has_no_second_verdict():
    follower = lengths_follower()
    assert follower.play(Attempt(60, 0.0))[0].verdict is Verdict.CORRECT
    assert follower.release(Attempt(60, 0.8)) == []  # a breath before the next note
    assert follower.reach(1.2) == []


def test_a_note_let_go_too_soon_is_short_and_one_held_on_is_long_once():
    follower = lengths_follower()
    follower.play(Attempt(60, 0.0))
    (short,) = follower.release(Attempt(60, 0.3))
    assert (short.verdict, short.event_id) == (Verdict.SHORT, 1)
    follower.play(Attempt(62, 1.0))
    assert follower.reach(2.2) == []  # a legato overlap is fine
    (long,) = follower.reach(2.3)
    assert (long.verdict, long.event_id) == (Verdict.LONG, 2)
    assert follower.release(Attempt(62, 2.5)) == []  # judged already


def test_a_short_note_and_a_run_without_lengths_judge_only_the_start():
    follower = lengths_follower()
    follower.play(Attempt(64, 2.0))
    assert follower.release(Attempt(64, 2.01)) == []  # an eighth note: too short to judge
    plain = TempoFollower(HALF_NOTES)
    plain.play(Attempt(60, 0.0))
    assert plain.release(Attempt(60, 0.1)) == []
    assert plain.reach(1.2) == []


def test_two_keys_of_one_pitch_each_end_their_own_note():
    follower = TempoFollower(HALF_NOTES, lengths=True, any_pitch=True)  # the taps: one pitch
    follower.play(Attempt(71, 0.0))
    follower.play(Attempt(71, 0.98))  # the next key goes down before the first comes up
    assert follower.release(Attempt(71, 1.02)) == []  # the first key: its note is over
    (short,) = follower.release(Attempt(71, 1.3))  # the second key: let go far too soon
    assert (short.verdict, short.event_id) == (Verdict.SHORT, 2)


def test_a_note_judged_long_keeps_its_turn_until_its_key_comes_up():
    follower = TempoFollower(HALF_NOTES, lengths=True, any_pitch=True)
    follower.play(Attempt(71, 0.0))
    follower.play(Attempt(71, 1.0))
    (long,) = follower.reach(1.3)
    assert (long.verdict, long.event_id) == (Verdict.LONG, 1)
    assert follower.release(Attempt(71, 1.4)) == []  # the first key, judged already
    (short,) = follower.release(Attempt(71, 1.5))  # the second ends its own note
    assert short.event_id == 2


def test_the_length_window_follows_the_music_speed():
    follower = TempoFollower(HALF_NOTES, lengths=True)
    follower.rate = 2.0  # twice as fast: a second of music lasts half a second
    follower.play(Attempt(60, 0.0))
    assert follower.release(Attempt(60, 0.7)) == []  # 0.15 s of real time early: fine
    assert follower.release(Attempt(60, 0.7)) == []  # the key is no longer held


@pytest.mark.parametrize("waits", [True, False])
def test_the_end_of_a_trill_is_not_taken_for_the_same_note_after_it(waits):
    trill = frozenset({60, 62})
    asked = [Expected(0.0, 60, 1, 1.0, trill), Expected(1.0, 60, 2, 2.0)]
    follower = WaitFollower(chords(asked)) if waits else TempoFollower(asked)
    played = [(0.0, 60), (0.7, 62), (0.8, 60), (1.0, 60)]
    found = [item for at, pitch in played for item in follower.play(Attempt(pitch, at))]
    assert [(item.verdict, item.position) for item in found] == [
        (Verdict.CORRECT, 0.0),
        (Verdict.CORRECT, 1.0),
    ]
