r"""Syntax that real Mutopia files use and the parser once rejected.

Each test is a few lines of LilyPond that holds one such construct. LilyPond 2.26 compiles every
one of them; the parser must read it with no error and give the notes LilyPond gives.
"""

import pytest

from euterpes.core.lilypond import Severity, parse
from euterpes.core.model import Barline, Clef


def _problems(text):
    """The errors and warnings of reading ``text`` (what is only kept as written is left out)."""
    return [d.text() for d in parse(text).diagnostics if d.severity is not Severity.INFO]


def _kept(text):
    return [d.text() for d in parse(text).diagnostics if d.severity is Severity.INFO]


def _midi(text):
    return [note.pitch.midi for event in parse(text).score.events() for note in event.notes]


def _sung(text):
    return [[(s.text, s.verse) for s in e.lyrics] for e in parse(text).score.events() if e.notes]


# Lyrics ---------------------------------------------------------------------------------


def test_a_lyrics_context_named_and_left_empty_only_declares_it():
    text = r"""
    words = \lyricmode { la la la la }
    \score { <<
      \context Lyrics = one
      \context Staff = s { \context Voice = mel { c'4 d' e' f' } }
      \context Lyrics = one \lyricsto mel \words
    >> }
    """
    assert _problems(text) == []
    assert _sung(text) == [[("la", 0)]] * 4


def test_the_old_lyricsto_with_a_new_lyrics_context_sings_its_variable():
    text = r"""
    words = \lyricmode { la la la la }
    \score { << \new Staff { \context Voice = mel { c'4 d' e' f' } }
      \lyricsto mel \new Lyrics \words >> }
    """
    assert _problems(text) == []
    assert _sung(text) == [[("la", 0)]] * 4


def test_a_variable_of_several_lyrics_contexts_sings_every_verse():
    text = r"""
    verseOne = \lyricmode { a b c d }
    verseTwo = \lyricmode { e f g h }
    words = \context Lyrics <<
      \context Lyrics = x \verseOne
      \context Lyrics = y \verseTwo
    >>
    \score { << \new Staff { \context Voice = mel { c'4 d' e' f' } } \lyricsto mel \words >> }
    """
    assert _problems(text) == []
    assert _sung(text) == [
        [("a", 0), ("e", 1)],
        [("b", 0), ("f", 1)],
        [("c", 0), ("g", 1)],
        [
            ("d", 0),
            ("h", 1),
        ],
    ]


# Words after a note and in a tempo ----------------------------------------------------------


def test_a_bare_word_after_a_direction_is_a_text_or_the_markup_it_names():
    text = r"cresc = \markup { \italic cresc. } { c'4^cresc d'_dolce e'^\cresc f' }"
    assert _problems(text) == []
    texts = [[t.text for t in e.texts] for e in parse(text).score.events()]
    assert texts == [["cresc."], ["dolce"], ["cresc."], []]


def test_a_note_name_after_a_direction_is_still_the_next_note():
    assert _midi("{ c'4 d'-> e' }") == [60, 62, 64]


def test_a_bare_word_is_the_text_of_a_tempo():
    score = parse(r"{ \tempo Adagio c'1 }").score
    assert [tempo.text for tempo in score.tempos] == ["Adagio"]


# Pitches --------------------------------------------------------------------------------


def test_octave_marks_and_a_reminder_may_stand_apart_from_their_note_name():
    # LilyPond ignores the space or the comment between a note name and its marks.
    assert _problems("{ c ' d , e%{x%}'' f ?4 }") == []
    assert _midi("{ c ' d , e%{x%}'' f ?4 }") == [60, 38, 76, 53]


def test_a_names_underscore_between_letters_belongs_to_the_name():
    text = r"guitar_staff = { c'1 } { \guitar_staff d'1_\markup { x } }"
    assert _problems(text) == []
    assert _midi(text) == [60, 62]


# Commands -------------------------------------------------------------------------------


def test_accidental_style_may_name_its_style_in_a_string():
    assert _problems(r"""{ \accidentalStyle "modern-cautionary" c'1 }""") == []


def test_unfold_repeats_writes_a_volta_repeat_out():
    score = parse(r"{ \unfoldRepeats \repeat volta 2 { c'4 d' } }").score
    assert [note.pitch.midi for event in score.events() for note in event.notes] == [60, 62] * 2


def test_simultaneous_with_braces_is_a_double_angle_bracket():
    text = r"\new Staff { \simultaneous { c'2 e'2 } g'1 }"
    assert _problems(text) == []
    assert [
        (float(e.onset), [n.pitch.midi for n in e.notes]) for e in parse(text).score.events()
    ] == [
        (0.0, [60, 64]),
        (0.5, [67]),
    ]


