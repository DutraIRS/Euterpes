"""The phone's playback in the player's own soundfont, as the desktop plays it.

Android's built-in synthesiser cannot load a SoundFont, so the score is rendered with the
desktop's own soundfont synthesiser into a WAV file, which the phone's player then plays like
any recording. Preparing (on the core's thread) only takes a snapshot of what is to be heard;
rendering it, the long part, runs on a thread of its own, so engraving and typing go on. A
newer preparation cancels a render still going, and a sound already rendered is kept, so
playing the same thing again starts at once.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import wave
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from euterpes import PLAYFUL_SOUNDFONT_DOWNLOADS, SOUNDFONT_DOWNLOADS
from euterpes.core.playback import PlayedNote
from euterpes.core.scheduler import sounds_of
from euterpes.dsp.sf2 import PresetInfo, SoundFont, SoundfontError
from euterpes.dsp.soundfont import SoundfontSynth
from euterpes.dsp.stem_render import BLOCK_FRAMES, TAIL_SECONDS
from euterpes.mobile_practice import hearing

RATE = 32000
"""Samples per second of the rendered sound: all a phone's speaker gives, in less time."""

KEPT = 3
"""How many rendered sounds are kept in the folder, the latest used, to replay at once."""

KEPT_BYTES = 256 * 1024 * 1024
"""The most the kept sounds take together (half an hour is about 115 MB); the latest stays."""


class _CancelledError(Exception):
    """A newer preparation took the render's place."""


@dataclass(frozen=True, slots=True)
class _Job:
    """What a render needs: a snapshot, so the score may change while it runs.

    Attributes:
        notes: The notes, in seconds of the file (after the count-in, at the tempo).
        knocks: The clicks, as ``(seconds of the file, accented)``.
        font: The soundfont's file.
        preset: The sound chosen, as ``bank:program``.
        target: The WAV file to write.
    """

    notes: list[PlayedNote]
    knocks: list[tuple[float, bool]]
    font: Path
    preset: str
    target: Path


_lock = threading.Lock()
_jobs: dict[int, _Job] = {}
_progress: dict[int, float] = {}
_latest = 0
_opened: tuple[Path, int, SoundFont] | None = None


def soundfont_offers() -> str:
    """The soundfonts Options offers to download, as the desktop offers them, as JSON.

    Each is ``{key, name, megabytes, licence, file, url, sha256, playful}``.
    """
    offers = [(entry, False) for entry in SOUNDFONT_DOWNLOADS]
    offers += [(entry, True) for entry in PLAYFUL_SOUNDFONT_DOWNLOADS]
    return json.dumps(
        [
            {
                "key": key,
                "name": name,
                "megabytes": megabytes,
                "licence": licence,
                "file": file_name,
                "url": url,
                "sha256": sha256,
                "playful": playful,
            }
            for (key, name, megabytes, licence, file_name, url, sha256), playful in offers
        ]
    )


def soundfont_about(path: str) -> str:
    """A soundfont's presets, as JSON: ``{presets: [[key, name]...], first}``, or ``{error}``.

    The presets are in General MIDI's order (bank, then program); ``first`` is the one a newly
    chosen soundfont plays: its piano, else the first the file lists.
    """
    try:
        font = SoundFont(Path(path))
    except SoundfontError as error:
        return json.dumps({"error": str(error)})
    ordered = sorted(font.presets, key=lambda preset: (preset.bank, preset.program))
    first = font.find_preset(0, 0) or font.presets[0]
    return json.dumps(
        {"presets": [[_key(preset), preset.name] for preset in ordered], "first": _key(first)}
    )


def prepare_sound(
    folder: str,
    font: str,
    preset: str,
    percent: int = 100,
    metronome: bool = False,
    count_in: int = 0,
    silent: str = "",
    solo: int = -1,
) -> str:
    """Take what is to be heard, for :func:`render_sound`, cancelling any render going on.

    The arguments after ``preset`` are :func:`~euterpes.mobile_practice.write_midi_file`'s.
    Returns its JSON, with the ``token`` to render, the ``file`` the sound is written to in
    ``folder``, and whether it is ``ready``: rendered before, for exactly this.
    """
    global _latest
    heard = hearing(percent, metronome, count_in, silent, solo)
    notes = heard.moved_notes()
    knocks = [(at, accent) for at, accent, _beat in heard.knocks()]
    source = Path(font)
    try:
        stamp = source.stat()
        mark = (stamp.st_mtime_ns, stamp.st_size)
    except OSError:
        mark = (0, 0)
    recipe = repr((notes, knocks, font, mark, preset, RATE))
    target = Path(folder) / f"{hashlib.sha1(recipe.encode()).hexdigest()[:20]}.wav"
    ready = target.is_file()
    with _lock:
        _latest += 1
        token = _latest
        _jobs.clear()
        _progress.clear()
        if not ready:
            _jobs[token] = _Job(notes, knocks, source, preset, target)
            _progress[token] = 0.0
    if ready:
        os.utime(target)  # used now: the last to be pruned
    return json.dumps(
        {**heard.about(), "token": token, "file": str(target), "ready": ready, "rate": RATE}
    )


