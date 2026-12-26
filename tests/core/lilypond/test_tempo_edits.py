r"""Tempo marks set at a note: ``\tempo`` written before it, as one edit of the text."""

import pytest

from euterpes.core.duration import Duration
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.note_edits import CROTCHET, set_tempo, tempo_text

TEXT = "\\relative c' {\n  \\time 4/4\n  c4 d e f | g1\n}\n"


def _ids(document):
    return [event.id for event in document.score.events() if event.notes]


def _set(text, index, word, per_minute=None, beat=CROTCHET):
    document = parse(text)
    edit = set_tempo(document, _ids(document)[index], word, per_minute, beat)
    return edit.apply(text)


def test_a_word_and_a_number_go_before_the_note():
    new = _set(TEXT, 0, "Allegro", 120)
    assert '\\tempo "Allegro" 4 = 120 c4 d e f' in new
    mark = parse(new).score.tempos[0]
    assert (mark.text, mark.per_minute, mark.beat) == ("Allegro", 120, pytest.approx(0.25))


def test_a_word_alone_and_a_number_alone():
    assert '\\tempo "Andante" e f' in _set(TEXT, 2, "Andante")
    assert "\\tempo 2 = 60 g1" in _set(TEXT, 4, "", 60, Duration(1))


def test_a_mark_already_before_the_note_is_replaced():
    once = _set(TEXT, 1, "Allegro", 120)
    twice = _set(once, 1, "Presto", 168)
    assert twice.count("\\tempo") == 1
    assert '\\tempo "Presto" 4 = 168 d' in twice


def test_nothing_takes_the_mark_away():
    once = _set(TEXT, 1, "Allegro", 120)
    assert _set(once, 1, "") == TEXT


@pytest.mark.parametrize(
    "command", ["\\grace", "\\acciaccatura", "\\appoggiatura", "\\slashedGrace"]
)
def test_a_mark_at_a_grace_note_goes_before_its_command(command):
    text = f"\\relative c'' {{ {command} b16 c4 d e f | g1 }}\n"
    new = _set(text, 0, "Allegro", 120)
    assert f'\\tempo "Allegro" 4 = 120 {command} b16 c4' in new
    before, after = parse(text), parse(new)
    # Between the command and its note the mark would be the grace, and the note a full one.
    assert [e.grace for e in after.score.events()] == [e.grace for e in before.score.events()]
    assert [bar.end for bar in after.score.bars] == [bar.end for bar in before.score.bars]
    assert not after.diagnostics
    focus = set_tempo(before, _ids(before)[0], "Allegro", 120).focus
    assert after.event_at(focus).grace  # the grace note stays the one selected
    twice = _set(new, 0, "Presto", 168)  # it is found there again, and replaced
    assert twice.count("\\tempo") == 1
    assert f'\\tempo "Presto" 4 = 168 {command} b16' in twice
    assert _set(new, 0, "") == text


def test_a_mark_at_a_note_in_the_braces_of_a_grace_stays_in_them():
    text = "\\relative c'' { \\grace { b16 a } c4 d e f | g1 }\n"
    assert '\\grace { \\tempo "Largo" b16 a }' in _set(text, 0, "Largo")
    assert '\\grace { b16 \\tempo "Largo" a }' in _set(text, 1, "Largo")


def test_a_mark_at_the_one_note_of_a_tuplet_goes_before_the_tuplet():
    text = "{ \\tuplet 3/2 c'8 d'4 e'2 r4 | g'1 }\n"
    new = _set(text, 0, "Allegro", 120)
    assert '\\tempo "Allegro" 4 = 120 \\tuplet 3/2 c\'8' in new
    before, after = parse(text), parse(new)
    assert [e.length for e in after.score.events()] == [e.length for e in before.score.events()]
    assert _set(new, 0, "") == text


def test_the_notes_keep_their_pitches():
    new = _set(TEXT, 2, "Lento", 50)
    before = [e.notes[0].pitch for e in parse(TEXT).score.events() if e.notes]
    after = [e.notes[0].pitch for e in parse(new).score.events() if e.notes]
    assert after == before


def test_the_text_of_a_mark():
    assert tempo_text("Allegro", 120) == '\\tempo "Allegro" 4 = 120'
    assert tempo_text("", 80, Duration(2, 1)) == "\\tempo 4. = 80"
    assert tempo_text('Say "hi"', None) == '\\tempo "Say \\"hi\\""'
