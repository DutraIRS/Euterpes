"""Which version the Microsoft Store offers, as the website's build asks: never a failure."""

import io
import json
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from euterpes.adapters.updates import VERSION_URL
from tools import store_version

ROOT = Path(__file__).resolve().parents[1]
LIVE = "https://site.invalid/version.json"
PRODUCT = "9MXHPJLTHTWR"


@pytest.fixture(autouse=True)
def _listed(monkeypatch):
    """A Store listing, whatever euterpes.MS_STORE_URL holds (empty is a state it may be in)."""
    monkeypatch.setattr(
        store_version, "MS_STORE_URL", f"https://apps.microsoft.com/detail/{PRODUCT}"
    )


def _offering(*packages):
    """The display catalog's answer, cut down, listing these packages for the product."""
    return {
        "Products": [
            {
                "ProductId": PRODUCT,
                "ProductKind": "Application",
                "DisplaySkuAvailabilities": [
                    {
                        "Sku": {
                            "SkuId": "0010",
                            "SkuType": "full",
                            "Properties": {
                                "FulfillmentType": "WindowsUpdate",
                                "Packages": packages,
                            },
                        },
                        "Availabilities": [],
                    }
                ],
            }
        ]
    }


def _package(full_name):
    return {
        "Architectures": ["x64"],
        "PackageFormat": "Msix",
        "PackageFamilyName": "DutraIRS.Euterpes_abcdefghjkmnp",
        "PackageFullName": full_name,
    }


ANSWER = json.dumps(
    _offering(
        _package("DutraIRS.Euterpes_2.10.0.0_x64__abcdefghjkmnp"),
        _package("DutraIRS.Euterpes_2.9.1.0_x64__abcdefghjkmnp"),
    )
).encode()
"""Two packages: Euterpes 1.10.0 and 1.9.1."""


def _web(store: bytes | Exception, live: bytes | Exception = b"{}"):
    """A fetch that answers the catalog with *store* and any other address with *live*."""
    asked = []

    def fetch(url):
        asked.append(url)
        answer = store if url.startswith(store_version.CATALOG_URL) else live
        if isinstance(answer, Exception):
            raise answer
        return answer

    return fetch, asked


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


@pytest.mark.parametrize(
    ("package", "version"),
    [
        ("DutraIRS.Euterpes_2.2.2.0_x64__abcdefghjkmnp", "1.2.2"),
        ("DutraIRS.Euterpes_1.9.0.0_x64__abcdefghjkmnp", "0.9.0"),
        ("DutraIRS.Euterpes_2.0.0.0_neutral_~_abcdefghjkmnp", "1.0.0"),
        ("DutraIRS.Euterpes_2.2.2.7_x64__abcdefghjkmnp", "1.2.2"),  # the fourth is the Store's
        ("DutraIRS.Euterpes_0.9.0.0_x64__abcdefghjkmnp", None),  # no version comes before 0
        ("DutraIRS.Euterpes_2.10000.0.0_x64__abcdefghjkmnp", None),  # more digits than the app's
        ("DutraIRS.Euterpes_2.2.2_x64__abcdefghjkmnp", None),
        ("DutraIRS.Euterpes_2.2.x.0_x64__abcdefghjkmnp", None),
        ("Someone.Else_2.2.2.0_x64__abcdefghjkmnp", None),
        ("DutraIRS.Euterpes", None),
        (None, None),
        (2220, None),
    ],
)
def test_a_store_package_holds_the_program_version_one_lower(package, version):
    assert store_version.program_version(package) == version


def test_the_store_is_asked_of_euterpes_and_its_highest_version_read():
    fetch, asked = _web(ANSWER)
    assert store_version.offered_version(fetch) == "1.10.0"  # by number, not as text
    assert asked == [f"{store_version.CATALOG_URL}?bigIds={PRODUCT}&market=US&languages=en-us"]


def test_parts_of_another_shape_are_passed_over():
    catalog = _offering(None, "text", {}, {"PackageFullName": 7}, _package("DutraIRS.Euterpes"))
    skus = catalog["Products"][0]["DisplaySkuAvailabilities"]
    skus.insert(0, {"Sku": {"SkuType": "trial", "Properties": {"Packages": None}}})
    later = _package("DutraIRS.Euterpes_2.3.0.0_x64__abcdefghjkmnp")
    skus.append({"Sku": {"SkuType": "full", "Properties": {"Packages": [later]}}})
    fetch, _ = _web(json.dumps(catalog).encode())
    assert store_version.offered_version(fetch) == "1.3.0"


@pytest.mark.parametrize(
    "catalog",
    [
        {"Products": []},  # the answer for a product the catalog does not list
        {},
        [],
        None,
        "Products",
        {"Products": {}},
        {"Products": [None]},
        {"Products": [{"DisplaySkuAvailabilities": {}}]},
        {"Products": [{"DisplaySkuAvailabilities": [{"Sku": None}]}]},
        {"Products": [{"DisplaySkuAvailabilities": [{"Sku": {"Properties": []}}]}]},
        _offering(),
        _offering({"PackageFullName": None}, "DutraIRS.Euterpes_2.2.2.0_x64__x"),
        _offering(_package("Someone.Else_2.2.2.0_x64__abcdefghjkmnp")),
    ],
)
def test_an_answer_of_another_shape_is_no_version(catalog):
    fetch, _ = _web(json.dumps(catalog).encode())
    assert store_version.offered_version(fetch) is None


