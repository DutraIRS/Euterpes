"""The command line: check, convert, export and render, without a window."""

import json
import os
import subprocess
import sys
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


def test_a_byte_order_mark_is_not_part_of_the_score(tmp_path, capsys):
    path = tmp_path / "notepad.ly"
    path.write_text(MELODY, encoding="utf-8-sig")
    assert cli.main(["check", str(path)]) == 0
    assert "no problems" in capsys.readouterr().out


def test_check_reports_problems_with_their_place_and_fails(tmp_path, capsys):
    broken = tmp_path / "broken.ly"
    broken.write_text("{ c4 x d }", encoding="utf-8")
    assert cli.main(["--json", "check", str(broken)]) == 1
    report = json.loads(capsys.readouterr().out)
    (problem,) = report[str(broken)]
    assert (problem["line"], problem["column"]) == (1, 6)
    assert "x is not a note name" in problem["message"]


def test_an_unknown_command_is_a_warning_unless_another_file_could_define_it(tmp_path, capsys):
    typo = tmp_path / "typo.ly"
    typo.write_text("{ c4 \\bogus d }", encoding="utf-8")
    assert cli.main(["check", str(typo)]) == 1
    assert "warning: Unknown command \\bogus" in capsys.readouterr().out
    included = tmp_path / "included.ly"
    included.write_text('\\include "macros.ly"\n{ c4 \\bogus d }', encoding="utf-8")
    assert cli.main(["check", str(included)]) == 0


def test_convert_turns_musicxml_into_lilypond(tmp_path, capsys):
    output = tmp_path / "minuet.ly"
    assert (
        cli.main(["convert", str(FIXTURES / "musicxml" / "minuet.musicxml"), "-o", str(output)])
        == 0
    )
    assert r"\score" in output.read_text(encoding="utf-8")
    assert cli.main(["convert", str(FIXTURES / "musicxml" / "minuet.musicxml")]) == 0
    assert r"\score" in capsys.readouterr().out  # to standard output without -o


def test_a_file_of_several_scores_is_printed_whole(tmp_path):
    import pypdfium2

    source = tmp_path / "book.ly"
    pieces = "".join(
        f"\\score {{ \\header {{ piece = \"No. {n}\" }} {{ c'1 d'1 }} }}\n" for n in (1, 2, 3)
    )
    source.write_text('\\header { title = "Book" }\n' + pieces, encoding="utf-8")
    target = tmp_path / "book.pdf"
    assert cli.main(["export", str(source), "-o", str(target)]) == 0
    text = pypdfium2.PdfDocument(str(target))[0].get_textpage().get_text_range()
    joined = "".join(text.split())  # the reader of the PDF breaks lines where it likes
    assert all(f"No.{n}" in joined for n in (1, 2, 3))


def test_a_pdf_is_printed_on_the_sheet_the_file_asks_for(tmp_path):
    import pypdfium2

    source = tmp_path / "old.ly"
    source.write_text(r"\paper { paper-width = 258\mm paper-height = 347\mm } { c'1 }", "utf-8")
    target = tmp_path / "old.pdf"
    assert cli.main(["export", str(source), "-o", str(target)]) == 0
    width, height = pypdfium2.PdfDocument(str(target))[0].get_size()
    assert (round(width / 72 * 25.4), round(height / 72 * 25.4)) == (258, 347)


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


def test_render_with_a_soundfont_uses_it_and_explains_a_bad_one(score, tmp_path, capsys):
    from tests.dsp.sf2_builder import simple_font

    font = simple_font(tmp_path / "mine.sf2")
    plain, sampled = tmp_path / "plain.wav", tmp_path / "sampled.wav"
    assert cli.main(["render", str(score), "-o", str(plain)]) == 0
    command = ["render", str(score), "-o", str(sampled), "--soundfont", str(font)]
    assert cli.main(command) == 0
    assert cli.main([*command, "--preset", "0:19"]) == 0
    assert sampled.read_bytes() != plain.read_bytes()
    capsys.readouterr()

    assert cli.main([*command, "--preset", "9:9"]) == 1
    assert "no preset 9:9" in capsys.readouterr().err
    bad = tmp_path / "bad.sf2"
    bad.write_bytes(b"nothing")
    assert cli.main(["render", str(score), "-o", str(sampled), "--soundfont", str(bad)]) == 1
    assert "not a SoundFont" in capsys.readouterr().err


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


