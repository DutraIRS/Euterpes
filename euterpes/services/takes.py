"""Recording practice runs and keeping them.

:class:`TakeRecorder` listens to the player, the practice service and the microphone while a run
goes on. :class:`TakeStore` keeps each take in a folder of its own, under a folder for the piece:
``take.json`` and, when the microphone was the input, ``microphone.wav``. Nothing is recorded
unless you ask for it, and nothing leaves this computer.
"""

from __future__ import annotations

import json
import logging
import re
import shutil
import tempfile
import threading
import wave
from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from euterpes.core import take as takes
from euterpes.core.library import DEVICES
from euterpes.core.practice import Judgement
from euterpes.services.listening import Listener
from euterpes.services.player import Player
from euterpes.services.practice import Practice

log = logging.getLogger(__name__)

TAKE_FILE = "take.json"
MICROPHONE_FILE = "microphone.wav"

SECONDS_LIMIT = 30 * 60.0
"""A take stops growing after half an hour: memory and the disk never fill without bound."""

EVENT_LIMIT = 100_000
"""The most sounds, keys or marks a take keeps."""

TRACK_STEP = 0.03
"""The shortest time between two samples of where the music is, in seconds."""


@dataclass(frozen=True, slots=True)
class RunInfo:
    """What is being practiced, written into the take.

    Attributes:
        title: The piece's title.
        created: When the run starts, as ``2026-11-26 18:30:05``.
        score: The score's text.
        staves: The staves the player plays.
        mode: ``wait`` or ``tempo``.
        delay: How late the input reaches the program, in seconds.
        microphone: Whether the microphone's sound is to be kept.
    """

    title: str
    created: str
    score: str
    staves: tuple[int, ...]
    mode: str
    delay: float = 0.0
    microphone: bool = False


@dataclass(frozen=True, slots=True)
class Kept:
    """A take as a list of them shows it; the take itself may hold megabytes.

    Attributes:
        folder: Where it is kept.
        name: The name you gave it, or the piece's title.
        created: When the run started.
        duration: How long it lasted, in seconds.
    """

    folder: Path
    name: str
    created: str
    duration: float


class TakeStore:
    """The takes kept in a folder, a folder for each piece and one inside it for each take."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._known: dict[tuple[Path, int, int], Kept] = {}
        """What was listed last, by the take's file, its time and its size."""

    def kept(self) -> list[Kept]:
        """Every take there is, the newest first.

        Reading them all takes seconds once there are many, so one is read again only when its
        file has changed.
        """
        found = {}
        for file in self.root.glob(f"*/*/{TAKE_FILE}"):
            try:
                there = file.stat()
                key = (file, there.st_mtime_ns, there.st_size)
                found[key] = self._known.get(key) or self._about(file.parent)
            except (OSError, ValueError, KeyError, TypeError):
                log.warning("Could not read the take in %s", file.parent, exc_info=True)
        self._known = found
        return sorted(found.values(), key=lambda take: take.created, reverse=True)

    @staticmethod
    def _about(folder: Path) -> Kept:
        """What the list shows of the take in a folder, without what was played in it."""
        data = json.loads((folder / TAKE_FILE).read_text(encoding="utf-8"))
        if data["format"] != takes.FORMAT:
            raise ValueError("this take was written by another version of the program")
        name = str(data.get("name") or data["title"])
        return Kept(folder, name, str(data["created"]), float(data["duration"]))

    def load(self, folder: Path) -> takes.Take:
        """The take kept in a folder.

        Raises:
            OSError: If it cannot be read.
            ValueError: If it is not a take.
        """
        return takes.from_data(json.loads((folder / TAKE_FILE).read_text(encoding="utf-8")))

    def save(self, take: takes.Take, microphone: Path | None = None) -> Path:
        """Keep a take, moving its microphone recording beside it. Returns its folder.

        Raises:
            OSError: If it cannot be written.
        """
        piece = self.root / safe_name(take.title)
        stem = safe_name(take.created.replace(":", "."))
        folder, number = piece / stem, 1
        while folder.exists():
            number += 1
            folder = piece / f"{stem} ({number})"
        folder.mkdir(parents=True)
        self._write(folder, take)
        if microphone is not None:
            shutil.move(microphone, folder / MICROPHONE_FILE)
        return folder

    def rename(self, folder: Path, name: str) -> None:
        """Give a take a name of one's own.

        Raises:
            OSError: If it cannot be written.
            ValueError: If it is not a take.
        """
        self._write(folder, replace(self.load(folder), name=name.strip()))

    def delete(self, folder: Path) -> None:
        """Delete a take, and its piece's folder once that holds nothing else.

        Raises:
            OSError: If it cannot be deleted.
            ValueError: If the folder is not one of this store's takes.
        """
        if folder.parent.parent != self.root or not (folder / TAKE_FILE).is_file():
            raise ValueError(f"not a take of this store: {folder}")
        shutil.rmtree(folder)
        if not any(folder.parent.iterdir()):
            folder.parent.rmdir()

    @staticmethod
    def microphone(folder: Path) -> Path | None:
        """The take's microphone recording, or None if it has none."""
        file = folder / MICROPHONE_FILE
        return file if file.is_file() else None

    @staticmethod
    def _write(folder: Path, take: takes.Take) -> None:
        part = folder / f"{TAKE_FILE}.part"
        part.write_text(json.dumps(takes.to_data(take), ensure_ascii=False), encoding="utf-8")
        part.replace(folder / TAKE_FILE)


