r"""Reading music the way LilyPond does. Every expected pitch here is what LilyPond 2.26 plays."""

from fractions import Fraction

import pytest

from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.header_edits import TITLE_FIELDS, set_titles
from euterpes.core.model import Barline, Clef, grace_slurs
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline


def _midi(text):
    return [note.pitch.midi for event in parse(text).score.events() for note in event.notes]


def _problems(text):
    return [d.text() for d in parse(text).diagnostics if d.severity is not Severity.INFO]


@pytest.mark.parametrize(
    ("text", "pitches"),
    [
        (r"\relative c' { \repeat unfold 3 { g'4 b d f } c4 }", [67, 71, 74, 77] * 3 + [72]),
        (r"\relative c' { \repeat percent 3 { g'4 b g e } c4 }", [67, 71, 67, 64] * 3 + [60]),
        (
            r"\relative c' { \repeat unfold 3 { g'4 } \alternative { { c1 } { e1 } } c4 }",
            [67, 72, 67, 72, 67, 76, 72],
        ),
        (
            r"\relative c' { <c e>4 \repeat unfold 2 { q <g' b> } c }",
            [60, 64, 60, 64, 67, 71, 60, 64, 67, 71, 72],
        ),
        (
            r"\relative c' { \repeat unfold 2 { g'4 \repeat unfold 2 { b d } f } c }",
            [67, 71, 74, 71, 74, 77] * 2 + [72],
        ),
    ],
    ids=["unfold", "percent", "endings", "chord repeats", "nested"],
)
def test_a_repeat_written_out_in_relative_mode_sounds_the_same_each_time(text, pitches):
    assert _midi(text) == pitches


def test_a_tremolo_of_one_note_is_one_head_that_sounds_again_and_again():
    score = parse(r"\relative c' { \repeat tremolo 8 c'32 c4 }").score
    assert [note.pitch.midi for event in score.events() for note in event.notes] == [72, 72]
    first = next(score.events())
    assert (first.length, first.duration.log2, first.tremolo) == (Fraction(1, 4), 2, 32)
    assert [note.pitch for note in performance(score, Timeline(score))] == [72] * 9


@pytest.mark.parametrize(
    "text",
    [
        r"\relative c' { \repeat volta 2 { g'4 b \alternative { { c1 } { f,,1 } } } c'4 }",
        r"\repeat volta 2 \relative c' { g'4 b \alternative { { c1 } { f,,1 } } }",
    ],
    ids=["in the braces", "in relative braces"],
)
def test_endings_written_inside_the_repeat_braces_are_read(text):
    assert _midi(text)[:4] == [67, 71, 72, 53]
    assert _problems(text) == []
    inside = parse(text).score
    outside = parse(
        r"\relative c' { \repeat volta 2 { g'4 b } \alternative { { c1 } { f,,1 } } c'4 }"
    ).score
    assert inside.voltas == outside.voltas
    assert inside.play_order[:2] == outside.play_order[:2]


def test_endings_numbered_with_volta_are_read():
    text = (
        r"{ \repeat volta 3 { c'4 d' \alternative { \volta 1,2 { e'1 } \volta 3 { f'1 } } } g'1 }"
    )
    assert _midi(text) == [60, 62, 64, 65, 67]
    assert _problems(text) == []
    assert len(parse(text).score.voltas) == 2


@pytest.mark.parametrize(
    ("text", "pitches"),
    [
        ("{ c'4 4 4 4 }", [60] * 4),
        ("{ c'4. 8 2 16*2 8 }", [60] * 5),
        (r"\relative c' { c'4 4 8 8 r4 4 d 4 }", [72, 72, 72, 72, 72, 74]),
        (r"\relative c' { <c e g>4 4 d4 }", [60, 64, 67, 60, 64, 67, 62]),
        (r"\relative c' { g''4 4 4 g }", [79] * 4),
        ("bb = { 4 4 }\n{ c'4 \\bb d'4 \\bb }", [60, 60, 60, 62, 62, 62]),
        ("{ << { c'4 4 } \\\\ { e'4 4 } >> 4 }", [60, 60, 64, 64, 64]),
        (r"{ c'4 a'4\rest 4 }", [60, 60]),
        (r"{ c'4 \breve }", [60, 60]),
        (r"{ \tuplet 3/2 { c'8 8 8 } }", [60] * 3),
        (r"{ \time 2/4 \tempo 4 = 60 c'4 4~ | 4( 4) }", [60] * 4),
    ],
)
def test_a_duration_alone_repeats_the_note_before(text, pitches):
    assert sorted(_midi(text)) == sorted(pitches)
    assert _problems(text) == []


