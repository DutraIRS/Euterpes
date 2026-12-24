r"""Ways of writing that LilyPond allows and that must not move or lose a note.

Every expected note and its time is what LilyPond 2.26 plays for the same file, but for the
quarter tones, which are shown as the nearest note of their line.
"""

from fractions import Fraction

import pytest

from euterpes.core.lilypond import Severity, parse, tokenize
from euterpes.core.model import Barline, EventKind
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline


def heads(text):
    """The notes on the page: where each begins, how long it is, and its number."""
    return [
        (event.onset, event.length, note.pitch.midi)
        for event in parse(text).score.events()
        for note in event.notes
    ]


def played(text):
    score = parse(text).score
    return [(note.start, note.pitch) for note in performance(score, Timeline(score))]


def problems(text):
    return [d.text() for d in parse(text).diagnostics if d.severity is not Severity.INFO]


def quarters(*pitches):
    return [(Fraction(n, 4), Fraction(1, 4), pitch) for n, pitch in enumerate(pitches)]


FOUR = quarters(60, 62, 64, 65)


@pytest.mark.parametrize(
    "music",
    [
        r"\set fontSize = # 1 c'4 d' e' f'",
        r"c'4 \override Beam.positions = # '(1 . 1) d' e' f'",
        r"c'4 \ottava # -1 d' e' f'",
        r"c'4 \ottava -1 d' \ottava 0 e' f'",
        r"c'4\=1( d'\=2( e'\=1) f'\=2)",
        r"""c'4\="a"( d'-\="a") e'\=1\( f'\=1\)""",
        r"c'4 d' \section e' f'",
        r"\tempo 4 = 60 ~ 72 c'4 d' e' f'",
    ],
)
def test_what_a_command_is_given_is_never_a_note(music):
    text = "{ " + music + " }"
    assert heads(text) == FOUR
    assert problems(text) == []


@pytest.mark.parametrize(
    "scheme",
    [
        r"#(define (f x) (string-index x #\())",
        r"#(define q #\")",
        r"#(define q #{ { c'4 \( d' } #})",
    ],
)
def test_a_bracket_that_is_a_character_or_is_in_code_ends_no_scheme(scheme):
    text = scheme + "\n{ c'4 d' e' f' }"
    assert heads(text) == FOUR
    assert problems(text) == []
    assert "".join(token.text for token in tokenize(text)) == text


def test_space_may_stand_before_the_dots_and_the_strokes_of_a_note():
    text = r"{ c'4 . d'8 e'4 * 1/2 f'8 : 16 g'4 }"
    assert heads(text) == [
        (0, Fraction(3, 8), 60),
        (Fraction(3, 8), Fraction(1, 8), 62),
        (Fraction(1, 2), Fraction(1, 8), 64),
        (Fraction(5, 8), Fraction(1, 8), 65),
        (Fraction(3, 4), Fraction(1, 4), 67),
    ]
    assert [event.tremolo for event in parse(text).score.events()] == [0, 0, 0, 16, 0]


def test_an_octave_sign_below_zero_needs_no_scheme():
    events = parse(r"{ \ottava -1 c4 d \ottava # 1 e \ottava 0 f }").score.events()
    assert [event.ottava for event in events] == [-1, -1, 1, 0]


def test_a_quarter_tone_written_as_a_value_is_a_note():
    assert heads("high = cih''4\n{ c'4 \\high }") == [
        (0, Fraction(1, 4), 60),
        (Fraction(1, 4), Fraction(1, 4), 72),
    ]


def test_a_section_ends_with_a_double_line():
    bars = parse(r"{ c'1 \section d'1 }").score.bars
    assert bars[0].barline is Barline.DOUBLE


