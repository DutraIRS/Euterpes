"""The download of what the packages carry: only the very files expected are taken."""

import hashlib

import pytest

from tools import fetch_engines


def _wanted(source, content):
    digest = hashlib.sha256(content).hexdigest()
    return fetch_engines.Fetched("kept.bin", source.as_uri(), digest)


def test_a_file_is_fetched_once_and_checked(tmp_path):
    source = tmp_path / "there.bin"
    source.write_bytes(b"engine")
    wanted = _wanted(source, b"engine")
    kept = fetch_engines.fetch(wanted, tmp_path / "downloads")
    assert kept.read_bytes() == b"engine"
    source.unlink()  # what is here already is not fetched again
    assert fetch_engines.fetch(wanted, tmp_path / "downloads") == kept


def test_a_file_other_than_the_one_expected_is_refused(tmp_path):
    source = tmp_path / "there.bin"
    source.write_bytes(b"something else")
    with pytest.raises(SystemExit, match="SHA-256"):
        fetch_engines.fetch(_wanted(source, b"engine"), tmp_path / "downloads")
    assert list((tmp_path / "downloads").iterdir()) == []


def test_every_download_names_one_version_and_its_checksum():
    everything = (
        *fetch_engines.MODELS,
        *fetch_engines.OCR_MODELS,
        fetch_engines.LICENCE,
        fetch_engines.OCR_LICENCE,
    )
    for wanted in everything:
        assert wanted.url.startswith("https://") and len(wanted.sha256) == 64
    assert f"v{fetch_engines.HOMR}" in fetch_engines.LICENCE.url
    assert f"v{fetch_engines.RAPIDOCR}" in fetch_engines.OCR_LICENCE.url
    assert all(f"v{fetch_engines.RAPIDOCR}" in each.url for each in fetch_engines.OCR_MODELS)


def test_the_models_go_with_the_versions_the_program_is_built_with():
    pins = (fetch_engines.ROOT / "requirements.txt").read_text(encoding="utf-8").split()
    assert f"homr=={fetch_engines.HOMR}" in pins
    assert f"rapidocr=={fetch_engines.RAPIDOCR}" in pins
