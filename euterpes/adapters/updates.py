"""Check the project website for a newer Euterpes release.

The request contains only the public version file. Network failures are silent so an
offline connection never interrupts score editing.
"""

from __future__ import annotations

import json
import logging
import re
import urllib.request

from euterpes import HOMEPAGE_URL, __version__

log = logging.getLogger(__name__)

VERSION_URL = HOMEPAGE_URL + "version.json"
MAX_RESPONSE_BYTES = 16 * 1024
TIMEOUT_SECONDS = 8.0
_VERSION_RE = re.compile(r"^\d{1,4}(?:\.\d{1,4}){1,3}$")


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


def latest_version(timeout: float = TIMEOUT_SECONDS) -> str | None:
    """Read a valid version from the website, or return None on any failure."""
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
    version = payload.get("version") if isinstance(payload, dict) else None
    if isinstance(version, str) and parse_version(version) is not None:
        return version.strip()
    return None


def available_update() -> str | None:
    """The newer version available on the website, or None."""
    version = latest_version()
    return version if version is not None and is_newer(version) else None
