"""Rendering stems to cached segment files, and mixing them back for the sound card.

One staff (and the metronome) is one stem: its notes are rendered offline, with the
same block-scheduling loop the whole-score offline render uses, and written as
16-bit mono WAV segments of two seconds named after the stem's key (ADR 8,
items 4 and 5). The player asks the mixer for blocks; the mixer reads only the
segments of stems that are not muted, so mute, solo and volume are instant and
render nothing.
"""

from __future__ import annotations

import json
import multiprocessing
import os
import pickle
import time
import wave
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from euterpes.core.metronome import Click
from euterpes.core.playback import PlayedNote
from euterpes.core.render_plan import CACHE_LIMIT_BYTES, CachePolicy, StemJob, discard
from euterpes.core.scheduler import sounds_of
from euterpes.dsp import blas
from euterpes.dsp.flac import pcm16
from euterpes.dsp.sf2 import SoundFont
from euterpes.dsp.soundfont import SoundfontSynth
from euterpes.dsp.synth import AdditiveSynth

TAIL_SECONDS = 2.0
"""Extra silence rendered after the last note, so its release is not cut short."""

BLOCK_FRAMES = 4096
"""Samples rendered at a time."""

RING_SECONDS = 4.0
"""How long after its release a note may still be heard: rendering that starts in the
middle of a piece begins early enough for every such note."""

SEGMENT_SECONDS = 2.0
"""How much audio one segment file holds: short, so the first one is soon ready."""

SEGMENT_FRAMES = round(SEGMENT_SECONDS * 44100)
"""The fixed length of a segment file, in frames (at 44.1 kHz)."""


STEMS_PER_WORKER = 4
MOST_WORKERS = 4
"""How the stems of a large score are shared among rendering processes."""


class RenderingSynth(Protocol):
    """A synthesiser that can also be rendered in blocks."""

    def use_sounds(self, sounds: Mapping[int, int]) -> None:
        """Play these channels in these General MIDI sounds."""
        ...

    def render(self, frames: int) -> np.ndarray:
        """The next ``frames`` samples."""
        ...


SynthFactory = Callable[[int], RenderingSynth]
"""Makes a synthesiser for a sample rate."""


def render_notes(
    notes: Sequence[PlayedNote],
    sample_rate: int,
    synth_factory: SynthFactory,
    scale: float = 1.0,
    progress: Callable[[float], None] | None = None,
) -> np.ndarray:
    """One stem's notes as float32 samples within -1 to 1, block by block.

    Args:
        notes: The stem's notes, in performance seconds at the written tempo.
        sample_rate: Samples per second.
        synth_factory: Makes the synthesiser that plays them.
        scale: Multiplies every time, so the tempo is rendered (100 / tempo percent).
        progress: Told the share rendered, from 0 to 1, after every block.

    Returns:
        The whole stem as one float32 array.
    """
    changes = sorted(
        [(note.end * scale, 0, note) for note in notes]
        + [(note.start * scale, 1, note) for note in notes],
        key=lambda change: (change[0], change[1]),  # a release before an attack at one moment
    )
    last = max((note.end for note in notes), default=0.0)
    synth = synth_factory(sample_rate)
    synth.use_sounds(sounds_of(notes, lambda note: note.staff))
    total = _length_of(last, scale, sample_rate)
    return _render_blocks(synth, sample_rate, changes, total, hand_note, progress)


def render_clicks(
    clicks: Sequence[Click],
    sample_rate: int,
    synth_factory: SynthFactory,
    scale: float = 1.0,
    origin: float = 0.0,
) -> np.ndarray:
    """The metronome stem's clicks as float32 samples, from ``origin`` (a count-in start).

    Args:
        clicks: The clicks of the whole performance, count-in included.
        sample_rate: Samples per second.
        synth_factory: Makes the synthesiser that clicks.
        scale: Multiplies every time, so the tempo is rendered (100 / tempo percent).
        origin: The performance time the render begins at, so count-in clicks before
            zero are rendered too.
    """
    ordered = sorted(clicks, key=lambda click: click.time)
    changes = [((click.time - origin) * scale, 0, click) for click in ordered]
    last = max((click.time for click in ordered), default=origin)
    total = _length_of(last - origin, scale, sample_rate)
    synth = synth_factory(sample_rate)
    return _render_blocks(synth, sample_rate, changes, total, _hand_click)


