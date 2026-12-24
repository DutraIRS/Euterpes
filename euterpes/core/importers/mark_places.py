"""Where a page has its dynamics and hairpins, as the file says it for LilyPond to set them there.

Editions of piano music set them midway between the staves, where LilyPond sets each as near its
own staff as it can. MusicXML tells how far under the staff's top line a mark stands
(``default-y``), and how far beside its own place (``relative-x``), in tenths of a staff space.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import groupby, pairwise
from xml.etree import ElementTree

from euterpes.core.engraving.analysis import Analysis, Placed, positions
from euterpes.core.engraving.beam_quanting import unbeamed_stem_end
from euterpes.core.engraving.dynamic_lines import (
    DYNAMIC_LINE,
    HAIRPIN_HALF,
    MIDDLE,
    NOTES_PAD,
    STAFF_EDGE,
    half_height,
    ink_middle,
)
from euterpes.core.engraving.notation import beam_count, has_stem
from euterpes.core.model import Event, EventKind

_ASIDE = 0.3
"""How far beside its place a dynamic has to be for the file to say so, in staff spaces."""
_AWAY = 0.3
"""How far over or under its place."""
_HEAD = (-0.65, 0.65)
"""From where to where a note's head is, from its middle."""
_STEM = (0.52, 0.65)
"""From where to where the stem over it is."""


@dataclass(frozen=True, slots=True)
class Spot:
    """Where a dynamic or a hairpin stands, as :attr:`Event.dynamic_shift` and ``places`` say."""

    shift: tuple[float, float] = (0.0, 0.0)
    places: tuple[tuple[str, tuple[float, ...]], ...] = ()


def dynamic_spot(element: ElementTree.Element, name: str) -> Spot:
    """Where a ``<dynamics>`` stands. Its ``default-y`` is that of the line its letters are on."""
    aside = _tenths(element, "relative-x")
    if aside is not None and element.get("halign") == "center":
        aside -= ink_middle(name)
    right = round(aside, 2) if aside is not None and abs(aside) >= _ASIDE else 0.0
    return Spot((right, 0.0), _line_at(element, MIDDLE))


def hairpin_spot(element: ElementTree.Element) -> Spot:
    """Where a ``<wedge>`` stands. Its ``default-y`` is that of its middle."""
    return Spot(places=_line_at(element, 0.0))


def _line_at(
    element: ElementTree.Element, under: float
) -> tuple[tuple[str, tuple[float, ...]], ...]:
    """The height of a line of dynamics over the middle of its staff, from a sign's."""
    height = _tenths(element, "default-y")
    return () if height is None else ((DYNAMIC_LINE, (round(height + 2.0 + under, 2),)),)


def _tenths(element: ElementTree.Element, name: str) -> float | None:
    try:
        return float(element.get(name, "")) / 10
    except ValueError:
        return None


def moved_lines(analysis: Analysis) -> dict[int, float]:
    """The heights of the lines of dynamics that LilyPond would set elsewhere, by event.

    The height is said where the line begins: a hairpin, the dynamics at its ends and a hairpin
    that goes on from there stand on one.
    """
    staves: dict[int, _Reaches] = {}
    for item in analysis.placed:
        staves.setdefault(item.staff.number, _Reaches([], [], [])).add(analysis, item)
    found: dict[int, float] = {}
    for item, *rest in _lines(analysis.placed):
        event = item.event
        height = event.place(DYNAMIC_LINE)
        if height:
            above = event.dynamic_above if event.dynamic else event.hairpin_above
            own = staves[item.staff.number].room([event, *rest], above)
            if abs(height[0] - own) > _AWAY:
                found[event.id] = height[0]
    return found


def _lines(items: Iterable[Placed]) -> Iterator[tuple[Placed, *tuple[Event, ...]]]:
    """The events of each line of dynamics: those with a dynamic, or an end of a hairpin."""
    for _voice, group in groupby(items, key=lambda item: id(item.voice)):
        line: list[Event] = []
        first: Placed | None = None
        running = False
        for item in group:
            event = item.event
            if not (event.dynamic or event.hairpin_start or event.hairpin_end):
                continue
            if first is None or not running:
                if first is not None:
                    yield first, *line
                first, line = item, []
            else:
                line.append(event)
            running = bool(event.hairpin_start)
        if first is not None:
            yield first, *line


@dataclass(frozen=True, slots=True)
class _Reaches:
    """How far the heads and the stems of a staff reach under its middle, and over it, in order."""

    onsets: list[Fraction]
    under: list[tuple[float, float]]
    over: list[tuple[float, float]]

    def add(self, analysis: Analysis, item: Placed) -> None:
        event = item.event
        if event.kind is not EventKind.NOTE:
            return
        places = positions(event, item.staff)
        ends = (min(places), max(places))
        tip = 0.0
        if has_stem(event.duration):
            up = analysis.up[event.id]
            tip = unbeamed_stem_end(ends, up, beam_count(event.duration)) / 2
        at = bisect_right(self.onsets, event.onset)
        self.onsets.insert(at, event.onset)
        self.under.insert(at, (0.5 - ends[0] / 2, -tip))
        self.over.insert(at, (ends[1] / 2 + 0.5, tip))

    def room(self, line: Sequence[Event], above: bool) -> float:
        """How high LilyPond sets a line: just off the staff, or the notes that reach further."""
        reach = self.over if above else self.under
        first, last = line[0].onset, line[-1].onset
        away = 2.0 + STAFF_EDGE + max(_half_at(line, e.onset, above) for e in line)
        stem = _STEM if above else (-_STEM[1], -_STEM[0])
        for note in range(bisect_left(self.onsets, first), bisect_right(self.onsets, last)):
            head, tip = reach[note]
            onset = self.onsets[note]
            away = max(
                away,
                head + _half_at(line, onset, above, _HEAD),
                tip + _half_at(line, onset, above, stem),
            )
        return away + NOTES_PAD if above else -away - NOTES_PAD


def _half_at(
    line: Sequence[Event], onset: Fraction, above: bool, part: tuple[float, float] = (-9.0, 9.0)
) -> float:
    """How far a line of dynamics reaches toward its staff at a moment, from its middle.

    ``part`` is what is looked at there, from the left of the note's middle to the right.
    """
    found = [half_height(e.dynamic, above, *part) for e in line if e.dynamic and e.onset == onset]
    for start, end in pairwise(line):
        if start.onset <= onset <= end.onset and start.hairpin_start and end.onset > start.onset:
            gone = float((onset - start.onset) / (end.onset - start.onset))
            found.append(HAIRPIN_HALF * (gone if start.hairpin_start == "cresc" else 1 - gone))
    return max(found, default=0.0)
