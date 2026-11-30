"""Giving a staff its instrument: what is written into the text, and what is left alone."""

from fractions import Fraction

import pytest

from euterpes.core.instruments import INSTRUMENTS, by_name
from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.editing import staff_text
from euterpes.core.lilypond.instrument_edits import assign_instrument, rename_staff
from euterpes.core.model import Clef

TWO_STAVES = r"""<<
  \new Staff \with { instrumentName = "Flute" } { c'1 }
  \new Staff { \clef bass c1 }
>>
"""


def _clean(text):
    return [d.text() for d in parse(text).diagnostics if d.severity is not Severity.INFO]


def _assigned(text, number, name):
    count = len(parse(text).score.staves)
    edit = assign_instrument(text, number, count, by_name(name))
    assert edit is not None
    edited = edit.apply(text)
    assert _clean(edited) == []
    return edited


def _pitches(text):
    return [
        [note.pitch.midi for voice in staff.voices for e in voice.events for note in e.notes]
        for staff in parse(text).score.staves
    ]


def _is(text, number, name):
    instrument = by_name(name)
    staff = parse(text).score.staves[number]
    assert staff.instrument == name
    assert staff.sounding == instrument.transposition.semitones
    assert staff.program is not None
    if not instrument.grand:
        assert staff.clef_at(Fraction(0)) is instrument.clef


def test_a_staff_gets_the_name_sound_transposition_and_clef():
    edited = _assigned(TWO_STAVES, 1, "Clarinet in B flat")
    _is(edited, 1, "Clarinet in B flat")
    assert 'midiInstrument = "clarinet"' in edited
    assert "\\transposition bes" in edited  # written c' sounds as bes
    assert "\\clef treble" in edited and "\\clef bass" not in edited
    assert _pitches(edited) == _pitches(TWO_STAVES)


def test_every_instrument_can_follow_every_other_without_piling_up():
    text = TWO_STAVES
    for instrument in INSTRUMENTS:
        text = _assigned(text, 1, instrument.name)
        _is(text, 1, instrument.name)
        assert text.count("midiInstrument") == 1
        assert text.count("instrumentName") == 2  # one for each staff
        assert text.count("\\transposition") <= 1
        assert text.count("\\clef") == 1
    assert parse(text).score.staves[0].instrument == "Flute"


def test_a_staff_added_for_a_transposing_instrument_is_reassigned_cleanly():
    music = staff_text(by_name("Clarinet in B flat"), parse(r"{ c'1 }").score)
    text = f"<<\n  \\new Staff {{ c'1 }}\n  {music}\n>>\n"
    edited = _assigned(text, 1, "Cello")
    assert "\\transposition" not in edited
    _is(edited, 1, "Cello")


def test_the_rest_of_a_with_block_is_kept():
    text = (
        r'\new Staff \with { shortInstrumentName = "Fl." \RemoveEmptyStaves '
        r"instrumentName = \markup { \bold Flute } } { c'1 }"
    )
    edited = _assigned(text, 0, "Oboe")
    assert 'shortInstrumentName = "Fl."' in edited
    assert "\\RemoveEmptyStaves" in edited
    assert 'instrumentName = "Oboe"' in edited
    assert "\\markup" not in edited


def test_a_staff_of_a_variable_leaves_the_next_staff_alone():
    text = r"""upper = \relative c'' { \clef treble c1 }
<<
  \new Staff \upper
  \new Staff { c'1 }
>>
"""
    edited = _assigned(text, 0, "Cello")
    _is(edited, 0, "Cello")
    assert r"\new Staff { c'1 }" in edited
    assert _pitches(edited) == _pitches(text)


def test_music_in_a_variable_without_a_clef_is_braced_to_take_one():
    text = r"""tune = { c'1 }
\new Staff \tune
"""
    edited = _assigned(text, 0, "Tuba")
    assert "{ \\clef bass \\tune }" in edited


def test_music_outside_every_staff_gets_a_staff_of_its_own():
    for text in (r"\relative c' { c4 d e f }", "{ c'1 }\n", r"\relative { c'1 } \addlyrics { la }"):
        edited = _assigned(text, 0, "Viola")
        assert "\\new Staff" in edited
        _is(edited, 0, "Viola")
        assert _pitches(edited) == _pitches(text)


def test_the_transposition_is_written_in_the_files_note_names():
    text = '\\language "english"\n\\new Staff { bf\'1 }\n'
    edited = _assigned(text, 0, "Clarinet in B flat")
    assert "\\transposition bf" in edited
    _is(edited, 0, "Clarinet in B flat")


def test_a_staff_added_to_a_german_file_is_written_in_german():
    score = parse('\\language "deutsch"\n{ \\key b \\major b1 }').score
    text = staff_text(by_name("Flute"), score, "deutsch")
    assert "\\key b \\major" in text  # B flat major, as German names it


def test_a_staff_of_two_voices_has_its_clef_found_in_them():
    text = r"""low = \relative c { \clef bass c1 }
\new Staff << \new Voice \low >>
"""
    edited = _assigned(text, 0, "Violin")
    assert edited.count("\\clef") == 1 and "\\clef treble" in edited


def test_a_piano_keeps_the_clef_of_each_of_its_staves():
    edited = _assigned(TWO_STAVES, 1, "Piano")
    assert parse(edited).score.staves[1].clef_at(Fraction(0)) is Clef.BASS


def test_a_later_clef_change_stays():
    text = r"\new Staff { c'1 \clef tenor c'1 }"
    edited = _assigned(text, 0, "Cello")
    assert "\\clef tenor" in edited
    assert parse(edited).score.staves[0].clef_at(Fraction(0)) is Clef.BASS


def test_a_clef_shared_by_two_staves_is_not_changed_for_one():
    text = r"""low = { \clef bass c1 }
<< \new Staff \low \new Staff \low >>
"""
    assert assign_instrument(text, 0, 2, by_name("Violin")) is None


@pytest.mark.parametrize(("number", "count"), [(5, 2), (0, 3), (-1, 2)])
def test_nothing_is_written_when_the_staff_is_not_found(number, count):
    assert assign_instrument(TWO_STAVES, number, count, by_name("Flute")) is None
    assert rename_staff(TWO_STAVES, number, count, "Gone") is None


def test_a_staff_without_a_name_is_named_beside_the_other_settings():
    text = r"\new Staff \with { \RemoveEmptyStaves } { c'1 }"
    edit = rename_staff(text, 0, 1, "Solo")
    edited = edit.apply(text)
    assert "\\RemoveEmptyStaves" in edited
    assert parse(edited).score.staves[0].instrument == "Solo"
