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
    for name in ("WINDOWS", "LINUX", "LICENCE", "WORDS", "WORDS_LICENCE"):
        wanted = getattr(fetch_engines, name)
        assert wanted.url.startswith("https://") and len(wanted.sha256) == 64
        assert fetch_engines.AUDIVERIS in wanted.url or "4.1.0" in wanted.url
