"""A second voice is added to a bar, empty, ready for notes, with the first voice unchanged."""

from fractions import Fraction

import pytest

from euterpes.core.duration import Duration
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import EditError, fill_rest, insert_after
from euterpes.core.lilypond.syntax import Severity
from euterpes.core.lilypond.voice_edits import add_voice
from euterpes.core.model import BeamMark
from euterpes.core.pitch import Pitch
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline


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


def _kept(text):
    """What a second voice must not change: the sounds with ties joined, and the words."""
    document = parse(text)
    score = document.score
    played = sorted((n.start, n.pitch, n.end) for n in performance(score, Timeline(score)))
    words = sorted((event.onset, lyric.text) for event in score.events() for lyric in event.lyrics)
    open_lines = [
        (sum(e.slur_starts - e.slur_ends for e in voice.events))
        for staff in score.staves
        for voice in staff.voices
    ]
    beams = [
        sum({BeamMark.START: 1, BeamMark.END: -1}.get(e.beam, 0) for e in voice.events)
        for staff in score.staves
        for voice in staff.voices
    ]
    return played, words, len(score.staves), set(open_lines), set(beams), len(score.bars)


@pytest.mark.parametrize(
    ("text", "index"),
    [
        (r"\relative c'' { c4 d e f | g a b c | }", 0),
        (r"\relative c'' { c1~ | c1 | }", 0),
        (r"\relative c'' { c1~ | c1 | }", 1),
        (r"\relative c'' { c2 d( | e2) f2 | }", 0),
        (r"\relative c'' { c2( d | e2 f2) | }", 2),
        (r"\relative c'' { c2\< d | e1\f | }", 0),
        (r"\relative c'' { \time 2/4 c2~ | c4 d4 | e2 }", 1),
        (r"{ \grace d'8 c'1 | d'1 }", 1),
        (r"{ \tuplet 3/2 { c'4 d' e' } f'2 | d'1 }", 0),
        (r"{ c'2 \tuplet 3/2 { d'4 e' f' } | d'1 }", 0),
        (r"{ c'4 d' e' f' | g'1 } \addlyrics { a b c d e }", 0),
        (r"{ c'1 | d'4 e' f' g' } \addlyrics { a b c d e }", 1),
        (r"{ c'4 d' e'8 f' g'[ a' | b' c''] d''4 e''2 }", 0),
    ],
)
def test_a_second_voice_changes_nothing_that_sounds_or_is_sung(text, index):
    written = _voice(text, index)
    assert _kept(written) == _kept(text)
    assert not [d for d in parse(written).diagnostics if d.severity is Severity.ERROR]
    document = parse(written)
    assert any(e.kind.name == "REST" for e in document.score.events())


def test_a_voice_kept_for_its_lyrics_still_points_its_stems_apart():
    written = _voice(r"{ c'4 d' e' f' | g'1 } \addlyrics { a b c d e }", 0)
    assert written == (
        r"{ \stemUp << { c'4 d' e' f' } \new Voice { \voiceTwo r1 } >> \stemNeutral | g'1 }"
        r" \addlyrics { a b c d e }"
    )


def test_a_note_past_a_full_second_voice_goes_to_the_next_bar():
    text = r"{ << { c''4 d'' e'' f'' } \\ { c'1 } >> | g''1 | a''1 }"
    document = parse(text)
    low = next(e for e in document.score.events() if e.notes and e.notes[0].pitch.midi == 60)
    written = insert_after(document, low.id, Pitch(1, 0, 4), Duration(2)).apply(text)
    score = parse(written).score
    assert len(score.bars) == 3
    notes = sorted((e.onset, n.pitch.midi) for e in score.events() for n in e.notes)
    assert notes == [
        (0, 60),
        (0, 72),
        (Fraction(1, 4), 74),
        (Fraction(1, 2), 76),
        (Fraction(3, 4), 77),
        (1, 62),
        (1, 79),
        (2, 81),
    ]
    assert not parse(written).diagnostics