@pytest.mark.parametrize(
    "answer",
    [
        urllib.error.URLError("offline"),
        urllib.error.HTTPError(store_version.CATALOG_URL, 503, "Unavailable", {}, None),
        TimeoutError(),
        OSError("blocked"),
        b"",
        b"not json",
        b"\xff\xfe\x00",
        pytest.param(ANSWER + b" " * store_version.MAX_RESPONSE_BYTES, id="too long"),
    ],
)
def test_any_failure_is_no_version(answer):
    fetch, _ = _web(answer)
    assert store_version.offered_version(fetch) is None


def test_without_a_store_listing_nothing_is_asked(monkeypatch):
    monkeypatch.setattr(store_version, "MS_STORE_URL", "")
    fetch, asked = _web(ANSWER)
    assert store_version.offered_version(fetch) is None
    assert asked == []


def test_the_request_says_nothing_but_who_asks_and_is_short_and_capped(monkeypatch):
    seen = []

    def fake_urlopen(request, timeout):
        seen.append((request.full_url, dict(request.header_items()), timeout))
        return _Response(b"x" * (store_version.MAX_RESPONSE_BYTES + 100))

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    assert len(store_version.read(LIVE)) == store_version.MAX_RESPONSE_BYTES + 1
    url, headers, timeout = seen[0]
    assert url == LIVE and timeout <= 30
    assert headers == {"User-agent": "Euterpes-site-build", "Accept": "application/json"}

    def offline(request, timeout):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(urllib.request, "urlopen", offline)
    assert store_version.offered_version() is None


@pytest.mark.parametrize(
    ("live", "changed", "done"),
    [
        (b'{"version": "1.10.0", "windows": "1.10.0"}', "false", "true"),  # all is told
        (b'{"version": "1.10.1", "windows": "1.10.0"}', "false", "false"),  # 1.10.1 not certified
        (b'{"version": "1.10.0", "windows": "1.9.1"}', "true", "false"),  # certified, not told
        (b'{"version": "1.10.1", "windows": "1.9.1"}', "true", "false"),
        (b'{"version": "1.10.1"}', "true", "false"),  # built without the Store's answer
        (b'{"windows": "1.10.0"}', "false", "false"),  # no release to compare with
        (b"[]", "true", "false"),
        (b"<!DOCTYPE html>", "true", "false"),
        (urllib.error.URLError("offline"), "true", "false"),
    ],
)
def test_changed_says_whether_the_site_lacks_the_stores_version_and_done_whether_all_is_told(
    capsys, live, changed, done
):
    fetch, asked = _web(ANSWER, live)
    assert store_version.main(["--changed", LIVE], fetch) == 0
    assert capsys.readouterr().out == f"changed={changed}\ndone={done}\n"
    assert asked[1:] == [LIVE]


def test_a_store_that_cannot_be_read_changes_nothing_and_is_not_done(capsys):
    fetch, asked = _web(urllib.error.URLError("offline"))
    assert store_version.main(["--changed", LIVE], fetch) == 0
    assert capsys.readouterr().out == "changed=false\ndone=false\n"
    assert LIVE not in asked  # nor is the live file asked for


def test_changed_compares_with_the_file_the_program_reads_unless_told_another(capsys):
    fetch, asked = _web(ANSWER, b'{"windows": "1.10.0"}')
    assert store_version.main(["--changed"], fetch) == 0
    assert capsys.readouterr().out == "changed=false\ndone=false\n"
    assert asked[-1] == VERSION_URL


def test_the_store_check_acts_on_each_line_the_tool_prints(capsys):
    workflow = (ROOT / ".github" / "workflows" / "store-check.yml").read_text(encoding="utf-8")
    fetch, _ = _web(ANSWER, b'{"version": "1.10.0", "windows": "1.10.0"}')
    store_version.main(["--changed", LIVE], fetch)
    names = [line.partition("=")[0] for line in capsys.readouterr().out.splitlines()]
    assert names == ["changed", "done"]
    for name in names:
        assert f"if: steps.store.outputs.{name} == 'true'" in workflow


def test_alone_it_prints_the_version_the_store_offers(capsys):
    fetch, _ = _web(ANSWER)
    assert store_version.main([], fetch) == 0
    assert capsys.readouterr().out == "1.10.0\n"
    fetch, _ = _web(OSError("offline"))
    assert store_version.main([], fetch) == 1
    assert capsys.readouterr().out == ""


def test_packages_are_read_as_packaging_names_and_numbers_them():
    script = (ROOT / "packaging" / "make_msix.ps1").read_text(encoding="utf-8")
    assert f'$identity = "{store_version.IDENTITY}"' in script
    assert '"{0}.{1}.{2}.0" -f ([int]$parts[0] + 1), $parts[1], $parts[2]' in script
