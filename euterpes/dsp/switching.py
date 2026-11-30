"""Sounds that can be swapped while the sound card keeps running.

The sound card is opened once with one render callback. :class:`SwitchingSynth` and
:class:`SwitchingTone` sit behind that callback and hand the work to whichever sound is chosen:
the built-in one, or a SoundFont preset. A sound that is replaced fades out for a moment
instead of cutting off.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from threading import Lock
from typing import Protocol

import numpy as np

from euterpes.dsp.soundfont import SoundfontSynth
from euterpes.dsp.tone import LEVEL, ReferenceTone

RETIRE_BLOCKS = 4
"""How many blocks a replaced sound is still rendered, to finish its fade."""

_A4_MIDI, _A4_HERTZ = 69, 440.0
_TONE_GAIN = LEVEL / 0.3  # a sampled note is about as loud as the reference tone


class _Sound(Protocol):
    """What :class:`SwitchingSynth` needs of the synthesiser behind it."""

    sample_rate: int

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        """Start a note."""
        ...

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """Release a note."""
        ...

    def click(self, accent: bool, at: float) -> None:
        """Sound a click."""
        ...

    def silence(self) -> None:
        """Quieten everything."""
        ...

    def use_sounds(self, sounds: Mapping[int, int]) -> None:
        """Play these channels in these General MIDI sounds."""
        ...

    def render(self, frames: int) -> np.ndarray:
        """The next samples."""
        ...

    @property
    def position(self) -> int:
        """Samples rendered so far."""
        ...

    def catch_up(self, position: int) -> None:
        """Go on from a stream position it has not rendered to."""
        ...


class SwitchingSynth:
    """A synthesiser that forwards to the one in use, which can change at any time.

    Attributes:
        sample_rate: Samples per second of the stream it renders.
    """

    def __init__(self, default: _Sound) -> None:
        self.sample_rate = default.sample_rate
        self._default = default
        self._current = default
        self._retiring: list[tuple[_Sound, int]] = []
        self._lock = Lock()
        self._track: np.ndarray | None = None
        self._played = 0
        self._sounds: dict[int, int] = {}

    def play_track(self, samples: np.ndarray, start: int = 0) -> None:
        """Play ready-made samples at this stream's rate, from ``start``, over the other sound."""
        with self._lock:
            self._track, self._played = samples, max(start, 0)

    def stop_track(self) -> None:
        """Stop the samples of :meth:`play_track`."""
        with self._lock:
            self._track = None

    @property
    def current(self) -> _Sound:
        """The synthesiser sounding now."""
        return self._current

    def use(self, synth: _Sound | None) -> None:
        """Play through ``synth`` from now on, or through the built-in one when None."""
        chosen = synth or self._default
        with self._lock:
            if chosen is self._current:
                return
            self._current.silence()
            if self._current is not self._default:  # the built-in one is always rendered
                self._retiring = [*self._retiring, (self._current, RETIRE_BLOCKS)]
            # Notes are timed in stream seconds. A synthesiser made while the stream already
            # plays has rendered nothing: it would start every note that much later, in
            # silence. The built-in one is always rendered, so it knows where the stream is.
            chosen.catch_up(self._default.position)
            chosen.use_sounds(self._sounds)
            self._current = chosen

    def use_sounds(self, sounds: Mapping[int, int]) -> None:
        """Play these channels in these General MIDI sounds, whichever synthesiser is chosen."""
        self._sounds = dict(sounds)
        self._current.use_sounds(self._sounds)

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        """Start a note on the synthesiser in use."""
        self._current.note_on(pitch, velocity, channel, at)

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """Release a note on the synthesiser in use."""
        self._current.note_off(pitch, channel, at)

    def click(self, accent: bool, at: float) -> None:
        """Sound a metronome click. The click is always the built-in one's, so it never changes."""
        self._default.click(accent, at)

    def silence(self) -> None:
        """Quieten everything that sounds, in every synthesiser still fading."""
        with self._lock:
            self._default.silence()
            self._current.silence()
            for synth, _ in self._retiring:
                synth.silence()

    def render(self, frames: int) -> np.ndarray:
        """The next ``frames`` samples: the synthesiser in use plus any still fading out."""
        with self._lock:
            current, retiring = self._current, self._retiring
            self._retiring = [(synth, left - 1) for synth, left in retiring if left > 1]
        block = np.asarray(self._default.render(frames), dtype=np.float32)  # clicks, fading notes
        if current is not self._default:
            block = block + current.render(frames)
        for synth, _ in retiring:
            if synth is not current:  # chosen again while fading: it renders once
                block = block + synth.render(frames)
        return np.clip(self._with_track(block), -1.0, 1.0)

    def _with_track(self, block: np.ndarray) -> np.ndarray:
        """The block with the next samples of the track added to it."""
        with self._lock:
            if self._track is None:
                return block
            part = self._track[self._played : self._played + len(block)]
            self._played += len(block)
            if len(part) < len(block):
                self._track = None
        mixed = block.copy()
        mixed[: len(part)] += part
        return mixed


