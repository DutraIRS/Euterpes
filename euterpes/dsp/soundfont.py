"""A synthesiser that plays a SoundFont 2 preset, behind the same port as the built-in one.

It follows :class:`~euterpes.dsp.synth.AdditiveSynth`: notes are placed on the exact sample they
were asked for, :meth:`SoundfontSynth.render` runs on the audio thread and the other methods on
the interface thread, and a lock guards what they share. Samples are read from disk in
:meth:`SoundfontSynth.note_on`, never while rendering. Each block is resampled with cubic (or
linear) interpolation straight from the sample, so nothing large is kept per voice.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from dataclasses import dataclass
from threading import Lock
from typing import Literal

import numpy as np

from euterpes.dsp.click import make_click, mix_click
from euterpes.dsp.sf2 import PresetInfo, Region, SoundFont, SoundfontError

log = logging.getLogger(__name__)

MAX_LAYERS = 64
"""The most samples that sound together. Beyond it the oldest is dropped."""

FADE_SECONDS = 0.01
"""How long :meth:`SoundfontSynth.silence` takes to quieten what is sounding: no pop."""

_VOICE_GAIN = 1.97
"""The level of one note at full velocity. Measured on the installer's three soundfonts, a
middle C at mf then has about the loudness of the built-in sound's (it was left some 15 dB softer,
heard as next to silence); the mix's soft clipping keeps chords in bounds."""

_VELOCITY_CURVE = 1.4
"""How loudness follows velocity. The General MIDI curve (a square) puts pp 21 dB under ff, and
without the filters that make a soft note mellow as well as quiet, that is too wide to listen
to: pp was lost and ff sharp. At 1.4 it is 15 dB, with mf as loud as before."""
_SILENT = 6.9  # exp(-6.9) is a fall of 60 dB

Interpolation = Literal["cubic", "linear"]


@dataclass(slots=True)
class _Layer:
    """One sample sounding for one note. Positions are sample counts of the stream."""

    pitch: int
    channel: int
    gain: float
    start: int
    region: Region
    wave: np.ndarray
    ratio: float
    end: int | None = None
    cut: int | None = None


@dataclass(frozen=True, slots=True)
class _Click:
    start: int
    samples: np.ndarray


def _taps(wave: np.ndarray, index: np.ndarray, region: Region) -> np.ndarray:
    """Samples at integer positions, wrapped round the loop or zero past the end."""
    if region.loops:
        low, high = region.loop
        index = np.where(index >= high, low + (index - low) % (high - low), index)
    return wave.take(index, mode="clip")  # much faster than np.clip, and this is the hot path


