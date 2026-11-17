"""Rendering a whole score to audio, offline: no sound card, just the numbers.

Every note is scheduled on the built-in synthesiser at its performance time, then the whole span
is rendered in one block. Used to give a library piece a first hearing the moment it is added,
with no external program asked for.
"""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

from euterpes.core.model import Score
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline
from euterpes.dsp.synth import AdditiveSynth

TAIL_SECONDS = 2.0
"""Extra silence rendered after the last note, so its release is not cut short."""


def render_score(score: Score, sample_rate: int = 44100) -> np.ndarray:
    """The whole performance of a score, as float32 samples within -1 to 1."""
    timeline = Timeline(score)
    notes = performance(score, timeline)
    synth = AdditiveSynth(sample_rate)
    for note in notes:
        synth.note_on(note.pitch, note.velocity, note.staff, note.start)
        synth.note_off(note.pitch, note.staff, note.end)
    duration = (max((note.end for note in notes), default=0.0)) + TAIL_SECONDS
    return synth.render(max(round(duration * sample_rate), 1))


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