def hand_note(synth: RenderingSynth, change: tuple[float, int, Any], at: float) -> None:
    """One change of a note: an attack or a release, on the note's staff channel."""
    _, attack, note = change
    if attack:
        synth.note_on(note.pitch, note.velocity, note.staff, at)
    else:
        synth.note_off(note.pitch, note.staff, at)


def _hand_click(synth: RenderingSynth, change: tuple[float, int, Any], at: float) -> None:
    """One metronome click, accented or not."""
    synth.click(bool(change[2].accent), at)


def _length_of(span: float, scale: float, sample_rate: int) -> int:
    """The frames a stretch of ``span`` performance seconds takes, tail included."""
    return max(round(span * scale * sample_rate) + round(TAIL_SECONDS * sample_rate), 1)


def _render_blocks(
    synth: RenderingSynth,
    sample_rate: int,
    changes: Sequence[tuple[float, int, Any]],
    total: int,
    hand: Callable[[RenderingSynth, tuple[float, int, Any], float], None],
    progress: Callable[[float], None] | None = None,
) -> np.ndarray:
    """The whole of :func:`render_blocks` in one array, as the stems and the offline render keep it.

    After every block ``progress`` is told the share of the whole rendered, when given.
    """
    keep = np.empty(total, dtype=np.float32)
    begin = 0
    for block in render_blocks(synth, sample_rate, changes, total, hand):
        keep[begin : begin + len(block)] = block
        begin += len(block)
        if progress is not None:
            progress(begin / total)
    return keep


def render_blocks(
    synth: RenderingSynth,
    sample_rate: int,
    changes: Sequence[tuple[float, int, Any]],
    total: int,
    hand: Callable[[RenderingSynth, tuple[float, int, Any], float], None],
) -> Iterator[np.ndarray]:
    """The one block-scheduling loop: the desktop's stems and offline render, the phone's sound.

    Every change is handed to the synthesiser just before the block it falls in, so
    the synthesiser never holds more than the notes sounding at once. A change begins
    with the time it sounds at in the render, which ``hand`` is given with it. Yields each
    block of ``total`` frames as float32 as it is rendered, so a caller can write it at once.
    """
    upcoming = 0
    for begin in range(0, total, BLOCK_FRAMES):
        frames = min(BLOCK_FRAMES, total - begin)
        until = (begin + frames) / sample_rate
        while upcoming < len(changes) and changes[upcoming][0] < until:
            hand(synth, changes[upcoming], changes[upcoming][0])
            upcoming += 1
        yield np.asarray(synth.render(frames), dtype=np.float32)


class _StemSound:
    """One stem as it is rendered: going on from where it was, or starting anywhere.

    A note sounds the same wherever rendering starts, so long as it starts before
    every note still heard there; the synthesiser keeps its notes apart.
    """

    def __init__(
        self,
        notes: Sequence[PlayedNote],
        sample_rate: int,
        factory: SynthFactory,
        scale: float,
    ) -> None:
        self._notes = notes
        self._rate = sample_rate
        self._factory = factory
        self._scale = scale
        self._synth: RenderingSynth | None = None
        self._changes: list[tuple[float, int, Any]] = []
        self._upcoming = 0
        self._first = 0  # the frame the synthesiser's own time starts at
        self._at = 0  # the next frame it renders

    def render(self, begin: int, frames: int) -> np.ndarray:
        """The stem's ``frames`` samples from frame ``begin``, as float32."""
        if self._synth is None or begin != self._at:
            self._start(begin)
        out = np.empty(frames, dtype=np.float32)
        for at in range(0, frames, BLOCK_FRAMES):
            count = min(BLOCK_FRAMES, frames - at)
            out[at : at + count] = self._block(count)
        return out

    def _start(self, begin: int) -> None:
        """A fresh synthesiser, run up to ``begin`` from the first note heard there."""
        heard_from = begin / self._rate - RING_SECONDS
        near = [note for note in self._notes if note.end * self._scale > heard_from]
        starts = [round(note.start * self._scale * self._rate) for note in near]
        first = min([begin, *starts])
        self._first = first - first % BLOCK_FRAMES
        shift = self._first / self._rate
        self._changes = sorted(
            [(note.end * self._scale - shift, 0, note) for note in near]
            + [(note.start * self._scale - shift, 1, note) for note in near],
            key=lambda change: (change[0], change[1]),  # a release before an attack at one moment
        )
        self._upcoming = 0
        self._synth = self._factory(self._rate)
        self._synth.use_sounds(sounds_of(self._notes, lambda note: note.staff))
        self._at = self._first
        while self._at < begin:
            self._block(min(BLOCK_FRAMES, begin - self._at))

    def _block(self, frames: int) -> np.ndarray:
        assert self._synth is not None
        until = (self._at - self._first + frames) / self._rate
        changes = self._changes
        while self._upcoming < len(changes) and changes[self._upcoming][0] < until:
            hand_note(self._synth, changes[self._upcoming], changes[self._upcoming][0])
            self._upcoming += 1
        self._at += frames
        return np.asarray(self._synth.render(frames), dtype=np.float32)


