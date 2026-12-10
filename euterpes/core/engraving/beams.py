"""Stems and their flags, the beams that join them, and the brackets of tuplets."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from itertools import groupby

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import Placed
from euterpes.core.engraving.canvas import STEM_THICKNESS, Canvas
from euterpes.core.engraving.notation import beam_count, flag_glyph, y_of
from euterpes.core.engraving.primitives import Anchor, Glyph, Line, Polygon, Text, TextStyle
from euterpes.core.model import Event, EventKind, Staff

STEM_LENGTH = 3.5
SHORTEST_BEAMED_STEM = 2.6
BEAM_STEP = 0.75
"""The distance between two beams, edge to edge plus one beam."""
STEEPEST_BEAM = 1.0
"""The most a beam may rise or fall from its first note to its last, in staff spaces."""
BEAMLET = 1.1
BEAM_THICKNESS = metrics.default("beamThickness")
SIMILE_SIZE = 1.4
"""The size of the *sim.* after the first numbered group of a passage of like tuplets."""

type _BeamLine = Callable[[float], float]


@dataclass(frozen=True, slots=True)
class _Stem:
    """A stem waiting for its beam: where it is and the heads it joins."""

    x: float
    start: float
    near: float
    beams: int


class BeamDrawer:
    """Draws the stems of one line of music, its beams and its tuplets.

    A note gives its stem as it is drawn; the beams come once every stem is known, and the
    tuplets' numbers stand clear of where the stems ended.
    """

    def __init__(self, canvas: Canvas) -> None:
        self._canvas = canvas
        self._stems: dict[int, _Stem] = {}
        self._ends: dict[int, float] = {}
        self._trembling: list[tuple[Event, float, float]] = []
        """Stems that tremolo strokes will cross: event, x and the head nearest the stem's end."""
        self._twins: list[tuple[Event, float, float]] = []
        """The same for the notes of two-note tremolos, whose strokes go between two stems."""
        self._scaled_starts: dict[int, int | None] = {}
        r"""The first unmarked note of each ``\scaleDurations`` passage, by its tuplet's id."""

    def stem(
        self, event: Event, places: list[int], left: float, width: float, up: bool, top: float
    ) -> None:
        """A stem, waiting for its beam if the note has one, otherwise drawn with its flag."""
        lowest, highest = y_of(min(places), top), y_of(max(places), top)
        x = left + width - STEM_THICKNESS / 2 if up else left + STEM_THICKNESS / 2
        start = lowest - 0.17 if up else highest + 0.17
        near = highest if up else lowest
        if event.tremolo_pair:
            self._twins.append((event, x, near))
        elif event.tremolo:
            self._trembling.append((event, x, near))
        stem = _Stem(x, start, near, beam_count(event.duration))
        if event.id in self._canvas.analysis.beamed:
            self._stems[event.id] = stem
            return
        self._single_stem(event, stem, up, top)

    def _single_stem(self, event: Event, stem: _Stem, up: bool, top: float) -> None:
        """Draw an unbeamed stem and its flag."""
        middle = y_of(0, top)
        length = STEM_LENGTH + max(stem.beams - 1, 0) * 0.5
        end = min(stem.near - length, middle) if up else max(stem.near + length, middle)
        self._canvas.add(Line(stem.x, stem.start, stem.x, end, STEM_THICKNESS, event.id))
        self._ends[event.id] = end
        flag = flag_glyph(event.duration, up)
        if flag is not None:
            ax, ay = metrics.anchor(flag, "stemUpNW" if up else "stemDownSW")
            self._canvas.add(
                Glyph(stem.x - STEM_THICKNESS / 2 - ax, end - ay, flag, event_id=event.id)
            )

    def whole_tremolo(self, event: Event, centre: float, highest: float) -> None:
        """The strokes of a trembled note that has no stem: above its highest head."""
        self._strokes(event, centre, highest - 1.5)

    def _strokes(self, event: Event, x: float, y: float) -> None:
        glyph = f"tremolo{event.duration.tremolo_strokes(event.tremolo)}"
        self._canvas.add(Glyph(x, y, glyph, event_id=event.id))

    @property
    def stem_ends(self) -> Mapping[int, float]:
        """Where each stem drawn so far ends, by its event's id: at its beam, if it has one."""
        return self._ends

    # Beams ------------------------------------------------------------------------------------

    def beams(self) -> None:
        """Every beam of the line whose stems have all been given, and the tremolo strokes."""
        for staff, group in self._canvas.analysis.beams_of(self._stems):
            for hidden, events in groupby(group, key=lambda event: event.hidden):
                if hidden:
                    continue
                visible = list(events)
                stems = [self._stems.get(event.id) for event in visible]
                if any(stem is None for stem in stems):
                    continue
                present = [stem for stem in stems if stem is not None]
                if len(visible) == 1:
                    event = visible[0]
                    self._single_stem(
                        event,
                        present[0],
                        self._canvas.analysis.up[event.id],
                        self._canvas.top(staff),
                    )
                else:
                    self._beam(staff, visible, present)
        for event, x, near in self._trembling:
            self._strokes(event, x, (near + self._ends.get(event.id, near)) / 2)
        for (first, x1, near1), (second, x2, near2) in zip(
            self._twins, self._twins[1:], strict=False
        ):
            if (first.tremolo_pair, second.tremolo_pair) == (1, 2):
                self._twin_strokes(first, (x1, near1), (x2, near2), second.id)

    def _twin_strokes(
        self, first: Event, left: tuple[float, float], right: tuple[float, float], second_id: int
    ) -> None:
        """The strokes of a two-note tremolo: beams halfway up the two stems, slanting with them."""
        (x1, near1), (x2, near2) = left, right
        y1 = (near1 + self._ends.get(first.id, near1)) / 2
        y2 = (near2 + self._ends.get(second_id, near2)) / 2
        strokes = first.duration.tremolo_strokes(first.tremolo)
        slope = (y2 - y1) / (x2 - x1) if x2 > x1 else 0.0
        for stroke in range(strokes):
            offset = (stroke - (strokes - 1) / 2) * BEAM_STEP * 1.0

            def beam_y(x: float, base: float = y1) -> float:
                return base + slope * (x - x1)

            self._canvas.add(self._beam_polygon(x1, x2, beam_y, offset, 1.0, first.id))

    def _beam(self, staff: Staff, group: list[Event], stems: list[_Stem]) -> None:
        ups = [self._canvas.analysis.up[event.id] for event in group]
        if len(set(ups)) > 1:
            self._kneed_beam(group, stems, ups)
            return
        up = ups[0]
        sign = -1.0 if up else 1.0
        first, last = stems[0], stems[-1]
        y1 = first.near + sign * STEM_LENGTH
        rise = max(-STEEPEST_BEAM, min(STEEPEST_BEAM, last.near + sign * STEM_LENGTH - y1))
        slope = rise / (last.x - first.x) if last.x > first.x else 0.0
        shift = 0.0
        middle = y_of(0, self._canvas.top(staff))
        for stem in stems:
            reach = SHORTEST_BEAMED_STEM + (stem.beams - 1) * BEAM_STEP
            at = y1 + slope * (stem.x - first.x)
            if up:
                shift = min(shift, stem.near - reach - at, middle - at)
            else:
                shift = max(shift, stem.near + reach - at, middle - at)
        y1 += shift

        def beam_y(x: float) -> float:
            return y1 + slope * (x - first.x)

        for event, stem in zip(group, stems, strict=True):
            self._canvas.add(
                Line(stem.x, stem.start, stem.x, beam_y(stem.x), STEM_THICKNESS, event.id)
            )
            self._ends[event.id] = beam_y(stem.x)
        for level in range(max(stem.beams for stem in stems)):
            self._beam_level(group, stems, level, beam_y, -sign)

    def _kneed_beam(self, group: list[Event], stems: list[_Stem], ups: list[bool]) -> None:
        """A level beam between notes above and below it: a beam that crosses two staves.

        The stems of the notes under it rise to its top, those of the notes over it come down
        through every beam to the lowest.
        """
        levels = max(stem.beams for stem in stems)
        depth = (levels - 1) * BEAM_STEP + BEAM_THICKNESS
        highest = min(
            stem.near - SHORTEST_BEAMED_STEM - (levels - 1) * BEAM_STEP
            for stem, up in zip(stems, ups, strict=True)
            if up
        )
        lowest = max(
            stem.near + SHORTEST_BEAMED_STEM - BEAM_THICKNESS
            for stem, up in zip(stems, ups, strict=True)
            if not up
        )
        top = (highest + lowest) / 2  # halfway, where both kinds of stem have room

        def beam_y(_x: float) -> float:
            return top

        for event, stem, up in zip(group, stems, ups, strict=True):
            end = top if up else top + depth
            self._canvas.add(Line(stem.x, stem.start, stem.x, end, STEM_THICKNESS, event.id))
            self._ends[event.id] = end
        for level in range(levels):
            self._beam_level(group, stems, level, beam_y, 1.0)

    def _beam_level(
        self, group: list[Event], stems: list[_Stem], level: int, beam_y: _BeamLine, inward: float
    ) -> None:
        """The beams of one level: whole runs, and short beamlets for single notes."""
        offset = level * BEAM_STEP * inward
        runs: list[list[int]] = []
        for index, stem in enumerate(stems):
            if stem.beams > level:
                if runs and runs[-1][-1] == index - 1 and _joined(group, stems, index, level):
                    runs[-1].append(index)
                else:
                    runs.append([index])
        for run in runs:
            x1 = stems[run[0]].x - STEM_THICKNESS / 2
            x2 = stems[run[-1]].x + STEM_THICKNESS / 2
            if len(run) == 1:
                cut = run[0] > 0 and 0 <= group[run[0]].beam_right <= level  # nothing on the right
                if run[0] == len(stems) - 1 or cut:
                    x1 = x2 - BEAMLET
                else:
                    x2 = x1 + BEAMLET
                self._canvas.add(
                    self._beam_polygon(x1, x2, beam_y, offset, inward, group[run[0]].id)
                )
                continue
            # A segment for each note, ending halfway to the next, so each can take its own
            # note's colour while the run still reads as one beam.
            bounds = [x1, *((stems[i].x + stems[i + 1].x) / 2 for i in range(run[0], run[-1])), x2]
            for segment, here in enumerate(range(run[0], run[-1] + 1)):
                self._canvas.add(
                    self._beam_polygon(
                        bounds[segment],
                        bounds[segment + 1],
                        beam_y,
                        offset,
                        inward,
                        group[here].id,
                    )
                )

    def _beam_polygon(
        self, x1: float, x2: float, beam_y: _BeamLine, offset: float, inward: float, event_id: int
    ) -> Polygon:
        a, b = beam_y(x1) + offset, beam_y(x2) + offset
        thickness = BEAM_THICKNESS * inward
        return Polygon(((x1, a), (x2, b), (x2, b + thickness), (x1, a + thickness)), event_id)

    # Tuplets ----------------------------------------------------------------------------------

    def tuplets(self) -> None:
        """A bracket and numeral for each tuplet level, deepest innermost."""
        groups: dict[tuple[int, int, int], list[Placed]] = defaultdict(list)
        for item in self._canvas.placed():
            for depth, tuplet in enumerate(item.event.tuplets):
                if not item.event.grace:
                    groups[(id(item.voice), depth, tuplet.id)].append(item)
        # Sorted by staff, voice, depth and tuplet, never by id(): an address would make the
        # order, and so the display list, depend on what was allocated before.
        seen = {key: order for order, key in enumerate(groups)}

        def stable(entry: tuple[tuple[int, int, int], list[Placed]]) -> tuple[int, ...]:
            (_voice, depth, tuplet_id), members = entry
            first = members[0]
            return (first.staff.number, first.voice.number, seen[entry[0]], depth, tuplet_id)

        for (_voice, depth, _id), members in sorted(groups.items(), key=stable):
            self._tuplet(members, depth)

    def _tuplet(self, members: list[Placed], depth: int) -> None:
        tuplet = members[0].event.tuplets[depth]
        assert tuplet is not None
        if tuplet.scaled:
            first = self._first_scaled(tuplet.id, depth)
            for group in self._scaled_groups(members, depth):
                if any(item.event.id == first for item in group):
                    beamed = self._single_unbroken_beam(group)
                    self._mark_tuplet(group, depth, str(tuplet.numerator), not beamed, "sim.")
            return
        if not tuplet.number and not tuplet.bracket:
            return
        bracket = tuplet.bracket and not self._single_unbroken_beam(members)
        self._mark_tuplet(members, depth, str(tuplet.numerator) if tuplet.number else "", bracket)

    def _first_scaled(self, tuplet_id: int, depth: int) -> int | None:
        r"""The first note of a ``\scaleDurations`` passage that no marked tuplet covers.

        Its group alone is numbered, with *sim.* after it, as engravers mark a passage of
        like tuplets: the rest go the same way.
        """
        if tuplet_id not in self._scaled_starts:
            first = None
            for event in sorted(self._canvas.score.events(), key=lambda event: event.onset):
                if (
                    len(event.tuplets) > depth
                    and event.tuplets[depth].id == tuplet_id
                    and event.kind is EventKind.NOTE
                    and not event.grace
                    and not any(t.number for t in event.tuplets[depth + 1 :])
                ):
                    first = event.id
                    break
            self._scaled_starts[tuplet_id] = first
        return self._scaled_starts[tuplet_id]

    def _scaled_groups(self, members: list[Placed], depth: int) -> list[list[Placed]]:
        r"""The notes of a ``\scaleDurations`` passage, group by group.

        Each beam is a group, and so is each run of notes and rests between beams. A group
        whose every note is under a marked tuplet of its own already says what it is.
        """
        beam_of = {
            event.id: number
            for number, (_staff, events) in enumerate(self._canvas.analysis.beams)
            for event in events
        }
        groups: list[list[Placed]] = []
        for item in sorted(members, key=lambda item: item.event.onset):
            beam = beam_of.get(item.event.id)
            if groups and beam_of.get(groups[-1][-1].event.id) == beam:
                groups[-1].append(item)
            else:
                groups.append([item])
        return [
            group
            for group in groups
            if any(item.event.kind is EventKind.NOTE for item in group)
            and not all(any(t.number for t in item.event.tuplets[depth + 1 :]) for item in group)
        ]

    def _mark_tuplet(
        self, members: list[Placed], depth: int, digits: str, bracket: bool, words: str = ""
    ) -> None:
        """The numeral and, if asked, the bracket over a tuplet's notes; words after it."""
        notes = [item for item in members if item.event.kind is EventKind.NOTE]
        up = self._canvas.analysis.up[notes[0].event.id] if notes else True
        top = self._canvas.top(members[0].staff)
        ends = [self._ends.get(item.event.id) for item in members]
        known = [end for end in ends if end is not None] or [y_of(4 if up else -4, top)]
        if bracket or not words:
            y = min(known) - 0.6 if up else max(known) + 0.6 + 1.5
        else:  # over the middle of its beam, which may slant, so the words beside it fit
            middle = (known[0] + known[-1]) / 2
            y = middle - 0.6 if up else middle + 0.6 + 1.5
        y = min(y, top - 0.6) if up else max(y, top + 4 + 2.1)
        xs = [self._canvas.plan.centres[item.event.onset] for item in members]
        if digits:
            width = sum(metrics.advance(f"tuplet{digit}") for digit in digits)
            x = (min(xs) + max(xs)) / 2 - width / 2
            y -= depth * 1.6 if up else -depth * 1.6
            for digit in digits:
                self._canvas.add(Glyph(x, y, f"tuplet{digit}", event_id=members[0].event.id))
                x += metrics.advance(f"tuplet{digit}")
            if words:
                style = TextStyle.ITALIC
                owner = members[0].event.id
                self._canvas.add(Text(x + 0.4, y, words, SIMILE_SIZE, Anchor.LEFT, style, owner))
        # A bracket over a single note, the rest of its group on another staff, says nothing.
        if bracket and len(members) > 1:
            self._tuplet_bracket(min(xs) - 0.6, max(xs) + 0.6, y - 0.75, up)

    def _single_unbroken_beam(self, members: list[Placed]) -> bool:
        """Whether one unbroken beam spans every note of the tuplet group."""
        if any(item.event.kind is not EventKind.NOTE for item in members):
            return False
        member_ids = {item.event.id for item in members}
        for _staff, beam_events in self._canvas.analysis.beams:
            beam_ids = {event.id for event in beam_events}
            if member_ids.issubset(beam_ids):
                return True
        return False

    def _tuplet_bracket(self, left: float, right: float, y: float, up: bool) -> None:
        hook = 0.6 if up else -0.6
        middle = (left + right) / 2
        for start, end in ((left, middle - 1.0), (middle + 1.0, right)):
            if end > start:
                self._canvas.add(Line(start, y, end, y, 0.12))
        self._canvas.add(Line(left, y, left, y + hook, 0.12))
        self._canvas.add(Line(right, y, right, y + hook, 0.12))


def _joined(group: list[Event], stems: list[_Stem], index: int, level: int) -> bool:
    r"""Whether the beam of ``level`` runs on from the note before ``index`` to it.

    It does unless ``\set stemRightBeamCount`` on the one or ``stemLeftBeamCount`` on the
    other asks for fewer beams on that side.
    """
    before, here = group[index - 1], group[index]
    right = before.beam_right if before.beam_right >= 0 else stems[index - 1].beams
    left = here.beam_left if here.beam_left >= 0 else stems[index].beams
    return right > level and left > level
