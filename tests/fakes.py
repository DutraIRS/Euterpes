"""Fakes for the ports, so tests run without a clock that moves on its own or a sound card."""

from __future__ import annotations

from dataclasses import dataclass, field


class FakeClock:
    """A clock that only moves when the test moves it."""

    def __init__(self, now: float = 0.0) -> None:
        self.time = now

    def now(self) -> float:
        return self.time

    def advance(self, seconds: float) -> None:
        self.time += seconds


@dataclass
class RecordingSynth:
    """A synthesiser that writes down what it is asked to do."""

    calls: list[tuple] = field(default_factory=list)
    sounds: dict[int, int] = field(default_factory=dict)

    def use_sounds(self, sounds) -> None:
        self.sounds = dict(sounds)

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        self.calls.append(("on", pitch, velocity, channel, at))

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        self.calls.append(("off", pitch, channel, at))

    def click(self, accent: bool, at: float) -> None:
        self.calls.append(("click", accent, at))

    def silence(self) -> None:
        self.calls.append(("silence",))

    def of(self, kind: str) -> list[tuple]:
        """The calls of one kind, in order."""
        return [call for call in self.calls if call[0] == kind]
