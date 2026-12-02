"""Editing commands as plain text edits, shared by the desktop and the Android app."""

import pytest

from euterpes.core.lilypond import parse
from euterpes.core.lilypond.commands import per_note, run
from euterpes.core.lilypond.note_edits import EditError
from euterpes.core.symbols import GROUPS

MELODY = r"\relative c' { c4 d e f | g1 }"


def _ids(text):
    return [e.id for e in parse(text).score.events()]


def _names(text):
    return [e.notes[0].pitch.name() if e.notes else "r" for e in parse(text).score.events()]


def test_a_note_moves_up_and_stays_chosen():
    first = _ids(MELODY)[0]
    outcome = run(MELODY, "up", [first])
    assert _names(outcome.text)[:2] == ["D4", "D4"]
    assert outcome.chosen == [_ids(outcome.text)[0]]


def test_a_marking_goes_on_every_chosen_note_at_once():
    ids = _ids(MELODY)[:3]
    outcome = run(MELODY, "mark staccato", ids)
    assert outcome.text.count("-.") == 3
    assert len(outcome.chosen) == 3


def test_a_sharp_then_a_natural_and_a_new_value():
    first = _ids(MELODY)[0]
    sharp = run(MELODY, "sharp", [first])
    assert _names(sharp.text)[0] == "C#4"
    natural = run(sharp.text, "natural", sharp.chosen)
    assert _names(natural.text)[0] == "C4"
    halved = run(MELODY, "value 3", [first])
    assert "c8" in halved.text


def test_a_letter_writes_a_note_after_the_chosen_one():
    outcome = run(MELODY, "add a", [_ids(MELODY)[3]])
    assert _names(outcome.text)[:5] == ["C4", "D4", "E4", "F4", "A4"]


def test_copy_then_paste_after_another_note():
    ids = _ids(MELODY)
    copied = run(MELODY, "copy", ids[:2])
    assert copied.text == MELODY and len(copied.clips) == 2
    pasted = run(MELODY, "paste", [ids[4]], clips=copied.clips)
    assert _names(pasted.text)[-2:] == ["C4", "D4"]


def test_nothing_chosen_or_an_unknown_command_is_refused():
    with pytest.raises(EditError):
        run(MELODY, "sharp", [])
    with pytest.raises(EditError):
        run(MELODY, "tempo", [_ids(MELODY)[0]])


def test_a_tempo_mark_from_its_word_and_number():
    outcome = run(MELODY, "tempo 96 Andante", [_ids(MELODY)[0]])
    assert r'\tempo "Andante" 4 = 96' in outcome.text


def test_legato_slurs_the_chosen_notes_and_needs_two():
    ids = _ids(MELODY)
    outcome = run(MELODY, "legato", ids[:3])
    assert "c4( d e)" in outcome.text and len(outcome.chosen) == 3
    with pytest.raises(EditError):
        run(MELODY, "legato", ids[:1])


def test_every_palette_symbol_is_understood_or_known_to_need_more():
    """Symbols needing a dialog (tempo, text, emoji, key/metre) or unwired are left to screen."""
    needs_more = {"tempo", "text", "key other", "time other", "emoji", "scribble"}
    for group in GROUPS:
        for symbol in group.symbols:
            word = symbol.command.partition(" ")[0]
            if symbol.command in needs_more:
                continue
            known = per_note(symbol.command) is not None or word in (
                "rest",
                "clef",
                "key",
                "time",
                "repeat",
                "endings",
                "rehearsal",
                "legato",
                "ottava",
                "line",
                "twin",
            )
            assert known, symbol.command
