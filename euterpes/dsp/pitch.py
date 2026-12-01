"""Pitch tracking with the YIN method (de Cheveigné and Kawahara, 2002).

YIN finds the period of a sound: the shift at which the sound looks most like itself. It works
on one voice at a time (singing, a wind or string instrument, one line on a keyboard) and is
robust to the loud overtones that fool a simple spectrum peak.

Sound arrives in blocks of any size. The tracker keeps what it has not analysed yet and
analyses one frame every ``hop`` samples, so it reports pitch at a steady rate.
"""

from __future__ import annotations

import numpy as np

from euterpes.core.frames import PitchFrame

FRAME = 2560
"""Samples analysed at once: about 58 ms at 44.1 kHz, enough to find a period of 40 Hz."""

HOP = 512
"""Samples between two analyses: a frame of pitch every 12 ms at 44.1 kHz."""

THRESHOLD = 0.15
"""How unlike itself a sound may be at its period and still have a pitch: lower is stricter."""

LOWEST = 40.0
"""The lowest pitch looked for, in hertz: just under a double bass's low E (41 Hz)."""

HIGHEST = 4300.0
"""The highest pitch looked for, in hertz: just over a piano's top C."""

SILENCE = 0.005
"""Frames quieter than this root mean square level have no pitch."""


class YinTracker:
    """A ``PitchTracker`` that finds the pitch of one voice with the YIN method."""

    def __init__(
        self,
        sample_rate: int = 44100,
        frame: int = FRAME,
        hop: int = HOP,
        threshold: float = THRESHOLD,
        lowest: float = LOWEST,
        highest: float = HIGHEST,
    ) -> None:
        self.sample_rate = sample_rate
        self._frame = frame
        self._hop = hop
        self._threshold = threshold
        self._longest = min(int(sample_rate / lowest), frame // 2)
        self._shortest = max(int(sample_rate / highest), 2)
        self._pending = np.zeros(0, dtype=np.float64)
        self._start = 0.0

    def feed(self, block: np.ndarray, time: float) -> list[PitchFrame]:
        """Take a block of mono samples that starts at ``time`` and return the frames it completes.

        Blocks are expected one after the other. A block that does not follow on from the last
        one starts the stream afresh.
        """
        expected = self._start + len(self._pending) / self.sample_rate
        if not len(self._pending) or abs(time - expected) > self._hop / self.sample_rate:
            self._pending, self._start = np.zeros(0, dtype=np.float64), time
        self._pending = np.concatenate((self._pending, np.asarray(block, dtype=np.float64)))
        found = []
        while len(self._pending) >= self._frame:
            frame = self._pending[: self._frame]
            found.append(PitchFrame(self._start, *self.analyse(frame)))
            self._pending = self._pending[self._hop :]
            self._start += self._hop / self.sample_rate
        return found

    def analyse(self, frame: np.ndarray) -> tuple[float | None, float]:
        """The pitch in hertz of one frame, or None, and its root mean square level."""
        level = float(np.sqrt(np.mean(frame * frame)))
        if level < SILENCE:
            return None, level
        curve = self._normalised_difference(frame)
        period = self._period(curve)
        if period is None:
            return None, level
        return self.sample_rate / period, level

    def _normalised_difference(self, frame: np.ndarray) -> np.ndarray:
        """YIN's cumulative mean normalised difference, for shifts 0 to the longest period."""
        longest = self._longest
        window = len(frame) - longest
        size = 1 << int(np.ceil(np.log2(len(frame) + window)))
        spectrum = np.fft.rfft(frame, size)
        head = np.fft.rfft(frame[:window], size)
        correlation = np.fft.irfft(spectrum * np.conj(head), size)[: longest + 1]
        energy = np.concatenate(([0.0], np.cumsum(frame * frame)))
        shifted = energy[window : window + longest + 1] - energy[: longest + 1]
        difference = energy[window] + shifted - 2 * correlation
        difference[0] = 0.0
        running = np.cumsum(difference[1:])
        curve = np.ones(longest + 1)
        shifts = np.arange(1, longest + 1)
        with np.errstate(divide="ignore", invalid="ignore"):
            curve[1:] = np.where(running > 0, difference[1:] * shifts / running, 1.0)
        return curve

    def _period(self, curve: np.ndarray) -> float | None:
        """The first dip of the curve under the threshold, refined between samples."""
        below = np.nonzero(curve[self._shortest : -1] < self._threshold)[0]
        if not len(below):
            return None
        shift = int(below[0]) + self._shortest
        while shift + 1 < len(curve) - 1 and curve[shift + 1] < curve[shift]:
            shift += 1
        before, here, after = curve[shift - 1], curve[shift], curve[shift + 1]
        bend = before - 2 * here + after
        step = (before - after) / (2 * bend) if bend > 0 else 0.0
        return shift + float(np.clip(step, -1.0, 1.0))
