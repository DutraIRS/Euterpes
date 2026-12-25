"""From a score to the notes that sound."""

from dataclasses import replace
from fractions import Fraction

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.model import Section, Voice
from euterpes.core.playback import (
    DEFAULT_VELOCITY,
    GRACE_SECONDS,
    VELOCITIES,
    PlayedNote,
    performance,
    written_notes,
)
from euterpes.core.timing import Timeline
from tests.builders import melody, score, simple_score, staff

F = Fraction


def play(built):
    return performance(built, Timeline(built))


def summary(notes):
    """(start, end, pitch) of each note: what the ear hears."""
    return [(note.start, note.end, note.pitch) for note in notes]


def edit(voice: Voice, index: int, **changes) -> Voice:
    """The voice with one event changed."""
    events = list(voice.events)
    events[index] = replace(events[index], **changes)
    return replace(voice, events=tuple(events))


def test_each_note_sounds_for_its_length_at_the_written_tempo():
    notes = play(simple_score("C4:1/4 D4:1/4 E4:1/2", tempo=120))
    assert summary(notes) == [(0.0, 0.5, 60), (0.5, 1.0, 62), (1.0, 2.0, 64)]
    assert notes[0] == PlayedNote(0.0, 0.5, 60, DEFAULT_VELOCITY, 0, 0, 0)


def test_rests_and_skips_are_silent():
    assert summary(play(simple_score("C4:1/4 r:1/4 s:1/4 G4:1/4"))) == [
        (0.0, 1.0, 60),
        (3.0, 4.0, 67),
    ]


def test_a_chord_sounds_every_pitch_together():
    assert summary(play(simple_score("C4+E4+G4:1/2"))) == [
        (0.0, 2.0, 60),
        (0.0, 2.0, 64),
        (0.0, 2.0, 67),
    ]


def test_a_tie_across_the_bar_line_makes_one_long_note_named_after_its_first_event():
    notes = play(simple_score("C4:1/2 D4:1/2~ D4:1/2 E4:1/2"))
    assert summary(notes) == [(0.0, 2.0, 60), (2.0, 6.0, 62), (6.0, 8.0, 64)]
    assert notes[1].event_id == 1


def test_a_chain_of_ties_joins_every_note():
    assert summary(play(simple_score("A4:1/4~ A4:1/4~ A4:1/2"))) == [(0.0, 4.0, 69)]


def test_in_a_chord_only_the_tied_pitch_continues():
    voice = melody("C4+E4:1/2 C4+G4:1/2")
    voice = edit(
        voice, 0, notes=(replace(voice.events[0].notes[0], tie=True), voice.events[0].notes[1])
    )
    assert summary(play(score(staff(voice)))) == [
        (0.0, 4.0, 60),
        (0.0, 2.0, 64),
        (2.0, 4.0, 67),
    ]


def test_a_tie_with_nothing_to_land_on_is_just_a_note():
    assert summary(play(simple_score("C4:1/4~ D4:1/4 C4:1/4~ r:1/4 C4:1/4~"))) == [
        (0.0, 1.0, 60),
        (1.0, 2.0, 62),
        (2.0, 3.0, 60),
        (4.0, 5.0, 60),
    ]


def test_a_repeat_plays_its_notes_again():
    built = simple_score("C4:1 D4:1", play_order=(Section(F(0), F(1)), Section(F(0), F(2))))
    assert summary(play(built)) == [(0.0, 4.0, 60), (4.0, 8.0, 60), (8.0, 12.0, 62)]


def test_a_dynamic_sets_the_loudness_of_its_staff_from_there_on():
    voice = edit(melody("C4:1/4 D4:1/4 E4:1/4 F4:1/4"), 1, dynamic="p")
    voice = edit(voice, 3, dynamic="ff")
    other = melody("C3:1")
    notes = play(score(staff(voice), staff(other)))
    by_pitch = {note.pitch: note.velocity for note in notes}
    assert by_pitch == {
        60: DEFAULT_VELOCITY,
        62: VELOCITIES["p"],
        64: VELOCITIES["p"],
        65: VELOCITIES["ff"],
        48: DEFAULT_VELOCITY,  # another staff is not affected
    }