def sound_progress(token: int) -> float:
    """The share of a render done, from 0 to 1; 1 when it is done or gone."""
    with _lock:
        return _progress.get(token, 1.0)


def cancel_sound() -> str:
    """Stop any render going on: the built-in sound was chosen, or the score closed.

    Returns "": the app reads every call's answer as text, and None would reach it as null.
    """
    global _latest
    with _lock:
        _latest += 1
        _jobs.clear()
        _progress.clear()
    return ""


def render_sound(token: int) -> str:
    """Render a prepared sound into its file. Returns "" when done, "cancelled", or why not.

    Runs on a thread of its own: it can take a while, the phone being slower than a desktop.
    """
    with _lock:
        job = _jobs.get(token)
    if job is None:
        return "cancelled"
    partial = job.target.with_suffix(".part")

    def told(share: float) -> None:
        with _lock:
            if token != _latest:
                raise _CancelledError
            _progress[token] = share

    try:
        _render(job, _font(job.font), partial, told)
        os.replace(partial, job.target)
        _prune(job.target.parent)
    except _CancelledError:
        partial.unlink(missing_ok=True)
        return "cancelled"
    except (SoundfontError, OSError) as error:
        partial.unlink(missing_ok=True)
        return str(error)
    finally:
        with _lock:
            _jobs.pop(token, None)
            _progress.pop(token, None)
    return ""


def _render(job: _Job, font: SoundFont, target: Path, told: Callable[[float], None]) -> None:
    """Play the job's notes and clicks on one synthesiser, block by block, into a WAV file.

    Each block is written as soon as it is rendered, so a long score needs no more memory than
    a short one: the whole sound is never held. The scheduling is the desktop's offline
    render's (``euterpes.dsp.stem_render``): every change is handed over just before the block
    it falls in, a release before an attack at one moment; the samples are the same 16-bit PCM.
    """
    synth = SoundfontSynth(font, _preset(font, job.preset), RATE)
    synth.use_sounds(sounds_of(job.notes, lambda note: note.staff))
    changes: list[tuple[float, int, PlayedNote | bool]] = sorted(
        [(note.end, 0, note) for note in job.notes]
        + [(note.start, 1, note) for note in job.notes]
        + [(at, 2, accent) for at, accent in job.knocks],
        key=lambda change: (change[0], change[1]),
    )
    last = max([0.0, *(note.end for note in job.notes), *(at for at, _ in job.knocks)])
    total = max(round(last * RATE) + round(TAIL_SECONDS * RATE), 1)
    target.parent.mkdir(parents=True, exist_ok=True)
    upcoming = 0
    with wave.open(str(target), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(RATE)
        for begin in range(0, total, BLOCK_FRAMES):
            frames = min(BLOCK_FRAMES, total - begin)
            until = (begin + frames) / RATE
            while upcoming < len(changes) and changes[upcoming][0] < until:
                at, kind, what = changes[upcoming]
                if isinstance(what, PlayedNote):
                    if kind:
                        synth.note_on(what.pitch, what.velocity, what.staff, at)
                    else:
                        synth.note_off(what.pitch, what.staff, at)
                else:
                    synth.click(what, at)
                upcoming += 1
            block = np.clip(synth.render(frames), -1.0, 1.0) * 32767.0
            writer.writeframes(block.astype("<i2").tobytes())
            told((begin + frames) / total)


def _font(path: Path) -> SoundFont:
    """The soundfont, opened once while its file is unchanged."""
    global _opened
    try:
        stamp = path.stat().st_mtime_ns
    except OSError as error:
        raise SoundfontError(f"{path.name} cannot be found: {error.strerror or error}") from error
    if _opened is None or _opened[:2] != (path, stamp):
        _opened = (path, stamp, SoundFont(path))
    return _opened[2]


def _key(preset: PresetInfo) -> str:
    return f"{preset.bank}:{preset.program}"


def _preset(font: SoundFont, key: str) -> PresetInfo:
    """The preset ``bank:program`` names, else the font's piano, else its first."""
    try:
        bank, program = (int(part) for part in key.split(":"))
        found = font.find_preset(bank, program)
    except ValueError:
        found = None
    return found or font.find_preset(0, 0) or font.presets[0]


def _prune(folder: Path) -> None:
    """Keep only the latest used sounds, within :data:`KEPT_BYTES`, and no half-written one."""
    sounds = sorted(folder.glob("*.wav"), key=lambda path: path.stat().st_mtime, reverse=True)
    kept = 0
    for number, sound in enumerate(sounds):
        size = sound.stat().st_size
        if number > 0 and (number >= KEPT or kept + size > KEPT_BYTES):
            sound.unlink(missing_ok=True)
        else:
            kept += size
    for partial in folder.glob("*.part"):
        partial.unlink(missing_ok=True)
