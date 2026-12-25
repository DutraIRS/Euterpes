r"""Where LilyPond has the bars after an ending, and the staff that music goes on in.

The numbers and places of the bars, and the staff of each note, are what LilyPond 2.26 gives for
the same files (``currentBarNumber`` and ``measurePosition`` at each ending, and its MIDI).
"""

from fractions import Fraction

import pytest

from euterpes.core.lilypond import Severity, parse
from euterpes.core.timing import beats


def bars(text):
    """Each bar: its number, how long it is and how much of it had gone by where it begins."""
    score = parse(r"\fixed c' { " + text + " }").score
    return [(bar.number, float(bar.length), float(bar.lead)) for bar in score.bars]


def staves(text):
    """The notes of each staff: where they begin and their numbers."""
    return [
        [
            (event.onset, note.pitch.midi)
            for voice in staff.voices
            for event in voice.events
            for note in event.notes
        ]
        for staff in parse(text).score.staves
    ]


FULL = (1, 1.0, 0.0)


def test_a_second_ending_begins_where_in_the_bar_the_first_did():
    r"""``c2 d2`` is a bar and so is ``c2 e2``, though the ``c2`` is written once."""
    text = r"\repeat volta 2 { c2 c c } \alternative { { d2 } { e2 } } f1"
    assert bars(text) == [FULL, (2, 1.0, 0.0), (3, 0.5, 0.5), (4, 1.0, 0.0)]


def test_every_ending_after_the_first_goes_back():
    text = r"\repeat volta 3 { c2 c c } \alternative { { d2 } { e2 } { e2 } } f1"
    assert bars(text) == [FULL, (2, 1.0, 0.0), (3, 0.5, 0.5), (4, 0.5, 0.5), (5, 1.0, 0.0)]


@pytest.mark.parametrize(
    "text",
    [
        r"\repeat volta 2 { c2 c c \alternative { \volta 1 { d2 } \volta 2 { e1 } } } f2",
        r"\repeat segno 2 { c2 c c } \alternative { { d2 } { e1 } } f2",
    ],
)
def test_endings_within_the_braces_and_of_other_repeats_do_so_too(text):
    assert bars(text) == [FULL, (2, 1.0, 0.0), (3, 0.5, 0.5), (4, 1.0, 0.0)]


def test_a_first_ending_that_leaves_its_bar_short_ends_it():
    """With a pickup before the repeat the first ending lacks what the pickup has."""
    text = r"\partial 4 \repeat volta 2 { c4 c1 } \alternative { { d2. } { e1 } } f1"
    assert bars(text) == [(0, 0.25, 0.0), FULL, (2, 0.75, 0.0), (2, 1.0, 0.0), (3, 1.0, 0.0)]


def test_an_ending_goes_back_to_the_metre_of_the_first():
    text = r"\repeat volta 2 { c1 c2 } \alternative { { d2 \time 3/4 d2. } { e2 e1 } }"
    assert bars(text) == [
        FULL,
        (2, 1.0, 0.0),
        (3, 0.75, 0.0),
        (4, 0.5, 0.5),
        (5, 1.0, 0.0),
    ]


def test_a_metre_written_in_an_ending_is_its_own():
    text = r"\repeat volta 2 { c1 } \alternative { { d1 } { \time 3/4 e2. } } f2."
    assert bars(text) == [FULL, (2, 1.0, 0.0), (3, 0.75, 0.0), (4, 0.75, 0.0)]


def test_partial_in_an_ending_says_how_much_of_the_bar_is_left():
    text = r"\repeat volta 2 { c1 c2 } \alternative { { d2 } { \partial 4 e4 } } f1"
    assert bars(text) == [FULL, (2, 1.0, 0.0), (3, 0.25, 0.75), (4, 1.0, 0.0)]


def test_an_ending_cuts_a_bar_that_partial_makes_longer():
    text = r"\repeat volta 2 { c1 c2 } \alternative { { \partial 2 d4 } { e2 } } f1"
    assert bars(text) == [FULL, (2, 0.75, 0.0), (2, 0.5, 0.5), (3, 1.0, 0.0)]


def test_a_metre_that_changes_ends_a_bar_that_partial_began():
    assert bars(r"c1 \partial 2. c4 \time 2/4 c2 c2") == [
        FULL,
        (2, 0.25, 0.25),
        (3, 0.5, 0.0),
        (4, 0.5, 0.0),
    ]


