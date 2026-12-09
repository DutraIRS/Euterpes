"""Check the project website for a newer Euterpes release.

The request contains only the public version file. Network failures are silent so an
offline connection never interrupts score editing.

Where Download opens the Microsoft Store (Windows), the release told of is the one the Store
offers: the version file's "windows", which the website's build asks the Store for
(tools/store_version.py). The Store offers a release only once it has certified it, hours to
days after the website tells of it, and without "windows" there is no notice.
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from euterpes import DEB_URL, HOMEPAGE_URL, MS_STORE_URL, SNAP_URL, __version__

log = logging.getLogger(__name__)

VERSION_URL = HOMEPAGE_URL + "version.json"
DOWNLOAD_PAGE = HOMEPAGE_URL + "#download"
"""The website's list of every way to get Euterpes."""
DEB_FOLDER = Path("/usr/lib/Euterpes")
"""Where the .deb puts the program (packaging/build-linux.sh)."""
MAX_RESPONSE_BYTES = 16 * 1024
TIMEOUT_SECONDS = 8.0
MAX_SUMMARY = 240
"""The most characters of the sentence on what is new: more than that is not one sentence."""
_VERSION_RE = re.compile(r"^\d{1,4}(?:\.\d{1,4}){1,3}$")


@dataclass(frozen=True, slots=True)
class Update:
    """A release the website tells of.

    Attributes:
        version: Its number.
        summary: One sentence on what is new in it, by interface language code; may be empty.
    """

    version: str
    summary: Mapping[str, str] = field(default_factory=dict)


def parse_version(text: object) -> tuple[int, ...] | None:
    """Return numeric components for a plain release number, or None if invalid."""
    if not isinstance(text, str) or not _VERSION_RE.fullmatch(text.strip()):
        return None
    parts = [int(part) for part in text.strip().split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def is_newer(candidate: str, current: str = __version__) -> bool:
    """Whether candidate is a valid release newer than current."""
    new, old = parse_version(candidate), parse_version(current)
    return new is not None and old is not None and new > old


def latest_release(timeout: float = TIMEOUT_SECONDS) -> Update | None:
    """Read the release the website tells of, or return None on any failure.

    Where Download opens the Microsoft Store (see download_url), the release is the one the
    Store offers, the file's "windows", and there is none without it. The sentence on what is
    new is about "version", so it goes with the Store's release only when the two are the same.
    """
    import urllib.request  # here, so that starting the program does not wait for it

    request = urllib.request.Request(
        VERSION_URL,
        headers={"User-Agent": f"Euterpes/{__version__}", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            data = response.read(MAX_RESPONSE_BYTES + 1)
        if len(data) > MAX_RESPONSE_BYTES:
            return None
        payload = json.loads(data.decode("utf-8"))
    except Exception as error:
        log.info("Update check skipped: %s", type(error).__name__)
        return None
    if not isinstance(payload, dict):
        return None
    version = payload.get("windows" if download_url() == MS_STORE_URL else "version")
    found = parse_version(version)
    if not isinstance(version, str) or found is None:
        return None
    newest = found == parse_version(payload.get("version"))
    return Update(version.strip(), _sentences(payload.get("summary")) if newest else {})


def _sentences(value: object) -> dict[str, str]:
    """The summaries fit to show: each one short line of plain, printable characters."""
    if not isinstance(value, dict):
        return {}
    found = {}
    for language, sentence in value.items():
        if isinstance(sentence, str):
            line = "".join(c for c in " ".join(sentence.split()) if c.isprintable())
            if 0 < len(line) <= MAX_SUMMARY:
                found[str(language)] = line
    return found


def download_url() -> str:
    """Where this copy of Euterpes gets a newer version: its store or its kind of package.

    A snap goes to the Snap Store, the .deb to the newest .deb, and Windows to the Microsoft
    Store. Other copies, and Windows while the Store has no listing, go to the website.
    """
    if os.environ.get("SNAP_NAME") == "euterpes":  # not SNAP: another snap's terminal sets that
        return SNAP_URL
    if sys.platform == "win32":
        return MS_STORE_URL or DOWNLOAD_PAGE
    if sys.platform == "linux" and Path(sys.executable).parent == DEB_FOLDER:
        return DEB_URL
    return DOWNLOAD_PAGE


def available_update() -> Update | None:
    """The newer release available on the website, or None."""
    release = latest_release()
    return release if release is not None and is_newer(release.version) else None
