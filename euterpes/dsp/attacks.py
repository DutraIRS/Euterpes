"""Finding where notes are struck: the spectral flux of sound, frame by frame.

A struck note brings new energy across the spectrum at once, even when the same pitch was
already sounding and the level hardly changes. The flux of a frame is how much the magnitude
spectrum (on a log scale) grew since the frame before, as a share of the whole: near 0 while a
sound holds or fades, high at an attack. Frames are cut as :class:`euterpes.dsp.pitch.YinTracker`
cuts them, so the two can be read side by side.
"""

from __future__ import annotations

import numpy as np

COMPRESSION = 100.0
"""How strongly magnitudes are compressed before comparing: quiet partials count too."""


class AttackTracker:
    """Measures the spectral flux of a stream of sound, one value per frame."""

    def __init__(self, frame: int, hop: int) -> None:
        self._frame = frame
        self._hop = hop
        self._window = np.hanning(frame)
        self._pending = np.zeros(0, dtype=np.float64)
        self._previous: np.ndarray | None = None

    def feed(self, block: np.ndarray) -> list[float]:
        """Take the next block of mono samples and return the flux of each frame it completes."""
        self._pending = np.concatenate((self._pending, np.asarray(block, dtype=np.float64)))
        found = []
        while len(self._pending) >= self._frame:
            spectrum = np.abs(np.fft.rfft(self._pending[: self._frame] * self._window))
            magnitude = np.log1p(COMPRESSION * spectrum)
            if self._previous is None:
                found.append(0.0)
            else:
                growth = np.maximum(magnitude - self._previous, 0.0).sum()
                found.append(float(growth / (magnitude.sum() + 1e-9)))
            self._previous = magnitude
            self._pending = self._pending[self._hop :]
        return found
