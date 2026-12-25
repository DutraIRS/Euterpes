"""Lyrics under a staff of several voices, written for the voice that sings them."""

import pytest

from euterpes.core.exporters import write_musicxml
from euterpes.core.importers import read_musicxml, write_score
from euterpes.core.lilypond import parse

LOWER = r"{ c'4 d' e' f' | c' d' e' f' }"
HELD = r"{ c''2 d'' | c'' d'' }"
LATE = r"{ s1 | c''4 d'' e'' f'' }"
EARLY = r"{ c'4 d' e' f' | s1 }"


def _sung(score):
    return [(e.onset, s.verse, s.text) for e in score.events() for s in e.lyrics]


def _both(upper, lower, lyrics):
    return (
        rf'<< \new Staff << \new Voice = "a" {{ \voiceOne {upper} }}'
        rf' \new Voice = "b" {{ \voiceTwo {lower} }} >> {lyrics} >>'
    )


@pytest.mark.parametrize(
    ("music", "written"),
    [
        (_both(HELD, LOWER, r'\new Lyrics \lyricsto "b" { a b c d e f g h }'), ["voice2"]),
        (
            _both(
                LATE,
                EARLY,
                r'\new Lyrics = "one" \lyricsto "b" { a b c d }'
                r' \context Lyrics = "one" \lyricsto "a" { e f g h }',
            ),
            ["voice1", "voice2"],
        ),
        (
            _both(
                HELD,
                LOWER,
                r'\new Lyrics \lyricsto "a" { one two three four }'
                r' \new Lyrics \lyricsto "b" { a b c d e f g h }',
            ),
            ["voice1", "voice2"],
        ),
    ],
    ids=["the lower voice sings", "one line for two voices in turn", "each its own words"],
)
def test_every_voices_lyrics_are_written(music, written):
    score = read_musicxml(write_musicxml(parse(music).score).encode())
    text = write_score(score)
    assert [f'\\lyricsto "staff1{voice}"' in text for voice in ("voice1", "voice2")] == [
        voice in written for voice in ("voice1", "voice2")
    ]
    assert _sung(parse(text).score) == _sung(score) != []
