"""An additive synthesiser: six partials per note with detune and modulation."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

import numpy as np

from euterpes.dsp.click import CLICK_SECONDS, make_click

ATTACK_SECONDS = 0.015
"""Length of the attack ramp."""

RELEASE_SECONDS = 0.15
"""Time a released note takes to fade to silence."""

_PARTIAL_AMPS = (1.0, 0.5, 0.3, 0.2, 0.1, 0.05)
_PARTIAL_DETUNES = (0.0, 0.01, -0.01, 0.015, -0.015, 0.02)
"""Slight detuning of each partial for richness: in semitones."""


@dataclass(slots=True)
class _Note:
    """One scheduled voice."""

    start: int
    end: int | None
    pitch: int
    velocity: float


@dataclass(slots=True)
class _Click:
    """One scheduled metronome click."""

    start: int
    accent: bool
    samples: np.ndarray = field(repr=False)


class AdditiveSynth:
    """A software synthesiser implementing the ``core.ports.Synth`` protocol.

    Notes are scheduled at exact sample positions and rendered block by block in
    :meth:`render`, which the audio output calls on its own thread.
    
    Uses six partials per note with slight detuning and slow LFO modulation for richness.
    """

    def __init__(self, sample_rate: int = 44100) -> None:
        """Store the rate and start with a silent, empty schedule."""
        self.sample_rate = sample_rate
        self._now = 0
        self._notes: deque[_Note] = deque()
        self._clicks: deque[_Click] = deque()
        self._lfo_phase = 0.0  # Slow LFO for amplitude modulation

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        """Schedule a note; a time in the past means now. Overlaps of any kind are safe."""
        del channel  # One instrument, one channel; kept for protocol compatibility.
        self._notes.append(_Note(self._sample_at(at), None, pitch, velocity / 127.0))

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """Release the most recently started unreleased note of this pitch."""
        del channel
        end = self._sample_at(at)
        for note in reversed(self._notes):
            if note.pitch == pitch and note.end is None:
                note.end = max(end, note.start)
                return

    def click(self, accent: bool, at: float) -> None:
        """Schedule a metronome click, stronger when ``accent`` is true."""
        samples = make_click(self.sample_rate, accent)
        self._clicks.append(_Click(self._sample_at(at), accent, samples))

    def silence(self) -> None:
        """Stop every sounding and scheduled note at once."""
        self._notes.clear()
        self._clicks.clear()

    def render(self, frames: int) -> np.ndarray:
        """Mix the next ``frames`` samples of everything scheduled, soft-clipped."""
        block = np.zeros(frames, dtype=np.float64)
        until = self._now + frames
        self._render_notes(block, until)
        self._render_clicks(block, until)
        self._now = until
        self._lfo_phase = (self._lfo_phase + frames) % (self.sample_rate * 4)
        return np.tanh(block).astype(np.float32)

    def _render_notes(self, block: np.ndarray, until: int) -> None:
        """Mix every note sounding in this block and retire the finished ones."""
        frames = len(block)
        release_samples = int(RELEASE_SECONDS * self.sample_rate)
        survivors: deque[_Note] = deque()
        for note in self._notes:
            done = self._mix_note(block, frames, until, release_samples, note)
            if not done:
                survivors.append(note)
        self._notes = survivors

    def _mix_note(
        self, block: np.ndarray, frames: int, until: int, release_samples: int, note: _Note
    ) -> bool:
        """Mix one note into ``block``; return whether it has finished for good."""
        tail = release_samples if note.end is not None else 0
        if note.end is not None and note.end + tail <= self._now:
            return True
        begin = max(note.start, self._now)
        stop = min(until, note.end + tail if note.end is not None else until)
        if stop <= begin:
            return note.end is not None and note.end + tail <= until
        
        local = np.arange(begin, stop, dtype=np.float64)
        wave = np.zeros(stop - begin)
        
        # Mix all partials with slight detuning
        base_freq = 440.0 * 2.0 ** ((note.pitch - 69) / 12.0)
        for k, (amp, detune) in enumerate(zip(_PARTIAL_AMPS, _PARTIAL_DETUNES), start=1):
            # Detune each partial slightly
            detune_factor = 2.0 ** (detune / 12.0)
            freq = base_freq * k * detune_factor
            # Add slow sine wave modulation to amplitude (0.5 Hz LFO)
            lfo = 0.95 + 0.05 * np.sin(2.0 * np.pi * 0.5 * local / self.sample_rate)
            wave += amp * lfo * np.sin(2.0 * np.pi * freq * local / self.sample_rate)
        
        i0 = int(begin - self._now)
        block[i0 : i0 + (stop - begin)] += (
            note.velocity * wave * self._envelope(local - note.start, note.end, release_samples)
        )
        return note.end is not None and note.end + tail <= until

    def _envelope(self, t: np.ndarray, end: int | None, release_samples: int) -> np.ndarray:
        """Smooth attack, sustain, exponential decay after end.
        
        Uses a quadratic curve for attack to avoid clicks, exponential decay for release.
        """
        env = np.ones_like(t)
        attack = max(1, int(ATTACK_SECONDS * self.sample_rate))
        
        # Smooth quadratic attack (0 to 1 over attack time)
        ramp = t < attack
        env[ramp] = (t[ramp] / attack) ** 2
        
        if end is not None:
            released = t > end
            # Exponential decay with gentler curve
            env[released] = np.exp(-4.6 * (t[released] - end) / release_samples)
        return env

    def _render_clicks(self, block: np.ndarray, until: int) -> None:
        """Mix scheduled clicks into ``block`` and retire the finished ones."""
        len(block)
        click_samples = int(CLICK_SECONDS * self.sample_rate)
        survivors: deque[_Click] = deque()
        for click in self._clicks:
            begin = max(click.start, self._now)
            stop = min(until, click.start + click_samples)
            if stop > begin:
                i0, i1 = int(begin - self._now), int(begin - self._now) + stop - begin
                j0 = int(begin - click.start)
                block[i0:i1] += click.samples[j0 : j0 + (i1 - i0)]
            if click.start + click_samples > until:
                survivors.append(click)
        self._clicks = survivors

    def _sample_at(self, at: float) -> int:
        """Convert a stream time in seconds to a sample position, clamped to now."""
        return max(round(at * self.sample_rate), self._now)