class _ClickSound:
    """The metronome's stem as it is rendered, from any segment of it."""

    def __init__(
        self,
        clicks: Sequence[Click],
        sample_rate: int,
        factory: SynthFactory,
        scale: float,
        origin: float,
    ) -> None:
        self._times = [((click.time - origin) * scale, click) for click in clicks]
        self._rate = sample_rate
        self._factory = factory

    def render(self, begin: int, frames: int) -> np.ndarray:
        """The stem's ``frames`` samples from frame ``begin``, as float32."""
        lead = min(begin, self._rate)  # a click begun just before is still heard
        first = (begin - lead) / self._rate
        until = (begin + frames) / self._rate
        near = [(at - first, 0, click) for at, click in self._times if first <= at < until]
        near.sort(key=lambda change: change[0])
        synth = self._factory(self._rate)
        return _render_blocks(synth, self._rate, near, lead + frames, _hand_click)[lead:]


@dataclass(frozen=True, slots=True)
class SynthSpec:
    """Which synthesiser renders the stems: the built-in one, or a SoundFont preset.

    Simple fields only, so a worker process can be handed one.
    """

    kind: str = "builtin"
    path: str = ""
    bank: int = 0
    program: int = 0

    def factory(self) -> SynthFactory:
        """The synthesiser factory the spec asks for."""
        if self.kind != "soundfont":
            return AdditiveSynth
        font = SoundFont(Path(self.path))
        preset = font.find_preset(self.bank, self.program) or font.presets[0]
        return lambda rate: SoundfontSynth(font, preset, rate)


