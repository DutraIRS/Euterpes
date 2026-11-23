"""The LilyPond adapter, against a fake program: finding it, running it, failing, cleaning up."""

import os
import time
from pathlib import Path

import pytest

from euterpes.adapters import lilypond
from euterpes.adapters.lilypond import EXECUTABLE, LilyPondAdapter, find_lilypond
from euterpes.core.engraved import EngravingError
from tests.fake_lilypond import make_fake_lilypond, runs

SCORE = "\\relative c' { c4 d e f }\n"


@pytest.fixture(autouse=True)
def _no_real_lilypond(monkeypatch, tmp_path):
    """Hide any LilyPond on this machine, so only the fakes are ever found."""
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    for name in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
        monkeypatch.setenv(name, str(tmp_path / "nowhere"))
    monkeypatch.delenv("EUTERPES_LILYPOND_PATH", raising=False)


def test_nothing_is_found_when_nothing_is_installed():
    assert find_lilypond() is None
    assert not LilyPondAdapter().available()


def test_a_chosen_file_is_found(tmp_path, monkeypatch):
    program, _ = make_fake_lilypond(tmp_path / "chosen", monkeypatch)
    assert find_lilypond(str(program)) == program


@pytest.mark.parametrize("inside", ["", "bin", "usr/bin"])
def test_a_chosen_folder_is_searched_for_the_program(tmp_path, inside):
    folder = tmp_path / "chosen"
    place = folder / inside
    place.mkdir(parents=True)
    (place / EXECUTABLE).write_text("", encoding="utf-8")
    assert find_lilypond(str(folder)) == place / EXECUTABLE


def test_a_wrong_choice_does_not_fall_back_to_another_program(tmp_path, monkeypatch):
    program, _ = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    monkeypatch.setenv("PATH", str(program.parent))
    assert find_lilypond(str(tmp_path / "missing")) is None


def test_the_path_is_searched(tmp_path, monkeypatch):
    program, _ = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    monkeypatch.setenv("PATH", str(program.parent))
    monkeypatch.setenv("PATHEXT", ".CMD;.EXE")
    assert find_lilypond() is not None


def test_the_usual_install_folders_are_searched_newest_first(tmp_path, monkeypatch):
    root = tmp_path / "programs"
    for version in ("2.22.1", "2.24.3", "2.9.0"):
        program = root / f"LilyPond {version}" / "bin" / EXECUTABLE
        program.parent.mkdir(parents=True)
        program.write_text("", encoding="utf-8")
    monkeypatch.setattr(lilypond, "_install_places", lambda: [root])
    assert find_lilypond().parent.parent.name == "LilyPond 2.24.3"


def test_the_local_app_data_install_is_searched(tmp_path, monkeypatch):
    local = tmp_path / "local"
    program = local / "Programs" / "LilyPond" / "lilypond-2.24.1" / "bin" / EXECUTABLE
    program.parent.mkdir(parents=True)
    program.write_text("", encoding="utf-8")
    monkeypatch.setattr(lilypond, "_install_places", lambda: [local / "Programs"])
    assert find_lilypond() == program