def test_export_and_render_write_a_flac_with_the_wav_s_samples_and_the_copy(
    score, tmp_path, capsys
):
    import numpy as np

    from euterpes.core import carrier

    miniaudio = pytest.importorskip("miniaudio")
    wav, flac = tmp_path / "a.wav", tmp_path / "b.flac"
    assert cli.main(["render", str(score), "-o", str(wav)]) == 0
    assert cli.main(["export", str(score), "-o", str(flac)]) == 0
    capsys.readouterr()
    with wave.open(str(wav), "rb") as reader:
        wanted = np.frombuffer(reader.readframes(reader.getnframes()), dtype=np.int16)
    sound = miniaudio.decode(
        flac.read_bytes(),
        output_format=miniaudio.SampleFormat.SIGNED16,
        nchannels=1,
        sample_rate=44100,
    )
    assert np.array_equal(np.frombuffer(sound.samples, dtype=np.int16), wanted)
    assert flac.stat().st_size < wav.stat().st_size
    assert carrier.extract_file(flac) == score.read_text(encoding="utf-8")
    assert cli.main(["render", str(score), "-o", str(tmp_path / "c.flac")]) == 0
    assert carrier.extract_file(tmp_path / "c.flac") is None  # render carries no copy


def test_export_and_render_write_an_ogg_with_the_sound_and_the_copy(score, tmp_path, capsys):
    from euterpes.adapters import ogg
    from euterpes.core import carrier

    miniaudio = pytest.importorskip("miniaudio")
    if not ogg.available():
        pytest.skip("no Vorbis encoder here")
    wav, vorbis = tmp_path / "a.wav", tmp_path / "b.ogg"
    assert cli.main(["render", str(score), "-o", str(wav)]) == 0
    assert cli.main(["export", str(score), "-o", str(vorbis)]) == 0
    capsys.readouterr()
    with wave.open(str(wav), "rb") as reader:
        frames = reader.getnframes()
    assert miniaudio.decode(vorbis.read_bytes()).num_frames == frames
    assert vorbis.stat().st_size < wav.stat().st_size / 4
    assert carrier.extract_file(vorbis) == score.read_text(encoding="utf-8")


def test_render_to_ogg_without_its_encoder_fails_and_says_why(score, tmp_path, capsys, monkeypatch):
    from euterpes.adapters import ogg

    monkeypatch.setattr(ogg, "available", lambda: False)
    target = tmp_path / "c.ogg"
    assert cli.main(["render", str(score), "-o", str(target)]) == 1
    assert "soundfile" in capsys.readouterr().err
    assert not target.exists()


def test_wrong_files_and_suffixes_fail_with_a_reason(score, tmp_path, capsys):
    assert cli.main(["check", str(tmp_path / "missing.ly")]) == 1
    assert "no such file" in capsys.readouterr().err
    assert cli.main(["export", str(score), "-o", str(tmp_path / "out.doc")]) == 1
    assert "cannot export to .doc" in capsys.readouterr().err


def test_export_writes_musicxml_that_converts_back(score, tmp_path):
    target = tmp_path / "melody.musicxml"
    assert cli.main(["export", str(score), "-o", str(target), "--no-copy"]) == 0
    assert "<score-partwise" in target.read_text(encoding="utf-8")
    back = tmp_path / "back.ly"
    assert cli.main(["convert", str(target), "-o", str(back)]) == 0
    assert r"\score" in back.read_text(encoding="utf-8")


def hide_lilypond(monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "none"))
    for name in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
        monkeypatch.setenv(name, str(tmp_path / "none"))


def test_export_with_lilypond_uses_the_program_and_the_builtin_stays_the_default(
    score, tmp_path, monkeypatch
):
    from tests.fake_lilypond import make_fake_lilypond, runs

    hide_lilypond(monkeypatch, tmp_path)
    program, log = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    output = tmp_path / "melody.pdf"
    arguments = ["export", str(score), "-o", str(output), "--engraver", "lilypond"]
    assert cli.main([*arguments, "--lilypond", str(program)]) == 0
    assert output.read_bytes().startswith(b"%PDF-1.4\n% fake")
    assert len(runs(log)) == 1
    other = tmp_path / "plain.pdf"
    assert cli.main(["export", str(score), "-o", str(other)]) == 0
    assert len(runs(log)) == 1 and other.read_bytes()[:4] == b"%PDF"
    assert b"% fake" not in other.read_bytes()


