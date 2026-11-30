"""The sound of a practice take, worked out again from what was kept.

The program's own notes and clicks are played once more through a synthesiser, exactly when they
sounded. Over them goes the microphone's recording when there is one; otherwise the keys you
played are sounded too. Replay and the audio export use the same mix, so they sound alike.
"""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

from euterpes.core.lilypond import parse
from euterpes.core.playback import performance
from euterpes.core.scheduler import sounds_of
from euterpes.core.take import CLICK, OFF, ON, Take
from euterpes.core.timing import Timeline
from euterpes.dsp.offline import SynthFactory
from euterpes.dsp.synth import AdditiveSynth

BLOCK_FRAMES = 1024
"""Samples rendered at a time."""

TAIL_SECONDS = 1.0
"""Sound rendered after the run ends, so that a last release is not cut short."""

LIVE_CHANNEL = 127
"""The channel the program sounded your keys on, as an echo; the mix adds your keys itself."""

KEY_CHANNEL = 126
"""The channel of your keys in the mix."""


def render_take(
    take: Take,
    sample_rate: int = 44100,
    synth_factory: SynthFactory | None = None,
    microphone: tuple[np.ndarray, int] | None = None,
) -> np.ndarray:
    """The take's whole sound, as float32 samples within -1 to 1.

    Args:
        take: The run.
        sample_rate: Samples per second of the result.
        synth_factory: Makes the synthesiser that plays the notes; the built-in one when None.
        microphone: The microphone's samples and their rate, if the take has them.
    """
    heard = microphone is not None and take.microphone is not None
    changes = [
        (event.time, event.kind, event.pitch, event.velocity, event.channel, event.accent)
        for event in take.sounds
        if event.channel != LIVE_CHANNEL
    ]
    if not heard:
        changes += [
            (key.time, ON if key.velocity else OFF, key.pitch, key.velocity, KEY_CHANNEL, False)
            for key in take.keys
        ]
    changes.sort(key=lambda change: change[0])
    total = max(round((take.duration + TAIL_SECONDS) * sample_rate), 1)
    synth = (synth_factory or AdditiveSynth)(sample_rate)
    score = parse(take.score).score  # the staves' own sounds, as they played in the run
    synth.use_sounds(sounds_of(performance(score, Timeline(score))))
    samples = np.empty(total, dtype=np.float32)
    upcoming = 0
    for begin in range(0, total, BLOCK_FRAMES):
        frames = min(BLOCK_FRAMES, total - begin)
        until = (begin + frames) / sample_rate
        while upcoming < len(changes) and changes[upcoming][0] < until:
            at, kind, pitch, velocity, channel, accent = changes[upcoming]
            if kind == ON:
                synth.note_on(pitch, velocity, channel, at)
            elif kind == OFF:
                synth.note_off(pitch, channel, at)
            elif kind == CLICK:
                synth.click(accent, at)
            else:
                synth.silence()
            upcoming += 1
        samples[begin : begin + frames] = synth.render(frames)
    if microphone is not None and take.microphone is not None:
        _lay_over(samples, microphone, take.microphone, sample_rate)
    return np.clip(samples, -1.0, 1.0)


def _lay_over(
    samples: np.ndarray, microphone: tuple[np.ndarray, int], start: float, sample_rate: int
) -> None:
    """Add the microphone's sound from ``start`` seconds, brought to the mix's rate."""
    heard, rate = microphone
    if rate != sample_rate and len(heard):
        wanted = round(len(heard) * sample_rate / rate)
        spots = np.arange(wanted) * rate / sample_rate
        heard = np.interp(spots, np.arange(len(heard)), heard).astype(np.float32)
    offset = round(start * sample_rate)
    if offset < 0:
        heard, offset = heard[-offset:], 0
    part = heard[: max(len(samples) - offset, 0)]
    samples[offset : offset + len(part)] += part


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    """A mono 16-bit WAV file as float32 samples and their rate.

    Raises:
        OSError: If the file cannot be read or is not such a WAV file.
    """
    try:
        with wave.open(str(path), "rb") as reader:
            if reader.getnchannels() != 1 or reader.getsampwidth() != 2:
                raise OSError(f"not a mono 16-bit WAV file: {path}")
            data = reader.readframes(reader.getnframes())
            rate = reader.getframerate()
    except (wave.Error, EOFError) as error:
        raise OSError(f"not a WAV file: {path}") from error
    return np.frombuffer(data, dtype="<i2").astype(np.float32) / 32767.0, rate
