"""The master switch of everything the program sounds."""

from __future__ import annotations

from collections.abc import Callable

import numpy as np


class MasterVolume:
    """Passes the sound of a render callback on, or silence while muted.

    The callback is still called while muted, so the synthesiser and everything scheduled on it
    keep time: unmuting goes on with the music where it is now. A change fades over one block,
    so it never clicks.
    """

    def __init__(self, render: Callable[[int], np.ndarray]) -> None:
        self._render = render
        self._gain = 1.0
        self.muted = False
        """Whether the program is silent. Safe to set from any thread."""

    def render(self, frames: int) -> np.ndarray:
        """The next ``frames`` samples, at full strength or silenced."""
        block = np.asarray(self._render(frames), dtype=np.float32)
        target = 0.0 if self.muted else 1.0
        if target == self._gain:
            return block if target else np.zeros_like(block)
        ramp = np.linspace(self._gain, target, len(block), endpoint=False, dtype=np.float32)
        self._gain = target
        return block * ramp
