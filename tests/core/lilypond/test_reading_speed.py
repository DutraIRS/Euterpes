"""Reading a score makes no copy of what it does not change."""

from __future__ import annotations

import pytest

from euterpes.core.lilypond import document, interpreter, parse


@pytest.fixture
def copied(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The kinds of thing the interpreter copies with a field changed, while a text is read."""
    kinds: list[str] = []
    real = interpreter.replace

    def counting(thing, **changes):
        kinds.append(type(thing).__name__)
        return real(thing, **changes)

    monkeypatch.setattr(interpreter, "replace", counting)
    document._parse.cache_clear()
    return kinds


def test_plain_notes_and_chords_are_read_without_a_copy_of_their_marks_or_pitches(
    copied: list[str],
) -> None:
    parse("{ c'4 d'8 e' <f' a'>2 | r4 g'2. }")
    assert "Marks" not in copied
    assert "Note" not in copied


def test_what_is_written_at_a_note_is_still_taken_in(copied: list[str]) -> None:
    score = parse(r"{ c'4(( d') <e' g'-> b'\harmonic>2 }").score
    first, _second, chord = score.staves[0].voices[0].events
    assert first.slur_starts == 1  # the second of "((" is not drawn
    assert "accent" in chord.articulations
    assert [note.harmonic for note in chord.notes] == [False, False, True]
    assert {"Marks", "Note"} <= set(copied)
