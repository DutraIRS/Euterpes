r"""``\include`` of a file beside the score: read in its place, never changed from here."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest

from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.document import include_from
from euterpes.core.lilypond.note_edits import EditError, move_many, set_text_mark


@pytest.fixture
def folder(tmp_path: Path) -> Iterator[Path]:
    include_from(tmp_path)
    yield tmp_path
    include_from(None)


def _pitches(text: str) -> list[str]:
    names = "CDEFGAB"
    return [
        f"{names[note.pitch.step]}{note.pitch.octave}"
        for event in parse(text).score.events()
        for note in event.notes
    ]


def test_music_kept_in_an_included_file_is_shown(folder: Path):
    (folder / "notes.ily").write_text("melody = \\relative c'' { c4 d e f }\n", encoding="utf-8")
    text = '\\include "notes.ily"\n\\score { \\new Staff \\melody }\n'
    assert _pitches(text) == ["C5", "D5", "E5", "F5"]
    assert not [d for d in parse(text).diagnostics if d.severity is not Severity.INFO]


def test_an_include_inside_an_included_file_is_read_from_its_own_folder(folder: Path):
    (folder / "parts").mkdir()
    (folder / "parts" / "all.ily").write_text('\\include "upper.ily"\n', encoding="utf-8")
    (folder / "parts" / "upper.ily").write_text("upper = { g'2 a' }\n", encoding="utf-8")
    assert _pitches('\\include "parts/all.ily"\n{ \\upper }') == ["G4", "A4"]


def test_a_file_that_includes_itself_is_read_once(folder: Path):
    (folder / "loop.ily").write_text('\\include "loop.ily"\nloop = { c\'1 }\n', encoding="utf-8")
    assert _pitches('\\include "loop.ily"\n{ \\loop }') == ["C4"]


def test_a_file_included_twice_is_read_twice_and_a_byte_order_mark_is_no_note(folder: Path):
    (folder / "bar.ily").write_text("c'2 d'2\n", encoding="utf-8-sig")
    text = '{ \\include "bar.ily" \\include "bar.ily" }'
    assert _pitches(text) == ["C4", "D4", "C4", "D4"]
    assert not [d for d in parse(text).diagnostics if d.severity is not Severity.INFO]


def test_a_file_changed_since_it_was_read_is_read_again(folder: Path):
    notes = folder / "notes.ily"
    notes.write_text("melody = { c'4 }\n", encoding="utf-8")
    text = '\\include "notes.ily"\n{ \\melody }'
    assert _pitches(text) == ["C4"]
    notes.write_text("melody = { c'4 d' }\n", encoding="utf-8")
    include_from(folder)  # as opening the score again does
    assert _pitches(text) == ["C4", "D4"]


@pytest.mark.parametrize("start", ["//", "\\\\\\\\"])
def test_a_file_on_another_computer_is_never_looked_for(folder: Path, monkeypatch, start: str):
    looked = []
    monkeypatch.setattr(Path, "resolve", lambda self, *a, **k: looked.append(self))
    document = parse(f'\\include "{start}server/share/a.ily"\n{{ c\'1 }}')
    assert (("what", "include"),) in [d.arguments for d in document.diagnostics]
    assert not looked
    marked = parse(f'{{ c\'1^\\markup \\image #Y #4 "{start}server/share/a.png" }}')
    assert "server" not in repr(marked.score.staves)


def test_notes_from_an_included_file_are_not_edited_from_the_score(folder: Path):
    (folder / "notes.ily").write_text("melody = { c'4 d' }\n", encoding="utf-8")
    text = '\\include "notes.ily"\n{ \\melody e\'4 }'
    document = parse(text)
    first, _second, own = document.score.events()
    with pytest.raises(EditError):
        set_text_mark(document, first.id, "dolce")
    assert set_text_mark(document, own.id, "dolce").apply(text).endswith("e'4^\\markup { dolce } }")


def test_a_selection_of_included_notes_is_refused_whole(folder: Path):
    (folder / "notes.ily").write_text("melody = { c'4 d' }\n", encoding="utf-8")
    document = parse("\\include \"notes.ily\"\n{ \\melody e'4 f' }")
    first, second, own, other = (event.id for event in document.score.events())
    with pytest.raises(EditError):
        move_many(document, [first, second], 1)
    edit = move_many(document, [second, own, other], 1)  # the score's own notes move
    assert edit.apply(document.text).endswith("\\melody f'4 g' }")
    assert edit.focus is not None and edit.focus < len(document.text)


def test_what_is_wrong_in_an_included_file_is_reported_at_its_include(folder: Path):
    (folder / "broken.ily").write_text("broken = { c'4 = }\n", encoding="utf-8")
    text = '{ c\'1 }\n\\include "broken.ily"\n'
    document = parse(text)
    errors = [d for d in document.diagnostics if d.severity is Severity.ERROR]
    assert errors
    assert all(text[d.span.start : d.span.end].startswith("\\include") for d in errors)


def test_what_is_wrong_two_includes_deep_is_reported_at_the_scores_own(folder: Path):
    (folder / "all.ily").write_text('\\include "broken.ily"\n', encoding="utf-8")
    (folder / "broken.ily").write_text("broken = { c'4 = }\n", encoding="utf-8")
    text = '{ c\'1 }\n\\include "all.ily"\n'
    errors = [d for d in parse(text).diagnostics if d.severity is Severity.ERROR]
    assert errors
    assert all(text[d.span.start : d.span.end].startswith("\\include") for d in errors)


def test_without_a_folder_an_include_is_kept_as_written(tmp_path: Path):
    (tmp_path / "notes.ily").write_text("melody = { c'4 }\n", encoding="utf-8")
    include_from(None)
    document = parse('\\include "notes.ily"\n{ c\'1 }')
    assert [d.arguments for d in document.diagnostics if d.severity is Severity.INFO] == [
        (("what", "include"),)
    ]


def test_a_setting_given_a_list_of_numbers_is_read_whole():
    # LilyPond 2.24 writes lists of numbers with commas, as Mutopia's Hanon sets its beats.
    document = parse(r"{ \set beatStructure = 4,4 \set Timing.beamExceptions = #'() c'1 }")
    assert not [d for d in document.diagnostics if d.severity is Severity.ERROR]
    assert len(list(document.score.events())) == 1


def test_a_file_of_lilyponds_own_is_kept_as_written(folder: Path):
    document = parse('\\include "articulate.ly"\n{ c\'1 }')
    assert (("what", "include"),) in [d.arguments for d in document.diagnostics]


def test_a_file_not_there_is_named_with_the_places_it_was_looked_for(folder: Path):
    (folder / "parts").mkdir()
    (folder / "parts" / "all.ily").write_text('\\include "upper.ily"\n', encoding="utf-8")
    text = '\\include "parts/all.ily"\n\\include "../style.ily"\n{ c\'1 }'
    assert parse(text).missing_includes == (
        ("parts/upper.ily", "upper.ily"),
        ("../style.ily",),
    )


def test_lilyponds_own_files_and_other_computers_are_not_missing(folder: Path):
    text = '\\include "articulate.ly"\n\\include "english.ly"\n\\include "//server/a.ily"\n{ c\'1 }'
    assert parse(text).missing_includes == ()


def test_with_no_folder_every_file_beside_the_score_is_missing():
    include_from(None)
    assert parse('\\include "./tune.ily"\n{ c\'1 }').missing_includes == (("tune.ily",),)