def test_partcombine_draws_its_two_parts_together_and_says_it_did_not_merge_them():
    text = r"{ \partcombine { c'1 } { e'1 } g'1 }"
    assert _problems(text) == []
    onsets = sorted((float(e.onset), e.notes[0].pitch.midi) for e in parse(text).score.events())
    assert onsets == [(0.0, 60), (0.0, 64), (1.0, 67)]
    assert any("partcombine" in line for line in _kept(text))


def test_parallel_music_inside_braces_defines_its_variables():
    text = r"music = { \parallelMusic #'(va vb) { c'1 | e'1 | } } { \va \vb }"
    assert _problems(text) == []
    assert _midi(text) == [60, 64]


def test_old_text_and_hairpin_style_commands_are_kept_not_unknown():
    text = r"{ \setTextCresc c'2\< d'\! \textSpannerUp e'2 \setTextDim f' }"
    assert _problems(text) == []
    assert not [line for line in _kept(text) if "Unknown" in line]


def test_clefs_may_be_named_by_their_sign_and_line():
    for name in ("G2", "F4", "C3", "C4", "tenorG"):
        assert _problems(r"{ \clef " + f'"{name}"' + " c'1 }") == []


def test_a_header_value_may_join_strings_and_fields_with_plus():
    header = parse(
        r"""\header { footer = "F" tagline = "a" + \footer + "b" } { c'1 }"""
    ).score.header
    assert dict(header)["tagline"] == "aFb"


def test_a_variable_that_holds_words_is_the_whole_of_a_markup():
    text = r"""
    exerciseNumber = "10."
    \score { \new PianoStaff = "pf" <<
      \set PianoStaff.instrumentName = \markup \huge \bold \exerciseNumber
      \new Staff = "up" { c'1 }
      \new Staff = "low" { c1 }
    >> }
    """
    assert _problems(text) == []
    assert len(parse(text).score.staves) == 2


# Bars -----------------------------------------------------------------------------------


def test_a_negative_measure_position_is_a_pickup():
    text = r"{ \set Timing.measurePosition = #(ly:make-moment -1 4) c'4 | d'1 | }"
    assert _problems(text) == []


def test_a_positive_measure_position_starts_part_way_into_the_bar():
    text = r"{ \set Timing.measurePosition = #(ly:make-moment 1/4) d'2. | c'1 | }"
    assert _problems(text) == []


def _bars(text):
    return [str(bar.length) for bar in parse(text).score.bars]


@pytest.mark.parametrize(
    "short", ["#1/4", "#(/ 1 4)", "#(ly:make-moment 1/4)", "#(ly:make-moment 1 4)"]
)
def test_a_measure_length_makes_the_bars_so_long_until_the_next_one(short):
    """A study's last bar before a repeat sign is cut short so, and the bars after it are whole.

    LilyPond 2.26 takes a number for the length. Up to 2.24 it was a moment, which the files
    of those years have; 2.26 warns of it and leaves the bars alone.
    """
    text = rf"""{{ \time 3/8 c'8 d' e' |
      \set Timing.measureLength = {short} g'4 |
      \set Timing.measureLength = #3/8 a'8 b' c'' | d''4. | }}"""
    assert _problems(text) == [] and _kept(text) == []
    assert _bars(text) == ["3/8", "1/4", "3/8", "3/8"]


def test_a_measure_length_is_read_from_the_score_and_in_whole_notes():
    """Old music with bars of many lengths under one time signature."""
    text = r"""{ \time 4/4 \set Score.measureLength = #(ly:make-moment 4 2) c'1 d' | e'1 f' |
      \set Score.measureLength = #3 g'1 a' b' | }"""
    assert _problems(text) == [] and _kept(text) == []
    assert _bars(text) == ["2", "2", "3"]


def test_a_measure_length_prints_no_numbers_and_the_next_time_signature_does():
    text = r"""{ \time 3/8 c'8 d' e' | \set Timing.measureLength = #1/4 g'4 |
      \time 2/4 a'4 b' | }"""
    times = parse(text).score.times
    assert [(str(c.position), c.printed) for c in times] == [
        ("0", True),
        ("3/8", False),
        ("5/8", True),
    ]
    assert [(c.time.numerator, c.time.denominator) for c in times] == [(3, 8), (3, 8), (2, 4)]
    assert _bars(text) == ["3/8", "1/4", "1/2"]


