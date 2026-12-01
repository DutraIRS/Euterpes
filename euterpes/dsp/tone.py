"""A steady tone to tune by, and the mixer that adds it to the rest of the sound.

The tuner sounds the note it is asked for until it is stopped: a fundamental with a few soft
harmonics, so that even the low strings of a bass are heard on small speakers. Its phase runs
on without a break when the note changes, and it fades in and out, so it never clicks.

:meth:`ReferenceTone.render` runs on the audio thread. The other methods only set what it reads
once per block, which is safe from any thread.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

LEVEL = 0.25
"""The peak of the tone, below the music so the two together stay clear."""

FADE_SECONDS = 0.03
"""How long the tone takes to start and to stop."""

STRIKE_SECONDS = 2.5
"""How long a struck tone takes to die away (to a thousandth of its start)."""

_SILENT = 1e-3

_PARTIALS = (1.0, 0.45, 0.25, 0.12)
_NYQUIST_SHARE = 0.45


class ReferenceTone:
    """A tone at any frequency, held until it is stopped.

    Attributes:
        sample_rate: Samples per second of the stream it renders.
    """

    def __init__(self, sample_rate: int = 44100) -> None:
        self.sample_rate = sample_rate
        self._frequency: float | None = None
        self._sounding = 0.0  # the frequency of the last block, kept while fading out
        self._phase = 0.0
        self._gain = 0.0
        self._decay: float | None = None  # per sample, while a struck tone dies away

    @property
    def frequency(self) -> float | None:
        """The frequency asked for, in hertz, or None when stopped."""
        return self._frequency

    @property
    def playing(self) -> bool:
        """Whether a tone is asked for."""
        return self._frequency is not None

    def play(self, frequency: float) -> None:
        """Sound a frequency, in hertz, or move a sounding tone to it.

        Raises:
            ValueError: If the frequency is not positive.
        """
        if frequency <= 0:
            raise ValueError(f"a tone needs a positive frequency, got {frequency}")
        self._frequency = float(frequency)
        self._decay = None

    def strike(self, frequency: float) -> None:
        """Sound a frequency once, as a plucked or struck string: at once, dying away.

        Raises:
            ValueError: If the frequency is not positive.
        """
        self.play(frequency)
        self._sounding = self._frequency or 0.0
        self._gain = 1.0
        self._decay = _SILENT ** (1.0 / (STRIKE_SECONDS * self.sample_rate))

    def stop(self) -> None:
        """Fade the tone out."""
        self._frequency = None
        self._decay = None

    def render(self, frames: int) -> np.ndarray:
        """The next ``frames`` samples of the tone, as float32."""
        if self._decay is not None:
            return self._render_struck(frames)
        asked = self._frequency
        target = 0.0 if asked is None else 1.0
        if asked is not None:
            self._sounding = asked
        if self._gain == 0.0 and target == 0.0:
            return np.zeros(frames, dtype=np.float32)
        step = 1.0 / max(FADE_SECONDS * self.sample_rate, 1.0)
        gains = np.clip(
            self._gain + np.sign(target - self._gain) * step * np.arange(1, frames + 1),
            min(self._gain, target),
            max(self._gain, target),
        )
        phases = self._phases(frames)
        self._gain = float(gains[-1])
        return (LEVEL * gains * self._wave(phases)).astype(np.float32)

    def _render_struck(self, frames: int) -> np.ndarray:
        decay = self._decay or 1.0
        gains = self._gain * decay ** np.arange(1, frames + 1)
        samples = (LEVEL * gains * self._wave(self._phases(frames))).astype(np.float32)
        self._gain = float(gains[-1])
        if self._gain < _SILENT:  # died away: as if stopped
            self._frequency, self._decay, self._gain = None, None, 0.0
        return samples

    def _phases(self, frames: int) -> np.ndarray:
        """The phase of each sample of the next block, carrying it on after the block."""
        step = 2.0 * np.pi * self._sounding / self.sample_rate
        phases = self._phase + step * np.arange(frames)
        self._phase = float((self._phase + step * frames) % (2 * np.pi))
        return phases

    def _wave(self, phases: np.ndarray) -> np.ndarray:
        """The partials that fit below the Nyquist frequency, at a peak near 1."""
        limit = _NYQUIST_SHARE * self.sample_rate / max(self._sounding, 1.0)
        partials = [(n, a) for n, a in enumerate(_PARTIALS, start=1) if n <= limit] or [(1, 1.0)]
        wave = sum(amplitude * np.sin(number * phases) for number, amplitude in partials)
        return np.asarray(wave) / sum(amplitude for _, amplitude in partials)


class LaterSource:
    """A render callback for a source made after the sound card was opened: silence till then."""

    def __init__(self) -> None:
        self.source: Callable[[int], object] | None = None

    def render(self, frames: int) -> np.ndarray:
        """The source's next samples."""
        if self.source is None:
            return np.zeros(frames, dtype=np.float32)
        return np.asarray(self.source(frames), dtype=np.float32)


def mix(*renders: Callable[[int], np.ndarray]) -> Callable[[int], np.ndarray]:
    """One render callback that adds several, kept within -1 to 1."""

    def render(frames: int) -> np.ndarray:
        total = np.zeros(frames, dtype=np.float32)
        for source in renders:
            total += np.asarray(source(frames), dtype=np.float32)
        return np.clip(total, -1.0, 1.0)

    return render
