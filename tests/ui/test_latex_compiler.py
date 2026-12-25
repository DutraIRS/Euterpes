"""Finding a LaTeX compiler for annotation blocks: the one named, the PATH, then our own."""

import shutil
import zipfile

import pytest

from euterpes import settings
from euterpes.ui import latex_compiler as latex


def test_pdflatex_on_the_path_is_found(monkeypatch):
    monkeypatch.setattr(
        shutil, "which", lambda name: "/bin/pdflatex" if name == "pdflatex" else None
    )
    found = latex.find_compiler()
    assert found == latex.Compiler("/bin/pdflatex", False)
    assert "-no-shell-escape" in found.command("block.tex")


def test_the_program_named_in_options_comes_first(monkeypatch):
    settings.put(settings.LATEX_PATH, "tectonic")
    try:
        monkeypatch.setattr(shutil, "which", lambda name: f"/opt/{name}")
        found = latex.find_compiler()
        assert found == latex.Compiler("/opt/tectonic", True)
        assert "--untrusted" in found.command("block.tex")
    finally:
        settings.put(settings.LATEX_PATH, "")


def test_our_own_tectonic_is_used_last(monkeypatch, tmp_path):
    own = tmp_path / "tectonic.exe"
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    monkeypatch.setattr(latex, "own_tectonic", lambda: own)
    assert latex.find_compiler() is None
    own.write_bytes(b"")
    assert latex.find_compiler() == latex.Compiler(str(own), True)


def test_nothing_is_offered_without_a_checksum(monkeypatch):
    monkeypatch.setattr(latex.sys, "platform", "win32")
    monkeypatch.setattr(latex, "TECTONIC_SHA256", "")
    assert not latex.can_offer()


def test_tectonic_is_offered_on_windows_with_a_valid_checksum(monkeypatch):
    monkeypatch.setattr(latex.sys, "platform", "win32")
    assert len(bytes.fromhex(latex.TECTONIC_SHA256)) == 32
    assert latex.can_offer()


def test_tectonic_is_not_offered_on_other_platforms(monkeypatch):
    monkeypatch.setattr(latex.sys, "platform", "linux")
    assert not latex.can_offer()


def test_a_compiler_cut_short_by_a_full_disk_does_not_count_as_there(monkeypatch, tmp_path):
    def download(_url, archive, *_rest):
        with zipfile.ZipFile(archive, "w") as bundle:
            bundle.writestr("tectonic.exe", b"x" * 1000)

    def cut_short(_source, target):
        target.write(b"x")
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(latex, "local_data_dir", lambda: tmp_path)
    monkeypatch.setattr(latex, "download", download)
    with monkeypatch.context() as full, pytest.raises(OSError, match="No space"):
        full.setattr(latex.shutil, "copyfileobj", cut_short)
        latex.fetch_tectonic()
    assert not latex.own_tectonic().exists()
    assert latex.fetch_tectonic().read_bytes() == b"x" * 1000
    assert [file.name for file in latex.own_tectonic().parent.iterdir()] == ["tectonic.exe"]
