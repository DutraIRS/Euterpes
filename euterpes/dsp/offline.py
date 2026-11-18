"""Rendering a whole score to audio, offline: no sound card, just the numbers.

The performance is rendered block by block, as the sound card would hear it: each note is handed
to the built-in synthesiser just before the block it starts in, so the synthesiser never holds
more than the notes sounding at once. Used for WAV export and to give a library piece a first
hearing the moment it is added, with no external program asked for.
"""

from __future__ import annotations

import wave
from collections.abc import Callable
from pathlib import Path
from typing import Protocol

import numpy as np

from euterpes.core.model import Score
from euterpes.core.playback import performance
from euterpes.core.ports import Synth
from euterpes.core.timing import Timeline
from euterpes.dsp.synth import AdditiveSynth

TAIL_SECONDS = 2.0
"""Extra silence rendered after the last note, so its release is not cut short."""


BLOCK_FRAMES = 4096
"""Samples rendered at a time."""


class RenderingSynth(Synth, Protocol):
    """A synthesiser that can also be rendered in blocks."""

    def render(self, frames: int) -> np.ndarray:
        """The next ``frames`` samples."""
        ...


SynthFactory = Callable[[int], RenderingSynth]
"""Makes a synthesiser for a sample rate."""


def render_score(
    score: Score, sample_rate: int = 44100, synth_factory: SynthFactory | None = None
) -> np.ndarray:
    """The whole performance of a score, as float32 samples within -1 to 1.

    Args:
        score: What to render.
        sample_rate: Samples per second.
        synth_factory: Makes the synthesiser that plays it; the built-in one when None.
    """
    notes = performance(score, Timeline(score))
    changes = sorted(
        [(note.end, 0, note) for note in notes] + [(note.start, 1, note) for note in notes],
        key=lambda change: (change[0], change[1]),  # a release before an attack at one moment
    )
    duration = max((note.end for note in notes), default=0.0) + TAIL_SECONDS
    total = max(round(duration * sample_rate), 1)
    synth = (synth_factory or AdditiveSynth)(sample_rate)
    samples = np.empty(total, dtype=np.float32)
    upcoming = 0
    for begin in range(0, total, BLOCK_FRAMES):
        frames = min(BLOCK_FRAMES, total - begin)
        until = (begin + frames) / sample_rate
        while upcoming < len(changes) and changes[upcoming][0] < until:
            at, attack, note = changes[upcoming]
            if attack:
                synth.note_on(note.pitch, note.velocity, note.staff, at)
            else:
                synth.note_off(note.pitch, note.staff, at)
            upcoming += 1
        samples[begin : begin + frames] = synth.render(frames)
    return samples


def write_wav(path: Path, samples: np.ndarray, sample_rate: int = 44100) -> None:
    """Write mono float32 samples within -1 to 1 as a 16-bit PCM WAV file.

    Raises:
        OSError: If the file cannot be written.
    """
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(sample_rate)
        writer.writeframes(pcm.tobytes())
