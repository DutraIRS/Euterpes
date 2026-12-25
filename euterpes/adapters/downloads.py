"""Downloading a file the user asked for, checked against the SHA-256 it must have.

Used only for the free soundfonts Options offers and the LaTeX compiler of annotations, and
only when the user asks: nothing about the user is sent, only a plain request for the file. The
file is streamed to disk beside its target, hashed on the way and kept only when its hash is
right, so a broken or altered download never replaces anything and never fills the memory.
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from euterpes import __version__

if TYPE_CHECKING:  # imported where used, so that starting the program does not wait for it
    import urllib.request

log = logging.getLogger(__name__)

CHUNK_BYTES = 256 * 1024
TIMEOUT_SECONDS = 30.0
"""How long to wait for the server before giving up, between any two chunks."""


class DownloadError(OSError):
    """The file could not be downloaded, or was not the file expected."""


class DownloadCancelledError(DownloadError):
    """The user cancelled the download."""


def download(
    url: str,
    target: Path,
    sha256: str,
    progress: Callable[[int, int], None] | None = None,
    cancelled: Callable[[], bool] = lambda: False,
    timeout: float = TIMEOUT_SECONDS,
) -> Path:
    """Download ``url`` to ``target`` if its SHA-256 is ``sha256``. Returns the target.

    Args:
        url: The pinned address.
        target: Where the file goes; its folder must exist.
        sha256: The hash the file must have, in hexadecimal.
        progress: Called with the bytes received so far and the total (0 when unknown).
        cancelled: Asked between chunks; True stops the download.
        timeout: Seconds to wait for the server.

    Raises:
        DownloadCancelledError: If ``cancelled`` said so.
        DownloadError: If the server failed, the file's hash is wrong or it cannot be put in
            its place. Nothing is left behind.
    """
    import urllib.request
    from http.client import HTTPException

    partial = target.with_name(target.name + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": f"Euterpes/{__version__}"})
    try:
        if _fetch(request, partial, progress, cancelled, timeout) != sha256.lower():
            raise DownloadError("the file downloaded is not the one expected (its SHA-256 differs)")
        partial.replace(target)
    except DownloadError:
        raise
    except (OSError, HTTPException) as error:  # URLError, timeouts and disk errors are OSErrors
        raise DownloadError(f"the download failed: {getattr(error, 'reason', error)}") from error
    finally:
        partial.unlink(missing_ok=True)
    return target


def _fetch(
    request: urllib.request.Request,
    partial: Path,
    progress: Callable[[int, int], None] | None,
    cancelled: Callable[[], bool],
    timeout: float,
) -> str:
    """Stream the response into ``partial``; the SHA-256 of what came."""
    import urllib.request

    hasher = hashlib.sha256()
    with urllib.request.urlopen(request, timeout=timeout) as response, partial.open("wb") as out:
        total = int(response.headers.get("Content-Length") or 0)
        received = 0
        while chunk := response.read(CHUNK_BYTES):
            if cancelled():
                raise DownloadCancelledError("cancelled")
            out.write(chunk)
            hasher.update(chunk)
            received += len(chunk)
            if progress is not None:
                progress(received, total)
    return hasher.hexdigest()


__all__ = ["DownloadCancelledError", "DownloadError", "download"]