def test_a_dynamic_in_one_voice_reaches_the_other_voices_of_its_staff():
    upper = edit(melody("E4:1/2 F4:1/2", voice=1), 0, dynamic="f")
    lower = melody("C4:1/2 D4:1/2", voice=2)
    notes = play(score(staff(upper, lower)))
    assert {note.velocity for note in notes} == {VELOCITIES["f"]}


def test_a_sforzando_accents_its_own_note_and_leaves_the_level():
    voice = edit(melody("C4:1/4 D4:1/4 E4:1/4", start=0), 0, dynamic="pp")
    voice = edit(voice, 1, dynamic="sfz")
    velocities = [note.velocity for note in play(score(staff(voice)))]
    assert velocities == [VELOCITIES["pp"], 115, VELOCITIES["pp"]]


@pytest.mark.parametrize(
    ("name", "end"), [("staccato", 0.5), ("staccatissimo", 0.25), ("tenuto", 1.0)]
)
def test_detached_notes_sound_shorter(name, end):
    voice = edit(melody("C4:1/4 D4:1/4"), 0, articulations=(name,))
    assert summary(play(score(staff(voice))))[0] == (0.0, end, 60)


def test_grace_notes_sound_just_before_their_main_note():
    voice = melody("C4:1/4 D4:1/4 E4:1/4")
    grace = [
        replace(
            voice.events[0],
            id=10,
            onset=F(1, 4),
            length=F(0),
            grace=True,
            notes=(replace(voice.events[0].notes[0], pitch=voice.events[2].notes[0].pitch),),
        )
    ]
    second = [
        replace(
            grace[0],
            id=11,
            notes=(replace(grace[0].notes[0], pitch=voice.events[0].notes[0].pitch),),
        )
    ]
    events = (voice.events[0], grace[0], second[0], *voice.events[1:])
    notes = play(score(staff(replace(voice, events=events))))
    assert summary(notes) == [
        (0.0, 1.0, 60),
        (pytest.approx(1.0 - 2 * GRACE_SECONDS), pytest.approx(1.0 - GRACE_SECONDS), 64),
        (pytest.approx(1.0 - GRACE_SECONDS), pytest.approx(1.0), 60),
        (1.0, 2.0, 62),
        (2.0, 3.0, 64),
    ]


def test_a_grace_note_at_the_very_start_never_sounds_before_time_zero():
    voice = melody("C4:1/4")
    grace = replace(voice.events[0], id=5, length=F(0), grace=True)
    notes = play(score(staff(replace(voice, events=(grace, voice.events[0])))))
    assert summary(notes)[0] == (0.0, GRACE_SECONDS, 60)


def test_notes_are_sorted_by_start_then_pitch_across_staves():
    built = score(staff(melody("G4:1/2 A4:1/2")), staff(melody("C3:1/4 E3:1/4 G3:1/2")))
    assert [(note.start, note.pitch, note.staff) for note in play(built)] == [
        (0.0, 48, 1),
        (0.0, 67, 0),
        (1.0, 52, 1),
        (2.0, 55, 1),
        (2.0, 69, 0),
    ]


def test_an_empty_score_has_no_notes():
    assert play(score(staff(melody("r:1")))) == ()


def test_dynamics_between_staves_apply_to_both_hands_in_grand_staff():
    """EN1: A dynamic written between the staves of a grand staff applies to both hands."""
    from euterpes.core.model import GroupKind, StaffGroup

    upper = staff(melody("C4:1/1"), number=0)
    upper_events = list(upper.voices[0].events)
    upper_events[0] = replace(upper_events[0], dynamic="pp")
    upper = replace(upper, voices=(replace(upper.voices[0], events=tuple(upper_events)),))

    lower = staff(melody("C3:1/1"), number=1)

    built = score(upper, lower)
    braced_score = replace(built, groups=(StaffGroup(GroupKind.BRACE, (0, 1)),))

    notes = play(braced_score)
    upper_note = next(n for n in notes if n.staff == 0)
    lower_note = next(n for n in notes if n.staff == 1)

    assert upper_note.velocity == 33  # 'pp'
    assert lower_note.velocity == 33  # lower staff inherits 'pp' from grand staff