def test_export_with_lilypond_explains_what_is_wrong(score, tmp_path, monkeypatch, capsys):
    from tests.fake_lilypond import make_fake_lilypond

    hide_lilypond(monkeypatch, tmp_path)
    output = tmp_path / "melody.pdf"
    arguments = ["export", str(score), "-o", str(output), "--engraver", "lilypond"]
    assert cli.main(arguments) == 1
    assert "not found" in capsys.readouterr().err
    program, _ = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    score.write_text(MELODY + " FAIL", encoding="utf-8")
    assert cli.main([*arguments, "--lilypond", str(program)]) == 1
    assert "syntax error" in capsys.readouterr().err and not output.exists()
    midi = ["export", str(score), "-o", str(tmp_path / "x.mid"), "--engraver", "lilypond"]
    assert cli.main(midi) == 1
    assert ".pdf, .png or .svg" in capsys.readouterr().err


def test_an_exported_file_converts_back_exactly_and_to_any_format(score, tmp_path):
    midi = tmp_path / "melody.mid"
    assert cli.main(["export", str(score), "-o", str(midi)]) == 0
    back = tmp_path / "back.ly"
    assert cli.main(["convert", str(midi), "-o", str(back)]) == 0
    assert back.read_text(encoding="utf-8") == score.read_text(encoding="utf-8")
    xml = tmp_path / "again.musicxml"
    assert cli.main(["convert", str(midi), "-o", str(xml)]) == 0
    assert "<score-partwise" in xml.read_text(encoding="utf-8")


def test_an_svg_converts_back_exactly_or_is_drawn_and_read_as_a_scan(
    score, tmp_path, capsys, monkeypatch
):
    from euterpes import cli_tools
    from euterpes.services.importing import Importer

    drawing = tmp_path / "melody.svg"
    assert cli.main(["export", str(score), "-o", str(drawing)]) == 0
    back = tmp_path / "back.ly"
    assert cli.main(["convert", str(drawing), "-o", str(back)]) == 0
    assert back.read_text(encoding="utf-8") == score.read_text(encoding="utf-8")

    pages = []

    class Engine:
        name = "Fake"

        def available(self):
            return True

        def recognise(self, page, folder, watch=None):
            pages.append((page.suffix, page.stat().st_size))
            return FIXTURES / "musicxml" / "minuet.musicxml"

    monkeypatch.setattr(cli_tools, "importer", lambda: Importer(Engine()))
    plain = tmp_path / "plain.svg"
    assert cli.main(["export", str(score), "-o", str(plain), "--no-copy"]) == 0
    assert cli.main(["convert", str(plain), "-o", str(back)]) == 0
    assert pages and pages[0][0] == ".png" and pages[0][1] > 1000
    assert r"\score" in back.read_text(encoding="utf-8")
    broken = tmp_path / "broken.svg"
    broken.write_text("not a drawing", encoding="utf-8")
    assert cli.main(["convert", str(broken)]) == 1
    assert "not a picture" in capsys.readouterr().err


def test_convert_says_what_a_page_was_read_without(tmp_path, capsys, monkeypatch):
    from euterpes import cli_tools
    from euterpes.services.importing import Importer

    class Engine:
        name = "Fake"

        def available(self):
            return True

        def recognise(self, page, folder, watch=None):
            watch.left_out.append((2, "hairpins not read: no lines"))
            return FIXTURES / "musicxml" / "minuet.musicxml"

    monkeypatch.setattr(cli_tools, "importer", lambda: Importer(Engine()))
    scan = tmp_path / "scan.pdf"
    scan.write_bytes(b"%PDF-1.4")
    assert cli.main(["convert", str(scan), "-o", str(tmp_path / "read.ly")]) == 0
    said = capsys.readouterr().err
    assert "scan.pdf: page 2 was read without a part: hairpins not read: no lines" in said
    assert cli.main(["--json", "convert", str(scan), "-o", str(tmp_path / "read.ly")]) == 0
    told = json.loads(capsys.readouterr().out)
    assert told["left_out"] == [{"page": 2, "what": "hairpins not read: no lines"}]


def test_export_notes_what_the_format_cannot_hold(score, tmp_path, capsys):
    assert cli.main(["export", str(score), "-o", str(tmp_path / "m.mid")]) == 0
    assert "note: mid cannot hold" in capsys.readouterr().err


def test_check_lists_what_is_kept_but_not_shown_only_when_asked(tmp_path, capsys):
    kept = tmp_path / "kept.ly"
    kept.write_text(r"{ \set Staff.foo = 1 c'4 d' }", encoding="utf-8")
    assert cli.main(["check", str(kept)]) == 0
    assert "no problems" in capsys.readouterr().out
    assert cli.main(["check", "--left-out", str(kept)]) == 0, "a note is not a failure"
    assert "Kept as written but not shown" in capsys.readouterr().out


