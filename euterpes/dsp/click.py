"""The metronome click as a sample buffer.

Kept separate from :class:`euterpes.dsp.synth.AdditiveSynth` only so the click sound can be
built and inspected on its own; the synthesiser simply mixes these buffers into its output.
"""

from __future__ import annotations

import numpy as np

CLICK_SECONDS = 0.002
"""Length of the burst in seconds (2 ms)."""

_BASE_GAIN = 0.5
_ACCENT_GAIN = 1.0


def make_click(sample_rate: int, accent: bool) -> np.ndarray:
    """Return a short metronome click: noise plus a 1 kHz sine.

    Args:
        sample_rate: Samples per second of the stream the click will be mixed into.
        accent: Whether this is a downbeat click, which is louder.

    Returns:
        A float32 array of length ``CLICK_SECONDS * sample_rate`` with values in -1 to 1.
    """
    frames = int(CLICK_SECONDS * sample_rate)
    t = np.arange(frames, dtype=np.float64) / sample_rate
    noise = np.random.default_rng(seed=0).uniform(-1.0, 1.0, frames)
    gain = _ACCENT_GAIN if accent else _BASE_GAIN
    burst = 0.6 * noise + 0.4 * np.sin(2.0 * np.pi * 1000.0 * t)
    envelope = np.exp(-t / (CLICK_SECONDS / 4.0))
    return (gain * burst * envelope).astype(np.float32)
