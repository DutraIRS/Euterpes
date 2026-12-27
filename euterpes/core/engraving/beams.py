"""Stems and their flags, the beams that join them, and the brackets of tuplets."""

from __future__ import annotations

from bisect import bisect
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from itertools import groupby

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import Analysis, Placed, positions
from euterpes.core.engraving.beam_quanting import (
    BeamedStem,
    beam_positions,
    beam_translation,
    unbeamed_stem_end,
)
from euterpes.core.engraving.beam_room import BeamRoom, Signs
from euterpes.core.engraving.beamlets import Beamlets, stretches
from euterpes.core.engraving.canvas import STEM_THICKNESS, Canvas
from euterpes.core.engraving.notation import beam_count, flag_glyph, y_of
from euterpes.core.engraving.primitives import Anchor, Glyph, Line, Polygon, Text, TextStyle
from euterpes.core.engraving.tuplet_lines import TupletLines
from euterpes.core.model import Event, EventKind, Staff

SHORTEST_BEAMED_STEM = 2.6
"""The least a stem of a kneed beam reaches, head to beam."""
BEAM_THICKNESS = metrics.default("beamThickness")
"""How thick a beam is drawn, in staff spaces: Bravura's."""
QUANT_BEAM = 0.48
QUANT_LINE = 0.1
QUANT_STEM = 0.13
"""The beam, staff-line and stem thicknesses LilyPond's beam rules count with, in staff spaces.

Its quant grid (a beam sitting on a line, hanging from one) and the distance between beams
are written in terms of them. Bravura's beams and lines are a little thicker; a beam quanted
with them lands a hair off LilyPond's quant and, where two placements score nearly alike, a
whole space away. So the rules keep LilyPond's figures, and only the ink takes Bravura's.
"""
BEAM_STEP = beam_translation(1, QUANT_BEAM, QUANT_LINE)
"""The distance from one beam's centre to the next, for up to three beams."""
UNBEAMED_STROKE_WIDTH = 1.5
"""The length of a tremolo stroke on an unbeamed stem, in staff spaces: LilyPond's."""
UNBEAMED_STROKE_SLOPE = 0.264
"""How steeply those strokes rise: LilyPond's fixed slant, measured on its output."""
BEAMED_STROKE_WIDTH = 1.0
"""The length of a tremolo stroke under a beam, which it runs parallel to."""
STROKE_PADDING = 0.2
"""The space between a beam and the first tremolo stroke hanging from it."""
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
    heads: tuple[int, int]
    """The lowest and the highest head, in staff positions."""
    top: float
    """The top line of its staff."""


