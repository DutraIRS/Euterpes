"""A small additive synthesiser: enough to hear a score, with no sound files.

Each note is a handful of sine partials under one envelope: a quick attack, a slow fade like a
struck string, and a short release. It will not be mistaken for a piano, but notes are clear,
repeated notes can be told apart, and chords stay clean. A sampled instrument can replace it
later behind the same :class:`~euterpes.core.ports.Synth` port.

Notes are placed on the sample they were asked for, so playback is exact however irregularly the
interface thread hands them over. :meth:`AdditiveSynth.render` runs on the audio thread and the
other methods on the interface thread, so a lock guards what they share.
"""

from __future__ import annotations

from dataclasses import dataclass
from threading import Lock

import numpy as np

from euterpes.dsp.click import make_click

ATTACK_SECONDS = 0.004
"""How long a note takes to reach full strength."""

DECAY_SECONDS = 1.2
"""The time constant of the fade of a held note."""

SUSTAIN_LEVEL = 0.3
"""The strength a held note fades towards, as a share of its peak."""

RELEASE_SECONDS = 0.12
"""How long a released note takes to fall by 60 dB."""

FADE_SECONDS = 0.01
"""How long :meth:`AdditiveSynth.silence` takes to quieten what is sounding: no pop."""

MAX_VOICES = 48
"""The most notes that sound together. Beyond it the oldest is dropped."""

_PARTIALS = (1.0, 0.5, 0.3, 0.18, 0.1, 0.05)
_VOICE_GAIN = 0.3
_NYQUIST_SHARE = 0.45
_SILENT = 6.9  # exp(-6.9) is a fall of 60 dB
_A4_MIDI, _A4_HERTZ = 69, 440.0


@dataclass(slots=True)
class _Voice:
    """One sounding or scheduled note. Positions are sample counts of the stream.

    Attributes:
        start: Where the note begins.
        end: Where its release begins, once :meth:`AdditiveSynth.note_off` has been called.
        cut: Where a quick fade begins, once :meth:`AdditiveSynth.silence` has been called.
    """

    pitch: int
    channel: int
    gain: float
    start: int
    end: int | None = None
    cut: int | None = None


@dataclass(frozen=True, slots=True)
class _Click:
    """One scheduled metronome click."""

    start: int
    samples: np.ndarray


class AdditiveSynth:
    """A software synthesiser behind the ``Synth`` port.

    Attributes:
        sample_rate: Samples per second of the stream it renders.
    """

    def __init__(self, sample_rate: int = 44100) -> None:
        self.sample_rate = sample_rate
        self._position = 0
        self._voices: list[_Voice] = []
        self._clicks: list[_Click] = []
        self._click_sounds = {accent: make_click(sample_rate, accent) for accent in (False, True)}
        self._lock = Lock()

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        """Start a note at stream time ``at``. A time in the past means now."""
        gain = _VOICE_GAIN * (min(max(velocity, 1), 127) / 127.0) ** 1.5
        with self._lock:
            if len(self._voices) >= MAX_VOICES:
                del self._voices[0]
            self._voices.append(_Voice(pitch, channel, gain, self._sample_at(at)))

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """Release the latest unreleased note of this pitch on this channel."""
        with self._lock:
            end = self._sample_at(at)
            for voice in reversed(self._voices):
                if voice.pitch == pitch and voice.channel == channel and voice.end is None:
                    voice.end = max(end, voice.start + 1)
                    return

    def click(self, accent: bool, at: float) -> None:
        """Sound one metronome click at stream time ``at``."""
        with self._lock:
            self._clicks.append(_Click(self._sample_at(at), self._click_sounds[accent]))

    def silence(self) -> None:
        """Drop everything scheduled and fade out everything sounding, within 10 ms."""
        with self._lock:
            self._clicks.clear()
            self._voices = [voice for voice in self._voices if voice.start < self._position]
            for voice in self._voices:
                if voice.cut is None:
                    voice.cut = self._position

    def render(self, frames: int) -> np.ndarray:
        """The next ``frames`` samples of the mix, as float32 within -1 to 1."""
        with self._lock:
            block = np.zeros(frames, dtype=np.float64)
            self._voices = [voice for voice in self._voices if self._mix_voice(block, voice)]
            self._clicks = [click for click in self._clicks if self._mix_click(block, click)]
            self._position += frames
        return np.tanh(block).astype(np.float32)

    @property
    def position(self) -> int:
        """Samples rendered so far: where the stream it plays into is."""
        return self._position

    def catch_up(self, position: int) -> None:
        """Go on from a stream position it has not rendered to, as when switched in late."""
        with self._lock:
            self._position = max(self._position, position)

    def _sample_at(self, at: float) -> int:
        """A stream time as a sample position, never before the next sample to render."""
        return max(round(at * self.sample_rate), self._position)

    def _mix_voice(self, block: np.ndarray, voice: _Voice) -> bool:
        """Add one voice to the block. Returns whether it has more to play afterwards."""
        until = self._position + len(block)
        last = self._last_sample(voice)
        begin, stop = max(voice.start, self._position), until if last is None else min(until, last)
        if stop > begin:
            offsets = np.arange(begin - voice.start, stop - voice.start, dtype=np.float64)
            wave = self._partials(voice.pitch, offsets) * self._envelope(voice, offsets)
            block[begin - self._position : stop - self._position] += voice.gain * wave
        return last is None or last > until

    def _last_sample(self, voice: _Voice) -> int | None:
        """Where a voice falls silent, or None while it is held."""
        ends = []
        if voice.end is not None:
            ends.append(voice.end + round(RELEASE_SECONDS * self.sample_rate))
        if voice.cut is not None:
            ends.append(voice.cut + round(FADE_SECONDS * self.sample_rate))
        return min(ends, default=None)

    def _partials(self, pitch: int, offsets: np.ndarray) -> np.ndarray:
        """The sum of the partials of a pitch at sample offsets from its start, at peak 1."""
        frequency = _A4_HERTZ * 2.0 ** ((pitch - _A4_MIDI) / 12.0)
        count = max(1, min(len(_PARTIALS), int(_NYQUIST_SHARE * self.sample_rate / frequency)))
        phase = 2.0 * np.pi * frequency / self.sample_rate * offsets
        wave = np.zeros_like(offsets)
        for number, amplitude in enumerate(_PARTIALS[:count], start=1):
            wave += amplitude * np.sin(number * phase)
        return wave / sum(_PARTIALS[:count])

    def _envelope(self, voice: _Voice, offsets: np.ndarray) -> np.ndarray:
        """The loudness curve of a voice at sample offsets from its start."""
        seconds = offsets / self.sample_rate
        envelope = np.minimum(seconds / ATTACK_SECONDS, 1.0)
        envelope *= SUSTAIN_LEVEL + (1.0 - SUSTAIN_LEVEL) * np.exp(-seconds / DECAY_SECONDS)
        for since, length in ((voice.end, RELEASE_SECONDS), (voice.cut, FADE_SECONDS)):
            if since is not None:
                elapsed = np.maximum(seconds - (since - voice.start) / self.sample_rate, 0.0)
                envelope *= np.exp(-_SILENT * elapsed / length)
        return envelope

    def _mix_click(self, block: np.ndarray, click: _Click) -> bool:
        """Add one click to the block. Returns whether it has more to play afterwards."""
        until = self._position + len(block)
        last = click.start + len(click.samples)
        begin, stop = max(click.start, self._position), min(until, last)
        if stop > begin:
            sound = click.samples[begin - click.start : stop - click.start]
            block[begin - self._position : stop - self._position] += sound
        return last > until
