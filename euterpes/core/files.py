"""Writing a file so that it is never left half written."""

from __future__ import annotations

import os
import shutil
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

_NEW_FILE = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)


@contextmanager
def replacing(path: Path, ending: str = "") -> Iterator[Path]:
    """A name beside ``path`` to write a file under, which then takes its place.

    When the block ends in an error the old file stays as it was. ``ending`` ends the name, for
    a program that goes by it. A link keeps pointing where it did.

    Raises:
        OSError: If the file cannot take the old one's place.
    """
    target = path.resolve() if path.is_symlink() else path
    part = target.with_name(f"{target.name}.{uuid.uuid4().hex[:8]}.part{ending}")
    try:
        yield part
        if target.exists():
            shutil.copymode(target, part)
        os.replace(part, target)
    finally:
        part.unlink(missing_ok=True)


def write_safely(path: Path, text: str) -> None:
    """Write ``text`` to a file, whole or not at all, as UTF-8 and with its line endings kept.

    A full disk, a crash or a power cut leaves the old file as it was.

    Raises:
        OSError: If the file cannot be written; the old one is then untouched.
    """
    with replacing(path) as part:
        handle = os.open(part, _NEW_FILE, 0o666)  # the usual permissions, less the user's mask
        with os.fdopen(handle, "wb") as out:
            out.write(text.encode("utf-8"))
            out.flush()
            os.fsync(out.fileno())
