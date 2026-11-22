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


def test_the_notes_keep_their_pitches():
    new = _set(TEXT, 2, "Lento", 50)
    before = [e.notes[0].pitch for e in parse(TEXT).score.events() if e.notes]
    after = [e.notes[0].pitch for e in parse(new).score.events() if e.notes]
    assert after == before


def test_the_text_of_a_mark():
    assert tempo_text("Allegro", 120) == '\\tempo "Allegro" 4 = 120'
    assert tempo_text("", 80, Duration(2, 1)) == "\\tempo 4. = 80"
    assert tempo_text('Say "hi"', None) == '\\tempo "Say \\"hi\\""'
