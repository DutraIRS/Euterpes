"""A second voice is added to a bar, empty, ready for notes, with the first voice unchanged."""

from fractions import Fraction

import pytest

from euterpes.core.duration import Duration
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import EditError, fill_rest
from euterpes.core.lilypond.voice_edits import add_voice
from euterpes.core.pitch import Pitch


def _voice(text, index=1):
    document = parse(text)
    return add_voice(document, list(document.score.events())[index].id).apply(text)


def test_the_bar_becomes_two_voices_the_second_resting():
    text = r"\relative c' { \time 3/4 c4 d e | f2. }"
    written = _voice(text)
    assert written == r"\relative c' { \time 3/4 << { c4 d e } \\ { r2. } >> | f2. }"
    score = parse(written).score
    rests = [e for e in score.events() if e.kind.name == "REST"]
    assert [(e.onset, e.length) for e in rests] == [(0, Fraction(3, 4))]


def test_a_note_written_into_the_new_rest_makes_a_second_voice():
    text = r"\relative c' { c4 d e f | g1 }"
    written = _voice(text)
    document = parse(written)
    rest = next(e for e in document.score.events() if e.kind.name == "REST")
    final = fill_rest(document, rest.id, Pitch(0, 0, 3), Duration(2)).apply(written)
    notes = sorted(n.pitch.midi for e in parse(final).score.events() for n in e.notes)
    assert 48 in notes and len(notes) == 6


def test_marks_on_the_last_note_stay_with_the_first_voice():
    written = _voice(r"\relative c' { c4( d e f)-. | g1 }")
    assert r"{ c4( d e f)-. }" in written


def test_the_notes_after_the_bar_keep_their_pitch():
    text = r"\relative c' { c4 d e f | g1 }"
    before = [n.pitch.midi for e in parse(text).score.events() for n in e.notes]
    after = [n.pitch.midi for e in parse(_voice(text)).score.events() for n in e.notes]
    assert sorted(after) == sorted(before)


def test_a_bar_with_two_voices_is_refused():
    with pytest.raises(EditError):
        _voice(r"<< { c'4 d' e' f' } \\ { c2 e } >>", 0)
