r"""The staves LilyPond makes for music written in no ``\new Staff``.

The numbers are those of the pages LilyPond 2.26 prints of these texts.
"""

import pytest

from euterpes.core.lilypond.document import parse


def _staves(text):
    return [
        sorted(note.pitch.midi for voice in staff.voices for e in voice.events for note in e.notes)
        for staff in parse(text).score.staves
    ]


@pytest.mark.parametrize(
    "text",
    [
        r"<< \new Voice { c'1 } \new Voice { e'1 } >>",
        r"\new StaffGroup << \new Voice { c'1 } \new Voice { e'1 } >>",
        r"{ \time 4/4 << \new Voice { c'1 } \new Voice { e'1 } >> }",
        r"<< { c'1 } { e'1 } >>",
        r"<< \relative { c'1 } \new Voice { e'1 } >>",
    ],
)
def test_each_part_with_no_staff_around_it_makes_one(text):
    assert _staves(text) == [[60], [64]]


@pytest.mark.parametrize(
    "text",
    [
        r"\new Staff << \new Voice { c'1 } \new Voice { e'1 } >>",
        r"{ \clef treble << { c'1 } { e'1 } >> }",
        r"{ \new Voice { c'1 } \new Voice { e'1 } }",
        r"<< { c'1 } \\ { e'1 } >>",
        r'<< \new Voice = "a" { c\'1 } \context Voice = "a" { e\'1 } >>'.replace("\\'", "'"),
    ],
)
def test_parts_of_a_staff_already_made_share_it(text):
    assert _staves(text) == [[60, 64]]


def test_the_staves_of_voices_in_a_group_are_joined_by_its_bracket():
    score = parse(r"\new StaffGroup << \new Voice { c'1 } \new Voice { e'1 } >>").score
    assert [group.staves for group in score.groups] == [(0, 1)]