def test_windows_searches_program_files_and_local_app_data(tmp_path, monkeypatch):
    monkeypatch.setattr(lilypond.sys, "platform", "win32")
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "pf"))
    monkeypatch.delenv("ProgramW6432", raising=False)
    monkeypatch.delenv("ProgramFiles(x86)", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    assert lilypond._install_places() == [tmp_path / "pf", tmp_path / "local" / "Programs"]


def test_linux_finds_the_official_download_unpacked_in_the_home_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(lilypond.sys, "platform", "linux")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert lilypond._install_places() == [tmp_path, tmp_path / ".local", Path("/opt")]
    program = tmp_path / "lilypond-2.24.4" / "bin" / EXECUTABLE
    program.parent.mkdir(parents=True)
    program.write_text("", encoding="utf-8")
    monkeypatch.setattr(lilypond, "_install_places", lambda: [tmp_path])
    assert find_lilypond() == program


def test_find_again_notices_a_newly_chosen_place(tmp_path, monkeypatch):
    adapter = LilyPondAdapter()
    assert not adapter.available()
    program, _ = make_fake_lilypond(tmp_path / "chosen", monkeypatch)
    assert adapter.configure(str(program)) == program
    assert adapter.available()


def test_engraving_returns_the_pdf(tmp_path, monkeypatch):
    """LilyPond 2.26, like every version since 2.23.12, has no safe mode: it is not asked for."""
    program, log = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    pages = LilyPondAdapter(str(program)).engrave(SCORE, "pdf")
    assert pages == (b"%PDF-1.4\n% fake\n",)
    arguments = runs(log)[0]["args"]
    assert "-dsafe" not in arguments and "--format=pdf" in arguments
    assert "-dno-point-and-click" in arguments


def test_the_score_s_folder_is_searched_for_its_pictures(tmp_path, monkeypatch):
    """LilyPond runs on a copy elsewhere, so a picture beside the score needs its folder."""
    program, log = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    LilyPondAdapter(str(program)).engrave(SCORE, "pdf", folders=(tmp_path / "piece",))
    arguments = runs(log)[0]["args"]
    assert arguments[arguments.index("-I") + 1] == str((tmp_path / "piece").resolve())


def test_an_older_lilypond_still_runs_in_its_safe_mode(tmp_path, monkeypatch):
    program, log = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    monkeypatch.setenv("FAKE_LILYPOND_VERSION", "2.22.2")
    LilyPondAdapter(str(program)).engrave(SCORE, "pdf")
    assert "-dsafe" in runs(log)[0]["args"]


def test_the_version_is_asked_once_for_many_engravings(tmp_path, monkeypatch):
    from euterpes.adapters import lilypond

    program, _log = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    asked = []
    real = lilypond.reported_version
    monkeypatch.setattr(lilypond, "reported_version", lambda path: asked.append(path) or real(path))
    adapter = LilyPondAdapter(str(program))
    for _ in range(3):
        adapter.engrave(SCORE, "pdf")
    assert len(asked) == 1
    assert real(program) == (2, 26, 0)


def test_svg_pages_come_in_order_with_links_when_asked(tmp_path, monkeypatch):
    program, log = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    pages = LilyPondAdapter(str(program)).engrave(SCORE + "PAGES3", "svg", links=True)
    assert len(pages) == 3 and all(b"<svg" in page for page in pages)
    assert "-dpoint-and-click" in runs(log)[0]["args"]
    assert b"textedit://" in pages[0]


def test_png_is_asked_for_at_a_resolution(tmp_path, monkeypatch):
    program, log = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    page = LilyPondAdapter(str(program)).engrave(SCORE, "png")[0]
    assert page.startswith(b"\x89PNG")
    assert any(a.startswith("-dresolution=") for a in runs(log)[0]["args"])


def test_an_unknown_form_is_refused(tmp_path, monkeypatch):
    program, _ = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    with pytest.raises(ValueError):
        LilyPondAdapter(str(program)).engrave(SCORE, "docx")


def test_the_temporary_folder_is_removed_after_success(tmp_path, monkeypatch):
    program, log = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    LilyPondAdapter(str(program)).engrave(SCORE, "pdf")
    assert not Path(runs(log)[0]["cwd"]).exists()


def test_errors_carry_lilypond_words_with_lines_in_the_users_text(tmp_path, monkeypatch):
    program, log = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    with pytest.raises(EngravingError) as caught:
        LilyPondAdapter(str(program)).engrave(SCORE + "FAIL", "pdf")
    error = caught.value
    assert "syntax error" in error.output and "second line" in error.output
    assert [(p.line, p.column, p.kind) for p in error.problems] == [(2, 5, "error")]
    assert "euterpes-lilypond" not in error.output  # our temporary folder is not shown
    assert not Path(runs(log)[0]["cwd"]).exists()


def test_a_run_that_makes_nothing_is_an_error(tmp_path, monkeypatch):
    program, _ = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    with pytest.raises(EngravingError, match="no PDF output"):
        LilyPondAdapter(str(program)).engrave(SCORE + "NOTHING", "pdf")


def test_a_slow_run_is_stopped_and_cleaned_up(tmp_path, monkeypatch):
    program, log = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    started = time.monotonic()
    with pytest.raises(EngravingError, match="longer than 1 seconds"):
        LilyPondAdapter(str(program), timeout=1.0).engrave(SCORE + "SLEEP", "pdf")
    assert time.monotonic() - started < 30
    run = runs(log)[0]
    assert not Path(run["cwd"]).exists()
    assert not _alive(run["pid"])


def _alive(pid: int) -> bool:
    if os.name == "nt":
        import subprocess

        shown = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True, check=False
        )
        # tasklist prints nothing at all (stdout None) when the filter matches no task
        return str(pid) in (shown.stdout or "")
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def test_a_missing_program_is_an_error_not_a_crash():
    with pytest.raises(EngravingError, match="not found"):
        LilyPondAdapter().engrave(SCORE, "pdf")


def test_oversized_output_is_refused(tmp_path, monkeypatch):
    program, _ = make_fake_lilypond(tmp_path / "bin", monkeypatch)
    monkeypatch.setattr("euterpes.adapters.lilypond.MAX_PAGE_BYTES", 5)
    with pytest.raises(EngravingError, match="larger"):
        LilyPondAdapter(str(program)).engrave(SCORE, "pdf")
