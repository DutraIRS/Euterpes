"""What one line of music is drawn on: its primitives, and the room still free among them."""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import Analysis, Placed
from euterpes.core.engraving.metrics import Box
from euterpes.core.engraving.planning import Plan
from euterpes.core.engraving.primitives import (
    BOLD_WIDTH,
    UNDERLINE,
    Glyph,
    Line,
    Polygon,
    Primitive,
    Text,
)
from euterpes.core.model import Event, EventKind, Staff

TEXT_SIZE = 1.6
"""The size of words written at a note (``^"dolce"``, a markup), in staff spaces."""

STAFF_LINE_REACH = 12.0
BARLINE_REACH = 15.0
"""A vertical line this tall is a barline, not a stem."""
"""A level line longer than this is taken for a staff line by what looks for clear room."""

THIN_LINE = metrics.default("staffLineThickness")
"""The thickness of a staff line, also that of hairpins and other lines as fine."""

STEM_THICKNESS = metrics.default("stemThickness")


def text_width(text: str) -> float:
    """About how wide words are at :data:`TEXT_SIZE`, in staff spaces: wide signs count double."""
    return sum(
        TEXT_SIZE * (1.0 if ord(char) > 0x2E7F else 0.52) for char in text if char != UNDERLINE
    )


@dataclass(frozen=True, slots=True)
class Head:
    """Where a note head is drawn, for ties and hit-testing.

    Attributes:
        left: The left edge of the head.
        right: The right edge of the head.
        y: The y of its centre.
        below: Whether a tie or a slur from it curves below or above.
        stem: Which way its stem points: 1 up, -1 down, 0 without one.
        place: How many steps over the staff's middle line it stands, below it negative.
    """

    left: float
    right: float
    y: float
    below: bool
    stem: int = 0
    place: int = 0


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
    begins: float = 0.0
    """Where the line's music starts, past its clef and signatures."""
    fingered: dict[int, float] = field(default_factory=dict)
    """The top of the fingerings over an event, which a tuplet number above it must clear."""
    word_lines: dict[int, tuple[int, ...]] = field(default_factory=dict)
    """Indices of the dashes and hooks attached to each text item's index."""
    whiteouts: list[Box] = field(default_factory=list)
    r"""Where words asked for ``\whiteout``: the staff lines break around these."""
    roomless: set[int] = field(default_factory=set)
    r"""The indices of the words that take no room (``\with-dimensions`` of nothing): they do
    not count for where their line stands, as LilyPond does not count them."""
    cross_staff: set[int] = field(default_factory=set)
    """The events whose beam crosses two staves.

    LilyPond keeps the stems, beams and marks of such notes out of a line's skyline, so they
    do not count for where the line stands on the page, and may reach past its ink.
    """


INK_COLUMN = 8.0
"""The width of the columns ink is sorted into to find what is near a place, in staff spaces."""


def ink_box(item: Primitive) -> tuple[float, float, float, float] | None:
    """Return the bounds of the ink a primitive draws, or None for non-ink.

    Curves, staff lines and barlines are things other objects cross rather than ink to clear.
    """
    if isinstance(item, Glyph):
        box = metrics.box(item.name)
        return (
            item.x + box.left * item.scale,
            item.x + box.right * item.scale,
            item.y + box.top * item.scale,
            item.y + box.bottom * item.scale,
        )
    if isinstance(item, Text):
        return (
            item.x,
            item.x + text_width(item.text) * item.size / TEXT_SIZE,
            item.y - item.size * 0.8,
            item.y + item.size * 0.35,
        )
    if isinstance(item, Line):
        x1, x2 = min(item.x1, item.x2), max(item.x1, item.x2)
        y1, y2 = min(item.y1, item.y2), max(item.y1, item.y2)
        if item.y1 == item.y2 and x2 - x1 > STAFF_LINE_REACH:
            return None  # a line of a staff is not something to clear
        if item.x1 == item.x2 and y2 - y1 >= BARLINE_REACH:
            return None  # nor is a barline: things cross it
        return x1, x2, y1, y2
    if isinstance(item, Polygon):
        xs, ys = zip(*item.points, strict=True)
        return min(xs), max(xs), min(ys), max(ys)
    return None


