"""Quiet version-file checks used by the desktop update notice."""

import io
import json
import urllib.error
import urllib.request

import pytest

from euterpes.adapters import updates


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


@pytest.fixture(autouse=True)
def _no_store(monkeypatch):
    """Download goes to the website, whatever system the tests run on, unless a test says not."""
    monkeypatch.setattr(updates, "MS_STORE_URL", "")


def _serve(monkeypatch, body: bytes | Exception):
    seen = []

    def fake_urlopen(request, timeout):
        seen.append((request.full_url, request.get_header("User-agent"), timeout))
        if isinstance(body, Exception):
            raise body
        return _Response(body)

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return seen


def _platform(monkeypatch, platform: str, store: str = "https://store"):
    monkeypatch.setattr(updates.sys, "platform", platform)
    monkeypatch.setattr(updates, "MS_STORE_URL", store)
    monkeypatch.delenv("SNAP_NAME", raising=False)


RELEASED = {"version": "99.0.1", "windows": "99.0.0", "summary": {"en": "Faster."}}
"""The website's version file a while after a release, before the Store has certified it."""


def test_versions_compare_numerically():
    assert updates.parse_version("1.10.0") == (1, 10)
    assert updates.parse_version("1.2") == updates.parse_version("1.2.0")
    for bad in ("1.0.0-beta", "v1.0", "", "1..2", None, 7):
        assert updates.parse_version(bad) is None
    assert updates.is_newer("1.10.0", "1.9.3")
    assert not updates.is_newer("1.0", "1.0.0")
    assert not updates.is_newer("0.9.9", "1.0.0")


def test_reads_version_from_the_project_website(monkeypatch):
    body = json.dumps({"name": "Euterpes", "version": "1.4.2"}).encode()
    seen = _serve(monkeypatch, body)
    assert updates.latest_release() == updates.Update("1.4.2")
    url, agent, timeout = seen[0]
    assert url == updates.VERSION_URL and url.startswith("https://")
    assert agent.startswith("Euterpes/") and timeout <= 10


def test_the_summary_is_read_as_plain_short_lines(monkeypatch):
    summary = {
        "en": "  Faster,\nand‮ fixed.\x07 ",
        "fr": "Plus rapide.",
        "de": "x" * (updates.MAX_SUMMARY + 1),
        "es": 7,
        "it": "   ",
    }
    _serve(monkeypatch, json.dumps({"version": "9.0.0", "summary": summary}).encode())
    found = updates.latest_release()
    assert found.summary == {"en": "Faster, and fixed.", "fr": "Plus rapide."}


@pytest.mark.parametrize("summary", [None, "one sentence", ["a"], 3])
def test_a_summary_of_another_shape_is_left_out(monkeypatch, summary):
    _serve(monkeypatch, json.dumps({"version": "9.0.0", "summary": summary}).encode())
    assert updates.latest_release() == updates.Update("9.0.0")


@pytest.mark.parametrize(
    "body",
    [
        urllib.error.URLError("offline"),
        TimeoutError(),
        OSError("blocked"),
        b"not json",
        b"[]",
        json.dumps({"version": "2.0.0-rc1"}).encode(),
        json.dumps({"version": 2}).encode(),
        json.dumps({"version": "9.9.9", "pad": "x" * updates.MAX_RESPONSE_BYTES}).encode(),
    ],
)
def test_any_failure_is_silent(monkeypatch, body):
    _serve(monkeypatch, body)
    assert updates.latest_release() is None
    assert updates.available_update() is None


@pytest.mark.parametrize(
    ("platform", "executable", "snap", "store", "expected"),
    [
        ("linux", "/snap/euterpes/1/bin/python3", "euterpes", "", updates.SNAP_URL),
        ("linux", "/usr/lib/Euterpes/Euterpes", None, "", updates.DEB_URL),
        ("linux", "/home/me/Euterpes/Euterpes", None, "", updates.DOWNLOAD_PAGE),
        ("linux", "/usr/lib/Euterpes/Euterpes", "code", "", updates.DEB_URL),  # a snap's shell
        ("win32", r"C:\Program Files\Euterpes\Euterpes.exe", None, "", updates.DOWNLOAD_PAGE),
        ("win32", r"C:\Euterpes\Euterpes.exe", None, "https://store", "https://store"),
    ],
)
def test_a_newer_version_is_fetched_where_this_copy_came_from(
    monkeypatch, platform, executable, snap, store, expected
):
    monkeypatch.setattr(updates.sys, "platform", platform)
    monkeypatch.setattr(updates.sys, "executable", executable)
    monkeypatch.setattr(updates, "MS_STORE_URL", store)
    monkeypatch.delenv("SNAP_NAME", raising=False)
    if snap:
        monkeypatch.setenv("SNAP_NAME", snap)
    found = updates.download_url()
    assert found == expected
    assert found == updates.DEB_URL or "/releases" not in found  # never the unsigned installer


def test_windows_tells_of_the_version_the_store_offers(monkeypatch):
    _platform(monkeypatch, "win32")
    _serve(monkeypatch, json.dumps(RELEASED).encode())
    assert updates.latest_release() == updates.Update("99.0.0")  # the sentence is on 99.0.1
    assert updates.available_update() == updates.Update("99.0.0")


@pytest.mark.parametrize("windows", ["99.0.1", "99.0.1.0"])
def test_the_sentence_goes_with_the_stores_version_once_it_is_the_newest(monkeypatch, windows):
    _platform(monkeypatch, "win32")
    _serve(monkeypatch, json.dumps(RELEASED | {"windows": windows}).encode())
    assert updates.latest_release() == updates.Update(windows, {"en": "Faster."})


@pytest.mark.parametrize(
    "windows",
    [{}, {"windows": None}, {"windows": ""}, {"windows": "99.0.0-rc1"}, {"windows": 99}],
)
def test_without_the_stores_version_windows_tells_of_none(monkeypatch, windows):
    _platform(monkeypatch, "win32")
    _serve(monkeypatch, json.dumps({"version": "99.0.1"} | windows).encode())
    assert updates.latest_release() is None
    assert updates.available_update() is None


@pytest.mark.parametrize(("platform", "store"), [("linux", "https://store"), ("win32", "")])
def test_elsewhere_the_newest_version_is_told_of(monkeypatch, platform, store):
    _platform(monkeypatch, platform, store)  # Linux, and Windows while the Store has no listing
    _serve(monkeypatch, json.dumps(RELEASED).encode())
    assert updates.latest_release() == updates.Update("99.0.1", {"en": "Faster."})


def test_only_a_newer_release_is_an_update(monkeypatch):
    newer = updates.Update("99.0.0")
    monkeypatch.setattr(updates, "latest_release", lambda: newer)
    assert updates.available_update() == newer
    same = updates.Update(updates.__version__)
    monkeypatch.setattr(updates, "latest_release", lambda: same)
    assert updates.available_update() is None