class SegmentStore:
    """The segment WAV files of the stems, named by key, under one cache folder.

    A stem is a ``meta`` file (its first frame, its rate, its full length) and numbered
    16-bit mono segments. The meta is written before the segments, so a half-rendered
    stem is seen as incomplete by :meth:`has` and read as silence where its segments
    are missing.
    """

    def __init__(self, directory: Path, segment_frames: int = SEGMENT_FRAMES) -> None:
        """A store in ``directory``, cutting stems into ``segment_frames`` apiece."""
        self.directory = directory
        self.segment_frames = max(segment_frames, 1)

    def plan(self, key: str, origin: int, sample_rate: int, frames: int) -> None:
        """Write a stem's meta first, so its length is known before its sound is."""
        self.directory.mkdir(parents=True, exist_ok=True)
        meta = {"origin": origin, "rate": sample_rate, "frames": frames}
        (self.directory / f"{key}.meta.json").write_text(json.dumps(meta), encoding="utf-8")

    def write_segment(self, key: str, index: int, block: np.ndarray) -> None:
        """Write one 16-bit mono segment from a float32 block.

        The segment lands whole: it is written under a temporary name and renamed, so
        a reader (the mixer, or ``has`` counting files) never sees one half written.
        """
        pcm = pcm16(np.asarray(block, dtype=np.float32))
        final = self._path(key, index)
        temp = self.directory / f"{key}.{index:04d}.{os.getpid()}.part"
        try:
            with wave.open(str(temp), "wb") as writer:
                writer.setnchannels(1)
                writer.setsampwidth(2)
                writer.setframerate(int(self._meta(key)["rate"]))
                writer.writeframes(pcm.tobytes())
            os.replace(temp, final)
        finally:
            temp.unlink(missing_ok=True)

    def has(self, key: str) -> bool:
        """Whether every segment the meta promises is on disk."""
        meta = self._meta(key)
        if meta is None:
            return False
        expected = -(-int(meta["frames"]) // self.segment_frames)
        return all(self.written(key, index) for index in range(expected))

    def written(self, key: str, index: int) -> bool:
        """Whether one segment of a stem is on disk."""
        return self._path(key, index).is_file()

    def frames(self, key: str) -> int:
        """The stem's full length in frames, 0 when it is not in the store."""
        meta = self._meta(key)
        return int(meta["frames"]) if meta else 0

    def origin(self, key: str) -> int:
        """The stream frame of the stem's first sample (negative for a count-in)."""
        meta = self._meta(key)
        return int(meta["origin"]) if meta else 0

    def layout(self, key: str) -> tuple[int, int, int]:
        """A stem's ``(origin, frames, segment_frames)``, or ``(0, 0, 1)`` without one."""
        meta = self._meta(key)
        if meta is None:
            return 0, 0, 1
        return int(meta["origin"]), int(meta["frames"]), self.segment_frames

    def load_segment(self, key: str, index: int) -> np.ndarray | None:
        """One segment as float32 samples, or None when its file is missing or damaged."""
        try:
            with wave.open(str(self._path(key, index)), "rb") as reader:
                pcm = np.frombuffer(reader.readframes(reader.getnframes()), dtype=np.int16)
        except (OSError, EOFError, wave.Error):
            return None
        return pcm.astype(np.float32) / 32767.0

    def read_segment(self, key: str, index: int) -> np.ndarray:
        """One segment as float32 samples; silence when its file is missing or damaged."""
        found = self.load_segment(key, index)
        if found is None:
            return np.zeros(self.segment_frames, dtype=np.float32)
        return found

    def write(self, key: str, samples: np.ndarray, sample_rate: int, origin: int = 0) -> None:
        """Write a whole stem: meta first, then every segment."""
        mono = np.asarray(samples, dtype=np.float32).reshape(-1)
        self.plan(key, origin, sample_rate, len(mono))
        for index, begin in enumerate(range(0, len(mono), self.segment_frames)):
            self.write_segment(key, index, mono[begin : begin + self.segment_frames])

    def read(self, key: str, start: int, frames: int) -> np.ndarray:
        """The stem's frames from ``start``, float32; silence where missing."""
        out = np.zeros(frames, dtype=np.float32)
        origin, total, segment = self.layout(key)
        first, last = start - origin, start - origin + frames
        for index in range(max(first, 0) // segment, -(-min(last, total) // segment)):
            a, b = index * segment, min((index + 1) * segment, total)
            lo, hi = max(a, first), min(b, last)
            if hi <= lo:
                continue
            block = self.read_segment(key, index)
            out[lo - first : hi - first] = block[lo - a : hi - a]
        return out

    def forget(self, key: str) -> None:
        """Delete a stem's files."""
        if not self.directory.is_dir():
            return
        for entry in self.directory.iterdir():
            if entry.name == f"{key}.meta.json" or entry.name.startswith(f"{key}."):
                discard(entry)

    def clear(self) -> None:
        """Delete every stem's files, the meta files and any part-written segment."""
        if not self.directory.is_dir():
            return
        for entry in self.directory.iterdir():
            if entry.suffix in {".wav", ".json", ".part"}:
                discard(entry)

    def _path(self, key: str, index: int) -> Path:
        return self.directory / f"{key}.{index:04d}.wav"

    def _meta(self, key: str) -> dict[str, int] | None:
        """A stem's meta, or None when it has none (or it is damaged)."""
        try:
            return json.loads((self.directory / f"{key}.meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None


class StemRenderer:
    """Renders stems into a :class:`SegmentStore`, now or in a worker process.

    The byte bound of the cache is kept with a :class:`~euterpes.core.render_plan.
    CachePolicy` before every write. Rendering a stem whose segments are already
    complete is skipped by the caller, via :meth:`has`.
    """

    def __init__(
        self,
        directory: Path,
        spec: SynthSpec | None = None,
        limit_bytes: int = CACHE_LIMIT_BYTES,
        segment_frames: int = SEGMENT_FRAMES,
    ) -> None:
        """A renderer writing into ``directory`` with ``spec``'s synthesiser."""
        self._store = SegmentStore(directory, segment_frames)
        self._policy = CachePolicy(directory, limit_bytes)
        self._spec = spec or SynthSpec()
        self._workers: list[Any] = []

    def render(
        self,
        key: str,
        notes: Sequence[PlayedNote],
        sample_rate: int,
        tempo_percent: float = 100.0,
    ) -> None:
        """Render a staff's notes to segment files, in this process."""
        self.render_together([StemJob(key, tuple(notes))], sample_rate, tempo_percent)

    def render_together(
        self,
        jobs: Sequence[StemJob],
        sample_rate: int,
        tempo_percent: float = 100.0,
        start: int = 0,
        keep: Sequence[str] = (),
    ) -> None:
        """Render several stems in this process, a segment of each at a time.

        The segment holding frame ``start`` comes first, of every stem, then those
        after it, then those before: what is about to be played is ready soonest.
        Segments already written are left as they are. Stems named in ``keep`` are not
        deleted to make room.
        """
        if not jobs:
            return
        scale = 100.0 / tempo_percent if tempo_percent else 1.0
        factory = self._spec.factory()
        size = self._store.segment_frames
        keys = [job.key for job in jobs]
        stems = []
        for job in jobs:
            origin = min((click.time for click in job.clicks), default=0.0)
            if job.clicks:
                last = max(click.time for click in job.clicks) - origin
                sound = _ClickSound(job.clicks, sample_rate, factory, scale, origin)
            else:
                last = max((note.end for note in job.notes), default=0.0)
                sound = _StemSound(job.notes, sample_rate, factory, scale)
            total = _length_of(last, scale, sample_rate)
            self._prepare(job.key, total, sample_rate, origin, scale, (*keys, *keep))
            count = -(-total // size)
            at = start - round(origin * scale * sample_rate)
            stems.append((job.key, total, count, min(max(at, 0) // size, count - 1), sound))
        for step in range(max(count for _, _, count, _, _ in stems)):
            for key, total, count, first, sound in stems:
                index = (first + step) % count
                if step < count and not self._store.written(key, index):
                    begin = index * size
                    block = sound.render(begin, min(size, total - begin))
                    self._store.write_segment(key, index, block)
        for key in keys:
            self._policy.touch(key)

    def render_clicks(
        self,
        key: str,
        clicks: Sequence[Click],
        sample_rate: int,
        tempo_percent: float = 100.0,
        origin: float = 0.0,
    ) -> None:
        """Render the metronome stem's clicks to segment files, in this process."""
        scale = 100.0 / tempo_percent if tempo_percent else 1.0
        last = max((click.time for click in clicks), default=origin)
        self._prepare(
            key, _length_of(last - origin, scale, sample_rate), sample_rate, origin, scale
        )
        self._keep(
            key,
            render_clicks(clicks, sample_rate, self._spec.factory(), scale, origin),
            sample_rate,
            origin,
            scale,
        )

    def render_async(
        self,
        jobs: Sequence[StemJob],
        sample_rate: int,
        tempo_percent: float = 100.0,
        start: int = 0,
    ) -> None:
        """Render these stems in worker processes, which returns at once.

        The workers take over from those before them, which are stopped: what those had
        written stays. Each renders its share as :meth:`render_together` does; a large
        score is shared among several, so that it renders faster than it plays.
        """
        self.stop()
        count = _worker_count(len(jobs))
        keys = tuple(job.key for job in jobs)
        for share in range(count):
            work = {
                "directory": str(self._store.directory),
                "segment": self._store.segment_frames,
                "spec": self._spec,
                "jobs": tuple(jobs[share::count]),
                "rate": sample_rate,
                "percent": tempo_percent,
                "start": start,
                "keep": keys,
            }
            handed = self._hand_over(work, share)
            process = multiprocessing.get_context("spawn").Process(target=_work, args=(handed,))
            process.daemon = True
            with blas.one_thread():  # a renderer needs no more than the window does
                process.start()
            self._workers.append(process)

    def _hand_over(self, work: dict[str, Any], share: int) -> str | dict[str, Any]:
        """A worker's work as the name of a file that holds it, or as it is if none can be made.

        Passed as it is, it goes through a pipe, and starting the process then waits until the
        new Python has started and read it all: the window stood still for each worker.
        """
        # A part-written file by its name: stopping the workers and clearing the cache take away
        # one that was never read.
        path = self._store.directory / f"work.{os.getpid()}.{share}.{time.monotonic_ns()}.part"
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(pickle.dumps(work, pickle.HIGHEST_PROTOCOL))
        except OSError:
            discard(path)
            return work
        return str(path)

    def busy(self) -> bool:
        """Whether a worker process is still rendering."""
        return any(worker.is_alive() for worker in self._workers)

    def stop(self) -> None:
        """Stop the worker processes that are rendering."""
        workers, self._workers = self._workers, []
        running = [worker for worker in workers if worker.is_alive()]
        for worker in running:
            worker.terminate()
        for worker in running:
            worker.join(2.0)
        if running:
            for part in self._store.directory.glob("*.part"):
                discard(part)

    def ready(self, key: str, frame: int) -> bool:
        """Whether the stem can be heard at a frame: written there, or over before it."""
        origin, total, segment = self._store.layout(key)
        if not total:
            return False
        at = max(frame - origin, 0)
        return at >= total or self._store.written(key, at // segment)

    def use(self, spec: SynthSpec) -> None:
        """Render with this sound from now on."""
        self.stop()
        self._spec = spec

    def wait(self, seconds: float) -> None:
        """Wait for the background rendering to end, at most about this long."""
        until = time.monotonic() + seconds
        for worker in self._workers:
            worker.join(max(until - time.monotonic(), 0.0))

    def has(self, key: str) -> bool:
        """Whether a stem is fully on disk."""
        return self._store.has(key)

    def frames(self, key: str) -> int:
        """The stem's full length in frames, 0 when it is not rendered."""
        return self._store.frames(key)

    def origin(self, key: str) -> int:
        """The stream frame of the stem's first sample (negative for a count-in)."""
        return self._store.origin(key)

    def forget(self, key: str) -> None:
        """Delete a stem from the store and from the age order."""
        self._store.forget(key)
        self._policy.forget(key)

    def clear(self) -> None:
        """Empty the store: *render everything again* (ADR 8)."""
        self.stop()
        self._store.clear()
        self._policy.clear()

    def _prepare(
        self,
        key: str,
        frames: int,
        sample_rate: int,
        origin: float,
        scale: float,
        keep: Sequence[str] = (),
    ) -> None:
        """Announce a stem's length and make room in the cache before rendering it."""
        origin_frames = round(origin * scale * sample_rate)
        for stale in self._policy.admit(key, frames * 2, protect=(key, *keep)):
            self._store.forget(stale)
        self._store.plan(key, origin_frames, sample_rate, frames)

    def _keep(
        self, key: str, samples: np.ndarray, sample_rate: int, origin: float, scale: float
    ) -> None:
        """Write a rendered stem whole, and mark it freshly used."""
        self._store.write(key, samples, sample_rate, round(origin * scale * sample_rate))
        self._policy.touch(key)


def _work(handed: str | dict[str, Any]) -> None:
    """The renders of a worker process (top level, because Windows spawns)."""
    work = handed
    if isinstance(work, str):  # the app wrote it a moment ago, in its own cache
        path = Path(work)
        work = pickle.loads(path.read_bytes())
        discard(path)
    renderer = StemRenderer(Path(work["directory"]), work["spec"], segment_frames=work["segment"])
    renderer.render_together(
        work["jobs"], work["rate"], work["percent"], work["start"], work["keep"]
    )


def _worker_count(stems: int) -> int:
    """How many processes render this many stems.

    One for every four, up to four, and no more than half the processors the app may use:
    each holds the soundfont's samples it plays.
    """
    return max(1, min(-(-stems // STEMS_PER_WORKER), _processors() // 2, MOST_WORKERS))


def _processors() -> int:
    """The processors this process may use; before Python 3.13, those the machine has."""
    count = getattr(os, "process_cpu_count", os.cpu_count)
    return count() or 2


class StemMixer:
    """Mixes the stems on disk into the mono blocks the sound card asks for.

    A stem whose gain is zero is skipped without a single disk read, which is what
    makes mute instant (ADR 8, item 5). Frames no present segment covers are served as
    silence and counted, so the player knows how many dropouts the ears heard.

    The sound card asks for a block every few milliseconds, so the segments being played
    are held in memory: :meth:`prepare`, called from another thread, reads the ones that
    are coming, and :meth:`mix` reads the disk only for one nobody prepared.
    """

    def __init__(self, store: SegmentStore) -> None:
        """A mixer over one store."""
        self._store = store
        self._layouts: dict[str, tuple[int, int, int]] = {}
        self._held: dict[tuple[str, int], np.ndarray] = {}

    def prepare(
        self, keys: Sequence[str], gains: Sequence[float], spans: Sequence[tuple[int, int]]
    ) -> None:
        """Read the segments these ``(start, frames)`` stretches need, and drop the rest."""
        held: dict[tuple[str, int], np.ndarray] = {}
        for key, gain in zip(keys, gains, strict=False):
            if not gain:
                continue
            for start, frames in spans:
                for index in self._covering(key, start, frames):
                    found = self._segment(key, index)
                    if found is not None:
                        held[key, index] = found
        self._held = held

    def drop(self) -> None:
        """Let go of everything read, as when the store is emptied."""
        self._layouts = {}
        self._held = {}

    def mix_spans(
        self,
        keys: Sequence[str],
        gains: Sequence[float],
        spans: Sequence[tuple[int | None, int]],
    ) -> tuple[np.ndarray, int]:
        """One block made of ``(start, frames)`` stretches, one after another.

        A stretch without a start is silence. Returns as :meth:`mix` does.
        """
        blocks, missing = [], 0
        for start, frames in spans:
            if start is None:
                blocks.append(np.zeros(frames, dtype=np.float32))
                continue
            block, gone = self.mix(keys, gains, start, frames)
            blocks.append(block)
            missing += gone
        return (blocks[0] if len(blocks) == 1 else np.concatenate(blocks)), missing

    def mix(
        self, keys: Sequence[str], gains: Sequence[float], start: int, frames: int
    ) -> tuple[np.ndarray, int]:
        """The mixed block, and how many of its frames a sounding stem was missing.

        Frames before frame 0 (a count-in) and blocks with no stem sounding at all are
        never counted missing: nothing is supposed to sound there.
        """
        block = np.zeros(frames, dtype=np.float32)
        covered = np.zeros(frames, dtype=bool)
        for key, gain in zip(keys, gains, strict=False):
            if gain:
                self._add(key, gain, start, frames, block, covered)
        covered[: max(-start, 0)] = True  # the count-in, before the music's first frame
        missing = 0 if not any(gains) else int(np.count_nonzero(~covered))
        return np.clip(block, -1.0, 1.0), missing

    def _add(
        self,
        key: str,
        gain: float,
        start: int,
        frames: int,
        block: np.ndarray,
        covered: np.ndarray,
    ) -> None:
        """One stem's present segments, over the block, marking what they cover."""
        for index in self._covering(key, start, frames):
            mono = self._segment(key, index)
            if mono is None:
                continue
            origin, _total, segment = self._layouts[key]
            a = origin + index * segment
            lo, hi = max(a, start), min(a + len(mono), start + frames)
            if hi > lo:
                block[lo - start : hi - start] += mono[lo - a : hi - a] * gain
                covered[lo - start : hi - start] = True

    def _covering(self, key: str, start: int, frames: int) -> range:
        """The indexes of the stem's segments that overlap these frames of the stream."""
        layout = self._layouts.get(key)
        if layout is None:
            layout = self._store.layout(key)
            if not layout[1]:  # not announced yet
                return range(0)
            self._layouts[key] = layout
        origin, total, segment = layout
        first, last = max(start - origin, 0), min(start + frames - origin, total)
        if last <= first:
            return range(0)
        return range(first // segment, (last - 1) // segment + 1)

    def _segment(self, key: str, index: int) -> np.ndarray | None:
        """A segment held in memory, read now when it is not; None while it is not written."""
        found = self._held.get((key, index))
        if found is None:
            found = self._store.load_segment(key, index)
            if found is not None:
                self._held[key, index] = found
        return found
