"""Tests of the constructs census (run with pytest)."""

from pathlib import Path

from tools.census import constructs

TEXT = r"""
\paper { ragged-right = ##t  system-count = 3 }
\header { title = "T" poet = "P" }
#(set-global-staff-size 18)
{ \override Staff.Slur.positions = #'(1 . 2) \slurDashed c'4( d') \set Staff.fontSize = #-2
  \once \override NoteHead.color = #red e' \tweak color #red g' }
"""


def test_comments_and_strings_are_blanked_in_place():
    text = 'a % \\foo\n"\\bar" %{ \\baz %} \\qux'
    made = constructs.cleaned(text)
    assert len(made) == len(text)
    assert [i for i, c in enumerate(made) if c == "\n"] == [
        i for i, c in enumerate(text) if c == "\n"
    ]
    assert "\\qux" in made
    assert not any(word in made for word in ("\\foo", "\\bar", "\\baz"))


def test_commands_overrides_and_settings_are_found():
    keys = {each.key for each in constructs.constructs(TEXT)}
    assert {
        "override Slur.positions",
        "override NoteHead.color",
        "set fontSize",
        "tweak color",
        "paper ragged-right",
        "paper system-count",
        "header title",
        "header poet",
        "scheme set-global-staff-size",
        "\\slurDashed",
        "\\once",
        "\\paper",
    } <= keys


def test_a_nested_block_setting_is_not_a_paper_setting():
    keys = {each.key for each in constructs.constructs("\\paper { a = 1 \\context { b = 2 } }")}
    assert "paper a" in keys and "paper b" not in keys


def test_what_the_parser_reports_is_counted(tmp_path):
    file = tmp_path / "a.ly"
    file.write_text('\\version "2.24.0"\n' + TEXT, encoding="utf-8")
    tallies, _problems = constructs.census([file])
    for key in (
        "override Slur.positions",
        "override NoteHead.color",
        "set fontSize",
        "tweak color",
    ):
        assert tallies[key].kept == 1
        assert constructs.said(key, tallies[key]) == "reported"
    assert constructs.said("\\slurDashed", tallies["\\slurDashed"]) == "dropped silently"
    for key in ("paper ragged-right", "header poet"):
        assert constructs.said(key, tallies[key]) == "nothing said"


def test_an_unknown_command_is_counted(tmp_path):
    file = tmp_path / "a.ly"
    file.write_text("{ c'4 \\foo d'4 }", encoding="utf-8")
    tallies, _problems = constructs.census([file])
    assert tallies["\\foo"].unknown == 1


def test_tool_outputs_are_skipped(tmp_path, capsys):
    for name in ("a.ly", "a.read.ly", "a-truth.ly", "a-score0.ly"):
        Path(tmp_path / name).write_text("{ c'4 }", encoding="utf-8")
    assert constructs.main([tmp_path], tmp_path / "out.md", None) == 0
    assert capsys.readouterr().out.startswith("1 files")


def test_the_markdown_has_every_section(tmp_path):
    (tmp_path / "a.ly").write_text("{ c'4 }", encoding="utf-8")
    out = tmp_path / "out.md"
    constructs.main([tmp_path], out, None)
    text = out.read_text(encoding="utf-8")
    for heading in (
        "## Summary",
        "## Dropped silently",
        "## Nothing said",
        "## Partly reported",
        "## Reported",
        "## Files with problems",
    ):
        assert heading in text
