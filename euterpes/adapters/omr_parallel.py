"""How many readers share a scanned score's pages, and what they say as one.

Reading a page of a scan takes a minute, most of it on one core, and a score is many pages: so
:class:`~euterpes.adapters.omr.HomrEngine` starts several workers (``euterpes.omr_worker --part``),
each of which takes the next page nobody has taken, and joins what they wrote afterwards. Each
worker tells its progress in a file of its own; :func:`merged` makes one account of them.
"""

from __future__ import annotations

import ctypes
import os
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

WORKERS_VARIABLE = "EUTERPES_OMR_WORKERS"
"""What sets how many workers read at once: ``1`` for one, as before."""

MAX_WORKERS = 4
"""The most workers started without being asked: past it the models' memory is not worth it."""

WORKER_MEMORY = 1_800_000_000
"""What a worker may take of the computer's free memory, in bytes (one takes about 1.1 GB)."""

PAGE_LINE = "page "
"""How a worker's line begins that gives how far it is in a page: ``page NUMBER SHARE``."""


def free_memory() -> int | None:
    """The bytes of memory programs can still take on this computer, or None when unknown."""
    if sys.platform == "win32":
        return _windows_free_memory()
    try:
        with open("/proc/meminfo", encoding="ascii") as meminfo:
            for line in meminfo:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def _windows_free_memory() -> int | None:
    """:func:`free_memory` on Windows."""

    class Status(ctypes.Structure):
        _fields_ = [
            ("length", ctypes.c_ulong),
            ("load", ctypes.c_ulong),
            ("total", ctypes.c_ulonglong),
            ("free", ctypes.c_ulonglong),
            ("page_total", ctypes.c_ulonglong),
            ("page_free", ctypes.c_ulonglong),
            ("virtual_total", ctypes.c_ulonglong),
            ("virtual_free", ctypes.c_ulonglong),
            ("extended", ctypes.c_ulonglong),
        ]

    status = Status()
    status.length = ctypes.sizeof(Status)
    try:
        ok = ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))  # type: ignore[attr-defined,unused-ignore]
    except (AttributeError, OSError):
        return None
    return int(status.free) if ok else None


def worker_count(
    pages: int,
    environment: Mapping[str, str] | None = None,
    cpus: int | None = None,
    memory: int | None = None,
) -> int:
    """How many workers should read ``pages`` pages: at least 1, never more than the pages.

    ``EUTERPES_OMR_WORKERS`` names the number when it is a positive whole one. Otherwise half
    the processors (they are mostly two threads of one core), at most :data:`MAX_WORKERS`,
    and as many as the free memory holds; the phone reads in its own process, one page at a time.
    """
    environment = os.environ if environment is None else environment
    try:
        asked = int(environment.get(WORKERS_VARIABLE, ""))
    except ValueError:
        asked = 0
    if asked > 0:
        return max(1, min(asked, pages))
    if hasattr(sys, "getandroidapilevel"):
        return 1
    cpus = os.cpu_count() or 1 if cpus is None else cpus
    memory = free_memory() if memory is None else memory
    count = min(MAX_WORKERS, cpus // 2)
    if memory is not None:
        count = min(count, memory // WORKER_MEMORY)
    return max(1, min(count, pages))


def threads_each(workers: int, cpus: int | None = None) -> int:
    """How many threads each model session of a worker gets, so that all fill the cores."""
    cpus = os.cpu_count() or 1 if cpus is None else cpus
    return max(1, cpus // 2 // workers)


def merged(progress_files: Sequence[Path], pages: int) -> tuple[list[str], float]:
    """What the workers said, and how far they are, as one.

    Returns their lines, the file's own order within each file and the files in order, without
    the lines of progress; and the share of the ``pages`` read, from 0 to 1.
    """
    lines, shares = _told(progress_files)
    return lines, min(sum(shares.values()) / max(pages, 1), 1.0)


def unfinished(progress_files: Sequence[Path], pages: int) -> list[int]:
    """The numbers of the pages, from 0, that no worker came to the end of."""
    shares = _told(progress_files)[1]
    return [page for page in range(pages) if shares.get(page, 0.0) < 1]


def _told(progress_files: Sequence[Path]) -> tuple[list[str], dict[int, float]]:
    """The workers' lines but those of progress, and the share of each page that is read."""
    shares: dict[int, float] = {}
    lines: list[str] = []
    for file in progress_files:
        try:
            said = file.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in said:
            if not line.startswith(PAGE_LINE):
                lines.append(line)
                continue
            try:
                _word, page, share = line.split()
                shares[int(page)] = max(shares.get(int(page), 0.0), float(share))
            except ValueError:
                continue
    return lines, shares
