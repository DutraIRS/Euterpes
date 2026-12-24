"""Drawing one line of music, with what the cursor and the mouse need to find things in it.

Each line is drawn with the top line of its first staff at y = 0. The layout moves whole lines
into place afterwards. :class:`SystemDrawer` draws the staves, signs, notes, rests and lyrics,
and says in which order the marks, spans, stems and beams are drawn around them.
"""

from __future__ import annotations

import heapq
from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from fractions import Fraction
from itertools import groupby, pairwise, zip_longest

from euterpes.core.bars import is_continuation
from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import (
    BARLINE_WIDTHS,
    GRACE_ROOM,
    SIGN_GAP,
    Analysis,
    Placed,
    clef_before,
    clef_change_at,
    grace_room,
    key_before,
    lyric_width,
    positions,
)
from euterpes.core.engraving.beam_quanting import unbeamed_stem_end
from euterpes.core.engraving.beams import BEAM_STEP, BEAM_THICKNESS, BeamDrawer
from euterpes.core.engraving.canvas import (
    OUTSIDE_GAP,
    STEM_THICKNESS,
    THIN_LINE,
    Canvas,
    Drawn,
    Head,
    ink_box,
)
from euterpes.core.engraving.long_rests import long_rest
from euterpes.core.engraving.manner import WORDS
from euterpes.core.engraving.marks import MarkDrawer
from euterpes.core.engraving.metrics import Box
from euterpes.core.engraving.notation import (
    ACCIDENTAL_GLYPHS,
    CLEF_GLYPHS,
    beam_count,
    flag_glyph,
    has_stem,
    head_of,
    key_glyph,
    key_positions,
    ledger_positions,
    notehead,
    rest_glyph,
    second_sides,
    staff_position,
    y_of,
)
from euterpes.core.engraving.options import LayoutOptions
from euterpes.core.engraving.planning import (
    KEY_STEP,
    PREFIX_GAP,
    PREFIX_START,
    Plan,
    at_line_end,
    change_widths,
    opens_repeat,
    time_sign,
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
    magnified,
    text_style,
)
from euterpes.core.engraving.rests import HEAD, WHOLE, clear_place, hung, usual_place
from euterpes.core.engraving.skyline import Skyline
from euterpes.core.engraving.spans import SpanDrawer
from euterpes.core.engraving.voltas import draw_voltas
from euterpes.core.model import (
    Barline,
    Clef,
    Event,
    EventKind,
    GroupKind,
    Score,
    Staff,
    Syllable,
    TimeSignature,
)
from euterpes.core.pitch import Key

GRACE_SCALE = 0.65
GRACE_STEM = 2.5
LYRIC_TOP = 8.2
"""How far below a staff's top line the first line of lyrics stands: under the dynamics."""
LYRIC_GAP = 0.5
"""The room lyrics keep from the staff and its ink, where they stand as near as LilyPond's."""
LYRIC_IDEAL = 7.5
"""How far below a staff's top line they stand where nothing asks for more or for less."""
LYRIC_UNDER = 1.55
"""The room they keep over the top line of the next staff, which draws them nearer their own."""
LYRIC_CAP, LYRIC_LOW = 0.72, 0.47
"""How far tall letters and low ones (``a``, ``n``) reach over their line, per unit of size."""
_LOW_LETTERS = frozenset("acegmnopqrsuvwxyz.,")
LYRIC_MOST = 8.0
"""The furthest such lyrics go down to clear what is over them, in staff spaces."""
NUMBER_FOOT = 0.05
"""How far a bar number stands over what is under it, more than its padding."""
CLEF_EDGE = 0.4
"""How far a number reaches over a treble clef's left edge before it stands over the clef, whose
top is not there."""
LYRIC_CLEARANCE = 3.0
"""The least room from the last line of lyrics under a staff to the next staff's top line."""
PEDAL_TO_LYRICS = 2.2
"""From the pedal signs' line down to the first line of lyrics under them, in staff spaces."""
PEDAL_ROOM = 6.2
"""How much further down lyrics stand under a staff with pedal signs, as LilyPond sets the
pedal line between the staff and its lyrics: room for signs under notes down to a ledger line
below the staff, and the gap under them."""

ARPEGGIO_GAP = 0.45
"""How far before a chord, or its accidentals, the arpeggio's wavy line stands."""
ARPEGGIO_STEP = 0.5
ARPEGGIO_SWING = 0.22
ARPEGGIO_LINE = 0.16
"""The height of each stroke of the arpeggio's wave, half its swing, and its thickness."""

_THIN = metrics.default("thinBarlineThickness")
_THICK = metrics.default("thickBarlineThickness")
_LEDGER = metrics.default("legerLineThickness")
_LEDGER_EXTENSION = metrics.default("legerLineExtension")


_HeadKey = tuple[int, Fraction, str, int, Fraction]
"""A place where a head can stand once: staff, time, shape, height and alteration."""

_NEAR = Fraction(1, 8)  # how long after a note another is close enough to meet it
_STAFF_AIR = 1.0  # between the lowest ink of a staff and the highest of the next
_DYNAMIC_ROOM = 6.0  # a dynamic's height, the marks on the notes and the air around it
_MOST_ROOM = 14.0  # the staves are never pushed further apart than this for a dynamic
_CROWDED_AIR = 0.4  # kept between two staves' ink where a first drawing had them touch
_MOST_CROWDING = 8.0  # the most one staff is moved on for what it touches
_STEM_ROOM = 3.0
_STRETCH = 4.0
"""The width of the stretches heads are sorted into, wider than any head."""


def _written_under(event: Event) -> bool:
    """Whether an event has a dynamic or words that stand under its staff."""
    return bool(event.dynamic) or any(mark.below and mark.over_bar is None for mark in event.texts)


def _head_key(item: Placed, index: int) -> _HeadKey:
    event = item.event
    height = positions(event, item.staff)[index]  # an 8va line moves where it stands
    alter = Fraction(event.notes[index].pitch.alter)
    return (item.staff.number, event.onset, notehead(event.duration), height, alter)


def _white_out(drawn: Drawn) -> None:
    r"""Break the level lines (staff lines, ledger lines) where words asked for ``\whiteout``.

    LilyPond paints white under such words; cutting the lines does the same on any paper,
    a dark theme's too. A line keeps its place in the list and its pieces after the first go
    at the end, so what holds an item's index still finds it.
    """
    for box in drawn.whiteouts:
        for index in range(len(drawn.items)):
            item = drawn.items[index]
            if not isinstance(item, Line) or item.y1 != item.y2:
                continue
            if not box.top < item.y1 < box.bottom:
                continue
            west, east = min(item.x1, item.x2), max(item.x1, item.x2)
            if east <= box.left or west >= box.right:
                continue
            pieces = [(west, box.left), (box.right, east)]
            kept = [(a, b) for a, b in pieces if b - a > 1e-6]
            if not kept:  # wholly under the words: left as a point, so indices hold
                kept = [(west, west)]
            drawn.items[index] = replace(item, x1=kept[0][0], x2=kept[0][1])
            drawn.items.extend(replace(item, x1=a, x2=b) for a, b in kept[1:])


