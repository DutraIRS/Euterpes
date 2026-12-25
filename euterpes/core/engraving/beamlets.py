r"""The stretches of the beams of a group, and which way a short one points.

A beam that belongs to a single note joins the neighbour that note goes with. In ``8. 16 8`` the
sixteenth ends a beat and points back at the dotted note; in ``8 16 8.`` it begins the second
half of one and points on. So of the places where the note begins and where it ends the stronger
decides, as LilyPond has it: a beat of the bar comes first, then the values a tuplet counts,
then the halves and quarters of each. Between two as strong it points back.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from itertools import pairwise

from euterpes.core.engraving.analysis import Placed
from euterpes.core.engraving.metre_beams import metre_at
from euterpes.core.model import Event, Score, Tuplet

LENGTH = 1.1
"""How long a short beam is, where its neighbour leaves it the room."""
_OF_THE_GAP = 0.75
"""How much of the way to the neighbour's stem a short beam may take."""

_NO_HALF = 2**32
"""The strength of a place in a tuplet that no halving of it comes to: under any that one does."""

_Strength = tuple[bool, int, int]
"""How weak a place in the bar is: the least is the strongest."""


@dataclass(frozen=True, slots=True)
class _Span:
    """Where a tuplet begins and ends."""

    start: Fraction
    end: Fraction


class Beamlets:
    """Tells the way of the short beams on a line of music."""

    def __init__(self, score: Score, placed: Sequence[Placed]) -> None:
        self._score = score
        self._spans: dict[int, _Span] = {}
        for item in placed:
            for tuplet in item.event.tuplets[-1:]:
                known = self._spans.get(tuplet.id, _Span(item.event.onset, item.event.end))
                self._spans[tuplet.id] = _Span(
                    min(known.start, item.event.onset), max(known.end, item.event.end)
                )

    def ends(
        self, group: Sequence[Event], at: int, level: int, stems: Sequence[float], half: float
    ) -> tuple[float, float]:
        """From where to where the short beam of a note goes.

        Args:
            group: The notes under the beam.
            at: Which of them it is on.
            level: Which beam it is, from 0: the sixteenths' is 1.
            stems: Where the stem of each note stands.
            half: How far a stem reaches to either side.
        """
        stem = stems[at]
        if self.points_back(group, at, level):
            length = min(LENGTH, _OF_THE_GAP * (stem - stems[at - 1]))
            return stem + half - length, stem + half
        length = min(LENGTH, _OF_THE_GAP * (stems[at + 1] - stem))
        return stem - half, stem - half + length

    def points_back(self, group: Sequence[Event], at: int, level: int) -> bool:
        """Whether the short beam of a note points at the note before it."""
        if at in (0, len(group) - 1):
            return at > 0
        event = group[at]
        if 0 <= event.beam_right <= level:  # as the file says
            return True
        if 0 <= event.beam_left <= level:
            return False
        if event.grace:  # counted from the note they lead to
            begins = -sum((each.duration.length for each in group[at:]), Fraction(0))
            return (begins + event.duration.length).denominator <= begins.denominator
        return self._strength(event, event.end) <= self._strength(event, event.onset)

    def _strength(self, event: Event, place: Fraction) -> _Strength:
        """How weak the place is where an event begins or ends."""
        rule, begins = metre_at(event, self._score)
        in_bar = begins + place - event.onset
        off_beat = not rule.is_beat(in_bar)
        if not event.tuplets:
            return off_beat, in_bar.denominator, 0
        tuplet = event.tuplets[-1]
        span = self._spans[tuplet.id]
        within = place - span.start
        counted = within / event.tuplet_ratio / _value_of(tuplet, span, event.tuplet_ratio)
        part = within / (span.end - span.start)
        halved = part.denominator & (part.denominator - 1) == 0  # its middle or a quarter of it
        return off_beat, counted.denominator, part.denominator if halved else _NO_HALF


def _value_of(tuplet: Tuplet, span: _Span, ratio: Fraction) -> Fraction:
    """The note value a tuplet counts: the eighth where three of them stand for two."""
    each = (span.end - span.start) / ratio / tuplet.numerator
    above, below = each.numerator, each.denominator
    return Fraction(above & -above, below & -below)  # a bracket over several groups counts alike


def stretches(group: Sequence[Event], beams: Sequence[int], level: int) -> list[list[int]]:
    r"""The notes each beam of a level goes over, a short one over one of them.

    A beam runs on unless ``\set stemRightBeamCount`` on the one note or ``stemLeftBeamCount``
    on the other asks for fewer beams on that side.
    """
    under = [index for index, count in enumerate(beams) if count > level]
    found = [[index] for index in under[:1]]
    for before, here in pairwise(under):
        right = group[before].beam_right if group[before].beam_right >= 0 else beams[before]
        left = group[here].beam_left if group[here].beam_left >= 0 else beams[here]
        if here == before + 1 and right > level and left > level:
            found[-1].append(here)
        else:
            found.append([here])
    return found
