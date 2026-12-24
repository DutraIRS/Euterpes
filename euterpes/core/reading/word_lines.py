"""Words that a dashed line carries on: ``rit. - - - -``, up to the note where they end."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass

from euterpes.core.reading.notes import Chord
from euterpes.core.reading.page import Page, once_a_page
from euterpes.core.reading.phrases import Phrase
from euterpes.core.reading.staves import System

_Line = tuple[float, float, float]
"""The left end of a level dashed line, its right end and its height."""


@dataclass(frozen=True, slots=True)
class WordLines:
    """The lines of words of one system.

    Attributes:
        begun: The words of each with the chord they begin at.
        ended: The chords at which one ends.
        unfinished: The staves on which one goes on into the next line of music.
        again: The words said a second time where one goes on.
    """

    begun: tuple[tuple[int, Phrase], ...] = ()
    ended: frozenset[int] = frozenset()
    unfinished: frozenset[int] = frozenset()
    again: tuple[Phrase, ...] = ()


def read_word_lines(
    page: Page,
    system: System,
    chords: Sequence[Chord],
    texts: Sequence[Phrase],
    coming: Collection[int],
    last: bool,
) -> WordLines:
    """The lines of words of a system, over the staff they are of, as LilyPond sets them.

    ``coming`` are the staves on which one comes from the line of music before. ``last`` is
    whether the music ends with this system: a line with no note after it ends at the last one.
    """
    lines = list(dashed_levels(page))
    space = system.space
    begun: dict[int, Phrase] = {}
    ends: list[tuple[int, float]] = []
    again = []
    goes_on = set(coming)
    for text in texts:
        line = next((each for each in lines if _follows(each, text, space)), None)
        staff = _staff_under(system, text.box.middle_y)
        if line is None or staff is None:
            continue
        near = [(abs(chords[n].x - text.box.left), n) for n in _of_staff(chords, staff)]
        if staff in coming and near and text.box.left < chords[near[0][1]].x:
            again.append(text)
            goes_on.discard(staff)
        elif near and min(near)[0] <= 4 * space:
            begun[min(near)[1]] = text
        else:
            continue
        ends.append((staff, line[1]))
        lines.remove(line)
    ends += [(staff, _comes_to(system, chords, lines, staff)) for staff in goes_on]
    ended: set[int] = set()
    unfinished: set[int] = set()
    for staff, right in ends:
        mine = _of_staff(chords, staff)
        later = [n for n in mine if chords[n].middle >= right - 0.6 * space and n not in begun]
        if later or (last and mine):
            ended.add((later or mine[-1:])[0])
        else:
            unfinished.add(staff)
    return WordLines(tuple(begun.items()), frozenset(ended), frozenset(unfinished), tuple(again))


def _of_staff(chords: Sequence[Chord], staff: int) -> list[int]:
    """The chords and rests of a staff from left to right, without the grace notes."""
    mine = [n for n, chord in enumerate(chords) if chord.staff == staff and not chord.small]
    return sorted(mine, key=lambda n: (chords[n].x, n))


@once_a_page
def dashed_levels(page: Page) -> tuple[_Line, ...]:
    """The dashed level lines of a page."""
    ends = [stroke.corners[:2] for stroke in page.strokes if stroke.dashed]
    return tuple(
        (min(x0, x1), max(x0, x1), y0) for (x0, y0), (x1, y1) in ends if abs(y1 - y0) <= 0.05
    )


def _follows(line: _Line, text: Phrase, space: float) -> bool:
    left, _right, y = line
    beside = -0.5 * space <= left - text.box.right <= 3 * space
    return beside and text.box.top <= y <= text.box.bottom + 0.3 * space


def _staff_under(system: System, y: float) -> int | None:
    return next((n for n, staff in enumerate(system.staves) if staff.top > y), None)


def _comes_to(system: System, chords: Sequence[Chord], lines: Sequence[_Line], staff: int) -> float:
    """Where a line that comes into a system over a staff ends; at its beginning without one."""
    first = min((chords[n].x for n in _of_staff(chords, staff)), default=0.0)
    mine = [
        (y, right)
        for left, right, y in lines
        if left <= first + system.space and _staff_under(system, y) == staff
    ]
    return max(mine)[1] if mine else 0.0