class SoundfontTone:
    """A held note from a SoundFont preset, with the interface of :class:`ReferenceTone`."""

    def __init__(self, synth: SoundfontSynth) -> None:
        self.sample_rate = synth.sample_rate
        self._synth = synth
        self._frequency: float | None = None
        self._sounding: tuple[int, float] | None = None

    @property
    def frequency(self) -> float | None:
        """The frequency asked for, in hertz, or None when stopped."""
        return self._frequency

    @property
    def playing(self) -> bool:
        """Whether a tone is asked for."""
        return self._frequency is not None

    def play(self, frequency: float) -> None:
        """Sound the preset's note nearest a frequency, tuned to it exactly.

        Raises:
            ValueError: If the frequency is not positive.
        """
        if frequency <= 0:
            raise ValueError(f"a tone needs a positive frequency, got {frequency}")
        midi = _A4_MIDI + 12.0 * math.log2(frequency / _A4_HERTZ)
        pitch = min(max(round(midi), 0), 127)
        cents = round((midi - pitch) * 100.0, 1)
        self._frequency = float(frequency)
        if self._sounding == (pitch, cents):
            return
        self._release()
        self._synth.note_on(pitch, 100, 0, 0.0, cents)
        self._sounding = (pitch, cents)

    def stop(self) -> None:
        """Release the note."""
        self._frequency = None
        self._release()

    def strike(self, frequency: float) -> None:
        """Sound the note once; the preset's own envelope lets it die away until it is stopped."""
        self.play(frequency)

    def render(self, frames: int) -> np.ndarray:
        """The next ``frames`` samples of the tone, as float32."""
        return np.asarray(self._synth.render(frames) * _TONE_GAIN, dtype=np.float32)

    def _release(self) -> None:
        if self._sounding is not None:
            self._synth.note_off(self._sounding[0], 0, 0.0)
            self._sounding = None


class SwitchingTone:
    """The tuner's tone, which can be the pure reference tone or a SoundFont note."""

    def __init__(self, default: ReferenceTone) -> None:
        self.sample_rate = default.sample_rate
        self._default = default
        self._current: ReferenceTone | SoundfontTone = default
        self._retiring: list[tuple[ReferenceTone | SoundfontTone, int]] = []
        self._lock = Lock()

    def use(self, tone: SoundfontTone | None) -> None:
        """Sound through ``tone`` from now on, or the pure tone when None. A held note goes on."""
        chosen = tone or self._default
        with self._lock:
            if chosen is self._current:
                return
            old, frequency = self._current, self._current.frequency
            old.stop()
            self._retiring = [*self._retiring, (old, RETIRE_BLOCKS)]
            self._current = chosen
            if frequency is not None:
                chosen.play(frequency)

    @property
    def frequency(self) -> float | None:
        """The frequency asked for, in hertz, or None when stopped."""
        return self._current.frequency

    @property
    def playing(self) -> bool:
        """Whether a tone is asked for."""
        return self._current.playing

    def play(self, frequency: float) -> None:
        """Sound a frequency, in hertz, or move a sounding tone to it."""
        self._current.play(frequency)

    def stop(self) -> None:
        """Fade the tone out."""
        self._current.stop()

    def strike(self, frequency: float) -> None:
        """Sound a frequency once, dying away."""
        self._current.strike(frequency)

    def render(self, frames: int) -> np.ndarray:
        """The next ``frames`` samples of the tone and of any tone still fading out."""
        with self._lock:
            current, retiring = self._current, self._retiring
            self._retiring = [(tone, left - 1) for tone, left in retiring if left > 1]
        block = np.asarray(current.render(frames), dtype=np.float32)
        for tone, _ in retiring:
            if tone is not current:  # chosen again while fading: it renders once
                block = block + tone.render(frames)
        return block
