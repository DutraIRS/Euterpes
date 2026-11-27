r"""The parser reads what LilyPond accepts for extensions (ADR 10, ROADMAP SC1).

Hyphenated ``\header`` names, no-op function calls with plain-string arguments at the top
level, inside music and around music: read quietly, kept byte for byte.
"""

import difflib
import shutil
import subprocess
from pathlib import Path

import pytest

from euterpes import cli
from euterpes.core.lilypond import Severity, parse
from euterpes.core.lilypond.note_edits import set_pitch
from euterpes.core.pitch import Pitch

FIXTURE = Path(__file__).parents[2] / "fixtures" / "scores" / "extensions.ly"

CONTROL = r"""
\header {
  title = "Extensions"
  composer = "Euterpes"
}

\score {
  \new PianoStaff <<
    \new Staff = "right" {
      \clef treble
      \time 4/4
      c'4 d' e' f' |
      { g'4 a' b' c'' } |
    }
    \new Staff = "left" {
      \clef bass
      c4 c c c |
      c c c c |
    }
  >>
}
"""


def _text() -> str:
    return FIXTURE.read_text(encoding="utf-8")


def _pitches(text: str) -> list[str]:
    return [
        "+".join(note.pitch.name() for note in event.notes)
        for event in parse(text).score.events()
        if event.notes
    ]


def test_the_fixture_reads_without_errors_or_warnings():
    document = parse(_text())
    problems = [d.text() for d in document.diagnostics if d.severity is not Severity.INFO]
    assert problems == []


def test_check_passes_on_the_fixture(capsys):
    assert cli.main(["check", str(FIXTURE)]) == 0
    assert "no problems" in capsys.readouterr().out


def test_hyphenated_header_fields_are_kept():
    score = parse(_text()).score
    assert score.header_field("euterpes-source") == "maths/picture.png"
    assert score.header_field("euterpes-longer-field-name") == "kept"
    assert score.title == "Extensions"


def test_the_calls_change_no_note():
    assert _pitches(_text()) == _pitches(CONTROL)


def test_an_edit_keeps_everything_else_byte_for_byte():
    text = _text()
    document = parse(text)
    first = next(event for event in document.score.events() if event.notes)
    edited = set_pitch(document, first.id, 0, Pitch.parse("E4")).apply(text)
    changed = [
        operation
        for operation in difflib.SequenceMatcher(None, text, edited).get_opcodes()
        if operation[0] != "equal"
    ]
    assert len(changed) == 1  # only the note's pitch: the extensions are byte for byte


def _lilyponds() -> list[Path]:
    """Every LilyPond of the machine, conftest's temporary folders notwithstanding."""
    found = []
    on_path = shutil.which("lilypond")
    if on_path:
        found.append(Path(on_path))
    programs = Path.home() / "AppData" / "Local" / "Programs" / "LilyPond"
    if programs.is_dir():
        found += sorted(programs.glob("*/bin/lilypond.exe"))
    return found


@pytest.mark.lilypond
def test_the_fixture_compiles_with_every_installed_lilypond(tmp_path):
    programs = _lilyponds()
    if not programs:
        pytest.skip("no LilyPond installed")
    for program in programs:
        compiled = subprocess.run(
            [str(program), "-o", str(tmp_path), str(FIXTURE)],
            capture_output=True,
            timeout=120,
        )
        assert compiled.returncode == 0, compiled.stderr.decode(errors="replace")
        assert b"warning" not in compiled.stderr.lower()