@pytest.mark.parametrize(
    "text",
    [
        r"{ \afterGrace 3/4 c'1 { d'16 } }",
        r"{ \clef treble_8 c'1 d'16 }",
        r"{ \magnifyMusic 0.63 { c'1 d'16 } }",
        r"{ \shiftDurations 1 0 { c'1 d'16 } }",
        r"{ \voices 1,2 << { c'1 } \\ { d'16 } >> }",
        r"{ \after 4 \! c'1 d'16 }",
        r"{ \time #'(2 3) 5/8 c'1 d'16 }",
    ],
)
def test_the_numbers_of_a_command_are_not_taken_for_notes(text):
    assert _midi(text) == [60, 62]


def test_a_number_stuck_to_stray_characters_is_not_a_note():
    # LilyPond rejects \' as an undefined shorthand; its number must not add a note.
    assert _midi("{ c\\'1 }") == [48]
    assert _midi("{ c4\\1 d4 }") == [48, 50]


def test_a_duration_alone_with_nothing_before_it_is_reported():
    text = "{ 4 c'4 }"
    assert _midi(text) == [60]
    assert [float(e.onset) for e in parse(text).score.events()] == [0.0, 0.25]
    assert _problems(text) == ["A duration alone has no note before it to repeat"]


@pytest.mark.parametrize(
    ("text", "pitches"),
    [
        (r"\relative c' { c4 r4 s4 \transpose c d { g'4 a } c4 }", [60, 69, 59, 60]),
        (r"\relative c' { g'4 \transpose c d { g a } c4 }", [67, 57, 59, 72]),
        (r"\relative c' { g'4 \transpose c d \relative c' { g'4 a } c4 }", [67, 69, 71, 72]),
    ],
)
def test_relative_leaves_the_inside_of_transpose_alone(text, pitches):
    assert _midi(text) == pitches


def test_transpose_moves_the_key_signature_with_the_notes():
    score = parse(r"\transpose bes c' { \key ees \major ees'4 \key g \minor g' }").score
    assert [change.key.fifths for change in score.staves[0].keys] == [-1, 0]


@pytest.mark.parametrize(
    ("text", "pitches", "failed"),
    [
        (r"\relative c' { c4 a' \octaveCheck e' c }", [60, 69, 72], False),
        (r"\relative c' { c4 a' \octaveCheck e'' c }", [60, 69, 84], True),
        (r"\relative c' { c4 a' \octaveCheck e c }", [60, 69, 60], True),
        (r"\relative c' { \octaveCheck g' c4 e }", [72, 76], True),
    ],
    ids=["right", "an octave low", "an octave high", "first"],
)
def test_an_octave_check_corrects_the_note_it_is_measured_from(text, pitches, failed):
    assert _midi(text) == pitches
    assert bool(_problems(text)) is failed


def test_quotes_and_backslashes_in_strings_are_read_without_their_escapes():
    text = r"""\header { title = "The \"Trout\" \\ 1" }
\new Staff \with { instrumentName = "Flute \"A\"" } { \tempo "\"Slow\"" 4 = 60 c'1 }
\addlyrics { "say\"" }"""
    score = parse(text).score
    assert score.header_field("title") == 'The "Trout" \\ 1'
    assert score.staves[0].instrument == 'Flute "A"'
    assert score.tempos[0].text == '"Slow"'
    assert [s.text for e in score.events() for s in e.lyrics] == ['say"']


@pytest.mark.parametrize(
    "music",
    [
        r'\repeat volta 2 { c1 } \bar "||" d1',
        r'\repeat volta 2 { c1 \bar "||" } d1',
        r'\repeat volta 2 { c1 } \bar "|."',
        r'c1 \bar "||" \repeat volta 2 { d1 } e1',
        r'\repeat volta 2 { c1 } \bar "||" \repeat volta 2 { d1 } e1',
        r'\repeat volta 2 { c1 } \alternative { { d1 \bar "||" } { e1 } } f1',
        r'\repeat volta 2 { c1 } \bar "" d1',
    ],
)
def test_a_bar_line_asked_for_at_a_repeat_sign_does_not_lose_the_repeat(music):
    r"""LilyPond draws the ``\bar`` in place of the sign, and still repeats."""
    score = parse("{ " + music + " }").score
    through_musicxml = read_musicxml(write_musicxml(score).encode())
    through_lilypond = parse(write_score(score)).score
    assert through_musicxml.play_order == score.play_order
    assert through_lilypond.play_order == score.play_order
    drawn = [bar.barline for bar in score.bars]
    assert [bar.barline for bar in through_lilypond.bars] == drawn


def test_a_slur_begun_inside_another_of_its_kind_is_ignored():
    text = r"{ c'4\( d' e'\( f' g'\) a' c'( d' e'( f') g'\((  a'\)) }"
    events = list(parse(text).score.events())
    assert [event.phrase_starts for event in events] == [1] + [0] * 9 + [1, 0]
    assert [event.slur_starts for event in events] == [0] * 6 + [1, 0, 0, 0, 1, 0]


