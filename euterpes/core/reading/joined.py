"""Things joined one to another: which of them belong together in the end."""

from __future__ import annotations


class Joined:
    """Things known by their numbers, each alone until it is joined to another."""

    __slots__ = ("_leads",)

    def __init__(self, count: int) -> None:
        self._leads = list(range(count))

    def join(self, first: int, second: int) -> None:
        """Make one set of the sets that two things are in."""
        self._leads[self._lead(second)] = self._lead(first)

    def sets(self) -> list[list[int]]:
        """The sets, by the first thing of each; the things of each in order."""
        found: dict[int, list[int]] = {}
        for number in range(len(self._leads)):
            found.setdefault(self._lead(number), []).append(number)
        return list(found.values())

    def _lead(self, number: int) -> int:
        while self._leads[number] != number:
            self._leads[number] = self._leads[self._leads[number]]
            number = self._leads[number]
        return number
