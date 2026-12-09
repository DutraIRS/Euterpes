"""Rendering a whole score to audio, offline: no sound card, just the numbers.

The performance is rendered block by block, as the sound card would hear it: each note is handed
to the built-in synthesiser just before the block it starts in, so the synthesiser never holds
more than the notes sounding at once. Used for WAV export and to give a library piece a first
hearing the moment it is added, with no external program asked for.

The block-scheduling loop itself lives in :mod:`euterpes.dsp.stem_render`, where the render-first
playback engine reuses it one stem at a time.
"""

from __future__ import annotations

import wave
from collections.abc import Callable
from pathlib import Path

import numpy as np

from euterpes.core.model import Score
from euterpes.core.playback import performance
from euterpes.core.timing import Timeline
from euterpes.dsp.flac import pcm16_chunks
from euterpes.dsp.stem_render import BLOCK_FRAMES as BLOCK_FRAMES
from euterpes.dsp.stem_render import TAIL_SECONDS as TAIL_SECONDS
from euterpes.dsp.stem_render import RenderingSynth as RenderingSynth
from euterpes.dsp.stem_render import SynthFactory as SynthFactory
from euterpes.dsp.stem_render import render_notes
from euterpes.dsp.synth import AdditiveSynth


def render_score(
    score: Score,
    sample_rate: int = 44100,
    synth_factory: SynthFactory | None = None,
    progress: Callable[[float], None] | None = None,
) -> np.ndarray:
    """The whole performance of a score, as float32 samples within -1 to 1.

    Args:
        score: What to render.
        sample_rate: Samples per second.
        synth_factory: Makes the synthesiser that plays it; the built-in one when None.
        progress: Told the share rendered, from 0 to 1, after every block.
    """
    notes = performance(score, Timeline(score))
    return render_notes(notes, sample_rate, synth_factory or AdditiveSynth, progress=progress)


def write_wav(path: Path, samples: np.ndarray, sample_rate: int = 44100) -> None:
    """Write mono float32 samples within -1 to 1 as a 16-bit PCM WAV file.

    The samples are converted a few seconds at a time, so a long sound is not copied whole.

    Raises:
        OSError: If the file cannot be written.
    """
    flat = np.asarray(samples).reshape(-1)
    with wave.open(str(path), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(sample_rate)
        writer.setnframes(len(flat))  # the header is then right from the start
        for chunk in pcm16_chunks(flat):
            writer.writeframesraw(chunk.tobytes())
