"""Keeping each annotation with its note while the text of the score changes.

An annotation names its note by number, and the numbers are counted anew at every reading: a
note added before it would move the mark to a neighbour. What can be followed through any edit,
a text half typed included, is the place in the text where the note is written.
"""

from __future__ import annotations

import re
from bisect import bisect_left, bisect_right
from collections import defaultdict
from collections.abc import Callable, Sequence
from difflib import SequenceMatcher
from itertools import accumulate
from os.path import commonprefix

from euterpes.core.model import Score

Place = tuple[int, int]
"""Where a note is written, and which it is of the events written there: a variable used twice
plays the same text twice."""

_WORD = re.compile(r"\S+")


class Places:
    """Where the events of one reading of a score are written."""

    def __init__(self, score: Score) -> None:
        self._at: defaultdict[int, list[int]] = defaultdict(list)
        for event in sorted(score.events(), key=lambda e: e.id):
            if event.span is not None:
                self._at[event.span.start].append(event.id)
        self._starts = sorted(self._at)
        self._places = {
            number: (start, nth)
            for start, numbers in self._at.items()
            for nth, number in enumerate(numbers)
        }

    def of(self, number: int | None) -> Place | None:
        """Where the event of this number is written, or None if it is not known."""
        return None if number is None else self._places.get(number)

    def number(self, place: Place) -> int | None:
        """The event written at ``place``, else the next one after it, else the last one.

        None for a score with no events.
        """
        if not self._starts:
            return None
        start, nth = place
        found = self._at[self._starts[min(bisect_left(self._starts, start), len(self._starts) - 1)]]
        return found[min(nth, len(found) - 1)]


def renumbered(
    numbers: Sequence[int | None], before: str, old: Score, after: str, new: Score
) -> list[int | None]:
    """The numbers the same notes have once the text ``before``, read as ``old``, is ``after``.

    One that names no known note stays as it is.
    """
    places, there, moved = Places(old), Places(new), mover(before, after)

    def found(number: int | None) -> int | None:
        place = places.of(number)
        if place is None:
            return number
        now = there.number((moved(place[0]), place[1]))
        return number if now is None else now

    return [found(number) for number in numbers]


def mover(before: str, after: str) -> Callable[[int], int]:
    """A function giving, for an offset of ``before``, where that stands in ``after``."""
    # commonprefix compares character by character, which is what is wanted here.
    head = len(commonprefix([before, after]))  # noqa: RUF071
    ends = len(commonprefix([before[::-1], after[::-1]]))  # noqa: RUF071
    tail = min(ends, min(len(before), len(after)) - head)
    old = before[head : len(before) - tail].splitlines(keepends=True)
    new = after[head : len(after) - tail].splitlines(keepends=True)
    old_starts = list(accumulate(map(len, old), initial=0))
    new_starts = list(accumulate(map(len, new), initial=0))
    line_for = _lined_up(old, new)

    def moved(offset: int) -> int:
        if offset < head or offset > len(before):
            return offset  # past the text: in a file read by \include, which did not change
        if offset >= len(before) - tail:
            return offset + len(after) - len(before)
        line = bisect_right(old_starts, offset - head) - 1
        there, gone = line_for(line)
        if gone or there >= len(new):
            return head + new_starts[min(there, len(new))]
        column = offset - head - old_starts[line]
        return head + new_starts[there] + _in_line(old[line], new[there], column)

    return moved


def _in_line(old: str, new: str, column: int) -> int:
    """Where what stood at ``column`` of a changed line stands in the line it became."""
    olds, news = list(_WORD.finditer(old)), list(_WORD.finditer(new))
    word = bisect_right([found.start() for found in olds], column) - 1
    if word < 0:
        return 0
    there, gone = _lined_up([found[0] for found in olds], [found[0] for found in news])(word)
    if there >= len(news):
        return len(new)
    if gone or news[there][0] != olds[word][0]:
        return news[there].start()
    return news[there].start() + column - olds[word].start()


def _lined_up(old: Sequence[str], new: Sequence[str]) -> Callable[[int], tuple[int, bool]]:
    """Which item of ``new`` stands for the item of ``old`` at an index, and whether it is gone.

    With as many items as before, each stands where it stood: a transposition changes them all
    and can make one look like its neighbour. Otherwise the two are lined up on what they share.
    For an item that is gone, the index is that of what followed it.
    """
    if len(old) == len(new):
        return lambda index: (index, False)
    changes = SequenceMatcher(None, old, new, autojunk=False).get_opcodes()

    def found(index: int) -> tuple[int, bool]:
        _tag, i1, _i2, j1, j2 = next(c for c in changes if c[1] <= index < c[2])
        if j1 == j2:
            return j1, True
        return j1 + min(index - i1, j2 - j1 - 1), False

    return found
