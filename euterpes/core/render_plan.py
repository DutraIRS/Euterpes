"""The plan of a render: which stems a score needs, and what would make one stale.

ADR 8 makes the cache content-addressed: a stem's name is a hash of what its audio
depends on, so an edit that cannot be heard renders nothing again, and a change
re-renders only the stem that changed. This module computes those names and keeps
the byte bound of the cache folder. It is pure standard library: the plan knows
nothing about sound, only about notes and names.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from euterpes.core.metronome import Click
from euterpes.core.model import Score
from euterpes.core.playback import PlayedNote

ENGINE_VERSION = 2
"""Bumped whenever rendering itself changes, so old cache entries are never played."""

CACHE_LIMIT_BYTES = 500_000_000
"""The default bound of the stem cache, in bytes (ADR 8: 500 MB)."""

BUILTIN_SOUNDFONT = "builtin"
"""The soundfont identity used when no SoundFont file is set."""


def staff_notes(notes: Sequence[PlayedNote]) -> dict[int, tuple[PlayedNote, ...]]:
    """The performance grouped by staff, each staff's notes in playing order."""
    grouped: dict[int, list[PlayedNote]] = {}
    for note in notes:
        grouped.setdefault(note.staff, []).append(note)
    return {number: tuple(found) for number, found in sorted(grouped.items())}


def soundfont_identity(path: Path | None) -> str:
    """The soundfont part of a stem key: the file's path and content hash, or ``builtin``."""
    if path is None:
        return BUILTIN_SOUNDFONT
    found = path.stat()
    return f"{path.resolve()}:{_digest(path, found.st_size, found.st_mtime_ns)}"


@lru_cache(maxsize=4)
def _digest(path: Path, size: int, modified: int) -> str:
    """The hash of a file's content, read again only when its size or time changes."""
    with path.open("rb") as content:
        return hashlib.file_digest(content, "sha256").hexdigest()


def tempo_map_of(score: Score) -> tuple[tuple[str, str], ...]:
    """The tempo marks as text, so a tempo change changes every key.

    The play order is not part of it: a repeat or a cut shows up in the notes
    themselves, which are hashed apart. Only the tempo marks are hashed here, so an
    edit that lengthens one staff does not make the other staves' keys move.
    """
    return tuple((str(mark.position), repr(mark.per_minute)) for mark in score.tempos)


@dataclass(frozen=True, slots=True)
class StemJob:
    """One stem to render: the name of its audio, and the notes of its staff.

    The metronome's stem has clicks instead; the first of them, which a count-in puts
    before the music, is where it begins.
    """

    key: str
    notes: tuple[PlayedNote, ...] = ()
    clicks: tuple[Click, ...] = ()


@dataclass(frozen=True, slots=True)
class RenderSettings:
    """What every stem of a render shares.

    Attributes:
        soundfont: The soundfont identity (path and hash, or ``builtin``).
        tempo_percent: The playing tempo as per cent of the written one.
        sample_rate: Samples per second of the rendered audio.
        engine_version: The version of the rendering engine.
    """

    soundfont: str = BUILTIN_SOUNDFONT
    tempo_percent: float = 100.0
    sample_rate: int = 44100
    engine_version: int = ENGINE_VERSION


DEFAULT_RENDER = RenderSettings()
"""The built-in sound at the written tempo."""


def stem_key(
    notes: Sequence[PlayedNote],
    settings: RenderSettings = DEFAULT_RENDER,
    entering: Sequence[Sequence[float]] = (),
    instrument: str = "",
    tempo_map: Sequence[Sequence[object]] = (),
) -> str:
    """The hash that names a stem's audio (ADR 8, item 4).

    Args:
        notes: The staff's played notes, in performance seconds.
        settings: The sound, tempo, rate and engine the stem is rendered with.
        entering: The sounding state entering the stem's chunk (held notes, pedals).
            Empty in version 1, where a staff is one chunk; the argument stays so that
            chunking lands without a redesign.
        instrument: The staff's instrument label.
        tempo_map: The play order and tempo marks the times were computed from.

    Returns:
        A hex digest, safe as a file name.
    """
    payload = {
        "engine": settings.engine_version,
        "entering": [list(state) for state in entering],
        "instrument": instrument,
        "notes": [
            [
                note.start,
                note.end,
                note.pitch,
                note.velocity,
                note.staff,
                note.voice,
                note.program,  # not the event's number: an edit of another staff changes it
            ]
            for note in notes
        ],
        "rate": settings.sample_rate,
        "soundfont": settings.soundfont,
        "tempo_percent": settings.tempo_percent,
        "tempo_map": [list(part) for part in tempo_map],
    }
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def metronome_key(clicks: Sequence[Click], settings: RenderSettings = DEFAULT_RENDER) -> str:
    """The hash that names the metronome stem, which is a stem of its own (ADR 8, item 5)."""
    payload = {
        "clicks": [[click.time, click.accent] for click in clicks],
        "engine": settings.engine_version,
        "rate": settings.sample_rate,
        "tempo_percent": settings.tempo_percent,
    }
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class RenderPlan:
    """Which stems a score needs, each named by its key.

    Attributes:
        stems: One key per staff number.
        metronome: The key of the metronome stem, computed from the clicks (count-in
            included, so a change of count-in changes it).
    """

    stems: dict[int, str]
    metronome: str


