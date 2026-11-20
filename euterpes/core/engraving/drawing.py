"""Drawing one line of music, with what the cursor and the mouse need to find things in it.

Each line is drawn with the top line of its first staff at y = 0. The layout moves whole lines
into place afterwards.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from fractions import Fraction

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import GRACE_ROOM, Analysis, Placed, positions
from euterpes.core.engraving.metrics import Box
from euterpes.core.engraving.notation import (
    ACCIDENTAL_GLYPHS,
    CLEF_GLYPHS,
    beam_count,
    flag_glyph,
    has_stem,
    key_glyph,
    key_positions,
    ledger_positions,
    notehead,
    rest_glyph,
    rest_position,
    second_sides,
    y_of,
)
from euterpes.core.engraving.options import LayoutOptions
from euterpes.core.engraving.planning import (
    KEY_STEP,
    PREFIX_GAP,
    PREFIX_START,
    Plan,
    time_width,
)
from euterpes.core.engraving.primitives import (
    Anchor,
    Glyph,
    Line,
    Polygon,
    Primitive,
    Text,
    TextStyle,
)
from euterpes.core.model import Barline, Event, EventKind, GroupKind, Staff
from euterpes.core.pitch import Key

STEM_LENGTH = 3.5
SHORTEST_BEAMED_STEM = 2.6
BEAM_STEP = 0.75
"""The distance between two beams, edge to edge plus one beam."""
STEEPEST_BEAM = 1.0
"""The most a beam may rise or fall from its first note to its last, in staff spaces."""
BEAMLET = 1.1
GRACE_SCALE = 0.65
GRACE_STEM = 2.5
REST_SHIFT = 4
"""How far the rests of an upper or lower voice move away from the middle, in half spaces."""

_THIN = metrics.default("thinBarlineThickness")
_THICK = metrics.default("thickBarlineThickness")
_HAIRPIN = metrics.default("staffLineThickness")
ARTICULATION_SIDES = {
    side: {
        name: f"artic{base}{side.capitalize()}"
        for name, base in (
            ("staccato", "Staccato"),
            ("accent", "Accent"),
            ("tenuto", "Tenuto"),
            ("marcato", "Marcato"),
            ("staccatissimo", "Staccatissimo"),
        )
    }
    for side in ("above", "below")
}
"""The glyph of each articulation on the head side: below when the stem is up, above if down."""

ABOVE_ALWAYS = frozenset({"fermata", "trill"})
ARTICULATIONS = {"fermata": "fermataAbove", "trill": "ornamentTrill"}
DYNAMICS = {
    "ppp": "dynamicPPP",
    "pp": "dynamicPP",
    "p": "dynamicPiano",
    "mp": "dynamicMP",
    "mf": "dynamicMF",
    "f": "dynamicForte",
    "ff": "dynamicFF",
    "fff": "dynamicFFF",
    "sf": "dynamicSforzando1",
    "sfz": "dynamicSforzato",
    "fp": "dynamicFortePiano",
}
_STEM = metrics.default("stemThickness")
_BEAM = metrics.default("beamThickness")
_LEDGER = metrics.default("legerLineThickness")
_LEDGER_EXTENSION = metrics.default("legerLineExtension")
_STAFF_LINE = metrics.default("staffLineThickness")

type _BeamLine = Callable[[float], float]


@dataclass(frozen=True, slots=True)
class Head:
    """Where a note head is drawn, for ties and hit-testing.

    Attributes:
        left: The left edge of the head.
        right: The right edge of the head.
        y: The y of its centre.
        below: Whether a tie from it curves below (the stem points up) or above.
    """

    left: float
    right: float
    y: float
    below: bool


@dataclass(frozen=True, slots=True)
class _Stem:
    """A stem waiting for its beam: where it is and the heads it joins."""

    x: float
    start: float
    near: float
    beams: int


@dataclass
class Drawn:
    """One line of music, drawn."""

    items: list[Primitive] = field(default_factory=list)
    heads: dict[tuple[int, int], Head] = field(default_factory=dict)
    targets: list[tuple[Box, int, int | None]] = field(default_factory=list)
    boxes: dict[int, Box] = field(default_factory=dict)
    staff_tops: list[float] = field(default_factory=list)
    staff_numbers: list[int] = field(default_factory=list)
    stops: list[tuple[Fraction, float]] = field(default_factory=list)


class SystemDrawer:
    """Draws one line of music from its plan."""

    def __init__(self, analysis: Analysis, plan: Plan, options: LayoutOptions, first: bool) -> None:
        self._analysis = analysis
        self._score = analysis.score
        self._plan = plan
        self._first = first
        self._bars = [self._score.bars[index] for index in plan.bars]
        self._start = self._bars[0].start
        self._end = self._bars[-1].end
        stride = 4 + options.staff_distance
        self._shown = self._visible_staves(first or not options.hide_empty_staves)
        self._tops = {staff.number: place * stride for place, staff in enumerate(self._shown)}
        self._drawn = Drawn(
            staff_tops=list(self._tops.values()),
            staff_numbers=[staff.number for staff in self._shown],
        )
        self._stems: dict[int, _Stem] = {}
        self._ends: dict[int, float] = {}

    def _visible_staves(self, all_of_them: bool) -> list[Staff]:
        """The staves with a note in this line; every one if none has, or when asked."""
        staves = list(self._score.staves)
        if all_of_them or len(staves) < 2:
            return staves
        sounding = {
            item.staff.number
            for item in self._analysis.placed
            if item.event.kind is EventKind.NOTE and self._start <= item.event.onset < self._end
        }
        return [staff for staff in staves if staff.number in sounding] or staves

    def draw(self) -> Drawn:
        """Every primitive of the line, and where its notes are."""
        self._staff_lines()
        self._groups()
        self._prefix()
        for number, bar in enumerate(self._bars):
            if number:
                self._bar_start(bar.index)
            self._barline(self._plan.barlines[bar.index], bar.barline)
        for item in self._placed():
            self._event(item)
        self._beams()
        self._tuplets()
        self._hairpins()
        self._voltas()
        self._bar_number()
        self._drawn.stops = [
            (column.onset, self._plan.centres[column.onset])
            for bar in self._bars
            for column in self._analysis.columns[bar.index]
        ] + [(self._end, self._plan.final_x)]
        return self._drawn

    # Helpers --------------------------------------------------------------------------------

    def _add(self, item: Primitive) -> None:
        self._drawn.items.append(item)

    def _top(self, staff: Staff) -> float:
        return self._tops[staff.number]

    def _placed(self) -> list[Placed]:
        return [
            item
            for item in self._analysis.placed
            if self._start <= item.event.onset < self._end and item.staff.number in self._tops
        ]

    def _record(self, event: Event, box: Box, note: int | None) -> None:
        self._drawn.targets.append((box, event.id, note))
        known = self._drawn.boxes.get(event.id)
        self._drawn.boxes[event.id] = box if known is None else known.union(box)

    # Staves and signs -------------------------------------------------------------------------

    def _staff_lines(self) -> None:
        for top in self._drawn.staff_tops:
            for line in range(5):
                self._add(Line(0.0, top + line, self._plan.right, top + line, _STAFF_LINE))
        if len(self._drawn.staff_tops) > 1:
            self._add(Line(_THIN / 2, 0.0, _THIN / 2, self._drawn.staff_tops[-1] + 4, _THIN))

    def _groups(self) -> None:
        for group in self._score.groups:
            members = [number for number in group.staves if number in self._tops]
            if not members or (group.kind is GroupKind.BRACE and len(members) < 2):
                continue
            top = self._tops[members[0]]
            bottom = self._tops[members[-1]] + 4
            if group.kind is GroupKind.BRACE:
                scale = (bottom - top) / 4
                width = metrics.box("brace").width * scale
                self._add(Glyph(-0.35 - width, bottom, "brace", scale))
            else:
                self._add(Line(-0.7, top - 0.6, -0.7, bottom + 0.6, _THICK))
                self._add(Glyph(-0.95, top - 0.6, "bracketTop"))
                self._add(Glyph(-0.95, bottom + 0.6, "bracketBottom"))

    def _prefix(self) -> None:
        clef_room = max(
            metrics.advance(CLEF_GLYPHS[staff.clef_at(self._start)][0])
            for staff in self._score.staves
        )
        key_x = PREFIX_START + clef_room + PREFIX_GAP
        keys = max(
            len(key_positions(staff.key_at(self._start), staff.clef_at(self._start)))
            for staff in self._score.staves
        )
        time_x = key_x + (keys * KEY_STEP + PREFIX_GAP if keys else 0.0)
        for staff in self._shown:
            clef = staff.clef_at(self._start)
            glyph, _small, line = CLEF_GLYPHS[clef]
            self._add(Glyph(PREFIX_START, y_of(line, self._top(staff)), glyph))
            self._key(staff, staff.key_at(self._start), key_x)
            if self._plan.time_at_start:
                self._time(staff, time_x)

    def _key(self, staff: Staff, key: Key, x: float, cancel: Key | None = None) -> float:
        """Draw a key signature, after naturals cancelling the old one. Returns where it ends."""
        clef = staff.clef_at(self._start)
        top = self._top(staff)
        if cancel is not None:
            for position in key_positions(cancel, clef):
                self._add(Glyph(x, y_of(position, top), "accidentalNatural"))
                x += KEY_STEP
        for position in key_positions(key, clef):
            self._add(Glyph(x, y_of(position, top), key_glyph(key)))
            x += KEY_STEP
        return x

    def _time(self, staff: Staff, x: float, position: Fraction | None = None) -> None:
        time = self._score.time_at(self._start if position is None else position)
        width = time_width(time.numerator, time.denominator)
        top = self._top(staff)
        for number, line in ((time.numerator, 2), (time.denominator, -2)):
            digits = str(number)
            used = sum(metrics.advance(f"timeSig{digit}") for digit in digits)
            cursor = x + (width - used) / 2
            for digit in digits:
                self._add(Glyph(cursor, y_of(line, top), f"timeSig{digit}"))
                cursor += metrics.advance(f"timeSig{digit}")

    def _bar_start(self, index: int) -> None:
        """Signs a bar starts with when it does not start the line: time, key and clef changes."""
        bar = self._score.bars[index]
        before = self._score.bars[index - 1].start
        x = self._plan.bar_starts[index] + 0.4
        if bar.start in {change.position for change in self._score.times}:
            for staff in self._shown:
                self._time(staff, x, bar.start)
            time = self._score.time_at(bar.start)
            x += time_width(time.numerator, time.denominator) + PREFIX_GAP
        for staff in self._shown:
            if staff.key_at(bar.start) != staff.key_at(before):
                self._key(staff, staff.key_at(bar.start), x, cancel=staff.key_at(before))
            if staff.clef_at(bar.start) != staff.clef_at(before):
                _glyph, small, line = CLEF_GLYPHS[staff.clef_at(bar.start)]
                self._add(Glyph(x, y_of(line, self._top(staff)), small))

    def _barline(self, x: float, kind: Barline) -> None:
        cursor = x
        for part in _BARLINE_PARTS[kind]:
            if part == "dots":
                for top in self._drawn.staff_tops:
                    self._add(Glyph(cursor, top + 4, "repeatDots"))
                cursor += 0.4 + 0.16
                continue
            thickness = _THIN if part == "thin" else _THICK
            for top, bottom in self._spans():
                self._add(
                    Line(cursor + thickness / 2, top, cursor + thickness / 2, bottom, thickness)
                )
            cursor += thickness + 0.4

    def _spans(self) -> list[tuple[float, float]]:
        """The stretches a bar line covers: through braced or bracketed staves, else each staff."""
        tops = self._drawn.staff_tops
        joined = set()
        for group in self._score.groups:
            members = [number for number in group.staves if number in self._tops]
            joined.update(members[:-1])
        spans: list[tuple[float, float]] = []
        start = 0
        for place, number in enumerate(self._drawn.staff_numbers):
            if number not in joined:
                spans.append((tops[start], tops[place] + 4))
                start = place + 1
        return spans

    # Events -------------------------------------------------------------------------------------

    def _event(self, item: Placed) -> None:
        event = item.event
        centre = self._plan.centres.get(event.onset)
        if centre is None:
            return
        if event.grace:
            self._grace(item, centre)
        elif event.kind is EventKind.NOTE:
            self._note(item, centre)
        elif event.kind is EventKind.REST:
            self._rest(item, centre, rest_glyph(event.duration), rest_position(event.duration))
        elif event.kind is EventKind.MEASURE_REST:
            bar = self._score.bar_at(event.onset)
            assert bar is not None
            middle = (self._plan.bar_starts[bar.index] + self._plan.barlines[bar.index]) / 2
            self._rest(item, middle, "restWhole", 2)

    def _note(self, item: Placed, centre: float) -> None:
        event = item.event
        top = self._top(item.staff)
        places = positions(event, item.staff)
        up = self._analysis.up[event.id]
        head = notehead(event.duration)
        width = metrics.box(head).width
        far = second_sides(places, up)
        left = centre - width / 2
        rights = []
        for index, (position, aside) in enumerate(zip(places, far, strict=True)):
            x = left + ((width - _STEM) if up else -(width - _STEM)) if aside else left
            y = y_of(position, top)
            self._add(Glyph(x, y, head, event_id=event.id, note=index))
            self._record(event, metrics.box(head).moved(x, y), index)
            self._drawn.heads[(event.id, index)] = Head(x, x + width, y, up)
            for ledger in ledger_positions(position):
                line_y = y_of(ledger, top)
                self._add(
                    Line(
                        x - _LEDGER_EXTENSION,
                        line_y,
                        x + width + _LEDGER_EXTENSION,
                        line_y,
                        _LEDGER,
                    )
                )
            rights.append(x + width)
        edge = left - (width - _STEM) if any(far) and not up else left
        self._accidentals(event, places, edge, top)
        self._dots(event, places, max(rights), top)
        if has_stem(event.duration):
            self._stem(event, places, left, width, up, top)
        self._marks(item, centre, up)

    def _marks(self, item: Placed, centre: float, up: bool) -> None:
        """Articulations on the head side, fermata and trill above, a dynamic below the staff."""
        event, top = item.event, self._top(item.staff)
        ys = [y_of(position, top) for position in positions(event, item.staff)]
        side = ARTICULATION_SIDES["below" if up else "above"]
        reach = max(ys) if up else min(ys)
        reach = max(reach, top + 4.0) if up else min(reach, top)  # clear the staff itself
        towards = 1.0 if up else -1.0
        last = 0.0  # the height of the previous mark on the head side
        for name in event.articulations:
            if name in side:
                glyph_box = metrics.box(side[name])
                reach += towards * max(0.9, last + 0.2)
                self._add(Glyph(centre - glyph_box.width / 2, reach, side[name], 1.0, event.id))
                last = glyph_box.height
        high = min(min(ys), top, reach) - 1.2  # above the head-side stack, never inside it
        for name in event.articulations:
            if name in ABOVE_ALWAYS:
                glyph = ARTICULATIONS[name]
                self._add(Glyph(centre - metrics.box(glyph).width / 2, high, glyph, 1.0, event.id))
                high -= 1.6
        dynamic = DYNAMICS.get(event.dynamic)
        if dynamic is not None:
            y = max(max(ys) + 1.0, top + 4.0) + 3.4
            self._add(Glyph(centre - 0.6, y, dynamic, 1.0, event.id))

    def _accidentals(self, event: Event, places: list[int], edge: float, top: float) -> None:
        """Accidentals left of the heads, in columns so that none overlap."""
        shown = [
            (places[index], self._analysis.shown[(event.id, index)], event.notes[index].cautionary)
            for index in range(len(places))
            if (event.id, index) in self._analysis.shown
        ]
        columns: list[list[int]] = []
        for position, alter, cautionary in sorted(shown, reverse=True):
            column = next(
                (
                    n
                    for n, used in enumerate(columns)
                    if all(abs(position - other) >= 6 for other in used)
                ),
                len(columns),
            )
            if column == len(columns):
                columns.append([])
            columns[column].append(position)
            glyph = ACCIDENTAL_GLYPHS[alter]
            right = edge - 0.18 - column * 1.15
            y = y_of(position, top)
            self._add(Glyph(right - metrics.box(glyph).width, y, glyph, event_id=event.id))
            if cautionary:
                self._add(Glyph(right, y, "accidentalParensRight", event_id=event.id))
                left = right - metrics.box(glyph).width - metrics.box("accidentalParensLeft").width
                self._add(Glyph(left, y, "accidentalParensLeft", event_id=event.id))

    def _dots(self, event: Event, places: list[int], right: float, top: float) -> None:
        for position in places:
            y = y_of(position + 1 if position % 2 == 0 else position, top)
            for dot in range(event.duration.dots):
                self._add(Glyph(right + 0.3 + dot * 0.5, y, "augmentationDot", event_id=event.id))

    def _stem(
        self, event: Event, places: list[int], left: float, width: float, up: bool, top: float
    ) -> None:
        """A stem, waiting for its beam if the note has one, otherwise drawn with its flag."""
        lowest, highest = y_of(min(places), top), y_of(max(places), top)
        x = left + width - _STEM / 2 if up else left + _STEM / 2
        start = lowest - 0.17 if up else highest + 0.17
        near = highest if up else lowest
        if event.id in self._analysis.beamed:
            self._stems[event.id] = _Stem(x, start, near, beam_count(event.duration))
            return
        middle = y_of(0, top)
        length = STEM_LENGTH + max(beam_count(event.duration) - 1, 0) * 0.5
        end = min(near - length, middle) if up else max(near + length, middle)
        self._add(Line(x, start, x, end, _STEM, event.id))
        self._ends[event.id] = end
        flag = flag_glyph(event.duration, up)
        if flag is not None:
            ax, ay = metrics.anchor(flag, "stemUpNW" if up else "stemDownSW")
            self._add(Glyph(x - _STEM / 2 - ax, end - ay, flag, event_id=event.id))

    def _grace(self, item: Placed, centre: float) -> None:
        """A grace note: small, with a short stem up, before its main note."""
        event = item.event
        column = next(
            c
            for c in self._analysis.columns[self._bar_index(event.onset)]
            if c.onset == event.onset
        )
        siblings = [
            other for other in item.voice.events if other.grace and other.onset == event.onset
        ]
        rank = siblings.index(event)
        x_centre = centre - column.lead + (rank + 0.5) * GRACE_ROOM
        top = self._top(item.staff)
        head = "noteheadBlack"
        width = metrics.box(head).width * GRACE_SCALE
        for index, position in enumerate(positions(event, item.staff)):
            y = y_of(position, top)
            x = x_centre - width / 2
            self._add(Glyph(x, y, head, GRACE_SCALE, event.id, index))
            self._record(event, Box(x, y - 0.35, x + width, y + 0.35), index)
            self._drawn.heads[(event.id, index)] = Head(x, x + width, y, True)
        places = positions(event, item.staff)
        up = self._analysis.up[event.id]
        x_stem = x_centre + width / 2 - _STEM / 2 if up else x_centre - width / 2 + _STEM / 2
        low, high = y_of(min(places), top), y_of(max(places), top)
        stem_end = high - GRACE_STEM if up else low + GRACE_STEM
        self._add(Line(x_stem, low - 0.1 if up else low + 0.1, x_stem, stem_end, _STEM, event.id))
        flag = flag_glyph(event.duration, up)
        if flag is not None:
            anchor = metrics.anchor(flag, "stemUpNW" if up else "stemDownSW")
            self._add(
                Glyph(
                    x_stem - _STEM / 2 - anchor[0],
                    stem_end - anchor[1],
                    flag,
                    GRACE_SCALE,
                    event.id,
                )
            )
        if event.grace_slash:
            left = x_centre - width / 2 - 0.3
            right = x_centre + width / 2 + 0.5
            top_y = high + 0.4 if up else high + 0.8
            bottom_y = low - 0.4 if up else low - 0.8
            self._add(Line(left, top_y, right, bottom_y, 0.14, event.id))

    def _rest(self, item: Placed, centre: float, glyph: str, position: int) -> None:
        number = item.voice.number
        shift = 0 if number == 0 else (REST_SHIFT if number % 2 else -REST_SHIFT)
        box = metrics.box(glyph)
        x = centre - box.width / 2 - box.left
        y = y_of(position + shift, self._top(item.staff))
        self._add(Glyph(x, y, glyph, event_id=item.event.id))
        self._record(item.event, box.moved(x, y), None)
        self._dots(item.event, [position + shift + 1], x + box.right, self._top(item.staff))
        self._rest_marks(item, centre, position + shift, box)

    def _rest_marks(self, item: Placed, centre: float, position: float, box: Box) -> None:
        """The marks a rest can carry: a fermata above it, a dynamic below the staff."""
        event, top = item.event, self._top(item.staff)
        y = y_of(position, top)
        high = min(y - box.height - 0.6, top - 0.8)
        for name in event.articulations:
            glyph = ARTICULATIONS.get(name)
            if glyph is None:
                continue
            width = metrics.box(glyph).width
            self._add(Glyph(centre - width / 2, high, glyph, 1.0, event.id))
            high -= 1.6
        dynamic = DYNAMICS.get(event.dynamic)
        if dynamic is not None:
            self._add(Glyph(centre - 0.6, max(y, top) + 3.4, dynamic, 1.0, event.id))

    def _bar_index(self, position: Fraction) -> int:
        bar = self._score.bar_at(position)
        assert bar is not None
        return bar.index

    # Beams ------------------------------------------------------------------------------------

    def _beams(self) -> None:
        for staff, group in self._analysis.beams:
            stems = [self._stems.get(event.id) for event in group]
            if any(stem is None for stem in stems):
                continue
            self._beam(staff, group, [stem for stem in stems if stem is not None])

    def _beam(self, staff: Staff, group: list[Event], stems: list[_Stem]) -> None:
        up = self._analysis.up[group[0].id]
        sign = -1.0 if up else 1.0
        first, last = stems[0], stems[-1]
        y1 = first.near + sign * STEM_LENGTH
        rise = max(-STEEPEST_BEAM, min(STEEPEST_BEAM, last.near + sign * STEM_LENGTH - y1))
        slope = rise / (last.x - first.x) if last.x > first.x else 0.0
        shift = 0.0
        middle = y_of(0, self._top(staff))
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
            self._add(Line(stem.x, stem.start, stem.x, beam_y(stem.x), _STEM, event.id))
            self._ends[event.id] = beam_y(stem.x)
        for level in range(max(stem.beams for stem in stems)):
            self._beam_level(group, stems, level, beam_y, -sign)

    def _beam_level(
        self, group: list[Event], stems: list[_Stem], level: int, beam_y: _BeamLine, inward: float
    ) -> None:
        """The beams of one level: whole runs, and short beamlets for single notes."""
        offset = level * BEAM_STEP * inward
        runs: list[list[int]] = []
        for index, stem in enumerate(stems):
            if stem.beams > level:
                if runs and runs[-1][-1] == index - 1:
                    runs[-1].append(index)
                else:
                    runs.append([index])
        for run in runs:
            x1 = stems[run[0]].x - _STEM / 2
            x2 = stems[run[-1]].x + _STEM / 2
            if len(run) == 1:
                if run[0] == len(stems) - 1:
                    x1 = x2 - BEAMLET
                else:
                    x2 = x1 + BEAMLET
            self._add(self._beam_polygon(x1, x2, beam_y, offset, inward, group[run[0]].id))

    def _beam_polygon(
        self, x1: float, x2: float, beam_y: _BeamLine, offset: float, inward: float, event_id: int
    ) -> Polygon:
        a, b = beam_y(x1) + offset, beam_y(x2) + offset
        thickness = _BEAM * inward
        return Polygon(((x1, a), (x2, b), (x2, b + thickness), (x1, a + thickness)), event_id)

    # Tuplets, voltas, bar numbers ---------------------------------------------------------------

    def _tuplets(self) -> None:
        """A bracket and numeral for each tuplet level, deepest innermost."""
        groups: dict[tuple[int, int, int], list[Placed]] = defaultdict(list)
        for item in self._placed():
            for depth, tuplet in enumerate(item.event.tuplets):
                if not item.event.grace:
                    groups[(id(item.voice), depth, tuplet.id)].append(item)
        for (_voice, depth, _id), members in sorted(groups.items()):
            self._tuplet(members, depth)

    def _tuplet(self, members: list[Placed], depth: int) -> None:
        tuplet = members[0].event.tuplets[depth]
        assert tuplet is not None
        notes = [item for item in members if item.event.kind is EventKind.NOTE]
        up = self._analysis.up[notes[0].event.id] if notes else True
        top = self._top(members[0].staff)
        ends = [self._ends.get(item.event.id) for item in members]
        known = [end for end in ends if end is not None] or [y_of(4 if up else -4, top)]
        y = min(known) - 0.6 if up else max(known) + 0.6 + 1.5
        y = min(y, top - 0.6) if up else max(y, top + 4 + 2.1)
        xs = [self._plan.centres[item.event.onset] for item in members]
        digits = str(tuplet.numerator)
        width = sum(metrics.advance(f"tuplet{digit}") for digit in digits)
        x = (min(xs) + max(xs)) / 2 - width / 2
        y -= depth * 1.6 if up else -depth * 1.6
        for digit in digits:
            self._add(Glyph(x, y, f"tuplet{digit}", event_id=members[0].event.id))
            x += metrics.advance(f"tuplet{digit}")
        if not all(item.event.id in self._analysis.beamed for item in members):
            self._tuplet_bracket(min(xs) - 0.6, max(xs) + 0.6, y - 0.75, up)

    def _tuplet_bracket(self, left: float, right: float, y: float, up: bool) -> None:
        hook = 0.6 if up else -0.6
        middle = (left + right) / 2
        for start, end in ((left, middle - 1.0), (middle + 1.0, right)):
            if end > start:
                self._add(Line(start, y, end, y, 0.12))
        self._add(Line(left, y, left, y + hook, 0.12))
        self._add(Line(right, y, right, y + hook, 0.12))

    def _hairpins(self) -> None:
        """Draw each crescendo and decrescendo of this line as two lines that spread."""
        for item in self._placed():
            event = item.event
            if not event.hairpin_start:
                continue
            end = next(
                (
                    other.event
                    for other in self._placed()
                    if other.event.onset > event.onset and other.event.hairpin_end
                ),
                None,
            )
            left = self._plan.centres.get(event.onset)
            right = self._plan.centres.get(end.onset) if end is not None else None
            if left is None or right is None or right <= left:
                continue
            y = self._top(item.staff) + 4.0 + 2.2
            spread = 1.0
            opening = event.hairpin_start == "cresc"
            near, far = (y - spread, y + spread) if opening else (y + spread, y - spread)
            gap = 0.7
            self._add(Line(left, near, right - gap, y, _HAIRPIN, event.id))
            self._add(Line(left, far, right - gap, y, _HAIRPIN, event.id))

    def _voltas(self) -> None:
        y = -3.0
        for volta in self._score.voltas:
            if volta.end <= self._start or volta.start >= self._end:
                continue
            starts_here = volta.start >= self._start
            left = self._x_of_bar_start(volta.start) if starts_here else self._plan.prefix
            right = self._x_of_bar_end(volta.end) if volta.end <= self._end else self._plan.right
            self._add(Line(left, y, right - 0.4, y, 0.16))
            if starts_here:
                self._add(Line(left, y, left, y + 1.8, 0.16))
                self._add(Text(left + 0.4, y + 1.6, volta.label, 1.5))

    def _x_of_bar_start(self, position: Fraction) -> float:
        bar = self._score.bar_at(position)
        return self._plan.bar_starts.get(bar.index, self._plan.prefix) if bar else self._plan.prefix

    def _x_of_bar_end(self, position: Fraction) -> float:
        for bar in self._bars:
            if bar.end == position:
                return self._plan.barlines[bar.index]
        return self._plan.right

    def _bar_number(self) -> None:
        if not self._first:
            number = str(self._bars[0].number)
            self._add(Text(PREFIX_START, -1.3, number, 1.3, Anchor.LEFT, TextStyle.ITALIC))


_BARLINE_PARTS = {
    Barline.NORMAL: ("thin",),
    Barline.DOUBLE: ("thin", "thin"),
    Barline.FINAL: ("thin", "thick"),
    Barline.REPEAT_START: ("thick", "thin", "dots"),
    Barline.REPEAT_END: ("dots", "thin", "thick"),
    Barline.REPEAT_END_START: ("dots", "thin", "thick", "thin", "dots"),
    Barline.INVISIBLE: (),
}