def test_a_measure_length_keeps_the_beats_of_its_time_signature():
    r"""A ``\time`` at its moment prints and counts the beats; numbers only shown count none."""
    text = r"""{ \time 4/4 c'1 | \time 3/4 \set Timing.measureLength = #1 d'1 |
      \set Score.timeSignatureFraction = 6/8 e'1 | }"""
    times = parse(text).score.times
    assert [(c.time.numerator, c.time.denominator, c.printed, c.counted) for c in times] == [
        (4, 4, True, True),
        (3, 4, True, True),
        (6, 8, True, False),
    ]
    assert _bars(text) == ["1", "1", "1"]


def test_a_time_signature_written_after_a_measure_length_sets_the_bars():
    text = r"{ \set Timing.measureLength = #5/8 \time 6/8 c'2. | d'2. | }"
    assert _problems(text) == []
    assert _bars(text) == ["3/4", "3/4"]


@pytest.mark.parametrize("where", ["Staff.", "Voice.", ""])
def test_a_measure_length_set_on_a_staff_or_a_voice_changes_no_bar(where):
    """As in LilyPond, where the bars are the score's."""
    text = rf"{{ \set {where}measureLength = #5/4 c'1 | d'1 | }}"
    assert _problems(text) == []
    assert _bars(text) == ["1", "1"]


def test_a_measure_length_of_nothing_is_kept_as_written():
    text = r"{ \set Timing.measureLength = #(ly:make-moment 0 4) c'1 | d'1 | }"
    assert _problems(text) == [] and len(_kept(text)) == 1
    assert _bars(text) == ["1", "1"]


def test_an_empty_chord_takes_no_time_and_gives_its_marks_to_the_next_note():
    notes = parse(r"{ <>\p c'2 d'2 }").score.events()
    assert [(float(e.onset), e.dynamic) for e in notes] == [(0.0, "p"), (0.5, "")]
    assert _problems(r"{ \time 2/4 <>\f s2 | s2 | }") == []


# Guitar fingering -----------------------------------------------------------------------


def test_a_string_number_after_a_fingering_leaves_the_slur_and_the_finger():
    text = r"{ c'4 d'-3\5( e'-4\4) f' }"
    assert _problems(text) == []
    events = list(parse(text).score.events())
    assert [e.notes[0].finger for e in events] == [None, 3, 4, None]
    assert [e.slur_starts for e in events] == [0, 1, 0, 0]


def test_string_numbers_are_reported_once_as_kept_not_shown():
    kept = _kept(r"{ c'4\1 d'\2 e'\3 }")
    assert kept == ["Kept as written but not shown: string number"]


def test_a_right_hand_finger_is_read_by_its_own_name_and_by_a_short_one():
    text = r"""
    #(define RH rightHandFinger)
    { <c'-\RH #1 e'>4 \rightHandFinger #2 d' <e'\RH #3 g'> }
    """
    assert _problems(text) == []
    assert _midi(text) == [60, 64, 62, 64, 67]


def test_a_function_of_the_files_own_may_take_a_pair_and_a_string_number():
    text = r"""
    fn = #(define-scheme-function (parser location xy str) (number-pair? string-or-music?) #{ #})
    mn = #(define-scheme-function (parser location text) (string?) #{ \markup \italic #text #})
    { <c'-3 -\fn #'(0 . 1) \4 e'-4>1 ^\mn "words" c'1 }
    """
    assert _problems(text) == []
    events = parse(text).score.events()
    assert [[n.finger for n in e.notes] for e in events] == [[3, 4], [None]]


def test_a_clef_the_model_cannot_draw_is_still_reported():
    assert _problems(r"{ \clef subbass c'1 }") == ["Unknown clef subbass"]


def test_a_c_clef_is_read_on_each_of_the_five_lines():
    names = ("soprano", "mezzosoprano", "alto", "tenor", "baritone")
    clefs = [parse(rf"{{ \clef {name} c'1 }}").score.staves[0].clefs[0].clef for name in names]
    assert clefs == [Clef.SOPRANO, Clef.MEZZOSOPRANO, Clef.ALTO, Clef.TENOR, Clef.BARITONE]
    assert _problems(r"{ \clef soprano c'1 }") == []


def test_two_repeats_back_to_back_print_two_thick_lines():
    r"""LilyPond draws ``:..:`` between two ``\repeat volta``, and for the old ``:|:`` too."""
    for text in (
        r"{ \repeat volta 2 { c'1 } \repeat volta 2 { d'1 } }",
        r'{ c\'1 \bar ":|:" d\'1 }'.replace("\\'", "'"),
    ):
        assert parse(text).score.bars[0].barline is Barline.REPEAT_END_START_THICK
