"""Turning notes played against a click into a score."""

from fractions import Fraction

import pytest

from euterpes.core.model import EventKind, TimeSignature
from euterpes.core.pitch import Key
from euterpes.core.recording import Take, TakenNote, beat_seconds, guess_key, take_to_score

FOUR_FOUR = TimeSignature(4, 4)
BEAT = 0.5  # 120 crotchets a minute


def take(*notes):
    """A take of (pitch, start in beats, length in beats) triples."""
    return Take(tuple(TakenNote(p, s * BEAT, (s + n) * BEAT, 80) for p, s, n in notes))


def events(score, staff=0):
    return score.staves[staff].voices[0].events


def shape(score, staff=0):
    return [
        (e.onset, e.length, tuple(n.pitch.midi for n in e.notes), e.kind)
        for e in events(score, staff)
    ]


def test_steady_crotchets_come_out_exact():
    score = take_to_score(take((60, 0, 1), (62, 1, 1), (64, 2, 1), (65, 3, 1)), 120, FOUR_FOUR)
    assert [(onset, length) for onset, length, _, _ in shape(score)] == [
        (Fraction(i, 4), Fraction(1, 4)) for i in range(4)
    ]
    assert [pitches for _, _, pitches, _ in shape(score)] == [(60,), (62,), (64,), (65,)]
    assert score.tempos[0].per_minute == 120
    assert len(score.bars) == 1


def test_a_chord_from_notes_that_start_almost_together():
    notes = [(60, 0, 1), (64, 0.03, 1), (67, 0.05, 0.9)]
    score = take_to_score(take(*notes), 120, FOUR_FOUR)
    [chord] = events(score)
    assert sorted(n.pitch.midi for n in chord.notes) == [60, 64, 67]
    assert chord.length == Fraction(1, 4)


def test_jitter_within_a_tolerance_is_rounded_away():
    jittery = [(60, -0.1, 1), (62, 1.08, 0.9), (64, 1.95, 1.1), (65, 3.06, 1)]
    score = take_to_score(take(*jittery), 120, FOUR_FOUR)
    assert [onset for onset, _, _, _ in shape(score)] == [
        Fraction(0),
        Fraction(1, 4),
        Fraction(1, 2),
        Fraction(3, 4),
    ]


def test_a_rest_between_notes():
    score = take_to_score(take((60, 0, 1), (62, 2, 1)), 120, FOUR_FOUR, key=Key(0))
    first, second = events(score)
    assert first.length == Fraction(1, 4)
    assert second.onset == Fraction(1, 2)


def test_a_long_note_across_the_bar_line_is_tied():
    score = take_to_score(take((60, 3, 2)), 120, FOUR_FOUR)
    first, second = events(score)
    assert first.onset == Fraction(3, 4) and second.onset == Fraction(1)
    assert first.notes[0].tie and not second.notes[0].tie
    assert len(score.bars) == 2


def test_two_hands_go_on_two_staves():
    both = [(72, 0, 2), (74, 2, 2), (48, 0, 2), (43, 2, 2)]
    score = take_to_score(take(*both), 120, FOUR_FOUR)
    assert len(score.staves) == 2
    assert [p for _, _, p, _ in shape(score, 0)] == [(72,), (74,)]
    assert [p for _, _, p, _ in shape(score, 1)] == [(48,), (43,)]
    assert len(score.groups) == 1


def test_a_finer_grid_keeps_quavers_apart():
    score = take_to_score(take((60, 0, 0.5), (62, 0.5, 0.5)), 120, FOUR_FOUR, Fraction(1, 8))
    assert [length for _, length, _, _ in shape(score)] == [Fraction(1, 8)] * 2


def test_the_time_signature_sets_the_bars():
    score = take_to_score(take((60, 0, 3), (62, 3, 3)), 120, TimeSignature(3, 4))
    assert [bar.end - bar.start for bar in score.bars] == [Fraction(3, 4)] * 2


def test_nothing_played_is_refused():
    with pytest.raises(ValueError):
        take_to_score(Take(()), 120, FOUR_FOUR)


def test_the_beat_is_a_note_of_the_lower_number():
    assert beat_seconds(120, TimeSignature(4, 4)) == pytest.approx(0.5)
    assert beat_seconds(120, TimeSignature(6, 8)) == pytest.approx(0.25)


def test_the_key_of_a_c_major_scale():
    scale = [(p, 1.0) for p in (60, 62, 64, 65, 67, 69, 71, 72, 60, 67, 64)]
    assert guess_key(scale) == Key(0, "major")


def test_the_key_of_an_e_flat_major_scale_and_its_flats_in_the_score():
    pitches = [63, 65, 67, 68, 70, 72, 74, 75, 63, 70, 67]
    assert guess_key([(p, 1.0) for p in pitches]) == Key(-3, "major")
    notes = [(p, i, 1) for i, p in enumerate(pitches[:4])]
    score = take_to_score(take(*notes), 120, FOUR_FOUR)
    assert score.staves[0].keys[0].key.fifths == -3
    assert shape(score)[1][2] == (65,)


def test_a_minor_key():
    pitches = [57, 59, 60, 62, 64, 65, 68, 69, 57, 64, 57, 60, 64]
    assert guess_key([(p, 1.0) for p in pitches]) == Key(0, "minor")


def test_no_notes_guess_c():
    assert guess_key([]) == Key(0)


def test_every_event_is_a_note():
    score = take_to_score(take((60, 0, 1)), 120, FOUR_FOUR)
    assert all(e.kind is EventKind.NOTE for e in events(score))


def _lengths(notes, tempo=100):
    beat = 60 / tempo
    take = Take(tuple(TakenNote(p, s * beat, e * beat, 90) for p, s, e in notes))
    score = take_to_score(take, tempo, TimeSignature(4, 4), key=Key(0))
    return [
        (event.onset, event.length)
        for event in score.staves[0].voices[0].events
        if event.kind is EventKind.NOTE
    ]


def test_a_note_let_go_a_little_early_lasts_until_the_next():
    # crotchets and a minim held for nine tenths of their time, as players hold them
    played = [(60, 0, 0.9), (62, 1, 1.9), (64, 2, 3.8), (65, 4, 4.9)]
    assert _lengths(played)[:3] == [
        (Fraction(0), Fraction(1, 4)),
        (Fraction(1, 4), Fraction(1, 4)),
        (Fraction(1, 2), Fraction(1, 2)),
    ]


def test_a_real_rest_before_the_next_note_is_kept():
    played = [(60, 0, 3), (62, 4, 5)]  # a dotted minim, then a crotchet's silence
    assert _lengths(played)[0] == (Fraction(0), Fraction(3, 4))