@pytest.mark.parametrize(
    ("language", "names", "pitches"),
    [
        ("nederlands", "cih' ceh' cisih' ceseh' eeh' aeseh' eeseh'", (60, 60, 61, 59, 64, 68, 63)),
        ("english", "cqs' cqf' ctqs' ctqf' eqf' btqf'", (60, 60, 61, 59, 64, 70)),
        ("deutsch", "cih' hih' heseh' eseh' aseh'", (60, 71, 70, 63, 68)),
        ("norsk", "cih' heh' beh' eeseh'", (60, 71, 70, 63)),
        ("italiano", "dosd' misb' soldsd' sibsb'", (60, 64, 68, 70)),
        ("français", "résd' misb' fadsd' sibsb'", (62, 64, 66, 70)),
        ("español", "docs' micb' fatcs' sitcb'", (60, 64, 66, 70)),
        ("português", "dosqt' mibqt' fastqt' sibtqt'", (60, 64, 66, 70)),
        ("català", "doqs' miqb' fatqd' sitqb'", (60, 64, 66, 70)),
        ("vlaams", "dohk' mihb' fakhk' sibhb'", (60, 64, 66, 70)),
    ],
)
def test_a_quarter_tone_is_the_nearest_note_of_its_line(language, names, pitches):
    text = f'\\language "{language}" {{ {names} }}'
    assert tuple(pitch for _start, _length, pitch in heads(text)) == pitches
    assert problems(text) == []
    said = [d.text() for d in parse(text).diagnostics]
    assert len(said) == len(pitches)
    assert all(name.rstrip("'") in line for name, line in zip(names.split(), said, strict=True))


@pytest.mark.parametrize("file", ["arabic.ly", "hel-arabic.ly"])
def test_the_files_for_arabic_music_have_italian_names(file):
    text = f"\\include \"{file}\" {{ do'4 re' mi' fa' }}"
    assert heads(text) == FOUR


def test_a_note_in_a_line_of_dynamics_only_says_when():
    text = r"""\new PianoStaff << \new Staff { c'4 d' e' f' }
        \new Dynamics { c4\p <d f>\< e f\! } \new Staff { c1 } >>"""
    assert heads(text) == [*FOUR, (0, 1, 48)]
    marks = [event for event in parse(text).score.events() if event.kind is EventKind.SKIP]
    assert marks[0].dynamic == "p"
    assert marks[1].hairpin_start


HALF = Fraction(1, 2)


@pytest.mark.parametrize(
    "music",
    [
        r"\stemUp c'16 \stemDown e'",
        r"{ c'16 e' }",
        r"\once \override Stem.color = #red c'16 e'",
        r"c'16\p \dynamicUp e'",
        r"\ottava #1 c'16 \ottava #0 e'",
        r"\pair",
    ],
)
def test_the_settings_among_the_two_notes_of_a_tremolo_leave_it_one(music):
    text = r"pair = { c'16 e' } { \repeat tremolo 4 { " + music + " } f'2 }"
    assert heads(text) == [
        (0, Fraction(1, 4), 60),
        (Fraction(1, 4), Fraction(1, 4), 64),
        (HALF, HALF, 65),
    ]
    assert [event.tremolo_pair for event in parse(text).score.events()] == [1, 2, 0]


def test_the_settings_before_the_one_note_of_a_tremolo_leave_it_one():
    text = r"{ \repeat tremolo 8 { \stemUp c'16 } f'2 }"
    assert heads(text) == [(0, HALF, 60), (HALF, HALF, 65)]


def test_a_tremolo_from_one_staff_to_another_is_written_out():
    text = r"""\new PianoStaff <<
        \new Staff = "u" { \repeat tremolo 4 { c'16 \change Staff = "l" e \change Staff = "u" } }
        \new Staff = "l" { s2 } >>"""
    assert sorted(start for start, _pitch in played(text)) == [Fraction(n, 4) for n in range(8)]
    begun = r"""\new PianoStaff <<
        \new Staff = "u" { \repeat tremolo 4 { \change Staff = "l" c16 e } }
        \new Staff = "l" { s2 } >>"""
    assert [event.tremolo_pair for event in parse(begun).score.events() if event.notes] == [1, 2]
