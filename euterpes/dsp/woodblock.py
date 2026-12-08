"""The woodblock the rhythm game listens with: a short, dry knock, with nothing but numpy.

A woodblock is struck, not held. Its sound is two modes a woodblock's hollow has, a tone and a
half apart, each dying away within a dozen milliseconds, and a breath of noise where the stick
lands. A note's pitch moves the modes a semitone for a semitone, around B4, the pitch a rhythm is
written on. Releasing a note does nothing: the knock ends by itself. The metronome's clicks are
the synthesiser's own (:mod:`euterpes.dsp.click`), so a count-in sounds as it does everywhere.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from threading import Lock

import numpy as np

from euterpes.dsp.click import make_click, mix_click

HIT_SECONDS = 0.08
"""How long a knock is: by its end every mode has fallen close to silence."""

FADE_SECONDS = 0.01
"""How fast ``silence`` fades a knock still sounding."""

LEVEL = 0.8
"""The peak of a knock at full velocity, within -1 to 1."""

REST_PITCH = 71
"""B4, the pitch a rhythm is written on, whose knock has the modes as tuned here."""

VELOCITY_CURVE = 1.2
"""How the velocity grows the knock's strength, as the built-in synthesiser's voices do."""

_MODES = ((1720.0, 0.012), (2540.0, 0.008))
"""Each mode: its frequency in hertz at the rest pitch, and its decay in seconds."""

_NOISE_SECONDS = 0.003
_NOISE_DECAY = 0.001
_NOISE_SHARE = 0.3


def make_woodblock(sample_rate: int, pitch: int = REST_PITCH) -> np.ndarray:
    """One knock of a woodblock at ``pitch``, at full velocity, as float32 samples within -1 to 1.

    Args:
        sample_rate: Samples per second of the stream the knock is mixed into.
        pitch: The MIDI number struck; B4 has the modes as tuned, an octave up a tone higher.
    """
    time = np.arange(round(HIT_SECONDS * sample_rate), dtype=np.float64) / sample_rate
    shape = 2.0 ** ((pitch - REST_PITCH) / 12)
    sound = np.zeros_like(time)
    for frequency, decay in _MODES:
        sound += np.sin(2.0 * np.pi * frequency * shape * time) * np.exp(-time / decay)
    noise_at = np.arange(round(_NOISE_SECONDS * sample_rate), dtype=np.float64) / sample_rate
    noise = np.random.default_rng(1).standard_normal(len(noise_at)) * np.exp(
        -noise_at / _NOISE_DECAY
    )
    sound[: len(noise)] += _NOISE_SHARE * noise
    peak = float(np.abs(sound).max()) or 1.0
    return (sound * (LEVEL / peak)).astype(np.float32)


@dataclass(frozen=True, slots=True)
class _Knock:
    """One knock or click scheduled: where it begins, and its samples at their strength."""

    start: int
    samples: np.ndarray


class WoodblockSynth:
    """A synthesiser behind the ``Synth`` port that sounds every note as a woodblock.

    Attributes:
        sample_rate: Samples per second of the stream it renders.
    """

    def __init__(self, sample_rate: int = 44100) -> None:
        self.sample_rate = sample_rate
        self._position = 0
        self._knocks: list[_Knock] = []
        self._sounds: dict[int, np.ndarray] = {}
        self._clicks = {accent: make_click(sample_rate, accent) for accent in (False, True)}
        self._lock = Lock()

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        """Strike a woodblock at stream time ``at``, as loud as the velocity asks."""
        gain = (min(max(velocity, 1), 127) / 127.0) ** VELOCITY_CURVE
        with self._lock:
            if pitch not in self._sounds:
                self._sounds[pitch] = make_woodblock(self.sample_rate, pitch)
            self._knocks.append(_Knock(self._sample_at(at), self._sounds[pitch] * gain))

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """Nothing: a woodblock is struck, and its knock ends by itself."""

    def use_sounds(self, sounds: Mapping[int, int]) -> None:
        """Nothing: there is one woodblock."""

    def click(self, accent: bool, at: float) -> None:
        """Sound one metronome click at stream time ``at``."""
        with self._lock:
            self._knocks.append(_Knock(self._sample_at(at), self._clicks[accent]))

    def silence(self) -> None:
        """Drop what is still to sound, and fade what is sounding within ten milliseconds."""
        with self._lock:
            kept = []
            for knock in self._knocks:
                at = self._position - knock.start
                if at <= 0 or at >= len(knock.samples):
                    continue
                samples = np.array(knock.samples)
                length = min(round(FADE_SECONDS * self.sample_rate), len(samples) - at)
                samples[at : at + length] *= np.linspace(1.0, 0.0, length, endpoint=False)
                samples[at + length :] = 0.0
                kept.append(_Knock(knock.start, samples))
            self._knocks = kept

    def render(self, frames: int) -> np.ndarray:
        """The next ``frames`` samples of the knocks and clicks, as float32 within -1 to 1."""
        with self._lock:
            block = np.zeros(frames, dtype=np.float64)
            self._knocks = [
                knock for knock in self._knocks if mix_click(block, knock, self._position)
            ]
            self._position += frames
        return np.clip(block, -1.0, 1.0).astype(np.float32)

    def _sample_at(self, at: float) -> int:
        """A stream time as a sample position, never before the next sample to render."""
        return max(round(at * self.sample_rate), self._position)


__all__ = ["HIT_SECONDS", "LEVEL", "REST_PITCH", "WoodblockSynth", "make_woodblock"]
