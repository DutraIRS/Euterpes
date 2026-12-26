"""Ask the Microsoft Store which version of Euterpes it offers.

On Windows the update notice's Download opens the Microsoft Store, which offers a release only
once it has certified it: hours to three business days after the release. So the website's
build (``tools/build_site.py --store``) asks the Store's public display catalog which version
it offers, and writes it into version.json as "windows", which Windows copies compare
themselves with. The users' computers ask nothing new: only the build asks the Store.

The display catalog is not documented, so any failure (no network, an HTTP error, an answer of
another shape) gives no version rather than an exception: Windows copies then show no notice.

    python tools/store_version.py              # the version the Store offers
    python tools/store_version.py --changed    # changed=true|false and done=true|false

``--changed`` is the hourly Store check (.github/workflows/store-check.yml), which a release
turns on. It prints two lines for ``$GITHUB_OUTPUT``. changed=true: the Store offers a version
other than the "windows" of the live version.json (the website's, or the one at the address
given), and the check runs the Pages workflow. A live file that cannot be read, or has no
"windows", counts as another; a Store that cannot be read, as no change. done=true: the Store
offers the newest release and the live file tells Windows copies of it ("windows" and "version"
are both what the Store offers), so nothing is left to wait for, and the check turns itself off
until the next release turns it on.

Only the standard library and the euterpes package's names, which import nothing: the check
installs nothing.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from euterpes import HOMEPAGE_URL, MS_STORE_URL  # noqa: E402

CATALOG_URL = "https://displaycatalog.mp.microsoft.com/v7.0/products"
"""The Store's display catalog: what it offers of a product, by the product's id."""
IDENTITY = "DutraIRS.Euterpes"
"""The name of Euterpes' Store package (packaging/make_msix.ps1)."""
SITE_VERSION_URL = HOMEPAGE_URL + "version.json"
USER_AGENT = "Euterpes-site-build"
TIMEOUT_SECONDS = 20.0
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
"""Far more than the catalog says of one product in one language."""
_PACKAGE_VERSION = re.compile(r"(\d{1,4})\.(\d{1,4})\.(\d{1,4})\.\d{1,5}", re.ASCII)
"""A package's four numbers; the program's three may have four digits each, as the app reads."""

Fetch = Callable[[str], bytes]
"""A GET: the body at an address, at most MAX_RESPONSE_BYTES and one byte more."""


def read(url: str) -> bytes:
    """GET url: its body, at most MAX_RESPONSE_BYTES and one byte more; urllib's errors pass."""
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        data: bytes = response.read(MAX_RESPONSE_BYTES + 1)
    return data


def product_id(store_url: str) -> str:
    """The Store's id of a product: the last part of its listing's address; empty for none."""
    return urllib.parse.urlsplit(store_url).path.rstrip("/").rpartition("/")[2]


def program_version(package: object) -> str | None:
    """The version of Euterpes a Store package holds, by its full name; None if it holds none.

    A full name is ``<name>_<version>_<architecture>_<resource id>_<publisher id>``, such as
    ``DutraIRS.Euterpes_2.2.2.0_x64__<publisher id>``. The package's version counts the first
    number one higher than the program's, as the Store takes no package whose first number is 0
    (packaging/make_msix.ps1): package 2.2.2.0 is Euterpes 1.2.2. The fourth number is the
    Store's.
    """
    if not isinstance(package, str):
        return None
    name, _, rest = package.partition("_")
    match = _PACKAGE_VERSION.fullmatch(rest.partition("_")[0])
    if name != IDENTITY or match is None or int(match[1]) < 1:
        return None
    return f"{int(match[1]) - 1}.{int(match[2])}.{int(match[3])}"


def package_names(catalog: object) -> list[object]:
    """The full names of the packages the catalog's answer lists for its first product."""
    products = _list(catalog, "Products")
    names: list[object] = []
    for availability in _list(products[0] if products else None, "DisplaySkuAvailabilities"):
        properties = _member(_member(availability, "Sku"), "Properties")
        names += [_member(package, "PackageFullName") for package in _list(properties, "Packages")]
    return names


def highest_version(catalog: object) -> str | None:
    """The highest version of Euterpes among the packages of the catalog's answer, or None."""
    found = [v for v in map(program_version, package_names(catalog)) if v is not None]
    return max(found, key=lambda v: tuple(int(n) for n in v.split(".")), default=None)


def offered_version(fetch: Fetch = read) -> str | None:
    """The version of Euterpes the Microsoft Store offers, or None if it cannot be told."""
    product = product_id(MS_STORE_URL)
    if not product:
        return None
    query = urllib.parse.urlencode({"bigIds": product, "market": "US", "languages": "en-us"})
    return highest_version(_document(f"{CATALOG_URL}?{query}", fetch))


def changed(offered: str | None, live: object) -> bool:
    """Whether the Store offers a version, other than the "windows" of the live version.json."""
    return offered is not None and _member(live, "windows") != offered


def done(offered: str | None, live: object) -> bool:
    """Whether the Store offers the newest release and the live version.json tells Windows so."""
    return offered is not None and _member(live, "windows") == offered == _member(live, "version")


def main(argv: Sequence[str] | None = None, fetch: Fetch = read) -> int:
    """Print the version the Store offers, or with --changed what the site still lacks of it."""
    parser = argparse.ArgumentParser(
        description="Ask the Microsoft Store which version of Euterpes it offers."
    )
    parser.add_argument(
        "--changed",
        nargs="?",
        const=SITE_VERSION_URL,
        metavar="URL",
        help='print changed=true if the Store offers a version other than the "windows" of the '
        "version.json at URL (by default the website's), and done=true if that file tells "
        "Windows of it and no release is newer",
    )
    args = parser.parse_args(argv)
    offered = offered_version(fetch)
    if args.changed is not None:
        live = None if offered is None else _document(args.changed, fetch)
        told, newest = _member(live, "windows"), _member(live, "version")
        note = (
            f'offers {offered}; the live "windows" is {told} and "version" is {newest}'
            if offered
            else "did not answer"
        )
        print(f"The Microsoft Store {note}.", file=sys.stderr)  # for the workflow's log
        print(f"changed={str(changed(offered, live)).lower()}")
        print(f"done={str(done(offered, live)).lower()}")
        return 0
    if offered is None:
        print("The Microsoft Store's version could not be read.", file=sys.stderr)
        return 1
    print(offered)
    return 0


def _document(url: str, fetch: Fetch) -> object:
    """The JSON document at url; None if it cannot be read, is too long or is not JSON."""
    try:
        body = fetch(url)
        return json.loads(body) if len(body) <= MAX_RESPONSE_BYTES else None
    except Exception:  # an undocumented service, and the network: any failure is no answer
        return None


def _member(value: object, key: str) -> object:
    """value[key] if value is a JSON object that has it, else None."""
    return value.get(key) if isinstance(value, dict) else None


def _list(value: object, key: str) -> list[object]:
    """value[key] if it is a JSON list, else an empty list."""
    found = _member(value, key)
    return found if isinstance(found, list) else []


if __name__ == "__main__":
    sys.exit(main())
