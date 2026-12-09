"""The phone's playback in the player's own soundfont, as the desktop plays it.

Android's built-in synthesiser cannot load a SoundFont, so the score is rendered with the
desktop's own soundfont synthesiser into a WAV file, which the phone's player then plays like
any recording. Preparing (on the core's thread) only takes a snapshot of what is to be heard;
rendering it, the long part, runs on a thread of its own, so engraving and typing go on. A
newer preparation cancels a render still going, and a sound already rendered is kept, so
playing the same thing again starts at once. An export's render is kept apart: playback
prepared meanwhile does not cancel it.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import os
import threading
import wave
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from euterpes import PLAYFUL_SOUNDFONT_DOWNLOADS, SOUNDFONT_DOWNLOADS, __version__
from euterpes.core.playback import PlayedNote
from euterpes.core.scheduler import sounds_of
from euterpes.mobile_practice import hearing

if TYPE_CHECKING:  # the synthesiser needs numpy, which the app then loads at its first sound
    from euterpes.dsp.sf2 import PresetInfo, SoundFont
    from euterpes.dsp.stem_render import RenderingSynth

logger = logging.getLogger(__name__)

RATE = 32000
"""Samples per second of the rendered sound: all a phone's speaker gives, in less time."""

KEPT = 3
"""How many rendered sounds are kept in the folder, the latest used, to replay at once."""

KEPT_BYTES = 256 * 1024 * 1024
"""The most the kept sounds take together (half an hour is about 115 MB); the latest stays."""

KEY_LOW, KEY_HIGH, KEY_STEP = 21, 108, 3
"""The pitches the keys' sound is rendered at, A0 to C8 every third semitone: a key between
plays the nearest, a semitone up or down at most, which a sampler's pitch shift hides."""

KEY_HELD = 2.5
"""How long each key's note is held in its rendering, in seconds."""

