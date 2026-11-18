"""The command line: check, convert, export and render, without a window."""

import json
import wave
from pathlib import Path

import pytest

from euterpes import cli

FIXTURES = Path(__file__).resolve().parent / "fixtures"
MELODY = r"\relative c' { \time 4/4 c4 d e f | g1 }"


@pytest.fixture
def score(tmp_path):
    path = tmp_path / "melody.ly"
    path.write_text(MELODY, encoding="utf-8")
    return path


def test_check_says_a_clean_score_has_no_problems(score, capsys):
    assert cli.main(["check", str(score)]) == 0
    assert "no problems" in capsys.readouterr().out


def test_check_reports_problems_with_their_place_and_fails(tmp_path, capsys):
    broken = tmp_path / "broken.ly"
    broken.write_text("{ c4 x d }", encoding="utf-8")
    assert cli.main(["--json", "check", str(broken)]) == 1
    report = json.loads(capsys.readouterr().out)
    (problem,) = report[str(broken)]
    assert (problem["line"], problem["column"]) == (1, 6)
    assert "x is not a note name" in problem["message"]


def test_convert_turns_musicxml_into_lilypond(tmp_path, capsys):
    output = tmp_path / "minuet.ly"
    assert (
        cli.main(["convert", str(FIXTURES / "musicxml" / "minuet.musicxml"), "-o", str(output)])
        == 0
    )
    assert r"\score" in output.read_text(encoding="utf-8")
    assert cli.main(["convert", str(FIXTURES / "musicxml" / "minuet.musicxml")]) == 0
    assert r"\score" in capsys.readouterr().out  # to standard output without -o


def test_export_writes_midi_a_picture_and_a_copy_by_suffix(score, tmp_path):
    for suffix in (".mid", ".png", ".ly"):
        target = tmp_path / f"out{suffix}"
        assert cli.main(["export", str(score), "-o", str(target)]) == 0
        assert target.stat().st_size > 0
    assert (tmp_path / "out.mid").read_bytes()[:4] == b"MThd"
    assert (tmp_path / "out.png").read_bytes()[:4] == b"\x89PNG"


def test_render_writes_the_sound_of_the_score(score, tmp_path, capsys):
    target = tmp_path / "melody.wav"
    assert cli.main(["--json", "render", str(score), "-o", str(target)]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["ok"] and result["seconds"] > 4
    with wave.open(str(target), "rb") as reader:
        assert reader.getnframes() > 44100 * 4


def test_export_and_render_write_an_mp3(score, tmp_path, capsys):
    pytest.importorskip("lameenc")
    for command in (["export"], ["render"]):
        target = tmp_path / f"{command[0]}.mp3"
        assert cli.main([*command, str(score), "-o", str(target)]) == 0
        assert target.stat().st_size > 10000


def test_mp3_without_an_encoder_says_so(score, tmp_path, capsys, monkeypatch):
    from euterpes.adapters import mp3

    monkeypatch.setattr(mp3, "_module", lambda: None)
    target = tmp_path / "out.mp3"
    assert cli.main(["render", str(score), "-o", str(target)]) == 1
    assert "not installed" in capsys.readouterr().err
    assert not target.exists()


def test_wrong_files_and_suffixes_fail_with_a_reason(score, tmp_path, capsys):
    assert cli.main(["check", str(tmp_path / "missing.ly")]) == 1
    assert "no such file" in capsys.readouterr().err
    assert cli.main(["export", str(score), "-o", str(tmp_path / "out.doc")]) == 1
    assert "cannot export to .doc" in capsys.readouterr().err


def test_export_writes_musicxml_that_converts_back(score, tmp_path):
    target = tmp_path / "melody.musicxml"
    assert cli.main(["export", str(score), "-o", str(target)]) == 0
    assert "<score-partwise" in target.read_text(encoding="utf-8")
    back = tmp_path / "back.ly"
    assert cli.main(["convert", str(target), "-o", str(back)]) == 0
    assert r"\score" in back.read_text(encoding="utf-8")