def test_after_a_cadenza_that_the_first_ending_was_in_a_bar_begins():
    text = r"\cadenzaOn c1 c \repeat volta 2 { c2 } \alternative { { d1 \cadenzaOff } { e1 } } f1"
    assert bars(text) == [(1, 3.5, 0.0), (1, 1.0, 0.0), (2, 1.0, 0.0)]


def test_a_repeat_written_out_goes_on_counting():
    text = r"\repeat unfold 2 { c1 c2 } \alternative { { d4 } { d4 } } c2"
    assert bars(text) == [FULL, (2, 1.0, 0.0), (3, 1.0, 0.0), (4, 1.0, 0.0)]


def test_bar_checks_hold_after_an_ending():
    text = r"\repeat volta 2 { c2 c | c } \alternative { { d2 | } { e2 | } } f1 |"
    found = parse(r"\fixed c' { " + text + " }").diagnostics
    assert not [each for each in found if each.severity is not Severity.INFO]


def test_the_metronome_goes_back_too():
    """The second ending is the second half of a bar, whose first beat is not accented."""
    text = r"\fixed c' { \repeat volta 2 { c2 c c } \alternative { { d2 } { e2 } } f1 }"
    heard = [(float(beat.position), beat.accent) for beat in beats(parse(text).score)]
    assert (2.0, False) in heard and (2.5, True) in heard


@pytest.mark.parametrize(
    "text",
    [
        r"\new Staff { \transposition c c'1 } d'1 e'1",
        r"\context Staff = \"g\" { \transposition c } c'1 d' e'",
        r"\time 4/4 { \new Staff { \transposition c c'1 } } d'1 e'1",
        r"\relative { \new Staff { \transposition c c'1 } } d'1 e'1",
        r"\new StaffGroup { \new Staff { \transposition c c'1 } d'1 } e'1",
        r"\new Staff << { \transposition c c'1 } >> d'1 e'1",
    ],
)
def test_music_after_a_staff_goes_on_in_it(text):
    (staff,) = parse("{ " + text.replace('\\"', '"') + " }").score.staves
    assert [event.onset for voice in staff.voices for event in voice.events] == [0, 1, 2]
    assert staff.sounding_at(Fraction(2)) == -12


def test_music_after_a_staff_goes_on_in_the_voice_it_opened():
    text = r"{ \new Staff \new Voice = v { \voiceTwo c'1 } d'1 }"
    (staff,) = parse(text).score.staves
    (voice,) = [voice for voice in staff.voices if voice.events]
    assert len(voice.events) == 2


def test_music_goes_on_in_the_first_staff_of_several():
    text = r"{ \new Staff { c'1 } \new Staff { d'1 } e'1 }"
    assert staves(text) == [[(0, 60), (2, 64)], [(1, 62)]]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (r"{ << \new Staff { c'1 } \new Staff { d'1 } >> e'1 }", [[(0, 60)], [(0, 62)], [(1, 64)]]),
        (r"{ c'1 \new Staff { d'1 } e'1 }", [[(0, 60), (2, 64)], [(1, 62)]]),
        (r"{ s1 \new Staff { d'1 } e'1 }", [[(2, 64)], [(1, 62)]]),
        (r"{ \clef bass \new Staff { d'1 } e'1 }", [[(1, 64)], [(0, 62)]]),
        (r"\new Staff { \new Staff { d'1 } e'1 }", [[(1, 64)], [(0, 62)]]),
        (
            r"{ \new Staff { c'1 } \new PianoStaff << { d'1 } { e'1 } >> }",
            [[(0, 60)], [(1, 62)], [(1, 64)]],
        ),
    ],
)
def test_music_after_staves_side_by_side_or_after_other_music_is_on_its_own(text, expected):
    assert sorted(staves(text)) == sorted(expected)


@pytest.mark.parametrize("voice", ["", r"\new Voice = down "])
def test_a_change_to_a_staff_there_is_none_of_changes_nothing(voice):
    document = parse(r"\new Staff = up " + voice + r"{ c'1 \change Staff = down d'1 }")
    (staff,) = document.score.staves
    assert len(list(document.score.events())) == 2 and staff.name == "up"
    assert [each.severity for each in document.diagnostics] == [Severity.INFO]


def test_a_change_to_a_staff_written_later_is_made():
    text = r"<< \new Staff = up { c'1 \change Staff = down d'1 } \new Staff = down { s1 s } >>"
    assert staves(text) == [[(0, 60)], [(1, 62)]]
