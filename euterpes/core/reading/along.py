"""Things in a row across the page, found by where they stand and not by looking at them all."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Callable, Iterable, Sequence


class Along[T]:
    """Things that each stand at one place across the page or more, such as a head's two edges."""

    __slots__ = ("_owners", "_things", "_xs")

    def __init__(self, things: Iterable[T], places: Callable[[T], Iterable[float]]) -> None:
        self._things: Sequence[T] = tuple(things)
        every = sorted((x, n) for n, thing in enumerate(self._things) for x in places(thing))
        self._xs = [x for x, _ in every]
        self._owners = [n for _, n in every]

    def near(self, x: float, reach: float) -> list[T]:
        """Those with a place no farther than ``reach`` from ``x``, in the order they were given.

        A hair more is let through, so that who asks can measure in its own way.
        """
        return self.between(x - reach, x + reach)

    def between(self, left: float, right: float) -> list[T]:
        """Those with a place from ``left`` to ``right``, in the order they were given."""
        first = bisect_left(self._xs, left - _HAIR)
        last = bisect_right(self._xs, right + _HAIR)
        return [self._things[n] for n in sorted(set(self._owners[first:last]))]


_HAIR = 1e-6
"""Millimetres: more than what rounding may shift a length by."""