KEY_SPAN = 3.0
"""Seconds from one rendered key's note to the next: its hold and its release."""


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
_kept: set[int] = set()
"""The tokens of exports' renders, which a newer preparation for playback leaves alone."""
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
    from euterpes.dsp.sf2 import SoundFont, SoundfontError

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
    keep: bool = False,
) -> str:
    """Take what is to be heard, for :func:`render_sound`, cancelling any render going on.

    The arguments after ``preset`` but ``keep`` are
    :func:`~euterpes.mobile_practice.write_midi_file`'s. ``keep`` is for an export: its render
    neither cancels playback's nor is cancelled by a newer preparation, only by
    :func:`cancel_sound` asked to stop everything. Returns its JSON, with the ``token`` to
    render, the ``file`` the sound is written to in ``folder``, and whether it is ``ready``:
    rendered before, for exactly this, by this version of the app.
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
    # The version too: an update may change how the synthesiser sounds.
    recipe = repr((notes, knocks, font, mark, preset, RATE, __version__))
    target = Path(folder) / f"{hashlib.sha1(recipe.encode()).hexdigest()[:20]}.wav"
    try:
        os.utime(target)  # used now: the last to be pruned
        ready = True
    except OSError:  # never rendered, or pruned or trimmed away by Android meanwhile
        ready = False
    with _lock:
        _latest += 1
        token = _latest
        if not keep:
            _forget(everything=False)
        if not ready:
            _jobs[token] = _Job(notes, knocks, source, preset, target)
            _progress[token] = 0.0
            if keep:
                _kept.add(token)
    return json.dumps(
        {**heard.about(), "token": token, "file": str(target), "ready": ready, "rate": RATE}
    )


def sound_progress(token: int) -> float:
    """The share of a render done, from 0 to 1; 1 when it is done or gone."""
    with _lock:
        return _progress.get(token, 1.0)


def cancel_sound(everything: bool = False) -> str:
    """Stop playback's render going on: the built-in sound was chosen, or the score closed.

    ``everything`` stops an export's render too: the app is going away. Returns "": the app
    reads every call's answer as text, and None would reach it as null.
    """
    with _lock:
        _forget(everything)
    return ""


def _forget(everything: bool) -> None:
    """Drop the renders waiting or going on (they stop at their next block); hold the lock."""
    for token in list(_jobs):
        if everything or token not in _kept:
            _jobs.pop(token, None)
            _progress.pop(token, None)
            _kept.discard(token)


def render_sound(token: int) -> str:
    """Render a prepared sound into its file. Returns "" when done, "cancelled", or why not.

    Runs on a thread of its own: it can take a while, the phone being slower than a desktop.
    Whatever goes wrong is told, never raised: the app would close.
    """
    from euterpes.dsp.sf2 import SoundfontError

    with _lock:
        job = _jobs.get(token)
    if job is None:
        return "cancelled"
    partial = job.target.with_suffix(".part")

    def told(share: float) -> None:
        with _lock:
            if token not in _jobs:
                raise _CancelledError
            _progress[token] = share

    try:
        if not job.target.is_file():  # else rendered meanwhile, for playback or an export
            _render(job, _font(job.font), partial, told)
            os.replace(partial, job.target)
    except _CancelledError:
        return "cancelled"
    except (SoundfontError, OSError) as error:
        return str(error)
    except Exception as error:  # a damaged soundfont the synthesiser trips on, memory
        logger.exception("The soundfont's sound could not be rendered")
        return str(error) or type(error).__name__
    finally:
        with contextlib.suppress(OSError):
            partial.unlink(missing_ok=True)
        with _lock:
            _jobs.pop(token, None)
            _progress.pop(token, None)
            _kept.discard(token)
    _prune(job.target.parent)  # at best: the sound is written whatever befalls the others
    return ""


def key_sounds(folder: str, font: str, preset: str) -> str:
    """The on-screen keys' sound in the chosen soundfont, rendered once, as JSON.

    One note every :data:`KEY_STEP` semitones from :data:`KEY_LOW` to :data:`KEY_HIGH`, each
    held :data:`KEY_HELD` seconds, :data:`KEY_SPAN` seconds apart, in one mono 16-bit WAV file
    in ``folder`` (about 5 MB), which the app's keys play from with a sampler's pitch shift.
    Rendered for this soundfont, sound and version only; the folder keeps no other. Blocks
    while it renders (half a minute or more on a phone): call it on a thread of its own.

    Returns ``{file, rate, low, step, count, span}`` (``span`` in samples), or ``{error}``.
    """
    from euterpes.dsp.sf2 import SoundfontError

    source = Path(font)
    pitches = list(range(KEY_LOW, KEY_HIGH + 1, KEY_STEP))
    try:
        stamp = source.stat()
        recipe = repr((font, stamp.st_mtime_ns, stamp.st_size, preset, pitches, RATE, __version__))
        place = Path(folder)
        target = place / f"keys-{hashlib.sha1(recipe.encode()).hexdigest()[:20]}.wav"
        if not target.is_file():
            place.mkdir(parents=True, exist_ok=True)
            notes = [
                PlayedNote(at * KEY_SPAN, at * KEY_SPAN + KEY_HELD, pitch, 90, 0, 0, -1)
                for at, pitch in enumerate(pitches)
            ]
            partial = target.with_suffix(".part")
            try:
                _render(_Job(notes, [], source, preset, partial), _font(source), partial, _quiet)
                os.replace(partial, target)
            finally:
                with contextlib.suppress(OSError):
                    partial.unlink(missing_ok=True)
        for other in place.glob("keys-*"):  # another soundfont's or sound's: never played again
            if other != target:
                with contextlib.suppress(OSError):
                    other.unlink(missing_ok=True)
    except (SoundfontError, OSError) as error:
        return json.dumps({"error": str(error)})
    except Exception as error:  # a damaged soundfont the synthesiser trips on, memory
        logger.exception("The keys' sound could not be rendered")
        return json.dumps({"error": str(error) or type(error).__name__})
    return json.dumps(
        {
            "file": str(target),
            "rate": RATE,
            "low": KEY_LOW,
            "step": KEY_STEP,
            "count": len(pitches),
            "span": round(KEY_SPAN * RATE),
        }
    )


def _quiet(share: float) -> None:
    """No one waits on the keys' render's progress."""


def _render(job: _Job, font: SoundFont, target: Path, told: Callable[[float], None]) -> None:
    """Play the job's notes and clicks on one synthesiser, block by block, into a WAV file.

    Each block is written as soon as it is rendered, so a long score needs no more memory than
    a short one: the whole sound is never held. The scheduling is the desktop's offline
    render's own loop (:func:`euterpes.dsp.stem_render.render_blocks`): every change is handed
    over just before the block it falls in, a release before an attack at one moment; the
    samples are the same 16-bit PCM.
    """
    from euterpes.dsp.flac import pcm16
    from euterpes.dsp.soundfont import SoundfontSynth
    from euterpes.dsp.stem_render import TAIL_SECONDS, hand_note, render_blocks

    synth = SoundfontSynth(font, _preset(font, job.preset), RATE)

    def hand(playing: RenderingSynth, change: tuple[float, int, Any], at: float) -> None:
        if isinstance(change[2], PlayedNote):
            hand_note(playing, change, at)
        else:
            synth.click(change[2], at)  # the one synthesiser render_blocks is playing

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
    with wave.open(str(target), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(RATE)
        done = 0
        for block in render_blocks(synth, RATE, changes, total, hand):
            writer.writeframes(pcm16(block).astype("<i2", copy=False).tobytes())
            done += len(block)
            told(done / total)


def _font(path: Path) -> SoundFont:
    """The soundfont, opened once while its file is unchanged."""
    from euterpes.dsp.sf2 import SoundFont, SoundfontError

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
    """Keep only the latest used sounds, within :data:`KEPT_BYTES`, and no half-written one.

    At best: a file gone meanwhile (Android trims its cache when it likes) or one that will
    not go is passed over, never a failure.
    """
    found: list[tuple[float, int, Path]] = []
    for sound in folder.glob("*.wav"):
        with contextlib.suppress(OSError):
            stamp = sound.stat()
            found.append((stamp.st_mtime, stamp.st_size, sound))
    found.sort(key=lambda entry: entry[0], reverse=True)
    kept = 0
    for number, (_used, size, sound) in enumerate(found):
        if number > 0 and (number >= KEPT or kept + size > KEPT_BYTES):
            with contextlib.suppress(OSError):
                sound.unlink(missing_ok=True)
        else:
            kept += size
    for partial in folder.glob("*.part"):
        with contextlib.suppress(OSError):
            partial.unlink(missing_ok=True)