def test_double_slurs_are_two_slurs_one_above_and_one_below():
    score = parse(
        r"{ \set doubleSlurs = ##t <c' e'>4( <d' f'>) \set doubleSlurs = ##f <c' e'>( <d' f'>) }"
    ).score
    marks = list(score.events())
    assert [(m.slur_starts, m.phrase_starts) for m in marks] == [(1, 1), (0, 0), (1, 0), (0, 0)]
    assert [(m.slur_ends, m.phrase_ends) for m in marks] == [(0, 0), (1, 1), (0, 0), (1, 0)]
    assert (marks[0].slur_side, marks[0].phrase_side) == (1, -1)


def test_a_context_with_no_name_is_the_one_around():
    score = parse(
        r"""\new Staff { \key d \major c'1 \context Staff { \clef bass \key g \major d1 } }"""
    ).score
    assert len(score.staves) == 1
    assert [event.notes[0].pitch.midi for event in score.events()] == [60, 50]


@pytest.mark.parametrize(
    "text",
    [r"\parallelMusic", r"\parallelMusic #'(a b)", "{ c'1 }\n\\parallelMusic #'(a b)\n"],
)
def test_a_file_that_stops_after_parallel_music_is_reported_not_raised(text):
    assert any("parallelMusic" in problem for problem in _problems(text))


def test_confirming_the_titles_as_they_are_changes_nothing():
    start = '\\header {\n  title = "x"\n}\n{ c1 }\n'
    first = set_titles(start, {"title": 'The "Trout" \\ 1'})
    assert first is not None
    text = first.apply(start)
    shown = {name: parse(text).score.header_field(name) for name in TITLE_FIELDS}
    assert shown["title"] == 'The "Trout" \\ 1'
    assert set_titles(text, shown) is None


def test_a_clef_after_a_change_of_staff_is_that_of_the_staff_changed_to():
    piano = r"""\new PianoStaff <<
      \new Staff = "up" { c''1 c''1 c''1 }
      \new Staff = "down" { \clef bass c1 \change Staff = "up" \clef alto c'1 }
    >>"""
    up, down = parse(piano).score.staves
    assert [at.clef for at in up.clefs][-1] == Clef.ALTO
    assert [at.clef for at in down.clefs] == [Clef.BASS]


def test_the_signs_of_a_repeat_inside_another_are_printed():
    text = r"{ \repeat volta 2 { c'1 \repeat volta 2 { d'1 } e'1 } \repeat volta 2 { f'1 } }"
    signs = [bar.barline for bar in parse(text).score.bars]
    assert signs == [
        Barline.REPEAT_START,
        Barline.REPEAT_END,
        Barline.REPEAT_END_START_THICK,
        Barline.REPEAT_END,
    ]


def test_grace_notes_go_with_their_note_into_the_chord_it_joins():
    r"""Both parts are of one voice, so the two half notes are one chord, slurred to."""
    text = r"\new Staff { << { f'2 } { \appoggiatura { a'16 b' } c''2 } >> }"
    (voice,) = parse(text).score.staves[0].voices
    heads = [[note.pitch.midi for note in event.notes] for event in voice.events]
    assert heads == [[69], [71], [65, 72]]
    assert list(grace_slurs(voice.events)) == [(voice.events[0].id, voice.events[2].id)]
    longer = r"\new Staff { << { f'2 } { \grace a'16 c''4 c'' } >> }"
    assert [len(voice.events) for voice in parse(longer).score.staves[0].voices] == [1, 3]


@pytest.mark.parametrize(
    ("written", "metre"),
    [
        (r"\time #'((3 2) . 8)", (5, 8)),
        (r"\time #'((3 . 8) (2 . 4))", (7, 8)),
        (r"\time #'(((3 2) . 8) (1 . 4))", (7, 8)),
        (r"\compoundMeter #'((3 2 8))", (5, 8)),
        (r"\compoundMeter #'((3 2 8) (1 4))", (7, 8)),
        (r"\time #'(3 2) 5/8", (5, 8)),
    ],
)
def test_a_metre_of_several_parts_lasts_as_long_as_all_of_them(written, metre):
    text = f"{{ {written} c'8 d' e' f' g' a' b' }}"
    (change,) = parse(text).score.times
    assert (change.time.numerator, change.time.denominator) == metre
    assert _problems(text) == []


@pytest.mark.parametrize(
    ("written", "beat"),
    [("4.", Fraction(3, 8)), (r"\breve", Fraction(2)), (r"\longa", Fraction(4))],
)
def test_a_metronome_mark_counts_any_note_value(written, beat):
    text = rf"""{{ \tempo "Largo" {written} = 60 c'1 \tempo {written} = 72 c' }}"""
    score = parse(text).score
    assert [(mark.beat, mark.per_minute) for mark in score.tempos] == [(beat, 60), (beat, 72)]
    assert _midi(text) == [60, 60] and _problems(text) == []


def test_a_metre_with_no_numbers_is_reported():
    assert len(_problems(r"{ \time #'(a . b) c'4 }")) == 1
