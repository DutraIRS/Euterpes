"""Playback: the score as sounding notes in seconds."""

from fractions import Fraction

from euterpes.core.model import Section, TempoMark
from euterpes.core.pitch import Pitch
from euterpes.core.playback import DEFAULT_VELOCITY, PlayedNote, performance, timeline
from tests.builders import simple_score

Q = Fraction(1, 4)
C4 = Pitch.parse("C4").midi
D4 = Pitch.parse("D4").midi
E4 = Pitch.parse("E4").midi


def played(score) -> tuple[PlayedNote, ...]:
    return performance(score)


def test_a_single_line_gives_the_expected_seconds():
    notes = played(simple_score("C4:1/4 D4:1/4 E4:1/2", tempo=60))
    assert [(n.pitch, n.start, n.end) for n in notes] == [
        (C4, 0.0, 1.0),
        (D4, 1.0, 2.0),
        (E4, 2.0, 4.0),
    ]


def test_every_note_has_the_default_velocity():
    notes = played(simple_score("C4:1/4 D4:1/4"))
    assert all(n.velocity == DEFAULT_VELOCITY == 90 for n in notes)


def test_rests_and_skips_do_not_sound():
    notes = played(simple_score("r:1/4 s:1/4 C4:1/4"))
    assert [n.pitch for n in notes] == [C4]
    assert notes[0].start == 2.0


def test_grace_notes_are_skipped():
    from dataclasses import replace

    score = simple_score("C4:1/4 D4:1/4 E4:1/2", tempo=60)
    events = score.staves[0].voices[0].events
    assert not events[1].grace  # the builders cannot write grace notes; patch one in
    graced = replace(events[1], grace=True, length=Fraction(0))
    new_voice = replace(
        score.staves[0].voices[0],
        events=(events[0], graced, events[2]),
    )
    new_staff = replace(score.staves[0], voices=(new_voice,))
    new_score = replace(score, staves=(new_staff,))
    notes = played(new_score)
    # D4 became a grace note: it does not sound. The graced event has length 0,
    # so E4 still starts at its written position of half a whole note: 2 s.
    assert [(n.pitch, n.start, n.end) for n in notes] == [
        (C4, 0.0, 1.0),
        (E4, 2.0, 4.0),
    ]


def test_tied_notes_merge_into_one():
    notes = played(simple_score("C4:1/4~ C4:1/4 D4:1/2", tempo=60))
    assert [(n.pitch, n.start, n.end) for n in notes] == [
        (C4, 0.0, 2.0),
        (D4, 2.0, 4.0),
    ]
    # The event_id is that of the first event of the tie.
    events = _events_of(simple_score("C4:1/4~ C4:1/4 D4:1/2"))
    assert notes[0].event_id == events[0].id
    assert notes[1].event_id == events[2].id


def test_a_tie_to_a_different_pitch_does_not_join():
    notes = played(simple_score("C4:1/4~ D4:1/4", tempo=60))
    # C4 carries a tie mark but D4 does not repeat the pitch, so both sound.
    assert [(n.pitch, n.start, n.end) for n in notes] == [
        (C4, 0.0, 1.0),
        (D4, 1.0, 2.0),
    ]


def test_three_tied_notes_become_one():
    notes = played(simple_score("C4:1/4~ C4:1/4~ C4:1/4 C4:1/4", tempo=60))
    assert [(n.start, n.end) for n in notes] == [(0.0, 3.0), (3.0, 4.0)]


def test_repeats_double_the_notes_with_correct_times():
    length = Fraction(1)  # one bar of 4/4
    score = simple_score(
        "C4:1/4 D4:1/4 E4:1/2",
        tempo=60,
        play_order=(
            Section(Fraction(0), length),
            Section(Fraction(0), length),
        ),
    )
    notes = played(score)
    assert [(n.pitch, n.start, n.end) for n in notes] == [
        (C4, 0.0, 1.0),
        (D4, 1.0, 2.0),
        (E4, 2.0, 4.0),
        (C4, 4.0, 5.0),
        (D4, 5.0, 6.0),
        (E4, 6.0, 8.0),
    ]


def test_a_section_outside_the_play_order_is_silent():
    score = simple_score(
        "C4:1/4 D4:1/4 E4:1/2",
        tempo=60,
        play_order=(Section(Fraction(0), Fraction(1, 2)),),
    )
    notes = played(score)
    assert [(n.pitch, n.start, n.end) for n in notes] == [(C4, 0.0, 1.0), (D4, 1.0, 2.0)]


def test_a_tempo_change_part_way_gives_exact_seconds():
    from dataclasses import replace

    score = simple_score("C4:1/4 D4:1/4 E4:1/2")
    score = replace(
        score,
        tempos=(
            TempoMark(Fraction(0), Q, 60.0),
            TempoMark(Fraction(1, 2), Q, 120.0),
        ),
    )
    notes = played(score)
    # Crotchet 60 until the half bar (2 s), then crotchet 120.
    assert [(n.start, n.end) for n in notes] == [
        (0.0, 1.0),
        (1.0, 2.0),
        (2.0, 3.0),
    ]


def test_two_voices_keep_their_voice_numbers():
    from tests.builders import melody, staff
    from tests.builders import score as build

    built = build(
        staff(melody("C4:1/2", voice=0), number=0),
        staff(melody("E4:1/2", voice=0), number=1),
        tempo=60,
    )
    notes = played(built)
    assert sorted((n.staff, n.pitch) for n in notes) == [(0, C4), (1, E4)]


def test_the_timeline_is_sorted_and_pairs_on_and_off():
    score = simple_score("C4:1/4 D4:1/4", tempo=60)
    events = list(timeline(score))
    assert [(e.time, e.kind) for e in events] == [
        (0.0, "note_on"),
        (1.0, "note_off"),
        (1.0, "note_on"),
        (2.0, "note_off"),
    ]
    # Each event carries its note.
    assert all(isinstance(e.note, PlayedNote) for e in events)


def test_a_repeat_makes_the_timeline_walk_the_piece_twice():
    length = Fraction(1, 2)
    score = simple_score(
        "C4:1/4 D4:1/4",
        tempo=60,
        play_order=(Section(Fraction(0), length), Section(Fraction(0), length)),
    )
    on_times = [e.time for e in timeline(score) if e.kind == "note_on"]
    assert on_times == [0.0, 1.0, 2.0, 3.0]


def _events_of(score):
    return score.staves[0].voices[0].events
