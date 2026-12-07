"""Hearing the pitch in sound files: WAV with the standard library, the rest with miniaudio.

miniaudio (MIT licence, through the ``miniaudio`` package) decodes MP3, FLAC, Ogg Vorbis and
every kind of WAV. Without it, plain PCM WAV files can still be read. Files are decoded in
blocks and mixed down to one channel at :data:`RATE`, so a long recording never sits in
memory whole; nothing is written to disk.
"""

from __future__ import annotations

import wave
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from euterpes.core.frames import PitchFrame
from euterpes.core.ports import Watch
from euterpes.dsp.attacks import AttackTracker
from euterpes.dsp.pitch import YinTracker

RATE = 22050
"""The rate sound is listened to at: enough for pitches up to the tracker's highest."""

BLOCK = 8192
"""Samples decoded at once."""

FRAME = 1024
HOP = 256
"""Samples analysed at once, and between two analyses: a frame every 12 ms."""

DECODED = frozenset({".wav", ".mp3", ".flac", ".ogg"})
"""The suffixes miniaudio decodes."""

MISSING = "the audio decoder (miniaudio) is not installed"


def _miniaudio() -> Any | None:
    try:
        import miniaudio
    except ImportError:
        return None
    return miniaudio


class SoundFiles:
    """A ``SoundFileListener`` that tracks the pitch of a file with YIN."""

    def can_read(self, suffix: str) -> bool:
        """WAV always; MP3, FLAC and Ogg when miniaudio is installed."""
        suffix = suffix.lower()
        return suffix == ".wav" or (suffix in DECODED and _miniaudio() is not None)

    def listen(self, path: Path, limit: float, watch: Watch | None = None) -> list[PitchFrame]:
        """The pitch frames of the file's first ``limit`` seconds.

        ``watch`` hears how much is listened to, and stops the listening: what was heard by
        then is returned.
        """
        tracker = YinTracker(sample_rate=RATE, frame=FRAME, hop=HOP)
        attacks = AttackTracker(FRAME, HOP)
        frames: list[PitchFrame] = []
        heard = 0
        length = min(_seconds(path) or limit, limit) * RATE
        for block in self._blocks(path):
            block = block[: max(int(limit * RATE) - heard, 0)]
            if not len(block) or (watch is not None and watch.stopped.is_set()):
                break
            if watch is not None and length > 0:
                watch.reached(min(heard / length, 1.0))
            pitches = tracker.feed(block, heard / RATE)
            frames.extend(
                replace(frame, attack=attack)
                for frame, attack in zip(pitches, attacks.feed(block), strict=True)
            )
            heard += len(block)
        return frames

    def _blocks(self, path: Path) -> Iterator[np.ndarray]:
        decoder = _miniaudio()
        if decoder is not None:
            yield from _decoded(decoder, path)
        elif path.suffix.lower() == ".wav":
            yield from _wav_blocks(path)
        else:
            raise OSError(f"cannot read {path.name}: {MISSING}")


def _seconds(path: Path) -> float | None:
    """How long a sound file plays, or None if that cannot be told before it is read."""
    decoder = _miniaudio()
    if decoder is not None:
        try:
            return float(decoder.get_file_info(str(path)).duration)
        except (decoder.MiniaudioError, OSError):
            return None
    try:
        with wave.open(str(path), "rb") as reader:
            return reader.getnframes() / reader.getframerate()
    except (wave.Error, EOFError, OSError, ZeroDivisionError):
        return None


def _decoded(decoder: Any, path: Path) -> Iterator[np.ndarray]:
    try:
        stream = decoder.stream_file(
            str(path),
            output_format=decoder.SampleFormat.FLOAT32,
            nchannels=1,
            sample_rate=RATE,
            frames_to_read=BLOCK,
        )
        for block in stream:
            yield np.frombuffer(block, dtype=np.float32).astype(np.float64)
    except decoder.DecodeError as error:
        raise OSError(f"cannot decode {path.name}: {error}") from error


def _wav_blocks(path: Path) -> Iterator[np.ndarray]:
    """Mono blocks of a PCM WAV file at :data:`RATE`, resampled by linear interpolation."""
    try:
        with wave.open(str(path), "rb") as reader:
            yield from _pcm_blocks(reader, path.name)
    except (wave.Error, EOFError) as error:
        raise OSError(f"cannot read {path.name}: {error}") from error


def _pcm_blocks(reader: wave.Wave_read, name: str) -> Iterator[np.ndarray]:
    width, channels, rate = reader.getsampwidth(), reader.getnchannels(), reader.getframerate()
    if width not in (1, 2, 4):
        raise OSError(f"cannot read {name}: {8 * width}-bit samples")
    kind = {1: np.uint8, 2: np.int16, 4: np.int32}[width]
    scale = {1: 255.0, 2: 32767.0, 4: 2147483647.0}[width]  # the kind's largest value
    step = rate / RATE
    start = 0.0
    while chunk := reader.readframes(BLOCK):
        samples = np.frombuffer(chunk, dtype=kind).astype(np.float64)
        if width == 1:
            samples -= 128.0
        mono = samples.reshape(-1, channels).mean(axis=1) / scale
        times = np.arange(start, len(mono), step)
        yield np.interp(times, np.arange(len(mono)), mono)
        start = (times[-1] + step - len(mono)) if len(times) else start - len(mono)
