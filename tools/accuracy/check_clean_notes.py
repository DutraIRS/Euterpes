"""Tests of the clean notes measure (run with pytest)."""

from euterpes.core.lilypond import parse
from tools.accuracy import clean_notes, omr_accuracy


def _pair(truth, read):
    return (
        omr_accuracy.Truth(((parse(truth).score, slice(None)),), False),
        omr_accuracy.Read((parse(read).score,)),
    )


def test_an_exact_reading_is_all_clean():
    text = "{ c'4-. d'4( e'4) f'4 | g'1\\f }"
    good, count, wrong = clean_notes.clean(*_pair(text, text))
    assert (good, count) == (5, 5) and not wrong


def test_a_wrong_length_spoils_one_note():
    good, count, wrong = clean_notes.clean(*_pair("{ c'4 d'4 e'2 }", "{ c'4 d'8 r8 e'2 }"))
    assert (good, count) == (2, 3) and wrong["rhythm"] >= 1


def test_a_missed_note_is_not_clean():
    good, count, wrong = clean_notes.clean(*_pair("{ c'4 d'4 e'4 f'4 }", "{ c'4 d'4 f'4 r4 }"))
    assert (good, count) == (3, 4) and wrong["missing note"] == 1


def test_a_missed_fingering_spoils_its_note():
    good, count, wrong = clean_notes.clean(*_pair("{ c'4-1 d'4 e'4 f'4 }", "{ c'4 d'4 e'4 f'4 }"))
    assert (good, count) == (3, 4) and wrong["fingering"] == 1


def test_the_voice_a_note_is_written_in_does_not_matter():
    _good, _count, wrong = clean_notes.clean(
        *_pair("<< { e'2 e'2 } \\\\ { c'2 c'2 } >>", "{ <c' e'>2 <c' e'>2 }")
    )
    assert "pitch" not in wrong and "missing note" not in wrong


def test_notes_before_the_first_match_are_another_piece():
    good, count, wrong = clean_notes.clean(
        *_pair("{ e'4 f'4 g'4 a'4 }", "{ c'4 d'4 c'4 d'4 | e'4 f'4 g'4 a'4 }")
    )
    assert (good, count) == (4, 4) and "extra note" not in wrong


def test_notes_of_reads_chords_backups_and_rests():
    xml = (
        '<score-partwise><part id="P1"><measure number="1">'
        "<attributes><divisions>1</divisions></attributes>"
        "<note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration>"
        "<type>quarter</type></note>"
        "<note><chord/><pitch><step>E</step><octave>4</octave></pitch><duration>1</duration>"
        "<type>quarter</type></note>"
        "<backup><duration>1</duration></backup>"
        "<forward><duration>1</duration></forward>"
        "<note><rest/><duration>1</duration><type>quarter</type><voice>2</voice></note>"
        "</measure></part></score-partwise>"
    )
    found = clean_notes.notes_of(xml)
    assert [n["pitch"] for n in found] == ["C4", "E4", "r"]
    assert all(n["bar"] == 1 for n in found)
