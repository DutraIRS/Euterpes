"""The size of the whole program that is in use now, to tell when Options chose another.

Qt is given the size as the application is made, so a size chosen later is used from the next
start. The application records here the size it started with; Options compares it with the
one now chosen and offers to start again when they differ.
"""

from __future__ import annotations

_in_use = 100


def use(percent: int) -> None:
    """Record the size, in percent, the program started with."""
    global _in_use
    _in_use = percent


def in_use() -> int:
    """The size, in percent, the program is drawn at."""
    return _in_use