def _covers(first: Box, second: Box) -> bool:
    across = first.right > second.left and first.left < second.right
    return across and first.bottom > second.top and first.top < second.bottom


class SystemDrawer:
    """Draws one line of music from its plan."""

    def __init__(
        self,
        analysis: Analysis,
        plan: Plan,
        options: LayoutOptions,
        first: bool,
        extra: dict[int, float] | None = None,
    ) -> None:
        self._extra = extra or {}
        """More room under a staff, by its number, found from the ink of a first drawing."""
        self._analysis = analysis
        self._score = analysis.score
        self._plan = plan
        self._first = first
        self._bars = [self._score.bars[index] for index in plan.bars]
        self._start = self._bars[0].start
        self._end = self._bars[-1].end
        self._shown = self._visible_staves(first, options.hide_empty_staves)
        stride = self._score.staff_spacing  # LilyPond's StaffGrouper.staff-staff-spacing
        place = self._score.system_place(self._start)
        distances = place.distances if place is not None else ()
        self._set = dict(zip((staff.number for staff in self._shown), distances, strict=False))
        """How far the staff under a staff stands, by its number, where the file says it for this
        line (``alignment-distances``): it holds whatever the ink does, as in LilyPond."""
        self._tops = self._staff_tops(4 + options.staff_distance if stride is None else stride)
        self._canvas = Canvas(analysis, plan, self._shown, self._tops, options.text_width)
        self._drawn = self._canvas.drawn
        self._markings = MarkDrawer(self._canvas)
        self._beaming = BeamDrawer(self._canvas)
        self._spanning = SpanDrawer(self._canvas)
        self._head_owners = self._shared_heads()
        self._head_boxes: dict[int, list[Box]] = {}
        self._accidental_room: dict[tuple[int, Fraction], tuple[float, list[list[int]]]] = {}
        """Where each staff's accidentals start at a moment, and the places in each column."""
        self._accidental_ink: dict[tuple[int, Fraction], float] = {}
        """The left edge of the accidental ink at a moment, for the fingers set to its left."""
        self._fingers_left: list[tuple[Placed, int, float, float]] = []
        """The fingers still to draw left of their heads: the item, the note, the head's left
        edge, its middle. Drawn once the moment's accidentals stand, which they clear."""
        self._fingers_right: list[tuple[Placed, int, float, float]] = []
        """The fingers still to draw right of their heads: the item, the note, the head's right
        edge, its middle. Drawn once the dots stand, which they clear."""
        self._dot_columns: dict[tuple[int, Fraction], float] = {}
        """Where each staff's dots start at a moment: the right edge of its heads."""
        self._dotted: list[tuple[Placed, list[int], float]] = []
        """The dots still to be placed: the event, its positions, the right of its heads."""
        """The note heads drawn so far, by the stretch of the line they stand in."""

    def _shared_heads(self) -> dict[_HeadKey, int]:
        """Which event draws each head that voices share: one with an accidental, if any."""
        owners: dict[_HeadKey, int] = {}
        marked: set[_HeadKey] = set()
        # Only this line's events are drawn, and a head is shared only at one onset.
        for item in (each for staff in self._shown for each in self._events_between(staff.number)):
            if item.event.kind is not EventKind.NOTE or item.event.grace:
                continue
            for index in range(len(item.event.notes)):
                key = _head_key(item, index)
                shown = (item.event.id, index) in self._analysis.shown
                if key not in owners or (shown and key not in marked):
                    owners[key] = item.event.id
                    if shown:
                        marked.add(key)
        return owners

    def _owns(self, item: Placed, index: int) -> bool:
        """Whether this event draws that head: grace notes follow each other, sharing none."""
        return item.event.grace or self._head_owners[_head_key(item, index)] == item.event.id

    def _staff_tops(self, stride: float) -> dict[int, float]:
        """Where each shown staff's top line is: a stride apart, more where something needs it.

        Verses of lyrics need more, and so do two staves whose notes reach into each other,
        or leave a dynamic or words no room between them. What the file sets for a staff holds.
        """
        verses = self._analysis.verses()
        pedalled = {
            staff.number
            for staff in self._score.staves
            if any(item.event.pedal for item in self._events_between(staff.number))
        }
        tops: dict[int, float] = {}
        y = 0.0
        for staff, following in zip_longest(self._shown, self._shown[1:]):
            tops[staff.number] = y
            if staff.number in self._set:
                y += self._set[staff.number]
                continue
            words = verses.get(staff.number, 0)
            verse = self._analysis.manner.verse
            under = LYRIC_TOP + (words - 1) * verse + LYRIC_CLEARANCE if words else 0.0
            if words and staff.number in pedalled:
                under += PEDAL_ROOM
            if following is not None:
                under = max(under, self._room_between(staff, following))
            y += max(stride, under) + self._extra.get(staff.number, 0.0)
        return tops

    def _room_between(self, upper: Staff, lower: Staff) -> float:
        """The stride that keeps two staves' notes apart, and their dynamics between them."""
        here = sorted(
            (
                item
                for staff in (upper, lower)
                for item in self._events_between(staff.number)
                if item.event.kind is EventKind.NOTE or _written_under(item.event)
            ),
            key=lambda item: item.event.onset,
        )
        onsets = [item.event.onset for item in here]
        room = 0.0
        for item in here:
            if item.staff is not upper:
                continue
            onset = item.event.onset
            words = any(mark.below and mark.over_bar is None for mark in item.event.texts)
            reach = _NEAR * (4 if words else 1)  # words run on past the notes after theirs
            near = [
                other
                for other in here[bisect_left(onsets, onset) : bisect_right(onsets, onset + reach)]
                if other.event.kind is EventKind.NOTE
            ]
            depth = max((self._reach(o)[1] - 4 for o in near if o.staff is upper), default=0.0)
            rise = max((-self._reach(o)[0] for o in near if o.staff is lower), default=0.0)
            written = _written_under(item.event)
            if rise > 0 and (depth > 0 or written):
                depth = max(depth, 0.0)
                air = _DYNAMIC_ROOM if written else _STAFF_AIR
                room = max(room, 4 + min(depth + rise + air, _MOST_ROOM))
        return room

    def _events_between(self, staff: int) -> list[Placed]:
        """The events of a staff that start in this line."""
        return self._analysis.events_between(staff, self._start, self._end)

    def _reach(self, item: Placed) -> tuple[float, float]:
        """How high and how low a note reaches with its stem, from its staff's top line.

        The stem of a beam that crosses staves is left out: it is meant to reach the other.
        """
        places = positions(item.event, item.staff)
        high, low = y_of(max(places), 0.0) - 0.5, y_of(min(places), 0.0) + 0.5
        if has_stem(item.event.duration) and item.event.id not in self._analysis.crossing:
            if self._analysis.up[item.event.id]:
                high -= _STEM_ROOM
            else:
                low += _STEM_ROOM
        return high, low

    def _visible_staves(self, first: bool, hide: bool) -> list[Staff]:
        r"""The staves to draw in this line: all but those empty here that ask to be hidden.

        A staff asks with ``\RemoveEmptyStaves`` (from the second line on) or
        ``\RemoveAllEmptyStaves`` (on the first line too); every staff shows if none would.
        """
        staves = list(self._score.staves)
        if not hide or len(staves) < 2:
            return staves
        sounding = {
            staff.number
            for staff in staves
            if any(item.event.kind is EventKind.NOTE for item in self._events_between(staff.number))
        }
        shown = [
            staff
            for staff in staves
            if staff.number in sounding or not (staff.remove_first if first else staff.remove_empty)
        ]
        return shown or staves

    def draw(self) -> Drawn:
        """Every primitive of the line, and where its notes are."""
        self._staff_lines()
        self._groups()
        self._prefix()
        if self._canvas.manner.near:  # before all that stands over the notes, which clears it
            self._bar_number()
        last = len(self._bars) - 1
        for number, bar in enumerate(self._bars):
            if number:
                self._bar_start(bar.index)
            if self._score.bar_lines:
                kind = at_line_end(bar.barline) if number == last else bar.barline
                self._barline(self._plan.barlines[bar.index], kind, bar.end)
        for item in self._canvas.placed():
            self._event(item)
        self._place_dots()
        self._place_fingers_beside()
        # What hangs over or under the notes comes after all their ink, beams included, and
        # each kind clears what was placed before it.
        self._clef_changes()
        self._inner_signs()
        self._beaming.beams()
        self._markings.place_fingers(self._beaming.stem_ends)
        self._beaming.tuplets()
        self._markings.place_dynamics()
        self._spanning.trills()
        self._spanning.text_spans()
        self._markings.place_texts()
        self._lyrics()
        self._spanning.hairpins()
        self._spanning.ottavas()
        self._spanning.glissandos()
        if not self._canvas.manner.near:
            self._bar_number()
        _white_out(self._drawn)
        self._drawn.stops = [
            (column.onset, self._plan.centres[column.onset])
            for bar in self._bars
            for column in self._analysis.columns[bar.index]
        ] + [(self._end, self._plan.final_x)]
        return self._drawn

    @property
    def drawn(self) -> Drawn:
        """The line as drawn so far."""
        return self._drawn

    def draw_outside(self) -> None:
        """Draw what stands over everything else, once the slurs are drawn and words clear them.

        The nearest first, as LilyPond's ``outside-staff-priority`` has them: the endings'
        brackets, the tempo, the rehearsal marks.
        """
        self._canvas.close()
        draw_voltas(self._canvas)
        self._markings.tempos()
        self._markings.over_bars()

    def crowding(self) -> dict[int, float]:
        """How far each staff must move from the one below it, from what was drawn.

        The ink of a staff (its lines, notes, marks, words, dynamics) is compared with the ink of
        the staff under it: where they meet, the lower staff needs that much room more. Only what
        the height estimate missed shows here, so a line that was spaced well asks for nothing,
        nor does a staff whose distance the file sets.
        """
        owner = {item.event.id: item.staff.number for item in self._canvas.placed()}
        boxes: dict[int, list[tuple[float, float, float, float]]] = {
            staff.number: [(0.0, self._plan.right, self._top(staff), self._top(staff) + 4.0)]
            for staff in self._shown
        }
        for item in self._drawn.items:
            event_id = getattr(item, "event_id", None)
            box = ink_box(item)
            if box is not None and event_id in owner and not self._joins_staves(item, event_id):
                boxes.setdefault(owner[event_id], []).append(box)
        needed: dict[int, float] = {}
        shown = [staff.number for staff in self._shown]
        for upper, lower in pairwise(shown):
            if upper in self._set:
                continue
            worst = self._crowding_between(boxes.get(upper, ()), boxes.get(lower, ()))
            if worst > 0:
                needed[upper] = min(worst, _MOST_CROWDING)
        return needed

    def _joins_staves(self, item: Primitive, event_id: int | None) -> bool:
        """Whether a stem, a beam or a fingering past it belongs to a beam across staves.

        Such ink reaches from one staff to the other on purpose: the staves keep their room.
        """
        if event_id not in self._analysis.crossing:
            return False
        if isinstance(item, Glyph):
            return item.name.startswith("fingering")
        return isinstance(item, Line | Polygon)

    @staticmethod
    def _crowding_between(
        upper: Iterable[tuple[float, float, float, float]],
        lower: Iterable[tuple[float, float, float, float]],
    ) -> float:
        """The greatest overlap while sweeping two staff's boxes from left to right."""
        starts = sorted(
            [(left, 0, right, bottom) for left, right, _top, bottom in upper]
            + [(left, 1, right, top) for left, right, top, _bottom in lower]
        )
        high: list[tuple[float, float]] = []
        low: list[tuple[float, float]] = []
        worst = 0.0
        for x, side in groupby(starts, key=lambda item: item[0]):
            while high and high[0][1] <= x:
                heapq.heappop(high)
            while low and low[0][1] <= x:
                heapq.heappop(low)
            batch = list(side)
            # Zero-width ink overlaps only boxes that strictly span its position.
            for _at, which, right, reach in batch:
                if right != x:
                    continue
                other = low if which == 0 else high
                if other:
                    gap = reach - other[0][0] if which == 0 else -other[0][0] - reach
                    worst = max(worst, gap + _CROWDED_AIR)
            for _at, which, right, reach in batch:
                if right == x:
                    continue
                heapq.heappush(
                    high if which == 0 else low, (-reach if which == 0 else reach, right)
                )
            if high and low:
                worst = max(worst, -high[0][0] - low[0][0] + _CROWDED_AIR)
        return worst

    def _add(self, item: Primitive) -> None:
        self._canvas.add(item)

    def _top(self, staff: Staff) -> float:
        return self._tops[staff.number]

    # Staves and signs -------------------------------------------------------------------------

    def _staff_lines(self) -> None:
        numbers = self._drawn.staff_numbers
        for place, top in enumerate(self._drawn.staff_tops):
            staff = self._score.staves[numbers[place]] if place < len(numbers) else None
            for left, right in self._lined(staff):
                for line in (2,) if staff is not None and staff.rhythm else range(5):
                    self._add(Line(left, top + line, right, top + line, THIN_LINE))
        if len(self._drawn.staff_tops) > 1:
            self._add(Line(_THIN / 2, 0.0, _THIN / 2, self._drawn.staff_tops[-1] + 4, _THIN))

    def _lined(self, staff: Staff | None) -> list[tuple[float, float]]:
        r"""Where along this line a staff has its lines: all of it but where ``\stopStaff`` is."""
        spans = [(0.0, self._plan.right)]
        for start, end in staff.unlined if staff is not None else ():
            if start >= self._end or (end is not None and end <= self._start):
                continue
            west = self._x_at(start) if start > self._start else 0.0
            east = self._x_at(end) if end is not None and end < self._end else self._plan.right
            spans = [
                piece
                for left, right in spans
                for piece in ((left, min(right, west)), (max(left, east), right))
                if piece[1] - piece[0] > 1e-6
            ]
        return spans

    def _x_at(self, position: Fraction) -> float:
        """Where a written position stands on this line: at its bar line, if a bar starts there."""
        plan = self._plan
        for index in plan.bars:
            if self._score.bars[index].start == position:
                if index == plan.bars[0]:
                    return 0.0
                return (
                    plan.barlines.get(index - 1, 0.0)
                    + BARLINE_WIDTHS[self._score.bars[index - 1].barline]
                )
        centre = plan.centres.get(position)
        return centre - 1.0 if centre is not None else 0.0

    def _groups(self) -> None:
        self._drawn.items.extend(group_signs(self._score, self._tops))

    def _prefix(self) -> None:
        time_at = _opening_columns(self._score, self._start)[1]
        begun = len(self._drawn.items)
        signs = opening_signs(
            self._score, self._start, self._shown, self._tops, self._plan.time_at_start
        )
        self._drawn.items.extend(signs)
        clefs_and_keys = (box for sign in signs if (box := ink_box(sign)) and box[0] < time_at)
        self._canvas.signed = max((box[1] for box in clefs_and_keys), default=0.0)
        if self._plan.time_at_start and any(staff.time_signatures for staff in self._shown):
            self._canvas.times[self._start] = time_at
        first = self._bars[0].index if self._bars else 0
        if self._score.bar_lines and opens_repeat(self._score, first):
            x = self._plan.prefix - BARLINE_WIDTHS[Barline.REPEAT_START]
            self._barline(x, Barline.REPEAT_START, self._start)
        inks = [box for item in self._drawn.items[begun:] if (box := ink_box(item)) is not None]
        self._canvas.opened = max((box[1] for box in inks), default=0.0)

    def _key(self, staff: Staff, key: Key, x: float, cancel: Key | None = None) -> float:
        """Draw a key signature, after naturals cancelling the old one. Returns where it ends."""
        items, end = key_signature(key, staff.clef_at(self._start), x, self._top(staff), cancel)
        self._drawn.items.extend(items)
        return end

    def _time(self, staff: Staff, x: float, position: Fraction | None = None) -> None:
        if not (self._score.time_signatures and staff.time_signatures):
            return
        position = self._start if position is None else position
        time = self._score.time_at(position)
        self._canvas.times.setdefault(position, x)
        numeric = self._score.numeric_time if staff.numeric_time is None else staff.numeric_time
        self._drawn.items.extend(time_signature(time, x, self._top(staff), numeric))

    def _bar_start(self, index: int) -> None:
        """Signs a bar starts with when it does not start the line: clef, key and time changes."""
        bar = self._score.bars[index]
        x = self._plan.bar_starts[index] + 0.4
        clef_width, key_width = change_widths(self._shown, bar.start)
        lined = [staff for staff in self._shown if not staff.rhythm]
        for staff in lined:
            change = clef_change_at(staff, bar.start)
            forced = change.forced if change is not None else False
            now = staff.clef_at(bar.start)
            if forced or now != clef_before(staff, bar.start):
                _glyph, small, line = CLEF_GLYPHS[now]
                self._add(Glyph(x, y_of(line, self._top(staff)), _glyph if forced else small))
        if clef_width:
            x += clef_width + PREFIX_GAP
        for staff in lined:
            old_key = key_before(staff, bar.start)
            if staff.key_at(bar.start) != old_key:
                self._key(staff, staff.key_at(bar.start), x, cancel=old_key)
        if key_width:
            x += key_width + PREFIX_GAP
        if bar.start in {change.position for change in self._score.times}:
            for staff in self._shown:
                self._time(staff, x, bar.start)

    def _lyrics(self) -> None:
        """The syllables under each staff, line by line, with hyphens and extender lines.

        Lyrics stand under the pedal signs, as in LilyPond, never among them.
        """
        pedal_foot = self._markings.pedal_foot
        for staff in self._shown:
            first = self._top(staff) + LYRIC_TOP
            if staff.number in pedal_foot:
                first = max(first, pedal_foot[staff.number] + PEDAL_TO_LYRICS)
            sung = [
                (self._plan.centres[item.event.onset], syllable)
                for item in self._canvas.placed()
                if item.staff is staff and not item.event.grace
                for syllable in item.event.lyrics
            ]
            if self._canvas.manner.near:
                first = self._near_lyrics(staff, sung)
            for verse in sorted({syllable.verse for _x, syllable in sung}):
                line = [(x, s) for x, s in sung if s.verse == verse]
                self._lyric_line(line, first + verse * self._canvas.manner.verse)

    def _near_lyrics(self, staff: Staff, sung: list[tuple[float, Syllable]]) -> float:
        """The first line lyrics can stand on under a staff, clear of all that reaches below it.

        As in LilyPond they keep to one distance from their staff, less where the next one is
        near.
        """
        manner = self._canvas.manner
        nearest = self._top(staff) + LYRIC_IDEAL
        following = self._shown[self._shown.index(staff) + 1 :]
        if following and sung:
            last = max(syllable.verse for _x, syllable in sung) * manner.verse
            nearest = min(nearest, self._top(following[0]) - LYRIC_UNDER - last)
        spans = [
            (x - half, x + half, syllable.verse * manner.verse, LYRIC_GAP + manner.lyrics * tall)
            for x, syllable in sung
            for half in [lyric_width(syllable.text, manner.lyrics) / 2]
            for tall in [LYRIC_LOW if _LOW_LETTERS.issuperset(syllable.text) else LYRIC_CAP]
        ]
        for step in range(round(LYRIC_MOST * 10)):
            y = nearest + step / 10
            if not any(
                self._canvas.ink_between(left, right, y + down - rise, y + down)
                for left, right, down, rise in spans
            ):
                return y
        return nearest

    def _lyric_line(self, line: list[tuple[float, Syllable]], y: float) -> None:
        size = self._canvas.manner.lyrics
        for index, (x, syllable) in enumerate(line):
            self._add(Text(x, y, syllable.text, size, Anchor.CENTRE))
            end = x + lyric_width(syllable.text, size) / 2
            following = (
                line[index + 1][0] - lyric_width(line[index + 1][1].text, size) / 2
                if (index + 1 < len(line))
                else self._plan.right
            )
            if syllable.hyphen and following - end > 0.6:
                middle = (end + following) / 2
                self._add(Line(middle - 0.35, y - 0.45, middle + 0.35, y - 0.45, 0.13))
            elif syllable.extender and following - end > 1.2:
                self._add(Line(end + 0.2, y + 0.1, following - 0.8, y + 0.1, 0.1))

    def _clef_changes(self) -> None:
        """A small clef where a staff changes clef inside a bar, before the notes it governs."""
        for bar in self._bars:
            columns = {column.onset: column for column in self._analysis.columns[bar.index]}
            for staff in self._shown:
                for change in () if staff.rhythm else staff.clefs:
                    column = columns.get(change.position)
                    if column is None or not bar.start < change.position < bar.end:
                        continue
                    _glyph, small, line = CLEF_GLYPHS[change.clef]
                    x = self._plan.centres[change.position] - column.lead + 0.2
                    self._add(Glyph(x, y_of(line, self._top(staff)), small))

    def _inner_signs(self) -> None:
        """A repeat sign inside a bar, after any small clef and before the notes it opens."""
        signs = dict(self._score.inner_signs)
        for bar in self._bars:
            for column in self._analysis.columns[bar.index]:
                if column.sign:
                    x = self._plan.centres[column.onset] - column.lead + column.clef + SIGN_GAP
                    self._barline(x, signs[column.onset], column.onset)

    def _barline(self, x: float, kind: Barline, position: Fraction) -> None:
        cursor = x
        stopped = self._unbarred(position)
        for part in _BARLINE_PARTS[kind]:
            if part == "dots":
                for place, top in enumerate(self._drawn.staff_tops):
                    if self._drawn.staff_numbers[place] not in stopped:
                        self._add(Glyph(cursor, top + 4, "repeatDots"))
                cursor += 0.4 + 0.16
                continue
            thickness = _THIN if part == "thin" else _THICK
            for top, bottom in self._spans(stopped):
                self._add(
                    Line(cursor + thickness / 2, top, cursor + thickness / 2, bottom, thickness)
                )
            cursor += thickness + 0.4

    def _unbarred(self, position: Fraction) -> set[int]:
        r"""The staves no bar line crosses at ``position``.

        Those whose lines a ``\stopStaff`` took away before it, and those whose ``\with``
        hides bar lines.
        """
        stopped = {
            staff.number
            for staff in self._shown
            for start, end in staff.unlined
            if start < position and (end is None or position <= end)
        }
        return stopped | {staff.number for staff in self._shown if not staff.bar_lines}

    def _spans(self, stopped: set[int] | frozenset[int] = frozenset()) -> list[tuple[float, float]]:
        """The stretches a bar line covers: through braced or bracketed staves, else each staff.

        A staff without lines there (``stopped``) has none: a bar line through a group goes
        through the others only.
        """
        tops = self._drawn.staff_tops
        joined = set()
        for group in self._score.groups:
            members = [number for number in group.staves if number in self._tops]
            joined.update(members[:-1])
        spans: list[tuple[float, float]] = []
        start: int | None = None
        for place, number in enumerate(self._drawn.staff_numbers):
            if number in stopped:
                if start is not None:
                    spans.append((tops[start], tops[place - 1] + 4))
                start = None
                continue
            start = place if start is None else start
            if number not in joined:
                spans.append((tops[start], tops[place] + 4))
                start = None
        return spans

    def _bar_number(self) -> None:
        halfway = is_continuation(self._score.bars, self._bars[0].index)
        if not self._first and self._score.bar_numbers and not halfway:
            number, size = str(self._bars[0].number), self._canvas.manner.number
            if self._canvas.manner.near:
                self._add(self._number_as_set(number))
            else:
                self._add(Text(PREFIX_START, -2.0, number, size, Anchor.LEFT, TextStyle.ITALIC))

    def _number_as_set(self, number: str) -> Text:
        """A bar number where LilyPond stands it: over the staff, and over the clef it reaches."""
        look = self._score.bar_number_look
        size, style = WORDS * magnified(look.steps), text_style(look.bold, look.italic)
        if look.side == 1:
            return Text(0.0, -look.padding - NUMBER_FOOT, number, size, Anchor.RIGHT, style)
        wide = self._canvas.words_width(number, size, look.bold)
        left = -wide * (1 + look.side) / 2
        signs = Skyline(self._drawn.items, self._canvas.words_width)
        ink = signs.highest(left, left + wide - CLEF_EDGE)
        y = min(-look.padding, ink - OUTSIDE_GAP) - NUMBER_FOOT
        return Text(left, y, number, size, Anchor.LEFT, style)

    # Events -------------------------------------------------------------------------------------

    def _event(self, item: Placed) -> None:
        event = item.event
        if event.hidden:
            return
        centre = self._plan.centres.get(event.onset)
        if centre is None:
            return
        if event.grace:
            if event.notes:  # a grace rest or skip, rare and LilyPond's own, shows nothing
                self._grace(item, centre)
        elif event.kind is EventKind.NOTE:
            self._note(item, centre)
        elif event.kind is EventKind.REST:
            self._rest(item, centre, rest_glyph(event.duration))
        elif event.kind is EventKind.SKIP:
            self._markings.spacer(item, centre)
        elif event.kind is EventKind.MEASURE_REST:
            bar = self._score.bar_at(event.onset)
            assert bar is not None
            left, right = self._plan.openings[bar.index], self._plan.barlines[bar.index]
            if event.bars > 1:
                self._long_rest(item, left, right)
            else:
                self._rest(item, (left + right) / 2, "restWhole")

    def _note(self, item: Placed, centre: float) -> None:
        event = item.event
        top = self._top(item.staff)
        places = positions(event, item.staff)
        up = self._analysis.up[event.id]
        head = notehead(event.duration)
        width = metrics.box(head).width
        far = second_sides(places, up)
        left = self._clear_head_left(item, centre, places, up)
        rights = []
        for index, (position, aside) in enumerate(zip(places, far, strict=True)):
            other_side = (width - STEM_THICKNESS) if up else -(width - STEM_THICKNESS)
            x = left + other_side if aside else left
            y = y_of(position, top)
            if self._owns(item, index):
                shape = head_of(
                    event.duration, event.notes[index].harmonic, event.notes[index].head_log
                )
                shift = (width - metrics.box(shape).width) / 2  # a diamond centred in its room
                self._add(Glyph(x + shift, y, shape, event_id=event.id, note=index))
                self._fingers_left.append((item, index, x, y))
                self._fingers_right.append((item, index, x + width, y))
                box = metrics.box(head).moved(x, y)
                self._head_boxes.setdefault(int(x // _STRETCH), []).append(box)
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
            self._canvas.record(event, metrics.box(head).moved(x, y), index)
            # Ties go opposite the stem; among several voices, on the stem's side,
            # each voice's out of the others' way, as LilyPond's \voiceOne to \voiceFour set.
            below = up if item.number == 0 else not up
            stem = (1 if up else -1) if has_stem(event.duration) else 0
            self._drawn.heads[(event.id, index)] = Head(x, x + width, y, below, stem, position)
            rights.append(x + width)
        edge = left - (width - STEM_THICKNESS) if any(far) and not up else left
        reached = self._accidentals(item, event, places, edge, top)
        if "arpeggio" in event.articulations:
            self._arpeggio(event, places, reached - ARPEGGIO_GAP, top)
        self._dotted.append((item, places, max(rights)))
        if has_stem(event.duration):
            self._beaming.stem(event, places, left, width, up, top)
        elif event.tremolo and not event.tremolo_pair:
            self._beaming.whole_tremolo(event, centre, y_of(max(places), top))
        self._markings.note(item, left + width / 2, up)

    def _clear_head_left(self, item: Placed, centre: float, places: list[int], up: bool) -> float:
        """Where a note column starts: moved aside when a head would cover another.

        Of two heads a step apart, the higher stands on the left and the lower on the right.
        """
        head = notehead(item.event.duration)
        width = metrics.box(head).width
        top = self._top(item.staff)
        visible = [
            y_of(position, top) for index, position in enumerate(places) if self._owns(item, index)
        ]
        side = 1.0 if up else -1.0
        offsets = [0.0, side * (width + 0.1), -side * (width + 0.1)]
        for number, offset in enumerate(offsets):
            left = centre - width / 2 + offset
            current = [metrics.box(head).moved(left, y) for y in visible]
            stretch = int(left // _STRETCH)
            near = [
                box
                for number in (stretch - 1, stretch, stretch + 1)
                for box in self._head_boxes.get(number, ())
            ]
            covered = [(a, b) for a in current for b in near if _covers(a, b)]
            if not covered:
                return left
            if number == 0:
                mine, other = covered[0]
                if mine.top != other.top:  # lower on the page: try the right first
                    side = 1.0 if mine.top > other.top else -1.0
                    offsets[1:] = [side * (width + 0.1), -side * (width + 0.1)]
        return centre - width / 2 + side * (width + 0.1)

    def _arpeggio(self, event: Event, places: list[int], x: float, top: float) -> None:
        """The wavy line before a chord that is played from its lowest note up."""
        y = y_of(max(places), top) - 0.6
        foot = y_of(min(places), top) + 0.6
        side = 1.0
        while y < foot:
            following = min(y + ARPEGGIO_STEP, foot)
            self._add(
                Line(
                    x - side * ARPEGGIO_SWING,
                    y,
                    x + side * ARPEGGIO_SWING,
                    following,
                    ARPEGGIO_LINE,
                    event.id,
                )
            )
            y, side = following, -side

    def _accidentals(
        self, item: Placed, event: Event, places: list[int], edge: float, top: float
    ) -> float:
        """Accidentals left of the heads, in columns so that none overlap.

        Voices that sound together share the columns, left of the leftmost head among them.

        Returns:
            The left edge of what stands before the heads: the leftmost accidental, or ``edge``.
        """
        shown = [
            (
                places[index],
                self._analysis.shown[(event.id, index)],
                event.notes[index].cautionary or (event.id, index) in self._analysis.courtesy,
                index,
            )
            for index in range(len(places))
            if (event.id, index) in self._analysis.shown and self._owns(item, index)
        ]
        moment = (item.staff.number, event.onset)
        before, columns = self._accidental_room.get(moment, (edge, []))
        edge = reached = min(edge, before)
        self._accidental_room[moment] = (edge, columns)
        for position, alter, cautionary, index in sorted(shown, reverse=True):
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
            self._add(
                Glyph(right - metrics.box(glyph).width, y, glyph, event_id=event.id, note=index)
            )
            left = right - metrics.box(glyph).width
            ink = left + metrics.box(glyph).left
            if cautionary:
                self._add(Glyph(right, y, "accidentalParensRight", event_id=event.id))
                left -= metrics.box("accidentalParensLeft").width
                self._add(Glyph(left, y, "accidentalParensLeft", event_id=event.id))
                ink = min(ink, left + metrics.box("accidentalParensLeft").left)
            reached = min(reached, left)
            best = self._accidental_ink.get(moment)
            self._accidental_ink[moment] = min(best, ink) if best is not None else ink
        return reached

    def _place_dots(self) -> None:
        """The dots of the notes, after all heads: voices that sound together share a column."""
        columns: dict[tuple[int, Fraction], float] = {}
        for item, _places, right in self._dotted:
            key = (item.staff.number, item.event.onset)
            columns[key] = max(right, columns.get(key, right))
        self._dot_columns = columns  # where the fingers set right of a chord must stand past
        for item, places, _right in self._dotted:
            event = item.event
            lower = item.number != 0 and not self._analysis.up[event.id]
            right = columns[(item.staff.number, event.onset)]
            self._dots(event, places, right, self._top(item.staff), -1 if lower else 1)

    def _dots(
        self, event: Event, places: list[int], right: float, top: float, off_line: int = 1
    ) -> None:
        """The dots after a head; one on a line moves ``off_line``, into a space."""
        for position in places:
            y = y_of(position + off_line if position % 2 == 0 else position, top)
            for dot in range(event.duration.dots):
                self._add(Glyph(right + 0.3 + dot * 0.5, y, "augmentationDot", event_id=event.id))

    def _place_fingers_beside(self) -> None:
        """The fingers set beside their heads, once every accidental and dot of the line stands.

        One set to the left stands before the moment's accidental ink, as LilyPond's skyline
        puts it; one set to the right stands past the heads, past their dots. A chord's digits
        share one ink edge, as LilyPond's column of them does.
        """
        left: dict[tuple[int, Fraction], list[tuple[Placed, int, float, float]]] = {}
        for entry in self._fingers_left:
            left.setdefault((entry[0].staff.number, entry[0].event.onset), []).append(entry)
        for (staff, onset), entries in left.items():
            head = min(x for _item, _index, x, _y in entries)
            clear = min(head, self._accidental_ink.get((staff, onset), head))
            self._markings.fingers_left(
                [(item.event, index, x, y) for item, index, x, y in entries], clear, 1.0
            )
        right: dict[int, list[tuple[Placed, int, float, float]]] = {}
        for entry in self._fingers_right:
            right.setdefault(entry[0].event.id, []).append(entry)
        for entries in right.values():
            item = entries[0][0]
            edge = max(x for _it, _index, x, _y in entries)
            column = self._dot_columns.get((item.staff.number, item.event.onset))
            if column is not None and item.event.duration.dots:
                count = item.event.duration.dots
                edge = max(
                    edge,
                    column + 0.3 + (count - 1) * 0.5 + metrics.box("augmentationDot").right,
                )
            self._markings.fingers_right(
                [(item2.event, index, x, y) for item2, index, x, y in entries], edge, 1.0
            )

    # Grace notes ------------------------------------------------------------------------------

    def _grace(self, item: Placed, centre: float) -> None:
        """A grace note: small, before its main note; graces of one beat share a beam."""
        event = item.event
        column = next(
            c
            for c in self._analysis.columns[self._bar_index(event.onset)]
            if c.onset == event.onset
        )
        siblings = [
            other
            for other in item.voice.events
            if other.grace and other.onset == event.onset and other.notes
        ]
        rank = siblings.index(event)
        start = centre - column.lead + column.clef + column.sign  # past a clef and repeat sign
        rooms = [grace_room(self._analysis, other) for other in siblings]

        def x_of(index: int) -> float:  # an accidental's room stands before its head
            return start + sum(rooms[: index + 1]) - 0.5 * GRACE_ROOM

        top = self._top(item.staff)
        width = metrics.box("noteheadBlack").width * GRACE_SCALE
        self._grace_heads(item, x_of(rank), width, top)
        places = positions(event, item.staff)
        low, high = y_of(min(places), top), y_of(max(places), top)
        if not has_stem(event.duration):  # a whole note: a head alone, as a held chord is
            self._markings.grace_fingers(event, x_of(rank), high - 0.6, low + 0.6, GRACE_SCALE)
            return
        beamed = len(siblings) > 1 and all(
            beam_count(other.duration) and self._analysis.up[other.id] for other in siblings
        )
        up = self._analysis.up[event.id]
        side = width / 2 - STEM_THICKNESS / 2
        x_stem = x_of(rank) + (side if up else -side)
        if beamed:
            stem_end = min(y_of(max(positions(s, item.staff)), top) for s in siblings) - GRACE_STEM
        else:
            stem_end = high - GRACE_STEM if up else low + GRACE_STEM
        foot = low - 0.1 if up else low + 0.1
        self._add(Line(x_stem, foot, x_stem, stem_end, STEM_THICKNESS, event.id))
        if beamed and rank == len(siblings) - 1:
            stems_x = [
                x_of(index) + width / 2 - STEM_THICKNESS / 2 for index in range(len(siblings))
            ]
            self._grace_beams(siblings, stems_x, stem_end)
        elif not beamed:
            self._grace_flag(event, x_stem, stem_end, up)
        if event.grace_slash and (not beamed or rank == 0):
            left, right = x_of(rank) - width / 2 - 0.3, x_of(rank) + width / 2 + 0.5
            top_y = high + 0.4 if up else high + 0.8
            bottom_y = low - 0.4 if up else low - 0.8
            self._add(Line(left, top_y, right, bottom_y, 0.14, event.id))
        above, below = min(high - 0.6, stem_end - 0.4), max(low + 0.6, stem_end + 0.4)
        self._markings.grace_fingers(event, x_of(rank), above, below, GRACE_SCALE)

    def _bar_index(self, position: Fraction) -> int:
        bar = self._score.bar_at(position)
        assert bar is not None
        return bar.index

    def _grace_heads(self, item: Placed, x_centre: float, width: float, top: float) -> None:
        event = item.event
        for index, position in enumerate(positions(event, item.staff)):
            y = y_of(position, top)
            x = x_centre - width / 2
            before = x
            alter = self._analysis.shown.get((event.id, index))
            if alter is not None:
                sign = ACCIDENTAL_GLYPHS[alter]
                box = metrics.box(sign)
                left = x - 0.12 - (box.left + box.width) * GRACE_SCALE
                self._add(Glyph(left, y, sign, GRACE_SCALE, event.id, index))
                before = left + box.left * GRACE_SCALE
            shape = head_of(
                event.duration, event.notes[index].harmonic, event.notes[index].head_log
            )
            if shape == "noteheadDiamondHalf" or not has_stem(event.duration):
                shift = width - metrics.box(shape).width * GRACE_SCALE
                x += shift / 2  # centred where a black head would stand
            else:
                shape = "noteheadBlack"  # a grace note is black whatever its value
            self._add(Glyph(x, y, shape, GRACE_SCALE, event.id, index))
            self._markings.finger_left(event, index, before, y, GRACE_SCALE)
            self._canvas.record(event, Box(x, y - 0.35, x + width, y + 0.35), index)
            self._drawn.heads[(event.id, index)] = Head(x, x + width, y, True)

    def _grace_flag(self, event: Event, x_stem: float, stem_end: float, up: bool) -> None:
        flag = flag_glyph(event.duration, up)
        if flag is not None:
            anchor = metrics.anchor(flag, "stemUpNW" if up else "stemDownSW")
            x = x_stem - STEM_THICKNESS / 2 - anchor[0]
            self._add(Glyph(x, stem_end - anchor[1], flag, GRACE_SCALE, event.id))

    def _grace_beams(self, siblings: list[Event], stems_x: list[float], y: float) -> None:
        """The beams of a group of grace notes: a segment for each, meeting between the stems."""
        thickness = BEAM_THICKNESS * GRACE_SCALE
        bounds = [
            stems_x[0],
            *((stems_x[i] + stems_x[i + 1]) / 2 for i in range(len(stems_x) - 1)),
            stems_x[-1],
        ]
        for level in range(min(beam_count(other.duration) for other in siblings)):
            top = y + level * BEAM_STEP * GRACE_SCALE
            for index, event in enumerate(siblings):
                left, right = bounds[index], bounds[index + 1]
                corners = (
                    (left, top),
                    (right, top),
                    (right, top + thickness),
                    (left, top + thickness),
                )
                self._add(Polygon(corners, event.id))

    # Rests ------------------------------------------------------------------------------------

    def _rest(self, item: Placed, centre: float, glyph: str) -> None:
        place = self._rest_place(item)
        box = metrics.box(glyph)
        x = centre - box.width / 2 - box.left
        y = y_of(place, self._top(item.staff))
        self._add(Glyph(x, y, glyph, event_id=item.event.id))
        self._canvas.record(item.event, box.moved(x, y), None)
        if item.event.kind is not EventKind.MEASURE_REST:  # a whole rest, whatever the metre
            self._dots(item.event, [place], x + box.right, self._top(item.staff))
        self._markings.rest(item, centre, place, box)

    def _long_rest(self, item: Placed, left: float, right: float) -> None:
        """A rest of several bars printed as one, its number over it once for the staff."""
        event, top = item.event, self._top(item.staff)
        place = self._rest_place(item) - 2  # where a whole rest hangs is the line over it
        beside = self._analysis.events_between(item.staff.number, event.onset, event.end)
        first = next(each.event.id for each in beside if each.event.bars > 1)
        signs = long_rest(event, left, right, y_of(place, top), top, numbered=first == event.id)
        for sign in signs:
            self._add(sign)
        boxes = [box for box in map(ink_box, signs) if box is not None]
        x1, x2, y1, y2 = zip(*boxes, strict=True)
        box = Box(min(x1), min(y1), max(x2), max(y2))
        self._canvas.record(event, box, None)
        self._markings.rest(item, (left + right) / 2, place, box)

    def _rest_place(self, item: Placed) -> int:
        """Where a rest stands: where the file sets it, else on its voice's side, clear of notes.

        Only notes that begin with it are in its way; the rest of a whole bar, set in its middle,
        gives way to none. In a voice that has no side the stem direction asked for is the way.
        """
        event, staff = item.event, item.staff
        whole_bar = event.kind is EventKind.MEASURE_REST
        log = WHOLE if whole_bar else event.duration.log2
        given = event.place(
            "MultiMeasureRest.staff-position" if whole_bar else "Rest.staff-position"
        )
        if event.rest_pitch is not None:
            return hung(staff_position(event.rest_pitch, staff.clef_at(event.onset)), log)
        if given:
            return hung(given[0], log)
        side = 0 if item.number == 0 else (1 if item.number % 2 else -1)
        place = usual_place(log, side)
        beside = self._canvas.notes_at(staff.number, item.voice, event.onset)
        if whole_bar or not beside:
            return place
        ends: list[float] = []
        for other in beside:
            heads = positions(other, staff)
            up = self._analysis.up.get(other.id, True)
            ends += (min(heads) - HEAD, max(heads) + HEAD)
            if has_stem(other.duration):
                flags = beam_count(other.duration)
                ends.append(unbeamed_stem_end((min(heads), max(heads)), up, flags))
        return clear_place(log, place, side or event.stem or -1, (min(ends), max(ends)))


def _opening_columns(score: Score, position: Fraction) -> tuple[float, float]:
    """Where the key signatures and the time signatures of a line begin, across."""
    clef_room = max(
        metrics.advance(CLEF_GLYPHS[staff.clef_at(position)][0]) for staff in score.staves
    )
    key_x = PREFIX_START + clef_room + PREFIX_GAP
    keys = max(
        len(key_positions(staff.key_at(position), staff.clef_at(position)))
        for staff in score.staves
    )
    return key_x, key_x + (keys * KEY_STEP + PREFIX_GAP if keys else 0.0)


def opening_signs(
    score: Score,
    position: Fraction,
    staves: Sequence[Staff],
    tops: Mapping[int, float],
    with_time: bool,
) -> list[Primitive]:
    """The clefs, key signatures and time signature that open a line of music at ``position``.

    ``tops`` holds the y of the top line of each staff drawn, by staff number; x starts at 0,
    as in a line of music before the layout moves it into place. The key signatures of all
    staves start at one x, as do the time signatures, whichever staves are drawn.
    """
    key_x, time_x = _opening_columns(score, position)
    items: list[Primitive] = []
    for staff in staves:
        clef = staff.clef_at(position)
        glyph, _small, line = CLEF_GLYPHS[clef]
        top = tops[staff.number]
        if not staff.rhythm:
            items.append(Glyph(PREFIX_START, y_of(line, top), glyph))
            items.extend(key_signature(staff.key_at(position), clef, key_x, top)[0])
        if with_time and staff.time_signatures:
            time = score.time_at(position)
            numeric = score.numeric_time if staff.numeric_time is None else staff.numeric_time
            items.extend(time_signature(time, time_x, top, numeric))
    return items


def group_signs(score: Score, tops: Mapping[int, float]) -> list[Primitive]:
    """The braces and brackets before a line, for the staves drawn in it (``tops`` by number)."""
    groups: list[tuple[float, float, list[Primitive]]] = []
    for group in score.groups:
        members = [number for number in group.staves if number in tops]
        if not members or (group.kind is GroupKind.BRACE and len(members) < 2):
            continue
        top = tops[members[0]]
        bottom = tops[members[-1]] + 4
        if group.kind is GroupKind.BRACE:
            scale = (bottom - top) / 4
            brace_box = metrics.box("brace")
            x = -0.35 - brace_box.width * scale
            signs: list[Primitive] = [Glyph(x, bottom, "brace", scale)]
        else:
            signs = [
                Line(-0.7, top - 0.6, -0.7, bottom + 0.6, _THICK),
                Glyph(-0.95, top - 0.6, "bracketTop"),
                Glyph(-0.95, bottom + 0.6, "bracketBottom"),
            ]
        groups.append((top, bottom, signs))

    placed: list[tuple[float, float, float, float]] = []
    items: list[Primitive] = []
    for _top, _bottom, signs in sorted(groups, key=lambda group: group[1] - group[0], reverse=True):
        boxes: list[tuple[float, float, float, float]] = []
        for item in signs:
            if isinstance(item, Glyph):
                ink = ink_box(item)
                if ink is not None:
                    boxes.append(ink)
            elif isinstance(item, Line):
                boxes.append((item.x1 - item.width / 2, item.x1 + item.width / 2, item.y1, item.y2))
        shift = min(
            (
                other_left - 0.5 - right
                for _left, right, y1, y2 in boxes
                for other_left, _other_right, a, b in placed
                if y1 < b and a < y2
            ),
            default=0.0,
        )
        shift = min(shift, 0.0)
        items.extend(item.moved(shift, 0.0) for item in signs)
        placed.extend((left + shift, right + shift, y1, y2) for left, right, y1, y2 in boxes)
    return items


def key_signature(
    key: Key, clef: Clef, x: float, top: float, cancel: Key | None = None
) -> tuple[list[Primitive], float]:
    """A key signature at ``x``, after naturals cancelling the old one, and where it ends.

    Only what the new key drops is cancelled, as LilyPond does: from G major to D major the F
    sharp stays and nothing is cancelled; from D major to F major both sharps are.
    """
    items: list[Primitive] = []
    if cancel is not None:
        for position in _cancelled(cancel, key, clef):
            items.append(Glyph(x, y_of(position, top), "accidentalNatural"))
            x += KEY_STEP
    for position in key_positions(key, clef):
        items.append(Glyph(x, y_of(position, top), key_glyph(key)))
        x += KEY_STEP
    return items, x


def _cancelled(old: Key, new: Key, clef: Clef) -> tuple[int, ...]:
    """The positions of the old key's accidentals that the new key does not keep."""
    positions = key_positions(old, clef)
    if old.fifths * new.fifths > 0:  # the same kind of accidental: the new key keeps the first
        return positions[abs(new.fifths) :]
    return positions


def time_signature(time: TimeSignature, x: float, top: float, numeric: bool) -> list[Primitive]:
    """A time signature from ``x``: C or ¢, or its two numbers, each centred over the other."""
    if sign := time_sign(time, numeric):
        return [Glyph(x, y_of(0, top), sign)]
    width = time_width(time, numeric)
    items: list[Primitive] = []
    for number, line in ((time.numerator, 2), (time.denominator, -2)):
        digits = str(number)
        used = sum(metrics.advance(f"timeSig{digit}") for digit in digits)
        cursor = x + (width - used) / 2
        for digit in digits:
            items.append(Glyph(cursor, y_of(line, top), f"timeSig{digit}"))
            cursor += metrics.advance(f"timeSig{digit}")
    return items


_BARLINE_PARTS = {
    Barline.NORMAL: ("thin",),
    Barline.DOUBLE: ("thin", "thin"),
    Barline.FINAL: ("thin", "thick"),
    Barline.REPEAT_START: ("thick", "thin", "dots"),
    Barline.REPEAT_END: ("dots", "thin", "thick"),
    Barline.REPEAT_END_START: ("dots", "thin", "thick", "thin", "dots"),
    Barline.REPEAT_END_START_THICK: ("dots", "thick", "thick", "dots"),
    Barline.INVISIBLE: (),
}
