"""What one line of music is drawn on: its primitives, and the room still free among them."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from euterpes.core.engraving import metrics
from euterpes.core.engraving.analysis import Analysis, Placed
from euterpes.core.engraving.arcs import boxes
from euterpes.core.engraving.letters import outline_of
from euterpes.core.engraving.metrics import Box
from euterpes.core.engraving.passages import passage_of
from euterpes.core.engraving.planning import Plan
from euterpes.core.engraving.primitives import (
    BOLD_WIDTH,
    UNDERLINE,
    Anchor,
    Curve,
    Glyph,
    Line,
    Polygon,
    Primitive,
    Text,
)
from euterpes.core.engraving.skyline import Skyline
from euterpes.core.model import Event, Staff

TEXT_SIZE = 1.6
"""The size of words written at a note (``^"dolce"``, a markup), in staff spaces."""

OUTSIDE_GAP = 0.46
"""The room between what stands outside everything else and the ink under it, in staff spaces:
LilyPond's ``outside-staff-padding``."""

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
        below: Whether a tie from it curves below or above.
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
    ties: tuple[float, float] = (0.0, 0.0)
    """Where a tie from the line before begins, and where one to the next line ends."""
    slurs: tuple[float, float] = (0.0, 0.0)
    """The same of a slur."""
    fingered: dict[int, float] = field(default_factory=dict)
    """The top of the fingerings over an event, which a tuplet number above it must clear."""
    word_lines: dict[int, tuple[int, ...]] = field(default_factory=dict)
    """Indices of the dashes and hooks attached to each text item's index."""
    whiteouts: list[Box] = field(default_factory=list)
    r"""Where words asked for ``\whiteout``: the staff lines break around these."""
    roomless: set[int] = field(default_factory=set)
    r"""The indices of the words that take no room (``\with-dimensions`` of nothing): they do
    not count for where their line stands, as LilyPond does not count them."""
    moved: dict[int, tuple[float, float]] = field(default_factory=dict)
    r"""How far ``extra-offset`` moves an item, right and down, by its index. It is moved once
    everything has its place: nothing makes room for it there."""
    tempos: dict[Fraction, tuple[float, float]] = field(default_factory=dict)
    """Where the tempo mark of a moment begins: how far right of the line's left end, and how
    far over its first staff the line its letters stand on is. Not moved by ``extra-offset``."""
    cross_staff: set[int] = field(default_factory=set)
    """The events whose beam crosses two staves.

    LilyPond keeps the stems, beams and marks of such notes out of a line's skyline, so they
    do not count for where the line stands on the page, and may reach past its ink.
    """


_FURTHEST = 14.0
"""How far words are moved at most to keep off the ink, in staff spaces."""
_CLEF_TAIL, _CLEF_CURL = (0.4, 2.2), 1.0
"""From where to where a treble clef reaches under its curl, and how low the curl does."""
_TOUCH = 0.005
"""How much of the room between two things may be wanting: they are reckoned that finely."""

INK_COLUMN = 8.0
"""The width of the columns ink is sorted into to find what is near a place, in staff spaces."""


