"""Rests of several bars that a MusicXML file prints as one, with their number.

It writes every bar and says at the first how many of them the page shows as one
(``<multiple-rest>``).
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import replace
from fractions import Fraction
from typing import NamedTuple
from xml.etree import ElementTree

from euterpes.core.model import Bar, Event, EventKind

THICK_BAR = ("MultiMeasureRest.expand-limit", (1.0,))
"""The place of a rest printed as a thick bar however few its bars are."""


class LongRest(NamedTuple):
    """How many bars print as one, and whether with the old signs of a few bars, not a thick bar."""

    bars: int
    signs: bool


def long_rest_of(attributes: ElementTree.Element) -> LongRest | None:
    """The long rest that begins with the measure of these attributes, if one does."""
    element = attributes.find("measure-style/multiple-rest")
    written = "" if element is None else (element.text or "").strip()
    if element is None or not written.isdecimal() or int(written) < 2:
        return None
    return LongRest(int(written), element.get("use-symbols") == "yes")


def joined_rests(
    asked: Mapping[Fraction, LongRest],
    bars: Sequence[Bar],
    events: Collection[Event],
    changes: Collection[Fraction],
) -> tuple[tuple[int, int], ...]:
    """The bars that print as one, each run its first and how many: see :attr:`.Score.joined`.

    A run that is not all rests in every part, or has a new line, key, clef or metre inside, is
    left as it is written: one part's word is not the whole score's.
    """
    found: list[tuple[int, int]] = []
    index_at = {bar.start: bar.index for bar in bars}
    sounding = [event for event in events if event.kind is not EventKind.MEASURE_REST]
    for start, rest in sorted(asked.items()):
        first = index_at.get(start)
        if first is None or first + rest.bars > len(bars) or (found and first < sum(found[-1])):
            continue
        end = bars[first + rest.bars - 1].end
        if any(event.onset < end and event.end > start for event in sounding):
            continue
        if not any(start < at < end for at in changes):
            found.append((first, rest.bars))
    return tuple(found)


def as_thick_bar(event: Event, starts: Collection[Fraction]) -> Event:
    """A rest at one of these positions, set to print as a thick bar."""
    if event.kind is not EventKind.MEASURE_REST or event.onset not in starts:
        return event
    return replace(event, places=(*event.places, THICK_BAR))