def test_what_is_written_to_a_file_or_a_pipe_is_utf_8(tmp_path):
    """Windows gives them its own few letters: a title beyond those ended the command."""
    score = tmp_path / "Dvořák.ly"
    score.write_text(r'\header { title = "Дума ♯1" } { c4 }', encoding="utf-8")
    narrow = os.environ | {"PYTHONIOENCODING": "ascii", "PYTHONUTF8": "0"}
    for command in (["info"], ["transpose", "--to", "D"]):
        done = subprocess.run(
            [sys.executable, "-m", "euterpes.cli", *command, str(score)],
            capture_output=True,
            env=narrow,
            check=False,
        )
        assert done.returncode == 0, done.stderr
        assert "Дума ♯1" in done.stdout.decode("utf-8")


def test_check_takes_a_pattern_as_windows_leaves_it(tmp_path, capsys):
    for name in ("b.ly", "a.ly", "a [draft].ly"):
        (tmp_path / name).write_text(MELODY, encoding="utf-8")
    assert cli.main(["--json", "check", str(tmp_path / "*.ly")]) == 0
    found = [Path(name).name for name in json.loads(capsys.readouterr().out)]
    assert found == ["a [draft].ly", "a.ly", "b.ly"]
    assert cli.main(["--json", "check", str(tmp_path / "a [draft].ly")]) == 0
    capsys.readouterr()
    assert cli.main(["check", str(tmp_path / "*.xyz")]) == 1
    assert "no such file" in capsys.readouterr().err


def test_a_score_not_in_utf_8_is_told_and_the_others_are_checked(score, tmp_path, capsys):
    old = tmp_path / "old.ly"
    old.write_bytes(b"{ c4 } % \xe9tude")
    assert cli.main(["--json", "check", str(old), str(score)]) == 1
    report = json.loads(capsys.readouterr().out)
    assert "UTF-8" in report[str(old)][0]["message"]
    assert report[str(score)] == []
    for command in (["info", str(old)], ["render", str(old), "-o", str(tmp_path / "a.wav")]):
        assert cli.main(["--json", *command]) == 1
        said = json.loads(capsys.readouterr().out)
        assert not said["ok"] and "UTF-8" in said["error"]


def test_a_folder_that_is_not_there_is_told(tmp_path, capsys):
    source = str(FIXTURES / "musicxml" / "minuet.musicxml")
    assert cli.main(["--json", "convert", source, "-o", str(tmp_path / "none" / "a.ly")]) == 1
    assert "could not write" in json.loads(capsys.readouterr().out)["error"]


def test_render_refuses_a_suffix_that_is_no_sound(score, tmp_path, capsys):
    output = tmp_path / "melody.mid"
    assert cli.main(["render", str(score), "-o", str(output)]) == 1
    assert "cannot render to .mid" in capsys.readouterr().err
    assert not output.exists()


def test_a_conversion_to_any_format_says_what_it_found_and_what_the_format_loses(
    tmp_path, capsys, monkeypatch
):
    from euterpes import cli_tools
    from euterpes.services.importing import Importer

    class Engine:
        name = "Fake"

        def available(self):
            return True

        def recognise(self, page, folder, watch=None):
            watch.left_out.append((2, "hairpins not read: no lines"))
            return FIXTURES / "musicxml" / "minuet.musicxml"

    monkeypatch.setattr(cli_tools, "importer", lambda: Importer(Engine()))
    scan = tmp_path / "scan.pdf"
    scan.write_bytes(b"%PDF-1.4")
    for name in ("read.mid", "read.wav"):
        assert cli.main(["--json", "convert", str(scan), "-o", str(tmp_path / name)]) == 0
        told = json.loads(capsys.readouterr().out)
        assert told["left_out"] == [{"page": 2, "what": "hairpins not read: no lines"}]
        assert told["pieces"] == 1 and "loses" in told


def test_info_counts_the_problems_that_check_reports(tmp_path, capsys):
    path = tmp_path / "typo.ly"
    path.write_text(r"\relative c' { c4 \stacato d e f }", encoding="utf-8")
    assert cli.main(["--json", "check", str(path)]) == 1
    listed = json.loads(capsys.readouterr().out)[str(path)]
    assert cli.main(["--json", "info", str(path)]) == 0
    assert json.loads(capsys.readouterr().out)["problems"] == len(listed) > 0
