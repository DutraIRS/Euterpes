"""Debug builds only: where the time of a long piece of work goes, on the phone or the desktop.

A thread of its own looks, many times a second, at the line every other thread is on, and counts
the time since it last looked for that line and for each function it was called from. Nothing is
wrapped, so what is watched runs as it always does, but for the looking.
"""

from __future__ import annotations

import sys
import threading
import time
from collections import Counter
from types import FrameType

EVERY = 0.02
"""How often to look, in seconds."""

_WAITING = {"wait", "_wait_for_tstate_lock", "result", "get", "acquire", "join", "result_iterator"}
"""Functions of Python's own library a thread sits in when it waits for another."""


class Sampler:
    """Watches every thread from entering to leaving a ``with`` block."""

    def __init__(self) -> None:
        self.lines: Counter[str] = Counter()
        self.functions: Counter[str] = Counter()
        self.waiting = 0.0
        self.took = 0.0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._watch, name="where-time-goes", daemon=True)

    def __enter__(self) -> Sampler:
        self._before = set(sys._current_frames()) - {threading.get_ident()}
        self._began = time.perf_counter()
        self._thread.start()
        return self

    def __exit__(self, *_error: object) -> None:
        self._stop.set()
        self._thread.join()
        self.took = time.perf_counter() - self._began

    def report(self, lines: int = 40, functions: int = 120) -> list[str]:
        """The lines and the functions that took longest, in seconds, summed over the threads."""
        told = [f"time: {self.took:.1f} s, threads waited {self.waiting:.1f} s for one another"]
        told += [f"time: line {spent:7.1f} s  {at}" for at, spent in self.lines.most_common(lines)]
        told += [
            f"time: with what it calls {spent:7.1f} s  {name}"
            for name, spent in self.functions.most_common(functions)
        ]
        return told

    def _watch(self) -> None:
        last = time.perf_counter()
        while not self._stop.wait(EVERY):
            now = time.perf_counter()
            spent, last = now - last, now
            for stack in _stacks(self._before):
                self._count(stack, spent)

    def _count(self, stack: list[tuple[str, str, int]], spent: float) -> None:
        module, name, line = stack[0]
        if name in _WAITING and module.partition(".")[0] in ("threading", "concurrent"):
            self.waiting += spent
            return
        self.lines[f"{module}:{line} {name}"] += spent
        for function in {f"{module}.{name}" for module, name, _line in stack}:
            self.functions[function] += spent


def _stacks(but: set[int]) -> list[list[tuple[str, str, int]]]:
    """Where each other thread is, innermost first: its modules, functions and lines.

    The threads' frames are let go of before this returns. One still held while its thread goes
    on is freed here, with what it names; and a Java object may be freed only by its own thread.
    """
    own = threading.get_ident()
    stacks = []
    for ident, innermost in sys._current_frames().items():
        if ident == own or ident in but:
            continue
        stack = []
        frame: FrameType | None = innermost
        while frame is not None:
            stack.append(
                (str(frame.f_globals.get("__name__", "?")), frame.f_code.co_name, frame.f_lineno)
            )
            frame = frame.f_back
        stacks.append(stack)
    return stacks
