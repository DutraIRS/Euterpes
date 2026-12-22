r"""The beams of the metre, joined as LilyPond 2.26 joins them: every case was run through it."""

import pytest

from euterpes.core.engraving.notation import score_beams
from euterpes.core.lilypond import parse


def _beams(music):
    """Where each beam starts and how many notes it joins, over every voice."""
    score = parse(r"\new Staff { " + music + " }").score
    beams = sorted((beam[0].onset, len(beam)) for beam in score_beams(score))
    return [(str(onset), size) for onset, size in beams]


@pytest.mark.parametrize(
    ("music", "beams"),
    [
        # A semiquaver among quavers: the beam ends at every beat, and so does what was before.
        (r"\time 4/4 c''8 c'' c'' c''16 c'' c''2", [("0", 2), ("1/4", 3)]),
        (r"\time 4/4 c''8 c'' c'' c'' c''2", [("0", 4)]),
        (r"\time 3/4 c''8 c'' c'' c'' c'' c''", [("0", 6)]),
        (r"\time 3/4 c''8 c'' c'' c'' c'' c''16 c''", [("0", 2), ("1/4", 2), ("1/2", 3)]),
        (r"\time 5/8 c''8 c'' c'' c'' c''", [("0", 3), ("3/8", 2)]),
        # Dots and rests: a rest parts a beam, a dotted note is as short as it is.
        (r"\time 6/8 c''8. c''16 c''8 c''8 r c''", [("0", 3)]),
    ],
)
def test_the_shortest_note_under_a_beam_says_where_it_ends(music, beams):
    assert _beams(music) == beams


@pytest.mark.parametrize(
    ("music", "beams"),
    [
        (r"\autoBeamOff c''8 c'' c'' c'' \autoBeamOn c'' c'' c'' c''", [("1/2", 4)]),
        (r"\set autoBeaming = ##f c''8 c''8 c''8[ c''8] c''2", [("1/4", 2)]),
        (r"c''8 c'' \noBeam c'' c'' c''2", [("1/4", 2)]),
        (r"c''8 c'' \breathe c'' c'' c''2", [("0", 2), ("1/4", 2)]),
        ('c4 c8 c \\bar "" c c c c', [("1/4", 2), ("1/2", 4)]),
        (r"c''4 \cadenzaOn c''8 c'' c'' c'' c'' c'' \cadenzaOff c''2.", [("1/4", 6)]),
        (r"\repeat tremolo 4 { c''16 e'' } c''2", []),
    ],
    ids=["off", "set off", "noBeam", "breath", "bar line", "cadenza", "tremolo"],
)
def test_what_parts_the_beams_of_the_metre(music, beams):
    assert _beams(music) == beams


def test_a_beam_runs_on_over_one_grace_note_and_not_over_two():
    assert _beams(r"c''8 \grace d''8 c'' c'' c'' c''2") == [("0", 4)]
    assert _beams(r"c''8 c'' \grace { d''16 e'' } c'' c'' c''2") == [("0", 2), ("1/4", 2)]


def test_a_beam_written_by_hand_runs_on_over_rests_and_skips():
    assert _beams(r"c''8[ r c''] r c''8[ s c''] r") == [("0", 2), ("1/2", 2)]


def test_the_beats_after_a_partial_bar_in_the_middle_are_counted_to_its_end():
    assert _beams(r"c''1 \partial 4. c''16 c'' c'' c'' c'' c'' c''2 c''") == [
        ("1", 2),
        ("9/8", 4),
    ]


@pytest.mark.parametrize(
    ("setting", "beams"),
    [
        (r"\set Timing.beatStructure = 3,1 \set Timing.beamExceptions = #'()", [6, 2]),
        (r"\set Timing.beamExceptions = #'()", [2, 2, 2, 2]),
        (
            r"\set beatBase = #1/8 \set beatStructure = #'(3 3 2) \set beamExceptions = #'()",
            [3, 3, 2],
        ),
        (
            r"\set Staff.baseMoment = #(ly:make-moment 1 8) \set Staff.beatStructure = #'(2 6)"
            r" \set Staff.beamExceptions = #'()",
            [2, 6],
        ),
        (r"\set Timing.beamExceptions = #'((end . (((1 . 8) . (3 5)))))", [3, 5]),
        (r"\set Timing.beamExceptions = \beamExceptions { 8[ 8 8 8 8] 8[ 8 8] }", [5, 3]),
        (r"\time 1,3,4 8/8", [1, 3, 4][1:]),
    ],
)
def test_the_beats_a_score_sets_are_followed(setting, beams):
    music = " ".join(["c''8"] * 8)
    assert [size for _at, size in _beams(rf"{setting} {music}")] == beams


def test_a_time_signature_puts_the_beats_of_the_metre_back_but_not_a_voices_own():
    music = " ".join(["c''8"] * 8)
    timing = rf"\set Timing.beamExceptions = #'() {music} \time 4/4 {music}"
    assert [size for _at, size in _beams(timing)] == [2, 2, 2, 2, 4, 4]
    voice = rf"\set beamExceptions = #'() {music} \time 4/4 {music}"
    assert [size for _at, size in _beams(voice)] == [2] * 8


def test_beats_set_in_one_staff_for_the_score_hold_in_the_others():
    music = " ".join(["c''8"] * 8)
    text = rf"<< \new Staff {{ {music} }} \new Staff {{ \set Timing.beamExceptions = #'() s1 }} >>"
    score = parse(text).score
    assert [len(beam) for beam in score_beams(score)] == [2, 2, 2, 2]


def test_the_beam_of_a_voice_that_changes_staff_joins_notes_of_both():
    score = parse(
        r"""\new PianoStaff << \new Staff = "up" { c'8 c' \change Staff = "down" c c c2 }
        \new Staff = "down" { \clef bass s1 } >>"""
    ).score
    assert [len(beam) for beam in score_beams(score)] == [4]


def test_a_voice_moved_to_a_staff_is_not_mixed_with_a_voice_of_that_staff():
    score = parse(
        r"""\new PianoStaff << \new Staff = "up" << { \change Staff = "down" c'8 c' c' c' s2 }
        \\ { g'1 } >> \new Staff = "down" << { e8 e e e e2 } \\ { c1 } >> >>"""
    ).score
    assert sorted(len(beam) for beam in score_beams(score)) == [4, 4]


def test_music_after_a_new_voice_that_opens_the_braces_stays_in_that_voice():
    score = parse(
        r"\new Staff << { \new Voice \voiceOne c''8 d'' e'' f'' }"
        r" { \new Voice \voiceTwo e'8 f' g' f' } >>"
    ).score
    assert [len(beam) for beam in score_beams(score)] == [4, 4]
    assert sorted(voice.number for voice in score.staves[0].voices if voice.events) == [1, 2]
