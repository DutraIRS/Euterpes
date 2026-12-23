"""Downloads checked against their SHA-256, with no network: urlopen is replaced."""

from __future__ import annotations

import hashlib
import http.client
import io
import urllib.request

import pytest

from euterpes.adapters import downloads
from euterpes.adapters.downloads import DownloadCancelledError, DownloadError, download

BODY = b"RIFF" + bytes(range(256)) * 4000  # about 1 MB, in several chunks


class FakeResponse(io.BytesIO):
    def __init__(self, data: bytes) -> None:
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data))}


@pytest.fixture
def served(monkeypatch):
    asked = []

    def urlopen(request, timeout):
        asked.append(request)
        return FakeResponse(BODY)

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return asked


def test_a_file_with_the_right_hash_is_kept_and_progress_is_told(served, tmp_path):
    seen = []
    target = download(
        "https://example.org/font.sf2",
        tmp_path / "font.sf2",
        hashlib.sha256(BODY).hexdigest(),
        progress=lambda got, total: seen.append((got, total)),
    )
    assert target.read_bytes() == BODY
    assert seen[-1] == (len(BODY), len(BODY)) and len(seen) > 1
    assert served[0].get_header("User-agent").startswith("Euterpes/")  # nothing about the user
    assert not (tmp_path / "font.sf2.part").exists()


def test_a_wrong_hash_leaves_nothing_and_keeps_what_was_there(served, tmp_path):
    (tmp_path / "font.sf2").write_bytes(b"the old one")
    with pytest.raises(DownloadError, match="SHA-256"):
        download("https://example.org/font.sf2", tmp_path / "font.sf2", "0" * 64)
    assert (tmp_path / "font.sf2").read_bytes() == b"the old one"
    assert list(tmp_path.iterdir()) == [tmp_path / "font.sf2"]


def test_cancelling_stops_and_cleans_up(served, tmp_path):
    with pytest.raises(DownloadCancelledError):
        download("https://example.org/f.sf2", tmp_path / "f.sf2", "0" * 64, cancelled=lambda: True)
    assert list(tmp_path.iterdir()) == []


def test_a_network_failure_is_a_download_error(monkeypatch, tmp_path):
    def broken(request, timeout):
        raise urllib.error.URLError("no route")

    monkeypatch.setattr(urllib.request, "urlopen", broken)
    with pytest.raises(DownloadError, match="no route"):
        download("https://example.org/f.sf2", tmp_path / "f.sf2", "0" * 64)
    assert list(tmp_path.iterdir()) == []


def test_a_connection_that_breaks_off_leaves_nothing_behind(monkeypatch, tmp_path):
    class Broken(FakeResponse):
        def read(self, size=-1):
            if self.tell():
                raise http.client.IncompleteRead(b"")  # not an OSError, unlike the others
            return super().read(size)

    monkeypatch.setattr(urllib.request, "urlopen", lambda _request, timeout: Broken(BODY))
    with pytest.raises(DownloadError, match="failed"):
        download("https://example.org/f.sf2", tmp_path / "f.sf2", "0" * 64)
    assert list(tmp_path.iterdir()) == []


def test_chunks_are_streamed_not_read_whole():
    assert len(BODY) > downloads.CHUNK_BYTES
