"""The marks of a page that wait for a note, and the voice each hairpin is written in.

LilyPond ends a hairpin in the voice it begins in. A page shows where one ends, not which of the
voices there it belongs to, and it may end while its voice holds a note: then both its ends go on
spacer rests in a voice of their own.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from fractions import Fraction

from euterpes.core.importers.mark_places import Spot
from euterpes.core.model import Event, TextMark

type Spacer = tuple[Fraction, Marks, str]
"""Marks that found no note where they stand: when, what they are, and their voice if known."""


@dataclass(frozen=True, slots=True)
class Marks:
    """The marks of directions, as a note or a spacer rest takes them."""

    dynamic: str = ""
    spot: Spot = field(default_factory=Spot)
    texts: tuple[TextMark, ...] = ()
    hairpin_start: str = ""
    hairpin_end: bool = False
    pedal: tuple[str, ...] = ()
    hairpin_text: bool = False
    trill_span: tuple[str, ...] = ()
    text_span: tuple[str, ...] = ()
    dynamic_above: bool = False
    hairpin_above: bool = False
    articulations: tuple[str, ...] = ()


HAIRPIN_END = Marks(hairpin_end=True)


def end_where_begun(lanes: Mapping[str, list[Event]], spacers: list[Spacer]) -> None:
    """Give each end of a hairpin that stands in a voice with none open to the voice that has one.

    ``lanes`` are the voices of a staff by name, and ``spacers`` its marks that no note took.
    """
    begun = [(e.onset, name) for name, lane in lanes.items() for e in lane if e.hairpin_start]
    begun += [(at, name) for at, marks, name in spacers if marks.hairpin_start]
    ended = [(e.onset, name) for name, lane in lanes.items() for e in lane if e.hairpin_end]
    ended += [(at, name) for at, marks, name in spacers if marks.hairpin_end]
    turns = sorted([(at, 1, name) for at, name in begun] + [(at, 0, name) for at, name in ended])
    still_open: list[str] = []
    for at, begins, name in turns:
        if begins:
            still_open.append(name)
        elif name in still_open:
            still_open.remove(name)
        elif still_open:
            _move_end(lanes, spacers, at, (name, still_open.pop(0)))


def _move_end(
    lanes: Mapping[str, list[Event]], spacers: list[Spacer], at: Fraction, way: tuple[str, str]
) -> None:
    """Take the end of a hairpin from one voice to another: to its note there, or to a spacer."""
    before, own = way
    for place, event in enumerate(lanes.get(before, [])):
        if event.onset == at and event.hairpin_end:
            lanes[before][place] = replace(event, hairpin_end=False)
    spacers[:] = [
        (when, replace(marks, hairpin_end=False), name)
        if (when, name) == (at, before) and marks.hairpin_end
        else (when, marks, name)
        for when, marks, name in spacers
    ]
    spacers[:] = [each for each in spacers if each[1] != Marks()]
    for place, event in enumerate(lanes.get(own, [])):
        if event.onset == at and not event.grace:
            lanes[own][place] = replace(event, hairpin_end=True)
            return
    spacers.append((at, HAIRPIN_END, own))


def taken_out(lane: list[Event], at: Fraction) -> list[tuple[Fraction, Marks]]:
    """Take the hairpin that ends at ``at``, inside a note of the lane, off the note it begins at.

    The dynamic whose line it is on goes with it.
    """
    for place in reversed([place for place, event in enumerate(lane) if event.onset < at]):
        event = lane[place]
        if event.hairpin_start:
            lane[place] = replace(
                event, hairpin_start="", dynamic="", dynamic_shift=(0.0, 0.0), places=()
            )
            marks = Marks(
                dynamic=event.dynamic,
                spot=Spot(event.dynamic_shift, event.places),
                hairpin_start=event.hairpin_start,
                hairpin_text=event.hairpin_text,
                dynamic_above=event.dynamic_above,
                hairpin_above=event.hairpin_above,
            )
            return [(event.onset, marks)]
        if event.hairpin_end:
            break
    return []
