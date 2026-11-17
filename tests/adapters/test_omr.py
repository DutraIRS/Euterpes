"""The Audiveris adapter, with its program replaced: no engine is run in the tests."""

import subprocess
from types import SimpleNamespace

import pytest

from euterpes.adapters import omr
from euterpes.adapters.omr import AudiverisEngine


@pytest.fixture
def nowhere(monkeypatch):
    monkeypatch.setattr(omr.shutil, "which", lambda name: None)
    monkeypatch.setattr(omr, "_candidates", lambda: [])


def test_a_missing_engine_is_not_available(nowhere):
    assert not AudiverisEngine().available()
    with pytest.raises(RuntimeError, match="not installed"):
        AudiverisEngine().recognise("page.png", "out")


def test_the_engine_is_found_on_the_path(monkeypatch, tmp_path):
    program = tmp_path / "audiveris.exe"
    program.write_bytes(b"")
    monkeypatch.setattr(omr.shutil, "which", lambda name: str(program))
    assert AudiverisEngine().find() == program


def test_an_engine_given_by_path_must_exist(tmp_path):
    assert AudiverisEngine(tmp_path / "missing.exe").find() is None


def test_recognising_runs_the_engine_without_a_shell_and_finds_its_file(monkeypatch, tmp_path):
    program = tmp_path / "Audiveris.exe"
    program.write_bytes(b"")
    calls = []

    def run(command, **options):
        calls.append((command, options))
        (tmp_path / "out" / "page").mkdir(parents=True)
        (tmp_path / "out" / "page" / "page.mxl").write_bytes(b"zip")
        return SimpleNamespace(returncode=0, stderr=b"")

    monkeypatch.setattr(omr.subprocess, "run", run)
    found = AudiverisEngine(program).recognise(tmp_path / "page.png", tmp_path / "out")
    assert found == tmp_path / "out" / "page" / "page.mxl"
    command, options = calls[0]
    assert command[0] == str(program) and "-batch" in command and "-export" in command
    assert "shell" not in options and options["timeout"] == omr.TIMEOUT_SECONDS


def test_an_engine_that_writes_nothing_says_why(monkeypatch, tmp_path):
    program = tmp_path / "Audiveris.exe"
    program.write_bytes(b"")
    result = SimpleNamespace(returncode=1, stderr=b"line one\nno staff found\n")
    monkeypatch.setattr(omr.subprocess, "run", lambda command, **options: result)
    (tmp_path / "out").mkdir()
    with pytest.raises(RuntimeError, match="no staff found"):
        AudiverisEngine(program).recognise(tmp_path / "page.png", tmp_path / "out")


def test_an_engine_that_hangs_is_given_up(monkeypatch, tmp_path):
    program = tmp_path / "Audiveris.exe"
    program.write_bytes(b"")

    def hang(command, **options):
        raise subprocess.TimeoutExpired(command, options["timeout"])

    monkeypatch.setattr(omr.subprocess, "run", hang)
    with pytest.raises(RuntimeError, match="did not finish"):
        AudiverisEngine(program).recognise(tmp_path / "page.png", tmp_path)
