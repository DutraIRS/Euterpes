"""The command line's info, transpose, part and library commands."""

import json
import os
from pathlib import Path

import pytest

from euterpes import cli
from euterpes.cli_tools import key_label, parse_interval, parse_key
from euterpes.core.lilypond import parse
from euterpes.core.pitch import Interval, Key

FIXTURES = Path(__file__).parent / "fixtures"
DUO = r"""\header { title = "Duo" composer = "Someone" }
\score {
  <<
    \new Staff \with { instrumentName = "Flute" } {
      \key d \major \time 3/4 \tempo 4 = 96 d''4( e'') fis''2.
    }
    \new Staff \with { instrumentName = "Cello" } { \clef bass \key d \major d2. d,2. }
  >>
}
"""


@pytest.fixture
def duo(tmp_path):
    path = tmp_path / "duo.ly"
    path.write_text(DUO, encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("written", "interval"),
    [
        ("+M3", Interval(2, 4)),
        ("-P5", Interval(-4, -7)),
        ("m2", Interval(1, 1)),
        ("down m3", Interval(-2, -3)),
        ("up P8", Interval(7, 12)),
        ("+A4", Interval(3, 6)),
        ("-d5", Interval(-4, -6)),
        ("d7", Interval(6, 9)),
    ],
)
def test_intervals_are_read_as_musicians_write_them(written, interval):
    assert parse_interval(written) == interval


@pytest.mark.parametrize("written", ["M5", "P3", "+X3", "3", "up"])
def test_impossible_intervals_are_refused(written):
    with pytest.raises(ValueError):
        parse_interval(written)


def test_keys_are_read_as_people_write_them():
    assert parse_key("D") == Key(2)
    assert parse_key("Bb") == Key(-2)
    assert parse_key("F#m") == Key(3, "minor")
    assert key_label(Key(-3)) == "Eb major"
    assert key_label(Key(3, "minor")) == "F# minor"


def test_info_tells_titles_metre_key_tempo_and_each_staff(duo, capsys):
    assert cli.main(["--json", "info", str(duo)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert (report["title"], report["composer"], report["bars"]) == ("Duo", "Someone", 2)
    assert (report["time"], report["key"], report["tempo"]) == (["3/4"], "D major", ["4 = 96"])
    assert [s["name"] for s in report["staves"]] == ["Flute", "Cello"]
    assert report["staves"][1]["lowest"] == "D2"
    assert report["staves"][0]["out_of_range"] == 0


def test_transpose_to_a_key_moves_the_notes_and_the_key_signatures(duo, tmp_path, capsys):
    output = tmp_path / "up.ly"
    assert cli.main(["transpose", str(duo), "--to", "E", "-o", str(output)]) == 0
    score = parse(output.read_text(encoding="utf-8")).score
    assert score.staves[0].key_at(0) == Key(4)
    assert score.staves[0].voices[0].events[0].notes[0].pitch.name() == "E5"
    assert "d''4(" not in output.read_text(encoding="utf-8")  # moved, slur kept
    assert "e''4(" in output.read_text(encoding="utf-8")


def test_transpose_by_an_interval_writes_to_standard_output(duo, capsys):
    assert cli.main(["transpose", str(duo), "--interval", "down M2"]) == 0
    assert "\\key c \\major" in capsys.readouterr().out


def test_an_impossible_interval_fails_with_a_reason(duo, capsys):
    assert cli.main(["transpose", str(duo), "--interval", "M5"]) == 1
    assert "perfect" in capsys.readouterr().err


def test_part_lists_the_staves_then_writes_one_cut_from_the_text(duo, tmp_path, capsys):
    assert cli.main(["part", str(duo)]) == 0
    assert capsys.readouterr().out.split() == ["1:", "Flute", "2:", "Cello"]
    output = tmp_path / "cello.ly"
    assert cli.main(["part", str(duo), "--staff", "cello", "-o", str(output)]) == 0
    text = output.read_text(encoding="utf-8")
    assert "Flute" not in text and 'title = "Duo"' in text
    assert cli.main(["part", str(duo), "--staff", "3"]) == 1


def test_the_library_is_listed_added_to_moved_and_rendered(tmp_path, capsys):
    root = tmp_path / "library"
    source = tmp_path / "duo.ly"
    source.write_text(DUO, encoding="utf-8")
    assert cli.main(["library", "--root", str(root), "add", str(source), "--folder", "Duets"]) == 0
    assert (root / "duets" / "someone-duo" / "someone-duo.pdf").is_file()
    assert cli.main(["library", "--root", str(root), "move", "someone-duo", "/"]) == 0
    assert (root / "someone-duo" / "metadata.json").is_file()
    capsys.readouterr()
    assert cli.main(["--json", "library", "--root", str(root), "list"]) == 0
    listed = json.loads(capsys.readouterr().out)
    assert [p["slug"] for p in listed["pieces"]] == ["someone-duo"]
    assert listed["folders"] == ["duets"]
    assert cli.main(["library", "--root", str(root), "render-audio"]) == 0
    assert (root / "someone-duo" / "someone-duo.wav").stat().st_size > 0
    assert cli.main(["library", "--root", str(root), "move", "nowhere", "duets"]) == 1


class _AnyApplication:
    """Stands in for QApplication, so the test starts no Qt."""

    @staticmethod
    def instance():
        return object()


def test_offscreen_qt_on_windows_is_told_where_the_fonts_are(monkeypatch):
    """Without it every word of a PDF, PNG or SVG made from the command line is a box."""
    from PySide6 import QtWidgets

    from euterpes import cli_tools

    monkeypatch.setattr(cli_tools.sys, "platform", "win32")
    monkeypatch.setenv("WINDIR", "D:/Win")
    monkeypatch.delenv("QT_QPA_FONTDIR", raising=False)
    monkeypatch.setattr(QtWidgets, "QApplication", _AnyApplication)
    cli_tools.offscreen()
    assert Path(os.environ["QT_QPA_FONTDIR"]) == Path("D:/Win") / "Fonts"


def test_bench_render_tool_runs_and_outputs_json(monkeypatch, capsys):
    """PL1: The benchmark script runs and outputs valid JSON."""
    from tools import bench_render

    monkeypatch.setattr(bench_render, "GOLDEN_PIECES", bench_render.GOLDEN_PIECES[:1])
    assert bench_render.main(["--json"]) == 0
    (result,) = json.loads(capsys.readouterr().out)
    assert result["audio_seconds"] > 0
    assert result["speed_ratio"] > 0