def test_independent_staff_dynamics_are_preserved():
    """EN1: Independent dynamics on each staff of a grand staff are kept for each hand."""
    from euterpes.core.model import GroupKind, StaffGroup

    upper = staff(melody("C4:1/1"), number=0)
    upper_events = list(upper.voices[0].events)
    upper_events[0] = replace(upper_events[0], dynamic="p")
    upper = replace(upper, voices=(replace(upper.voices[0], events=tuple(upper_events)),))

    lower = staff(melody("C3:1/1"), number=1)
    lower_events = list(lower.voices[0].events)
    lower_events[0] = replace(lower_events[0], dynamic="f")
    lower = replace(lower, voices=(replace(lower.voices[0], events=tuple(lower_events)),))

    built = score(upper, lower)
    braced_score = replace(built, groups=(StaffGroup(GroupKind.BRACE, (0, 1)),))

    notes = play(braced_score)
    upper_note = next(n for n in notes if n.staff == 0)
    lower_note = next(n for n in notes if n.staff == 1)

    assert upper_note.velocity == 49  # 'p'
    assert lower_note.velocity == 96  # 'f'


def test_clair_de_lune_dynamics_between_staves():
    """EN1: Clair de lune opening pp dynamic affects both upper and lower staves."""
    from pathlib import Path

    from euterpes.paths import resource_path

    seed = Path(resource_path("library_seed"))
    path = seed / "debussy-clair-de-lune" / "debussy-clair-de-lune.ly"
    de_bussy_score = parse(path.read_text(encoding="utf-8")).score
    notes = play(de_bussy_score)

    upper_first = next(n for n in notes if n.staff == 0)
    lower_first = next(n for n in notes if n.staff == 1)

    assert upper_first.velocity == 33  # 'pp'
    assert lower_first.velocity == 33  # 'pp'


def test_a_transposition_that_changes_inside_a_part_sounds_from_where_it_is_written():
    r"""Horns go from E flat to C at the change, as in Beethoven's Third Piano Concerto."""
    text = r"\new Staff { \transposition ees c'4 c' \transposition c c' c' }"
    built = parse(text).score
    sounded = [note.pitch for note in play(built)]
    assert sounded == [60 - 9, 60 - 9, 60 - 12, 60 - 12]
    assert [built.staves[0].sounding_at(Fraction(n, 4)) for n in range(4)] == [-9, -9, -12, -12]


@pytest.mark.parametrize(
    ("text", "asked"),
    [
        (r"d'2\trill e'2", [(0.0, 1.0, 62, {62, 64}), (1.0, 2.0, 64, set())]),
        (r"\transpose c d { c'2\turn }", [(0.0, 1.0, 62, {61, 62, 64})]),
        ("d'2:16", [(0.0, 1.0, 62, {62})]),
        (r"\repeat tremolo 4 { c'16 e' }", [(0.0, 1.0, 60, {60, 64}), (0.125, 1.0, 64, {60, 64})]),
        (r"\repeat volta 2 { d'2\trill }", [(at, at + 1, 62, {62, 64}) for at in (0.0, 1.0)]),
        ("d'4 r e'2", [(0.0, 0.5, 62, set()), (1.0, 2.0, 64, set())]),
    ],
)
def test_an_ornamented_note_is_asked_for_once_with_the_pitches_it_goes_through(text, asked):
    built = parse(r"{ \key d \major \tempo 4 = 120 " + text + " }").score
    notes = written_notes(built, Timeline(built))
    assert [(n.start, n.end, n.pitch, set(n.ornament)) for n in notes] == asked


@pytest.mark.parametrize(
    ("command", "order"),
    [("arpeggioNormal", [60, 64, 67]), ("arpeggioArrowDown", [67, 64, 60])],
)
def test_an_arpeggio_is_rolled_the_way_its_arrow_points(command, order):
    built = parse(rf"{{ \{command} <c' e' g'>1\arpeggio }}").score
    assert [note.pitch for note in sorted(play(built), key=lambda note: note.start)] == order
    assert len({note.start for note in play(built)}) == 3


def test_a_chord_in_an_arpeggio_bracket_is_struck_together():
    built = parse(r"{ \arpeggioBracket <c' e' g'>1\arpeggio }").score
    assert len({note.start for note in play(built)}) == 1
