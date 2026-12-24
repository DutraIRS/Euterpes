"""The beam that joins a group of grace notes.

In the house manner it lies level over the highest of them. In a file that places its own lines
it runs where LilyPond has it: as the beam of full-sized notes does, only with stems, strokes
and the distance between strokes four fifths as large, and on either side of the notes.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from itertools import pairwise

from euterpes.core.engraving.beam_quanting import (
    GRACE_STEM_SIZE,
    BeamedStem,
    beam_positions,
    beam_translation,
)
from euterpes.core.engraving.beamlets import Beamlets, stretches
from euterpes.core.engraving.beams import BEAM_STEP, BEAM_THICKNESS, QUANT_BEAM, QUANT_LINE
from euterpes.core.engraving.canvas import STEM_THICKNESS
from euterpes.core.engraving.notation import beam_count, y_of
from euterpes.core.engraving.primitives import Polygon
from euterpes.core.model import Event

GRACE_SCALE = 0.65
"""How large grace notes are beside the others."""
GRACE_STEM = 2.5
"""How far a grace note's stem goes from its head in the house manner, in staff spaces."""


def are_beamed(notes: Sequence[Event], up: Mapping[int, bool], near: bool) -> bool:
    """Whether a group of grace notes has a beam: each has a flag, and the stems point one way.

    That way is up in the house manner. ``up`` tells it of each note, by the event's id.
    """
    if len(notes) < 2 or not all(beam_count(event.duration) for event in notes):
        return False
    ways = {up[event.id] for event in notes}
    return ways == {True} or (near and len(ways) == 1)


class GraceBeam:
    """The beam of one group of grace notes, whose stems all point one way."""

    def __init__(
        self,
        notes: Sequence[tuple[Event, Sequence[int]]],
        stems: Sequence[float],
        up: bool,
        top: float,
        near: bool,
    ) -> None:
        """Place the beam.

        Args:
            notes: The grace notes, each with the staff positions of its heads.
            stems: The x of the middle of each stem.
            up: Whether the stems point up.
            top: The y of the staff's top line.
            near: Whether the file places its own lines.
        """
        self._events = [event for event, _ in notes]
        self._stems = stems
        self._beams = [beam_count(event.duration) for event in self._events]
        self._inward = 1.0 if up else -1.0
        levels = max(self._beams)
        if near and levels and len(notes) > 1:
            size = GRACE_STEM_SIZE
            left, half = stems[0], STEM_THICKNESS / 2
            beamed = [
                BeamedStem(x - left + half, (min(places), max(places)), beams, up)
                for x, (_, places), beams in zip(stems, notes, self._beams, strict=True)
            ]
            span = stems[-1] - left + 2 * half
            ends = beam_positions(beamed, span, QUANT_BEAM * size, QUANT_LINE, None, size)
            self._ends = y_of(2 * ends[0], top), y_of(2 * ends[1], top)
            self._step = beam_translation(levels, QUANT_BEAM, QUANT_LINE) * size
            self._thick = BEAM_THICKNESS * size
            self._edge = -self._thick / 2
        else:
            level = min(y_of(max(places), top) for _, places in notes) - GRACE_STEM
            self._ends = level, level
            self._step = BEAM_STEP * GRACE_SCALE
            self._thick = BEAM_THICKNESS * GRACE_SCALE
            self._edge = 0.0

    def at(self, x: float) -> float:
        """The y where the stem at ``x`` meets the beam."""
        first, last = self._stems[0], self._stems[-1]
        along = (x - first) / (last - first) if last > first else 0.0
        return self._ends[0] + (self._ends[1] - self._ends[0]) * along

    def strokes(self, beamlets: Beamlets) -> Iterator[Polygon]:
        """The strokes of the beam: a segment for each note, meeting between the stems."""
        for level in range(max(self._beams)):
            for run in stretches(self._events, self._beams, level):
                if len(run) == 1:
                    ends = beamlets.ends(self._events, run[0], level, list(self._stems), 0.0)
                    yield self._stroke(*ends, level, self._events[run[0]])
                    continue
                along = [self._stems[index] for index in run]
                bounds = [along[0], *((a + b) / 2 for a, b in pairwise(along)), along[-1]]
                for index, (left, right) in zip(run, pairwise(bounds), strict=True):
                    yield self._stroke(left, right, level, self._events[index])

    def _stroke(self, left: float, right: float, level: int, event: Event) -> Polygon:
        near = self._inward * (level * self._step + self._edge)
        far = near + self._inward * self._thick
        a, b = self.at(left), self.at(right)
        return Polygon(
            ((left, a + near), (right, b + near), (right, b + far), (left, a + far)), event.id
        )
