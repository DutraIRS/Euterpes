"""A tie holds only where playing goes straight on, not where a repeat jumps."""

from euterpes.core.lilypond import parse
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline


def _heard(text):
    score = parse(text).score
    notes = performance(score, Timeline(score))
    return [(note.pitch, round(note.start, 2), round(note.end)) for note in notes]


def test_a_note_tied_to_into_a_repeat_is_struck_again_when_the_repeat_is_taken():
    # c2, then d2 tied into the repeat: the second pass has nothing to hold it from
    heard = _heard(r"\relative c' { c2 d~ \repeat volta 2 { d2 e } }")

    assert [(pitch, start) for pitch, start, _end in heard] == [
        (60, 0.0),
        (62, 2.0),
        (64, 6.0),
        (62, 8.0),
        (64, 10.0),
    ]


def test_a_tie_into_a_first_ending_stops_at_the_jump_to_the_second():
    heard = _heard(r"\relative c' { \repeat volta 2 { c1~ } \alternative { { c1 } { c1 } } }")

    assert [(start, end) for _pitch, start, end in heard] == [(0.0, 8), (8.0, 12), (12.0, 16)]