class Canvas:
    """One line of music being drawn, shared by those who draw its parts.

    Attributes:
        analysis: What the score's notes need, wherever the line breaks fall.
        score: The score.
        manner: How large its words are set, and how near.
        plan: Where the line's columns and bar lines stand.
        bars: The bars of the line.
        start: The written position the line starts at.
        end: The written position it ends at.
        shown: The staves drawn in the line.
        tops: The y of each shown staff's top line, by staff number.
        drawn: The line as drawn so far.
    """

    def __init__(
        self,
        analysis: Analysis,
        plan: Plan,
        shown: Sequence[Staff],
        tops: dict[int, float],
        measure: Callable[[str, float], float] | None = None,
    ) -> None:
        self.analysis = analysis
        self.score = analysis.score
        self.manner = analysis.manner
        self._measure = measure
        self.plan = plan
        self.bars = [self.score.bars[index] for index in plan.bars]
        self.start = self.bars[0].start
        self.end = self.bars[-1].end
        self.shown = list(shown)
        self.tops = tops
        self.drawn = Drawn(
            staff_tops=list(tops.values()),
            staff_numbers=[staff.number for staff in shown],
            begins=plan.prefix,
        )
        self.times: dict[Fraction, float] = {}
        """The left edge of the time signature drawn at a position of this line."""
        self._inks: list[tuple[float, float, float, float]] = []
        """The bounds of the ink drawn, in the order of :attr:`drawn`'s items (those with ink)."""
        self._columns: dict[int, list[int]] = {}
        """The ink by the columns of the line it reaches into: indexes into ``_inks``."""
        self._indexed = 0
        """How many of the drawn items are in ``_inks``."""
        self._lanes: dict[tuple[int, bool], list[tuple[float, float, int]]] = {}
        self._placed: list[Placed] | None = None
        self._by_staff: dict[int, list[Placed]] | None = None
        self._notes_by_staff: (
            dict[
                int,
                list[tuple[object, tuple[Event, ...], tuple[Fraction, ...], tuple[Fraction, ...]]],
            ]
            | None
        ) = None
        """Words placed so far in this line, by staff and side: (left, right, line)."""

    def words_width(self, text: str, size: float | None = None, bold: bool = False) -> float:
        """How wide words are at a size, or at that of this score's words, in staff spaces.

        They are measured where the font is known, else reckoned by their letters.
        """
        size = self.manner.words if size is None else size
        if self._measure is None:
            return text_width(text) * size / TEXT_SIZE
        return self._measure(text, size) * (BOLD_WIDTH if bold else 1.0)

    def add(self, item: Primitive) -> None:
        """Draw one more thing."""
        self.drawn.items.append(item)

    def top(self, staff: Staff) -> float:
        """The y of a staff's top line."""
        return self.tops[staff.number]

    def placed(self) -> list[Placed]:
        """The events of this line, on its shown staves. Found once: callers must not change it."""
        if self._placed is None:
            self._placed = [
                item
                for staff in self.drawn.staff_numbers
                for item in self.analysis.events_between(staff, self.start, self.end)
            ]
        return self._placed

    def placed_on(self, staff: int) -> list[Placed]:
        """The events of this line on one staff, in the order of :meth:`placed`."""
        if self._by_staff is None:
            self._by_staff = {}
            for item in self.placed():
                self._by_staff.setdefault(item.staff.number, []).append(item)
        return self._by_staff.get(staff, [])

    def notes_during(
        self, staff: int, voice: object, start: Fraction, end: Fraction
    ) -> list[Event]:
        """Notes in other voices overlapping an interval, found with per-voice time ranges."""
        if self._notes_by_staff is None:
            grouped: dict[tuple[int, int], list[Placed]] = {}
            voices: dict[int, object] = {}
            for placed in self.placed():
                if placed.event.kind is EventKind.NOTE and not placed.event.grace:
                    key = (placed.staff.number, id(placed.voice))
                    grouped.setdefault(key, []).append(placed)
                    voices[id(placed.voice)] = placed.voice
            self._notes_by_staff = {}
            for (staff_number, voice_id), members in grouped.items():
                events = tuple(item.event for item in members)
                self._notes_by_staff.setdefault(staff_number, []).append(
                    (
                        voices[voice_id],
                        events,
                        tuple(event.onset for event in events),
                        tuple(event.onset + event.length for event in events),
                    )
                )
        found: list[Event] = []
        for own, events, onsets, ends in self._notes_by_staff.get(staff, ()):
            if own is voice:
                continue
            first = bisect_right(ends, start)
            last = bisect_left(onsets, end)
            found.extend(events[first:last])
        return found

    def record(self, event: Event, box: Box, note: int | None) -> None:
        """Remember where an event is, for the mouse."""
        self.drawn.targets.append((box, event.id, note))
        known = self.drawn.boxes.get(event.id)
        self.drawn.boxes[event.id] = box if known is None else known.union(box)

    # Free room --------------------------------------------------------------------------------

    def ink_between(self, left: float, right: float, top: float, bottom: float) -> bool:
        """Whether anything drawn so far between two x reaches between two y."""
        return self.ink_hits(left, right, top, bottom) > 0

    def ink_hits(self, left: float, right: float, top: float, bottom: float) -> int:
        """How many things drawn so far between two x reach between two y."""
        self._index_ink()
        near: set[int] = set()
        for column in range(int(left // INK_COLUMN), int(right // INK_COLUMN) + 1):
            near.update(self._columns.get(column, ()))
        hits = 0
        for index in near:
            x1, x2, y1, y2 = self._inks[index]
            if x2 > left and x1 < right and y2 > top and y1 < bottom:
                hits += 1
        return hits

    def _index_ink(self) -> None:
        """Sort what was drawn since the last time into columns.

        A question about the ink at one place then looks only at what is near it, not at the
        whole line drawn so far.
        """
        items = self.drawn.items
        for number in range(self._indexed, len(items)):
            box = ink_box(items[number])
            if box is None:
                continue
            self._inks.append(box)
            for column in range(int(box[0] // INK_COLUMN), int(box[1] // INK_COLUMN) + 1):
                self._columns.setdefault(column, []).append(len(self._inks) - 1)
        self._indexed = len(items)

    def clear_upwards(
        self,
        left: float,
        right: float,
        rise: float,
        drop: float,
        baseline: float,
        step: float = 0.5,
    ) -> float:
        """The nearest baseline at or over ``baseline`` where words or signs meet no ink.

        It is looked for one ``step`` at a time.
        """
        y = baseline
        for _ in range(round(14 / step)):  # past fourteen spaces it stays where it was meant
            if not self.ink_between(left, right, y - rise, y + drop):
                return y
            y -= step
        return baseline

    def clear_downwards(
        self,
        left: float,
        right: float,
        rise: float,
        drop: float,
        baseline: float,
        step: float = 0.5,
    ) -> float:
        """The nearest baseline at or under ``baseline`` where words or signs meet no ink.

        Past fourteen spaces they stay where they were meant, as over a staff.
        """
        y = baseline
        for _ in range(round(14 / step)):
            if not self.ink_between(left, right, y - rise, y + drop):
                return y
            y += step
        return baseline

    def ink_top(self, left: float, right: float, lowest: float) -> float:
        """The highest point drawn so far between two x, above ``lowest``; ``lowest`` if none."""
        top = lowest
        for item in self.drawn.items:
            if isinstance(item, Glyph):
                box = metrics.box(item.name)
                if (
                    item.x + box.right * item.scale > left
                    and item.x + box.left * item.scale < right
                ):
                    top = min(top, item.y + box.top * item.scale)
            elif (
                isinstance(item, Text) and left < item.x + text_width(item.text) and item.x < right
            ):
                top = min(top, item.y - item.size * 0.8)
        return top

    def free_line(self, lane: tuple[int, bool], left: float, right: float) -> int:
        """The nearest line of a staff's side where nothing placed overlaps; it is taken."""
        taken = self._lanes.setdefault(lane, [])
        line = 0
        while any(at == line and left < end and right > start for start, end, at in taken):
            line += 1
        taken.append((left, right + 0.4, line))
        return line