def height_of(item: Primitive) -> float:
    """The y a drawn thing stands on, or begins at."""
    if isinstance(item, Line):
        return item.y1
    if isinstance(item, Curve):
        return item.start[1]
    return item.points[0][1] if isinstance(item, Polygon) else item.y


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
            ties=plan.ties,
            slurs=plan.slurs,
        )
        self.signed = 0.0
        """Where the clefs and key signatures that open the line end."""
        self.opened = 0.0
        """Where all that opens the line ends, its time signature and repeat sign too."""
        self._sky = Skyline((), self.words_width)
        self._under_sky: list[Primitive] = []
        """What was drawn since the sky was last asked for, and is not in it yet."""
        self.times: dict[Fraction, float] = {}
        """The left edge of the time signature drawn at a position of this line."""
        self._inks: list[tuple[float, float, float, float]] = []
        """The bounds of the ink drawn, in the order of :attr:`drawn`'s items (those with ink)."""
        self._columns: dict[int, list[int]] = {}
        """The ink by the columns of the line it reaches into: indexes into ``_inks``."""
        self._indexed = 0
        """How many of the drawn items are in ``_inks``."""
        self._sources: list[int] = []
        """Which of the drawn items each of ``_inks`` is of."""
        self._ledgers: set[int] = set()
        """Which of the drawn items are ledger lines."""
        self._lanes: dict[tuple[int, bool], list[tuple[float, float, int]]] = {}
        """Words placed so far in this line, by staff and side: (left, right, line)."""
        self._placed: list[Placed] | None = None
        self._staves_of: dict[int, int] | None = None
        """The staff of each event of the line, by its id."""
        self._by_staff: dict[int, list[Placed]] | None = None
        self._notes_begun: dict[tuple[int, Fraction], list[tuple[object, Event]]] | None = None
        """The notes of the line that begin at each moment, each with its voice, by staff."""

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
        self._under_sky.append(item)

    def add_ledger(self, line: Line) -> None:
        """Draw a ledger line."""
        self._ledgers.add(len(self.drawn.items))
        self.add(line)

    def close(self) -> None:
        """Take the line as it now is, slurs and all, for what is set outside it."""
        self._sky = Skyline((), self.words_width)
        self._under_sky = list(self.drawn.items)

    @property
    def sky(self) -> Skyline:
        """How high the line reaches, once all that stands inside it is drawn (:meth:`close`).

        Most lines have nothing that asks, so what is drawn is sorted into it only then.
        """
        for item in self._under_sky:
            self._sky.add(item)
        self._under_sky.clear()
        return self._sky

    def top(self, staff: Staff) -> float:
        """The y of a staff's top line."""
        return self.tops[staff.number]

    def placed(self) -> list[Placed]:
        """The events of this line, on its shown staves. Found once: callers must not change it."""
        if self._placed is None:
            passage = passage_of(self.analysis, self.plan.bars)
            self._placed = [
                item for staff in self.drawn.staff_numbers for item in passage.events(staff)
            ]
        return self._placed

    def placed_on(self, staff: int) -> list[Placed]:
        """The events of this line on one staff, in the order of :meth:`placed`."""
        if self._by_staff is None:
            self._by_staff = {}
            for item in self.placed():
                self._by_staff.setdefault(item.staff.number, []).append(item)
        return self._by_staff.get(staff, [])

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
        hits = 0
        for index in self._near(left, right):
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
            for box in self._inks_of(items[number]):
                self._inks.append(box)
                self._sources.append(number)
                for column in range(int(box[0] // INK_COLUMN), int(box[1] // INK_COLUMN) + 1):
                    self._columns.setdefault(column, []).append(len(self._inks) - 1)
        self._indexed = len(items)

    def _inks_of(self, item: Primitive) -> Iterator[tuple[float, float, float, float]]:
        """The bounds of the ink of one thing.

        In a file that places its lines, words count by their letters and slurs by their arch,
        as in LilyPond; elsewhere things cross a slur.
        """
        if self.manner.near and isinstance(item, Text) and item.anchor is Anchor.LEFT:
            for box in self.outline(item.text, item.size, item.style.bold):
                yield item.x + box.left, item.x + box.right, item.y + box.top, item.y + box.bottom
        elif self.manner.near and isinstance(item, Curve):
            yield from boxes(item)
        elif self.manner.near and isinstance(item, Glyph) and item.name == "gClef":
            clef = metrics.box(item.name).moved(item.x, item.y)
            left, right = (item.x + each for each in _CLEF_TAIL)
            yield clef.left, clef.right, clef.top, item.y + _CLEF_CURL
            yield left, right, item.y + _CLEF_CURL, clef.bottom
        elif (whole := ink_box(item)) is not None:
            half = item.width / 2 if self.manner.near and isinstance(item, Line) else 0.0
            yield whole[0] - half, whole[1] + half, whole[2], whole[3]

    def outline(self, words: str, size: float, bold: bool = False) -> list[Box]:
        """The boxes about some words set from 0 on 0, one for each stretch of letters as high."""
        width = self.words_width(words, size, bold)
        return [
            Box(left, -rise, right, tail)
            for left, right, rise, tail in outline_of(words, size, width)
        ]

    def boxes(self, item: Primitive) -> list[Box]:
        """The boxes about the ink of a thing; of words, one for each stretch of letters as high."""
        if isinstance(item, Text):
            letters = self.outline(item.text, item.size, item.style.bold)
            return [box.moved(item.x, item.y) for box in letters]
        if isinstance(item, Line):
            level, half = item.y1 == item.y2, item.width / 2
            aside, down = (0.0, half) if level else (half, 0.0)
            (x1, x2), (y1, y2) = sorted((item.x1, item.x2)), sorted((item.y1, item.y2))
            return [Box(x1 - aside, y1 - down, x2 + aside, y2 + down)]
        ink = ink_box(item)
        return [] if ink is None else [Box(ink[0], ink[2], ink[1], ink[3])]

    def nearest(
        self, shape: Sequence[Box], baseline: float, up: bool, gap: float = OUTSIDE_GAP
    ) -> float:
        """The nearest place at ``baseline`` or past it where a shape keeps off all ink.

        The boxes of the shape are about its own 0; it is moved up, or down, by what is left to
        ``gap`` between it and what it runs into there, until nothing is.
        """
        self._index_ink()
        y, last = baseline, baseline + (-_FURTHEST if up else _FURTHEST)
        while (y > last) if up else (y < last):
            moved = y
            for box in shape:
                for top, bottom in self._in_the_way(box, y, gap):
                    if up:
                        moved = min(moved, top - gap - box.bottom)
                    else:
                        moved = max(moved, bottom + gap - box.top)
            if moved == y:
                return y
            y = moved
        return baseline

    def ink_on(self, staff: int, box: Box) -> Iterator[tuple[float, float]]:
        """The top and the bottom of each thing a staff has over a box, at it or under it.

        What crosses from one staff to another is of neither, and a note's head reaches past
        its ledger lines.
        """
        self._index_ink()
        for index in self._near(box.left, box.right):
            (left, right, top, bottom), source = self._inks[index], self._sources[index]
            beside = right <= box.left + _TOUCH or left >= box.right - _TOUCH
            if beside or source in self._ledgers:
                continue
            if self.staff_of(self.drawn.items[source]) == staff:
                yield top, bottom

    def staff_of(self, item: Primitive) -> int | None:
        """The staff a drawn thing is of: that of its note, or else the nearest to it.

        The stems and the beams of notes that cross from one staff to another are of none.
        """
        event_id = getattr(item, "event_id", None)
        if event_id in self.drawn.cross_staff and isinstance(item, Line | Polygon):
            return None
        if self._staves_of is None:
            self._staves_of = {each.event.id: each.staff.number for each in self.placed()}
        if event_id in self._staves_of:
            return self._staves_of[event_id]
        y = height_of(item)
        return min(self.tops, key=lambda number: abs(self.tops[number] + 2 - y))

    def _near(self, left: float, right: float) -> set[int]:
        """The ink in the columns between two x, and more beside them."""
        near: set[int] = set()
        for column in range(int(left // INK_COLUMN), int(right // INK_COLUMN) + 1):
            near.update(self._columns.get(column, ()))
        return near

    def _in_the_way(self, box: Box, y: float, gap: float) -> Iterator[tuple[float, float]]:
        """The top and the bottom of the ink nearer than ``gap`` to a box set at y."""
        top, bottom = y + box.top - gap + _TOUCH, y + box.bottom + gap - _TOUCH
        for index in self._near(box.left, box.right):
            x1, x2, y1, y2 = self._inks[index]
            if x2 > box.left + _TOUCH and x1 < box.right - _TOUCH and y2 > top and y1 < bottom:
                yield y1, y2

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

    def free_line(self, lane: tuple[int, bool], left: float, right: float) -> int:
        """The nearest line of a staff's side where nothing placed overlaps; it is taken."""
        taken = self._lanes.setdefault(lane, [])
        line = 0
        while any(at == line and left < end and right > start for start, end, at in taken):
            line += 1
        taken.append((left, right + 0.4, line))
        return line