class BeamDrawer:
    """Draws the stems of one line of music, its beams and its tuplets.

    A note gives its stem as it is drawn; the beams come once every stem is known, and the
    tuplets' numbers stand clear of where the stems ended.
    """

    def __init__(self, canvas: Canvas) -> None:
        self._canvas = canvas
        self._stems: dict[int, _Stem] = {}
        self._ends: dict[int, float] = {}
        self._beamed_at: dict[int, tuple[float, float]] = {}
        """For each stem under a beam: the slope of the beam (y down) and the edge of its
        innermost beam on that stem, where tremolo strokes hang from."""
        self._trembling: list[tuple[Event, float, float]] = []
        """Stems that tremolo strokes will cross: event, x and the head nearest the stem's end."""
        self._twins: list[tuple[Event, float, float]] = []
        """The same for the notes of two-note tremolos, whose strokes go between two stems."""
        self._signs: Signs | None = None
        """What the beams give way to, in a file that places its own lines."""
        self._lines: TupletLines | None = None
        """Draws the tuplets of a file that places its own lines, once there is one."""
        self._beamlets = Beamlets(canvas.score, canvas.placed())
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
        stem = _Stem(x, start, near, beam_count(event.duration), (min(places), max(places)), top)
        if event.id in self._canvas.analysis.beamed:
            self._stems[event.id] = stem
            return
        self._single_stem(event, stem, up, top)

    def _single_stem(self, event: Event, stem: _Stem, up: bool, top: float) -> None:
        """Draw an unbeamed stem and its flag, the stem as long as LilyPond makes it."""
        end = y_of(unbeamed_stem_end(stem.heads, up, stem.beams), top)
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

    def _strokes(self, event: Event, x: float, y: float, near: float | None = None) -> None:
        """The strokes of a trembled note, as thick as a beam, centred on ``x``.

        Under a beam they run parallel to it and hang just inside it, toward the head at
        ``near``; alone they are about as long as a notehead is wide again and slant up by
        a fixed amount, as LilyPond draws them (``y`` is then the middle of the group).
        """
        strokes = event.duration.tremolo_strokes(event.tremolo)
        step = beam_translation(strokes, QUANT_BEAM, QUANT_LINE)
        beamed = self._beamed_at.get(event.id)
        if beamed is None:
            slope, width = -UNBEAMED_STROKE_SLOPE, UNBEAMED_STROKE_WIDTH
            first = y - (strokes - 1) * step / 2
            inward = 1.0
        else:
            slope, width = beamed[0], BEAMED_STROKE_WIDTH
            inward = 1.0 if near is None or near > beamed[1] else -1.0
            first = beamed[1] + inward * (STROKE_PADDING + BEAM_THICKNESS / 2)
        for stroke in range(strokes):
            middle = first + inward * stroke * step
            left, right = middle - slope * width / 2, middle + slope * width / 2
            half = BEAM_THICKNESS / 2
            points = (
                (x - width / 2, left - half),
                (x + width / 2, right - half),
                (x + width / 2, right + half),
                (x - width / 2, left + half),
            )
            self._canvas.add(Polygon(points, event.id))

    @property
    def stem_ends(self) -> Mapping[int, float]:
        """Where the ink of each stem drawn so far ends, by its event's id.

        At the far edge of its beam, if it has one: the stem itself stops at the beam's
        centre, as in LilyPond.
        """
        return self._ends

    # Beams ------------------------------------------------------------------------------------

    def beams(self) -> None:
        """Every beam of the line whose stems have all been given, and the tremolo strokes."""
        if self._canvas.manner.near:
            self._signs = Signs(self._canvas)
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
            self._strokes(event, x, (near + self._ends.get(event.id, near)) / 2, near)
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
        """A beam whose stems all point one way, placed as LilyPond places it.

        The beam's centre line is found by :func:`beam_positions` in the frame of the staff
        the beam begins on, whatever staff each note stands on; the stems run to it, and the
        inner beams hang from it towards the notes.
        """
        ups = [self._canvas.analysis.up[event.id] for event in group]
        if len({stem.top for stem in stems}) > 1:
            self._canvas.drawn.cross_staff.update(event.id for event in group)
        if len(set(ups)) > 1:
            self._kneed_beam(group, stems, ups)
            return
        up = ups[0]
        sign = -1.0 if up else 1.0
        first, last = stems[0], stems[-1]
        left = first.x - STEM_THICKNESS / 2
        span = last.x + STEM_THICKNESS / 2 - left
        start = first.x - QUANT_STEM / 2
        beamed = [  # a staff lower on the page has its middle line below the beam's staff
            BeamedStem(stem.x - start, stem.heads, stem.beams, up, first.top - stem.top)
            for stem in stems
        ]
        middle = y_of(0, first.top)
        given = group[0].place("Beam.positions")  # by hand, in the same frame
        width = last.x - first.x + QUANT_STEM
        left_y, right_y = given or self._placed(beamed, width, self._room(staff, group, stems, up))

        def beam_y(x: float) -> float:
            return middle - (left_y + (right_y - left_y) * (x - left) / span)

        levels = max(stem.beams for stem in stems)
        depth = (levels - 1) * beam_translation(levels, QUANT_BEAM, QUANT_LINE) + BEAM_THICKNESS
        slope = (beam_y(last.x) - beam_y(first.x)) / (last.x - first.x) if last.x > first.x else 0.0
        for event, stem in zip(group, stems, strict=True):
            end = beam_y(stem.x)
            self._canvas.add(Line(stem.x, stem.start, stem.x, end, STEM_THICKNESS, event.id))
            self._ends[event.id] = end + sign * BEAM_THICKNESS / 2
            self._beamed_at[event.id] = (slope, self._ends[event.id] - sign * depth)
        for level in range(levels):
            self._beam_level(group, stems, level, beam_y, -sign)

    def _placed(
        self, beamed: list[BeamedStem], width: float, room: BeamRoom | None
    ) -> tuple[float, float]:
        """Where a beam lies (:func:`beam_positions`), found once for the same stems."""
        if room is not None:  # what stands between the stems counts too
            return beam_positions(beamed, width, QUANT_BEAM, QUANT_LINE, room)
        known = self._canvas.analysis.beam_places
        key = tuple(beamed), width
        if key not in known:
            known[key] = beam_positions(beamed, width, QUANT_BEAM, QUANT_LINE)
        return known[key]

    def _room(
        self, staff: Staff, group: list[Event], stems: list[_Stem], up: bool
    ) -> BeamRoom | None:
        """What stands between the stems of a beam, in a file that places its own lines."""
        if self._signs is None:
            return None
        left, right = stems[0].x - STEM_THICKNESS / 2, stems[-1].x + STEM_THICKNESS / 2
        middle = y_of(0, stems[0].top)
        step = beam_translation(max(stem.beams for stem in stems), QUANT_BEAM, QUANT_LINE)
        found = []
        for sign in self._signs.between(
            staff.number, (event.id for event in group), left, right, middle
        ):
            after = bisect([stem.x - left for stem in stems[1:-1]], sign.left)
            strokes = min(stems[after].beams, stems[after + 1].beams)
            found.append((sign, (strokes - 1) * step))
        return BeamRoom(found, right - left, QUANT_BEAM / 2, up)

    def _kneed_beam(self, group: list[Event], stems: list[_Stem], ups: list[bool]) -> None:
        """A level beam between notes above and below it: a beam that crosses two staves.

        The stems of the notes under it rise to its top, those of the notes over it come down
        through every beam to the lowest.
        """
        levels = max(stem.beams for stem in stems)
        step = beam_translation(levels, QUANT_BEAM, QUANT_LINE)
        depth = (levels - 1) * step + BEAM_THICKNESS
        highest = min(
            stem.near - SHORTEST_BEAMED_STEM - (levels - 1) * step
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
            return top + BEAM_THICKNESS / 2  # the centre of the topmost beam

        for event, stem, up in zip(group, stems, ups, strict=True):
            end = top if up else top + depth
            self._canvas.add(Line(stem.x, stem.start, stem.x, end, STEM_THICKNESS, event.id))
            self._ends[event.id] = end
        for level in range(levels):
            self._beam_level(group, stems, level, beam_y, 1.0)

    def _beam_level(
        self, group: list[Event], stems: list[_Stem], level: int, beam_y: _BeamLine, inward: float
    ) -> None:
        """The beams of one level: whole runs, and short beamlets for single notes.

        ``beam_y`` is the centre line of the outermost beam; each level lies one translation
        further in, towards the notes.
        """
        step = beam_translation(max(stem.beams for stem in stems), QUANT_BEAM, QUANT_LINE)
        offset = (level * step - BEAM_THICKNESS / 2) * inward
        for run in stretches(group, [stem.beams for stem in stems], level):
            x1 = stems[run[0]].x - STEM_THICKNESS / 2
            x2 = stems[run[-1]].x + STEM_THICKNESS / 2
            if len(run) == 1:
                along = [stem.x for stem in stems]
                x1, x2 = self._beamlets.ends(group, run[0], level, along, STEM_THICKNESS / 2)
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
        near = self._canvas.manner.near
        groups: dict[tuple[int, int, int], list[Placed]] = defaultdict(list)
        for item in self._canvas.placed():
            for depth, tuplet in enumerate(item.event.tuplets):
                if not item.event.grace:
                    voice = near and item.event.slur_voice  # one voice, on whatever staff it is
                    groups[(voice or id(item.voice), depth, tuplet.id)].append(item)
        # Sorted by staff, voice, depth and tuplet, never by id(): an address would make the
        # order, and so the display list, depend on what was allocated before.
        seen = {key: order for order, key in enumerate(groups)}

        def stable(entry: tuple[tuple[int, int, int], list[Placed]]) -> tuple[int, ...]:
            (_voice, depth, tuplet_id), members = entry
            first = members[0]
            return (first.staff.number, first.voice.number, seen[entry[0]], depth, tuplet_id)

        ordered = sorted(groups.items(), key=stable)
        if near:  # those inside others first, which these then keep off
            ordered.sort(key=lambda entry: -entry[0][1])
        for (_voice, depth, _id), members in ordered:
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
        near = self._canvas.manner.near  # there it looks for a beam of its own itself
        bracket = tuplet.bracket and (near or not self._single_unbroken_beam(members))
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
        stems = [self._canvas.analysis.up[item.event.id] for item in notes]
        tuplet = members[0].event.tuplets[depth]
        assert tuplet is not None
        up = (tuplet.side or tuplet_side(self._canvas.analysis, notes, members[0].number)) > 0
        if self._canvas.manner.near and not words:
            if self._lines is None:
                self._lines = TupletLines(self._canvas, self._ends)
            self._lines.draw(members, tuplet.side, up, digits, bracket)
            return
        top = self._canvas.top(members[0].staff)
        across = {item.event.id for item, stem in zip(notes, stems, strict=True) if stem != up}
        ends = [self._ends.get(item.event.id) for item in members if item.event.id not in across]
        known = [end for end in ends if end is not None]
        # Across from a note's stem, it keeps clear of the head.
        heads = [head.y for key, head in self._canvas.drawn.heads.items() if key[0] in across]
        if heads:
            known.append(min(heads) - 0.5 if up else max(heads) + 0.5)
        known = known or [y_of(4 if up else -4, top)]
        if bracket or not words:
            y = min(known) - 0.6 if up else max(known) + 0.6 + 1.5
        else:  # over the middle of its beam, which may slant, so the words beside it fit
            middle = (known[0] + known[-1]) / 2
            y = middle - 0.6 if up else middle + 0.6 + 1.5
        y = min(y, top - 0.6) if up else max(y, top + 4 + 2.1)
        if up:  # over the fingerings already on its notes
            fingered = self._canvas.drawn.fingered
            over = [fingered[item.event.id] for item in notes if item.event.id in fingered]
            y = min([y, *(edge - 0.3 for edge in over)])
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
        """Whether one unbroken beam spans every note of the tuplet group, which has some."""
        if any(item.event.kind is not EventKind.NOTE for item in members):
            return False
        member_ids = {item.event.id for item in members}
        beams = self._canvas.analysis.beams_of([members[0].event.id])
        return any(member_ids <= {event.id for event in events} for _staff, events in beams)

    def _tuplet_bracket(self, left: float, right: float, y: float, up: bool) -> None:
        hook = 0.6 if up else -0.6
        middle = (left + right) / 2
        for start, end in ((left, middle - 1.0), (middle + 1.0, right)):
            if end > start:
                self._canvas.add(Line(start, y, end, y, 0.12))
        self._canvas.add(Line(left, y, left, y + hook, 0.12))
        self._canvas.add(Line(right, y, right, y + hook, 0.12))


def tuplet_side(analysis: Analysis, notes: Sequence[Placed], voice: int) -> int:
    """Which side of its notes a tuplet's figure goes by itself, as LilyPond has it.

    That of its voice where the staff has several; else that of most of its stems. Where as
    many go up as down, that whose stems reach less far from the middle of the staff. Over a
    tuplet of rests.

    Args:
        analysis: Which way the stems go.
        notes: The tuplet's notes, without its rests.
        voice: The number its voice has there, 0 alone on its staff.

    Returns:
        1 over them, -1 under.
    """
    if voice:
        return 1 if voice % 2 else -1
    up = [item for item in notes if analysis.up[item.event.id]]
    down = [item for item in notes if not analysis.up[item.event.id]]
    if len(up) != len(down) or not up:
        return 1 if len(up) >= len(down) else -1
    high = max(max(positions(item.event, item.staff)) for item in up)
    low = min(min(positions(item.event, item.staff)) for item in down)
    return 1 if high + low <= 0 else -1
