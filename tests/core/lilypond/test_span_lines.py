"""Pedal and trill lines are written on their first and last note, and taken away again."""

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.commands import run
from euterpes.core.lilypond.note_edits import EditError

MELODY = r"\relative c' { c4 d e f | g1 }"


def _ids(text):
    return [event.id for event in parse(text).score.events()]


@pytest.mark.parametrize(
    ("kind", "on", "off"),
    [
        ("pedal", r"\sustainOn", r"\sustainOff"),
        ("trill", r"\startTrillSpan", r"\stopTrillSpan"),
    ],
)
def test_a_line_goes_from_the_first_note_to_the_last_and_off_again(kind, on, off):
    chosen = _ids(MELODY)[1:4]
    written = run(MELODY, f"line {kind}", chosen).text
    assert written == rf"\relative c' {{ c4 d{on} e f{off} | g1 }}"
    again = run(written, f"line {kind}", _ids(written)[1:4]).text
    assert again == MELODY


def test_an_end_already_written_is_not_written_twice():
    started = MELODY.replace("c4", r"c4\sustainOn")
    written = run(started, "line pedal", _ids(started)[:3]).text
    assert written.count(r"\sustainOn") == 1 and written.count(r"\sustainOff") == 1


def test_one_note_cannot_hold_a_line():
    with pytest.raises(EditError):
        run(MELODY, "line trill", _ids(MELODY)[:1])
