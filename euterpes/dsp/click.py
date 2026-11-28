"""The sound of the metronome: a short, bright tick.

A click is a sine burst that dies away in a few milliseconds. The accented click is higher and
louder, so the first beat of a bar is heard without looking.
"""

from __future__ import annotations

import numpy as np

CLICK_SECONDS = 0.04
"""The length of one click."""

_DECAY_SECONDS = 0.006
_ACCENT = (1568.0, 0.9)
_PLAIN = (1046.5, 0.6)


def make_click(sample_rate: int, accent: bool) -> np.ndarray:
    """One metronome click as samples.

    Args:
        sample_rate: Samples per second of the stream the click is mixed into.
        accent: Whether this is the first beat of a bar, which sounds higher and louder.

    Returns:
        A float32 array of ``CLICK_SECONDS * sample_rate`` samples within -1 to 1.
    """
    frequency, gain = _ACCENT if accent else _PLAIN
    time = np.arange(int(CLICK_SECONDS * sample_rate), dtype=np.float64) / sample_rate
    burst = np.sin(2.0 * np.pi * frequency * time) * np.exp(-time / _DECAY_SECONDS)
    return (gain * burst).astype(np.float32)


def mix_click(block: np.ndarray, click: object, position: int) -> bool:
    """Add one click to ``block``, whose first sample is the stream's ``position``.

    The click carries ``start`` and ``samples``. Returns whether it still has sound
    to play after this block, so the caller can drop it when that is false.
    """
    until = position + len(block)
    last = click.start + len(click.samples)
    begin, stop = max(click.start, position), min(until, last)
    if stop > begin:
        sound = click.samples[begin - click.start : stop - click.start]
        block[begin - position : stop - position] += sound
    return last > until