class SoundfontSynth:
    """A software synthesiser that plays presets of a SoundFont, behind the ``Synth`` port.

    A channel plays the preset given at the start, unless :meth:`use_sounds` names another.

    Attributes:
        sample_rate: Samples per second of the stream it renders.
    """

    def __init__(
        self,
        font: SoundFont,
        preset: PresetInfo,
        sample_rate: int = 44100,
        interpolation: Interpolation = "cubic",
    ) -> None:
        self.sample_rate = sample_rate
        self._font = font
        self._preset = preset
        self._channel_presets: dict[int, PresetInfo] = {}
        self._cubic = interpolation == "cubic"
        self._position = 0
        self._layers: list[_Layer] = []
        self._clicks: list[_Click] = []
        self._click_sounds = {accent: make_click(sample_rate, accent) for accent in (False, True)}
        self._lock = Lock()

    def note_on(
        self, pitch: int, velocity: int, channel: int, at: float, cents: float = 0.0
    ) -> None:
        """Start a note at stream time ``at``, ``cents`` off pitch. A time in the past means now.

        A sample that cannot be read leaves that layer silent; it never raises.
        """
        velocity = min(max(velocity, 1), 127)
        gain = _VOICE_GAIN * (velocity / 127.0) ** _VELOCITY_CURVE
        layers = []
        preset = self._channel_presets.get(channel, self._preset)
        for region in self._font.find(preset, pitch, velocity):
            tuning = (pitch - region.root_key) * region.scale + region.cents + cents
            ratio = self._font.rate_of(region) / self.sample_rate * 2.0 ** (tuning / 1200.0)
            try:
                wave = self._font.samples(region)
            except SoundfontError:  # the file went away: this note is silent, the rest play
                log.warning("Soundfont sample unreadable", exc_info=True)
                continue
            level = gain * 10.0 ** (-region.attenuation / 20.0)
            layers.append((region, wave, ratio, level))
        with self._lock:
            start = self._sample_at(at)
            for region, wave, ratio, level in layers:
                if len(self._layers) >= MAX_LAYERS:
                    del self._layers[0]
                self._layers.append(_Layer(pitch, channel, level, start, region, wave, ratio))

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """Release the latest unreleased note of this pitch on this channel."""
        with self._lock:
            end = self._sample_at(at)
            held = [
                layer
                for layer in self._layers
                if layer.pitch == pitch and layer.channel == channel and layer.end is None
            ]
            if held:
                latest = max(layer.start for layer in held)  # a note's layers share a start
                for layer in held:
                    if layer.start == latest:
                        layer.end = max(end, layer.start + 1)

    def use_sounds(self, sounds: Mapping[int, int]) -> None:
        """Play each of these channels in the font's General MIDI preset of that number.

        A channel whose preset the font does not have, and every channel not named, plays the
        preset the synthesiser was made with.
        """
        found = {channel: self._font.find_preset(0, program) for channel, program in sounds.items()}
        self._channel_presets = {channel: preset for channel, preset in found.items() if preset}

    def click(self, accent: bool, at: float) -> None:
        """Sound one metronome click at stream time ``at``."""
        with self._lock:
            self._clicks.append(_Click(self._sample_at(at), self._click_sounds[accent]))

    def silence(self) -> None:
        """Drop everything scheduled and fade out everything sounding, within 10 ms."""
        with self._lock:
            self._clicks.clear()
            self._layers = [layer for layer in self._layers if layer.start < self._position]
            for layer in self._layers:
                if layer.cut is None:
                    layer.cut = self._position

    def render(self, frames: int) -> np.ndarray:
        """The next ``frames`` samples of the mix, as float32 within -1 to 1."""
        with self._lock:
            block = np.zeros(frames, dtype=np.float64)
            self._layers = [layer for layer in self._layers if self._mix_layer(block, layer)]
            self._clicks = [
                click for click in self._clicks if mix_click(block, click, self._position)
            ]
            self._position += frames
        return np.tanh(block).astype(np.float32)

    @property
    def position(self) -> int:
        """Samples rendered so far: where the stream it plays into is."""
        return self._position

    def catch_up(self, position: int) -> None:
        """Go on from a stream position it has not rendered to, as when chosen while playing."""
        with self._lock:
            self._position = max(self._position, position)

    def _sample_at(self, at: float) -> int:
        return max(round(at * self.sample_rate), self._position)

    def _mix_layer(self, block: np.ndarray, layer: _Layer) -> bool:
        """Add one layer to the block. Returns whether it has more to play afterwards."""
        until = self._position + len(block)
        last = self._last_sample(layer)
        begin, stop = max(layer.start, self._position), until if last is None else min(until, last)
        if stop > begin:
            offsets = np.arange(begin - layer.start, stop - layer.start, dtype=np.float64)
            wave = self._resample(layer, offsets) * self._envelope(layer, offsets)
            block[begin - self._position : stop - self._position] += layer.gain * wave
        return last is None or last > until

    def _last_sample(self, layer: _Layer) -> int | None:
        """Where a layer falls silent, or None while it goes on."""
        region = layer.region
        ends = []
        if not region.loops:
            ends.append(layer.start + int(region.length / layer.ratio) + 1)
        if layer.end is not None:
            ends.append(layer.end + round(region.release * self.sample_rate))
        if layer.cut is not None:
            ends.append(layer.cut + round(FADE_SECONDS * self.sample_rate))
        return min(ends, default=None)

    def _resample(self, layer: _Layer, offsets: np.ndarray) -> np.ndarray:
        """The layer's sample at stream offsets from its start, interpolated."""
        region = layer.region
        played = np.maximum(offsets - region.delay * self.sample_rate, 0.0)
        position = played * layer.ratio
        if region.loops:
            low, high = region.loop
            position = np.where(position >= high, low + (position - low) % (high - low), position)
        whole = np.floor(position)
        fraction = position - whole
        index = whole.astype(np.int64)
        near, after = _taps(layer.wave, index, region), _taps(layer.wave, index + 1, region)
        if not self._cubic:
            return np.asarray(near + (after - near) * fraction)
        before, beyond = _taps(layer.wave, index - 1, region), _taps(layer.wave, index + 2, region)
        return np.asarray(
            near
            + 0.5
            * fraction
            * (
                after
                - before
                + fraction
                * (
                    2.0 * before
                    - 5.0 * near
                    + 4.0 * after
                    - beyond
                    + fraction * (3.0 * (near - after) + beyond - before)
                )
            )
        )

    def _envelope(self, layer: _Layer, offsets: np.ndarray) -> np.ndarray:
        """The volume envelope of a layer at stream offsets from its start."""
        region = layer.region
        seconds = offsets / self.sample_rate - region.delay
        rise = np.clip(seconds / region.attack, 0.0, 1.0)
        into_decay = np.maximum(seconds - region.attack - region.hold, 0.0)
        fall_db = np.minimum(60.0 * into_decay / region.decay, region.sustain)
        envelope: np.ndarray = rise * 10.0 ** (-fall_db / 20.0)
        for since, length in ((layer.end, region.release), (layer.cut, FADE_SECONDS)):
            if since is not None:
                elapsed = np.maximum(offsets - (since - layer.start), 0.0) / self.sample_rate
                envelope *= np.exp(-_SILENT * elapsed / length)
        return envelope