def safe_name(text: str) -> str:
    """Words as a file or folder name that every system accepts."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", text)
    # Windows takes an ending space or dot off a name it makes, and then does not find it.
    cleaned = " ".join(cleaned.split()).strip(" .")[:80].rstrip(" .")
    if cleaned.partition(".")[0].strip().lower() in DEVICES:
        cleaned = f"_{cleaned}"
    return cleaned or "Untitled"


class _Microphone:
    """The microphone's sound of a run, written to a temporary WAV file as it arrives."""

    def __init__(self, sample_rate: int) -> None:
        handle = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)  # noqa: SIM115
        handle.close()
        self.path = Path(handle.name)
        self.started: float | None = None
        self._writer = wave.open(str(self.path), "wb")  # noqa: SIM115 - closed by close()
        self._writer.setnchannels(1)
        self._writer.setsampwidth(2)
        self._writer.setframerate(sample_rate)

    def add(self, samples: Any, time: float) -> None:
        if self.started is None:
            self.started = time
        self._writer.writeframes((samples.clip(-1.0, 1.0) * 32767.0).astype("<i2").tobytes())

    def close(self) -> None:
        self._writer.close()


class TakeRecorder:
    """Gathers one run into a take, from the player, the practice service and the microphone."""

    def __init__(
        self,
        player: Player,
        practice: Practice,
        store: TakeStore,
        listener: Listener | None = None,
    ) -> None:
        self.store = store
        self._player = player
        self._practice = practice
        self._listener = listener
        self._info: RunInfo | None = None
        self._origin = 0.0
        self._track: list[tuple[float, float]] = []
        self._sounds: list[takes.SoundEvent] = []
        self._keys: list[takes.PlayedKey] = []
        self._marks: list[takes.Mark] = []
        self._microphone: _Microphone | None = None
        self._lock = threading.Lock()
        """Keys come from the MIDI thread while sounds come and the take is kept."""

    @property
    def recording(self) -> bool:
        """Whether a run is being recorded."""
        return self._info is not None

    def start(self, info: RunInfo) -> None:
        """Begin recording a run, just before it starts.

        Raises:
            OSError: If the microphone's file cannot be made.
        """
        self.discard()
        if info.microphone and self._listener is not None:
            self._microphone = _Microphone(self._listener.sample_rate)
            self._listener.tap = self._heard
        self._info = info
        self._origin = self._player.now()
        with self._lock:
            self._track, self._sounds, self._keys, self._marks = [], [], [], []
        self._player.listen(self._sounded)
        self._practice.recorder = self._key

    def sample(self) -> None:
        """Note where the music is now. Call this on every tick of the run."""
        if self._info is None:
            return
        now = self._player.now() - self._origin
        if now > SECONDS_LIMIT or (self._track and now - self._track[-1][0] < TRACK_STEP):
            return
        self._track.append((now, self._player.position()))

    def judged(self, judgements: Iterable[Judgement]) -> None:
        """Keep how notes went."""
        if self._info is None:
            return
        now = self._player.now() - self._origin
        for found in judgements:
            if len(self._marks) < EVENT_LIMIT:
                self._marks.append(
                    takes.Mark(now, found.verdict, found.pitch, found.position, found.event_id)
                )

    def stop(self, recorded: tuple[Path, float] | None = None) -> Path | None:
        """End the recording and keep it. Returns its folder, or None if nothing was played.

        ``recorded`` is a recording of the microphone made elsewhere, and when on the player's
        clock it began; it is moved beside the take. A run not played leaves it where it is.

        Raises:
            OSError: If the take cannot be written.
        """
        info = self._info
        if info is None:
            return None
        duration = min(self._player.now() - self._origin, SECONDS_LIMIT)
        microphone = self._detach()
        with self._lock:  # nothing more comes once detached; a key on its way is in or out
            sounds, keys = list(self._sounds), list(self._keys)
        if not keys and not self._marks:
            self._drop(microphone)
            return None
        started = file = None
        if microphone is not None and microphone.started is not None:
            started = microphone.started - info.delay - self._origin
            file = microphone.path
        if recorded is not None and info.microphone:
            file, began = recorded
            started = began - info.delay - self._origin
        take = takes.Take(
            title=info.title,
            created=info.created,
            score=info.score,
            staves=info.staves,
            mode=info.mode,
            duration=duration,
            track=tuple(self._track),
            sounds=tuple(sorted(sounds, key=lambda event: event.time)),
            keys=tuple(sorted(keys, key=lambda key: key.time)),
            marks=tuple(self._marks),
            microphone=started,
        )
        try:
            return self.store.save(take, file)
        finally:
            self._drop(microphone)

    def discard(self) -> None:
        """Throw the recording under way away."""
        if self._info is not None:
            self._drop(self._detach())

    def _detach(self) -> _Microphone | None:
        self._info = None
        self._player.listen(None)
        self._practice.recorder = None
        if self._listener is not None:
            self._listener.tap = None
        microphone, self._microphone = self._microphone, None
        if microphone is not None:
            microphone.close()
        return microphone

    @staticmethod
    def _drop(microphone: _Microphone | None) -> None:
        if microphone is not None:
            microphone.path.unlink(missing_ok=True)

    def _sounded(self, kind: str, at: float, pitch: int, velocity: int, channel: int) -> None:
        """Keep a sound the player asked for; a silence cancels what was still to come."""
        time = max(at - self._origin, 0.0)
        with self._lock:
            if kind == takes.SILENCE:
                self._sounds[:] = [event for event in self._sounds if event.time <= time]
            if len(self._sounds) < EVENT_LIMIT and time <= SECONDS_LIMIT:
                accent = kind == takes.CLICK and velocity > 0
                self._sounds.append(takes.SoundEvent(time, kind, pitch, velocity, channel, accent))

    def _key(self, pitch: int, velocity: int, at: float) -> None:
        """Keep a played key. Called from any thread, so under the lock."""
        info = self._info
        if info is None:  # the recording ended as the key came
            return
        time = max(at - info.delay - self._origin, 0.0)
        with self._lock:
            if len(self._keys) < EVENT_LIMIT:
                self._keys.append(takes.PlayedKey(time, pitch, velocity))

    def _heard(self, samples: Any, time: float) -> None:
        if self._microphone is not None and time - self._origin <= SECONDS_LIMIT:
            self._microphone.add(samples, time)