def make_plan(
    score: Score,
    notes: Sequence[PlayedNote],
    clicks: Sequence[Click],
    settings: RenderSettings = DEFAULT_RENDER,
) -> RenderPlan:
    """The stems of a score as they sound now, with a key apiece.

    Args:
        score: The score the notes were computed from (for instruments and the tempo map).
        notes: The whole performance, as :func:`~euterpes.core.playback.performance` gives it.
        clicks: Every metronome click of the score, count-in included.
        settings: The sound, tempo, rate and engine the stems are rendered with.
    """
    instruments = {staff.number: staff.instrument for staff in score.staves}
    tempo_map = tempo_map_of(score)
    stems = {
        number: stem_key(
            found, settings, instrument=instruments.get(number, ""), tempo_map=tempo_map
        )
        for number, found in staff_notes(notes).items()
    }
    return RenderPlan(stems=stems, metronome=metronome_key(clicks, settings))


def discard(path: Path) -> None:
    """Delete a file of the cache if that can be done now.

    Windows refuses while somebody has it open, as the mixer may; the cache's bound
    deletes it another time.
    """
    with contextlib.suppress(OSError):
        path.unlink(missing_ok=True)


class CachePolicy:
    """The byte bound and the age order of the stem cache folder (ADR 8, item 4).

    Every stem on disk is a set of segment files whose names begin with its key, plus
    a small ``meta`` file. The age of each stem is kept in an index file inside the
    folder, so least-recently-used survives a restart. Stem keys are hex digests, so
    they are safe as file names.
    """

    INDEX_NAME = "index.json"
    """The file the age order is kept in, inside the cache folder."""

    def __init__(self, directory: Path, limit_bytes: int = CACHE_LIMIT_BYTES) -> None:
        """A policy for one cache folder, kept under ``limit_bytes`` bytes."""
        self._directory = directory
        self._limit = max(limit_bytes, 0)
        self._counter = 0
        self._uses: dict[str, int] = {}
        self._load()

    def keys(self) -> list[str]:
        """Every stem key with files in the folder, least recently used first."""
        found: set[str] = set()
        if self._directory.is_dir():
            for entry in self._directory.iterdir():
                key = self._key_of(entry.name)
                if key is not None:
                    found.add(key)
        return sorted(found, key=lambda key: self._uses.get(key, 0))

    def touch(self, key: str) -> None:
        """Mark a stem as used now, so it is evicted last."""
        self._load()  # the worker processes record their uses in the file too
        self._counter += 1
        self._uses[key] = self._counter
        self._save()

    def forget(self, key: str) -> None:
        """Delete a stem's files and its place in the age order."""
        if self._directory.is_dir():
            for entry in self._directory.iterdir():
                if self._key_of(entry.name) == key:
                    discard(entry)
        self._load()
        self._uses.pop(key, None)
        self._save()

    def clear(self) -> None:
        """Empty the folder: *render everything again* starts from here."""
        self._uses = {}
        self._counter = 0
        if self._directory.is_dir():
            for entry in self._directory.iterdir():
                discard(entry)

    def size(self, key: str) -> int:
        """The bytes a stem's files take on disk."""
        return sum(entry.stat().st_size for entry in self._files_of(key))

    def total_bytes(self) -> int:
        """The bytes every stem in the folder takes together."""
        return sum(self.size(key) for key in self.keys())

    def admit(self, key: str, incoming: int, protect: Iterable[str] = ()) -> list[str]:
        """Make room for ``incoming`` bytes, deleting the least recently used stems.

        Stems named in ``protect`` (and ``key`` itself) are never chosen. When nothing
        evictable fits the bound, the cache is allowed to exceed it.

        Returns:
            The keys evicted; their files are already gone.
        """
        keep = set(protect) | {key}
        sizes = self._sizes()
        total = sum(sizes.values())
        evicted: list[str] = []
        for candidate in sorted(sizes, key=lambda found: self._uses.get(found, 0)):
            if total + incoming <= self._limit:
                break
            if candidate in keep:
                continue
            self.forget(candidate)
            total -= sizes[candidate]
            evicted.append(candidate)
        return evicted

    def _sizes(self) -> dict[str, int]:
        """The bytes of each stem, from one look through the folder."""
        sizes: dict[str, int] = {}
        if self._directory.is_dir():
            with os.scandir(self._directory) as entries:
                for entry in entries:
                    key = self._key_of(entry.name)
                    if key is not None:
                        sizes[key] = sizes.get(key, 0) + entry.stat().st_size
        return sizes

    def _files_of(self, key: str) -> list[Path]:
        """The entries of the folder that belong to a stem key."""
        if not self._directory.is_dir():
            return []
        return [entry for entry in self._directory.iterdir() if self._key_of(entry.name) == key]

    @classmethod
    def _key_of(cls, name: str) -> str | None:
        """The stem key a folder entry belongs to, or None for one that belongs to none."""
        for suffix in (".meta.json", ".wav"):
            if name.endswith(suffix):
                return name[: -len(suffix)].rsplit(".", 1)[0] or None
        return None

    def _load(self) -> None:
        """Read the age order from the index file, tolerating a missing or damaged one."""
        try:
            state = json.loads((self._directory / self.INDEX_NAME).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        self._counter = int(state.get("counter", 0))
        self._uses = {key: int(age) for key, age in state.get("uses", {}).items()}

    def _save(self) -> None:
        """Write the age order to the index file; the folder is made if need be."""
        try:
            self._directory.mkdir(parents=True, exist_ok=True)
            state = {"counter": self._counter, "uses": self._uses}
            (self._directory / self.INDEX_NAME).write_text(json.dumps(state), encoding="utf-8")
        except OSError:
            pass
