"""Laying out a whole score: lines stacked down a page, ties and the title.

It also gives the maps the interface needs: from time to the playback cursor, and from the
mouse to the notes.
"""

from __future__ import annotations

import gc
from bisect import bisect_right
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import pairwise

from euterpes.core.bars import folded
from euterpes.core.engraving import metrics, title_block
from euterpes.core.engraving.analysis import Analysis, analyse, positions_kept
from euterpes.core.engraving.arcs import along, bulge, outside, width
from euterpes.core.engraving.canvas import TEXT_SIZE, Drawn, Head, ink_box, text_width
from euterpes.core.engraving.drawing import SystemDrawer, group_signs, opening_signs
from euterpes.core.engraving.manner import HOUSE, Manner, manner_of
from euterpes.core.engraving.marks import (
    BOX_LINE,
    BOX_PAD,
    INSIDE_STAFF,
    TEXT_CAP,
)
from euterpes.core.engraving.markup_boxes import set_box
from euterpes.core.engraving.metrics import Box
from euterpes.core.engraving.options import LayoutOptions, Spacing
from euterpes.core.engraving.planning import BarRooms, Plan, Planner, bar_rooms
from euterpes.core.engraving.prefatory import opening
from euterpes.core.engraving.primitives import (
    Anchor,
    Curve,
    Glyph,
    Line,
    Picture,
    Polygon,
    Primitive,
    Text,
    TextStyle,
    magnified,
    text_style,
)
from euterpes.core.engraving.scripts import ARTICULATION_SIDES
from euterpes.core.engraving.slur_marks import clear_slurs, clear_ties
from euterpes.core.engraving.slurs import Span, set_slurs, slur_spans
from euterpes.core.engraving.ties import THICKNESS as TIE_THICKNESS
from euterpes.core.engraving.ties import draw_ties
from euterpes.core.engraving.tweaked import move_tweaked
from euterpes.core.model import (
    GroupKind,
    Paragraph,
    Score,
    Staff,
)

TOP_MARGIN = 1.5
_ARC_GAP = 0.9  # how far a slur's ends stand from the heads they join
_STEM_GAP = 0.45  # the room between a stem's tip and the end of a slur on that side
_STEM_ASIDE = 0.2  # how far past its first stem a slur on that side starts
_HEAD_HALF = 0.5  # half the height of a note head
_ARC_CLEAR = 0.35  # the room between a slur and a note it passes over
_DOT_GAP = 0.35  # the room between a staccato dot and the end of the slur past it
_OUTSIDE_SLUR = frozenset(
    glyph
    for marks in ARTICULATION_SIDES.values()
    for name, glyph in marks.items()
    if name not in INSIDE_STAFF
) | {"ornamentTrill"}  # accents and the like: with fingerings, moved off a slur
_INSIDE_SLUR = {  # by whether the slur is below: the marks by the head it goes round
    below: frozenset(ARTICULATION_SIDES[side][name] for name in INSIDE_STAFF)
    for below, side in ((False, "above"), (True, "below"))
}
LEAST_SCALE = 0.75
"""How small the lines a file sets may be scaled to fit a page narrower than their own."""
LEFT_MARGIN = 1.0
GROUP_MARGIN = 2.2
"""The left margin when braces or brackets stand before the lines."""
HIT_TOLERANCE = 0.4
"""How far above or below a note head a click still finds it, in staff spaces."""
HIT_SIDEWAYS = 0.6
"""How far to the side of a note head a click still finds it, in staff spaces."""
STEM_REACH = 0.45
"""How far to the side of a stem a click finds its note."""
_STEM_WIDTH = metrics.default("stemThickness")
_STAFF_LINE = metrics.default("staffLineThickness")
_THIN = metrics.default("thinBarlineThickness")


@dataclass(frozen=True, slots=True)
class TimeStop:
    """A moment of a line and the x where it is drawn."""

    position: Fraction
    x: float


@dataclass(frozen=True, slots=True)
class Leaf:
    r"""A page of words with no music on it, set off by ``\pageBreak``."""

    items: tuple[Primitive, ...]
    bare: bool = False
    """Whether the page carries no header or footer."""


@dataclass(frozen=True, slots=True)
class System:
    """One line of music.

    Attributes:
        index: Its place on the page, from 0.
        top: The top of everything drawn in it.
        bottom: The bottom of everything drawn in it.
        left: Its left edge.
        right: Where its staff lines end.
        start: The written position where it begins.
        end: The written position where it ends.
        bars: The indices of its bars.
        staff_tops: The y of the top line of each staff drawn in this line.
        staff_numbers: The score's number of each of those staves: a line may leave staves out.
        stops: Its moments and their x, in order, ending with the end of the line.
        items: What to draw.
    """

    index: int
    top: float
    bottom: float
    left: float
    right: float
    start: Fraction
    end: Fraction
    bars: tuple[int, ...]
    staff_tops: tuple[float, ...]
    stops: tuple[TimeStop, ...]
    items: tuple[Primitive, ...]
    staff_numbers: tuple[int, ...] = ()
    new_page: bool = False
    r"""Whether it must begin a page, as ``\pageBreak`` asks."""
    stays: bool = False
    r"""Whether it is on the page of the line before while there is paper, as ``\autoBreaksOff``
    asks."""
    y_offset: float | None = None
    r"""How far below the top of the page's music area the top of its ink stands, as
    ``line-break-system-details`` sets it and LilyPond measures it, in staff spaces; None to
    stand where it falls."""
    skyline: tuple[float, float] | None = None
    """The top and the bottom of what counts for where it stands, as LilyPond's skylines
    count: everything drawn but the stems, beams and marks of a beam across two staves, which
    may reach past them. None when the whole of its ink counts."""
    tempos: Mapping[Fraction, tuple[float, float]] = field(default_factory=dict)
    """Where the tempo mark of a moment falls: how far right of the line's left end it begins,
    and how far over the first staff the line its letters stand on is."""

    def page_top(self) -> float:
        """The layout y the top of a page it begins stands at.

        Its Y-offset above its ink when it has one, else a staff space above it.
        """
        top = self.top if self.skyline is None else self.skyline[0]
        if self.y_offset is not None:
            return top - self.y_offset
        return top - 1.0

    def moved(self, dx: float, dy: float) -> System:
        """The same line, moved."""
        skyline = self.skyline
        return replace(
            self,
            top=self.top + dy,
            bottom=self.bottom + dy,
            skyline=None if skyline is None else (skyline[0] + dy, skyline[1] + dy),
            left=self.left + dx,
            right=self.right + dx,
            staff_tops=tuple(top + dy for top in self.staff_tops),
            stops=tuple(TimeStop(stop.position, stop.x + dx) for stop in self.stops),
            items=tuple(item.moved(dx, dy) for item in self.items),
        )


@dataclass(frozen=True, slots=True)
class CursorPlace:
    """Where to draw the playback cursor."""

    system: int
    x: float
    top: float
    bottom: float


@dataclass(frozen=True, slots=True)
class Hit:
    """What the mouse is over: an event and, for a note head, which note of it."""

    event_id: int
    note: int | None


@dataclass(frozen=True, slots=True)
class Place:
    """A point on the music: a staff, a moment, and a line or space of the staff.

    Attributes:
        system: The line of music.
        staff: The staff's number in the score.
        position: The written position of the moment drawn nearest the point.
        step: The staff position, in half spaces above the middle line.
    """

    system: int
    staff: int
    position: Fraction
    step: int


@dataclass(frozen=True, slots=True)
class Layout:
    """A laid-out score: everything to draw, and where things are."""

    width: float
    height: float
    systems: tuple[System, ...]
    options_width: float = 120.0
    """The ``LayoutOptions.width`` the systems were laid out at, in staff spaces."""
    header: tuple[Primitive, ...] = ()
    leaves: tuple[Leaf, ...] = ()
    """The pages of words alone that stand before the music."""
    words: float = 0.0
    """Where the header, and the words written before the music, end: the layout y under
    them, from which the music may begin."""
    targets: tuple[tuple[Box, int, int | None], ...] = field(default=(), repr=False)
    boxes: Mapping[int, Box] = field(default_factory=dict, repr=False)
    stems: tuple[tuple[Box, int], ...] = field(default=(), repr=False)
    """The stems, as boxes a click finds them in, with their events."""
    _starts: tuple[Fraction, ...] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_starts", tuple(system.start for system in self.systems))

    def system_of(self, position: Fraction) -> int | None:
        """The line that shows a written position; the end of the piece is on the last line."""
        if not self.systems or position < self._starts[0] or position > self.systems[-1].end:
            return None
        at = bisect_right(self._starts, position) - 1
        system = self.systems[at]
        if position < system.end or (at == len(self.systems) - 1 and position == system.end):
            return system.index
        return None

    def cursor(self, position: Fraction) -> CursorPlace | None:
        """Where the playback cursor is for a written position, or None outside the piece."""
        index = self.system_of(position)
        if index is None:
            return None
        system = self.systems[index]
        stops = system.stops
        at = max(bisect_right(stops, position, key=lambda stop: stop.position) - 1, 0)
        before = stops[at]
        after = stops[min(at + 1, len(stops) - 1)]
        span = after.position - before.position
        x = (
            before.x
            if span == 0
            else before.x + (after.x - before.x) * float((position - before.position) / span)
        )
        return CursorPlace(index, x, system.staff_tops[0] - 1.5, system.staff_tops[-1] + 5.5)

    def event_at(self, x: float, y: float) -> Hit | None:
        """The note head or rest under a point, the nearest if several are close; else a stem.

        A click on a stem finds its note: the head of the chord nearest the click.
        """
        best: tuple[float, Hit] | None = None
        for box, event_id, note in self.targets:
            # Asked at every mouse move, over thousands of heads: make nothing for the far ones.
            if not (
                box.left - HIT_SIDEWAYS <= x <= box.right + HIT_SIDEWAYS
                and box.top - HIT_TOLERANCE <= y <= box.bottom + HIT_TOLERANCE
            ):
                continue
            distance = (x - (box.left + box.right) / 2) ** 2 + (y - box.middle) ** 2
            if best is None or distance < best[0]:
                best = (distance, Hit(event_id, note))
        if best is not None:
            return best[1]
        stem = next((event_id for box, event_id in self.stems if box.contains(x, y)), None)
        if stem is None:
            return None
        heads = [
            (abs(box.middle - y), note) for box, event_id, note in self.targets if event_id == stem
        ]
        return Hit(stem, min(heads)[1] if heads else None)

    def place_at(self, x: float, y: float, among: Sequence[System] | None = None) -> Place | None:
        """The staff, moment and staff position under a point, or None off the music.

        ``among`` are the lines looked at, such as those of one page; all of them by default.
        """
        system = min(
            (s for s in (self.systems if among is None else among) if s.staff_tops),
            key=lambda s: 0.0 if s.top <= y <= s.bottom else min(abs(y - s.top), abs(y - s.bottom)),
            default=None,
        )
        if system is None or not system.stops or not system.left <= x <= system.right + 2:
            return None
        staff = min(
            range(len(system.staff_tops)), key=lambda index: abs(system.staff_tops[index] + 2 - y)
        )
        step = round((system.staff_tops[staff] + 2 - y) * 2)
        moments = system.stops[:-1] or system.stops  # the last stop is the end of the line
        stop = min(moments, key=lambda item: abs(item.x - x))
        number = system.staff_numbers[staff] if system.staff_numbers else staff
        return Place(system.index, number, stop.position, step)

    def position_at(self, x: float, y: float) -> Fraction | None:
        """The written position under a point on a line of music, or None off the music.

        Unlike :meth:`place_at` it does not snap to the nearest moment, so a point in the last
        part of a bar is in that bar.
        """
        system = next((s for s in self.systems if s.top <= y <= s.bottom and s.stops), None)
        if system is None or not system.left <= x <= system.right + 2:
            return None
        stops = system.stops
        at = max(bisect_right(stops, x, key=lambda stop: stop.x) - 1, 0)
        before, after = stops[at], stops[min(at + 1, len(stops) - 1)]
        if after.x <= before.x or x <= before.x:
            found = before.position
        else:
            share = Fraction(min((x - before.x) / (after.x - before.x), 1.0))
            found = before.position + (after.position - before.position) * share
        return min(found, system.end - Fraction(1, 10**9))

    def bands(
        self, start: Fraction, end: Fraction
    ) -> tuple[tuple[float, float, float, float], ...]:
        """The rectangles (left, top, right, bottom) that cover a written region, per line."""
        found = []
        for system in self.systems:
            if system.end <= start or system.start >= end or not system.staff_tops:
                continue
            left = system.left if start <= system.start else self._x_at(system, start)
            right = system.right if end >= system.end else self._x_at(system, end)
            found.append((left, system.staff_tops[0] - 1.5, right, system.staff_tops[-1] + 5.5))
        return tuple(found)

    def barlines(self, starts: Sequence[Fraction]) -> tuple[tuple[int, int, float], ...]:
        """Where each bar begins, and where the music ends: (index, line of music, x).

        ``starts`` are the written positions where the bars begin; the index one past the last
        of them is the end of the piece. A bar's x is that of the bar line before its first
        note, or the left edge of the line it opens.
        """
        found = []
        for system in self.systems:
            if not system.staff_tops:
                continue
            top = system.staff_tops[0]
            lines = [
                item.x1
                for item in system.items
                if isinstance(item, Line)
                and item.event_id is None
                and item.x1 == item.x2
                and min(item.y1, item.y2) <= top + 0.01
                and max(item.y1, item.y2) >= top + 3.99
            ]
            for index, start in enumerate(starts):
                if system.start <= start < system.end:
                    note = self._x_at(system, start)
                    x = max((x for x in lines if x < note), default=system.left)
                    found.append((index, system.index, x))
        if self.systems:
            found.append((len(starts), self.systems[-1].index, self.systems[-1].right))
        return tuple(found)

    @staticmethod
    def _x_at(system: System, position: Fraction) -> float:
        """The x of a written position inside a line."""
        stops = system.stops
        at = max(bisect_right(stops, position, key=lambda stop: stop.position) - 1, 0)
        before, after = stops[at], stops[min(at + 1, len(stops) - 1)]
        span = after.position - before.position
        if span == 0:
            return before.x
        return before.x + (after.x - before.x) * float((position - before.position) / span)

    def box_of(self, event_id: int) -> Box | None:
        """The box around the heads or the rest of an event, or None if it is not drawn."""
        return self.boxes.get(event_id)


@contextmanager
def _collector_held() -> Iterator[None]:
    """Hold back the search for reference cycles while a layout is built.

    A layout makes objects by the hundred thousand, all of them kept, so the search ran over and
    over and freed nothing; it runs again as soon as the layout is done.
    """
    enabled = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if enabled:
            gc.enable()


@dataclass(frozen=True, slots=True)
class _Groundwork:
    """What is worked out of a score before its lines are, whatever the width of the page.

    Attributes:
        given: The score of the caller it was worked out of.
        score: The score as it is printed: bars of rests may be folded into one.
        printed: The bars of the score that each printed bar stands for, where some may be.
        analysis: Its stems, beams, accidentals and columns.
        rooms: The room each bar takes on a line.
    """

    given: Score
    score: Score
    printed: list[range] | None
    analysis: Analysis
    rooms: BarRooms


_groundworks: ContextVar[dict[tuple[int, bool, bool, bool], _Groundwork] | None] = ContextVar(
    "groundworks", default=None
)


@contextmanager
def groundwork_kept() -> Iterator[None]:
    """Do once, for all layouts of one score made while the block runs, what they have in common.

    Fitting a page lays a score out at one size of staff after another; only its lines depend on
    that. Nothing is kept once the block is left.
    """
    token = _groundworks.set({})
    try:
        with positions_kept():
            yield
    finally:
        _groundworks.reset(token)


def _groundwork(given: Score, score: Score, options: LayoutOptions) -> _Groundwork:
    """What a layout of the score is built on, taken from the layout before where it is kept.

    ``given`` is the score the caller has, ``score`` the same or that set afresh for a narrow page.
    """
    by_time = options.spacing is Spacing.CONSTANT_SPEED
    known = _groundworks.get()
    # What is kept holds the score it is of, so no other object can take its id meanwhile.
    key = id(given), score is given, by_time, options.single_line
    if known is not None and key in known:
        return known[key]
    whole = by_time or options.single_line
    shown, printed = (score, None) if whole else folded(score)
    analysis = analyse(shown, _manner(score, options))
    found = _Groundwork(given, shown, printed, analysis, bar_rooms(analysis, options))
    if known is not None:
        known[key] = found
    return found


def _indents(
    score: Score,
    options: LayoutOptions,
    names: tuple[list[tuple[int, str, float]], list[tuple[int, str, float]]],
    reach: float,
    margin: float,
) -> tuple[float, float]:
    """The room left of the first line and of the later ones, for braces reaching ``reach``."""
    gap = max(NAME_GAP, reach + NAME_CLEAR)
    first, later = (
        _indent(score, options, written, given, (gap, reach - margin))
        for written, given in zip(score.indents_mm, names, strict=True)
    )
    return first, later


@dataclass(frozen=True, slots=True)
class _Rough:
    """A line of music as first drawn, to see how far its staves must move apart.

    Attributes:
        drawer: What drew it.
        needed: How far each staff must move from the one under it, by number.
        prints: Whether it stands as it prints, with nothing to draw again.
    """

    drawer: SystemDrawer
    needed: dict[int, float]
    prints: bool

    def settled_tops(self) -> dict[int, float]:
        """Where each staff's top line stands once those that crowded have moved apart."""
        tops, below = {}, 0.0
        drawn = self.drawer.drawn
        for number, top in zip(drawn.staff_numbers, drawn.staff_tops, strict=True):
            tops[number] = top + below
            below += self.needed.get(number, 0.0)
        return tops


def _set_lines(
    ground: _Groundwork,
    options: LayoutOptions,
    seconds_at: Callable[[Fraction], float] | None,
    names: tuple[list[tuple[int, str, float]], list[tuple[int, str, float]]],
    margin: float,
) -> tuple[list[Plan], list[_Rough], float, float, float]:
    """The lines planned and roughly drawn, with room left of them for names and braces.

    Returns the plans, the lines, the indents of the first line and of the later ones, and how
    far left of the music the names stand.
    """
    score, analysis = ground.score, ground.analysis
    reach = _group_reach(score, options)
    while True:
        first, later = _indents(score, options, names, reach, margin)
        plans = Planner(analysis, options, seconds_at, (first, later), ground.rooms).plans()
        rough = [_rough(analysis, plan, options, number == 0) for number, plan in enumerate(plans)]
        actual = max(
            (_sign_reach(group_signs(score, line.settled_tops())) for line in rough), default=0.0
        )
        if actual <= reach + 1e-9:
            break
        reach = actual  # a wider brace than allowed for
        if (first, later) == _indents(score, options, names, reach, margin):
            break  # which moves no line in: they need not be set again
    return plans, rough, first, later, max(NAME_GAP, reach + NAME_CLEAR)


@_collector_held()
@positions_kept()
def layout_score(
    score: Score, options: LayoutOptions, seconds_at: Callable[[Fraction], float] | None = None
) -> Layout:
    """Lay a score out in lines of music down a page.

    Args:
        score: The music.
        options: The width, the spacing and the few distances a caller may choose.
        seconds_at: Seconds at each written position, needed for constant-speed spacing. Pass
            :meth:`~euterpes.core.timing.Timeline.written_seconds`.

    Raises:
        ValueError: If constant-speed spacing is asked for without ``seconds_at``.
    """
    by_time = options.spacing is Spacing.CONSTANT_SPEED
    if by_time and seconds_at is None:
        raise ValueError("constant-speed spacing needs the seconds of each position")
    given = score
    score = _set_afresh_if_narrow(given, options)
    manner = _manner(score, options)
    header = _header(score, options, manner) if options.title else []
    margin = GROUP_MARGIN if score.groups else LEFT_MARGIN
    if not score.bars or not score.staves:  # words alone are set as they are over music
        header, _foot, leaves = _above_music(score, options, header, margin, manner)
        height = _extent(header)[1] + TOP_MARGIN if header else 0.0
        return Layout(
            options.width + 2 * margin,
            height,
            (),
            options_width=options.width,
            header=tuple(header),
            leaves=leaves,
        )
    ground = _groundwork(given, score, options)
    score, printed, analysis = ground.score, ground.printed, ground.analysis
    names = [] if options.single_line else instrument_names(score, options)
    short_names = [] if options.single_line else instrument_names(score, options, short=True)
    plans, rough, first, later, gap = _set_lines(
        ground, options, seconds_at, (names, short_names), margin
    )
    drawers = [
        _drawn(analysis, plan, options, number == 0, line)
        for number, (plan, line) in enumerate(zip(plans, rough, strict=True))
    ]
    drawn = _finished(analysis, drawers)
    header, y, leaves = _above_music(score, options, header, margin, manner)
    under = _extent(header)[1] if header else 0.0  # where what stands above the music ends
    systems = []
    targets: list[tuple[Box, int, int | None]] = []
    boxes: dict[int, Box] = {}
    before: tuple[float, float, float | None, float] | None = None  # the line before, see _drop
    for number, (plan, lines) in enumerate(zip(plans, drawn, strict=True)):
        top, bottom = _extent(lines.items)
        apart = lines.cross_staff or lines.roomless
        counted = _extent(_counted(lines, lines.items)) if apart else (top, bottom)
        # At constant speed the lines are not the file's, whose places would scatter them.
        place = None if by_time else score.system_place(score.bars[plan.bars[0]].start)
        offset = None if place is None else place.y_offset
        spaced = _drop(score, lines, counted, before, offset)
        dy = y - top if spaced is None else spaced
        if lines.staff_tops:
            before = (counted[0] + dy, lines.staff_tops[-1] + dy, offset, counted[1] + dy)
        dx = margin + (first if number == 0 else later)
        system = replace(_system(number, plan, lines, analysis, (dx, dy)), y_offset=offset)
        if printed is not None:  # the bars of the score, not of the folded one
            its_bars = tuple(bar for index in system.bars for bar in printed[index])
            system = replace(system, bars=its_bars)
        its_names = names if number == 0 else short_names
        system = _names_of_line(system, score, its_names, dx - gap, analysis.manner.instrument)
        systems.append(system)
        targets.extend((box.moved(dx, dy), event_id, note) for box, event_id, note in lines.targets)
        boxes.update({event_id: box.moved(dx, dy) for event_id, box in lines.boxes.items()})
        y = bottom + dy + options.system_distance
    after = [paragraph for paragraph in score.paragraphs if not paragraph.before]
    if systems and after and options.title:
        # Words written after the music are set under its last line, and travel with it.
        last = systems[-1]
        words, foot = _paragraphs(
            score,
            margin,
            options.width,
            last.bottom + PARAGRAPH_LINE,
            options.text_width,
            after,
            options.picture_ratio,
        )
        systems[-1] = replace(last, items=(*last.items, *words), bottom=foot)
        y = foot + options.system_distance
    if systems and options.footer:
        last = systems[-1]
        metadata, foot = _footer(score, margin, options.width, last.bottom + PARAGRAPH_LINE)
        if metadata:
            systems[-1] = replace(last, items=(*last.items, *metadata), bottom=foot)
            y = foot + options.system_distance
    return Layout(
        width=options.width + 2 * margin,
        height=y,
        systems=tuple(systems),
        options_width=options.width,
        header=tuple(header),
        leaves=leaves,
        words=under,
        targets=tuple(targets),
        boxes=boxes,
        stems=tuple(stem for system in systems for stem in _stems(system)),
    )


def _set_afresh_if_narrow(score: Score, options: LayoutOptions) -> Score:
    r"""The score without its file's own lines, where these are far too long for the page.

    A file that says where its bar lines stand (``\euterpes-bars``) was measured for its own
    paper, and a line a little too long is scaled into the page. On a phone's narrow strip it
    would shrink until notes stood on their clef: there the music is broken and spaced for the
    page it is on, where the caller asks for it (``reflows``): on its own paper a file is
    followed. One endless line, and lines at constant speed, are the program's already.
    """
    longest = max(
        (place.bar_edges[-1] for place in score.system_places if place.bar_edges), default=0.0
    )
    by_time = options.spacing is Spacing.CONSTANT_SPEED
    own = by_time or options.single_line or not options.reflows
    if own or options.width >= LEAST_SCALE * longest:
        return score
    return replace(
        score,
        breaks=(),
        page_breaks=(),
        held=(),
        fixed_lines=(),
        fixed_pages=(),
        system_places=(),
        indents_mm=(None, None),
    )


def _manner(score: Score, options: LayoutOptions) -> Manner:
    """How the words are set: at constant speed the lines are the program's, and so are they."""
    return HOUSE if options.spacing is Spacing.CONSTANT_SPEED else manner_of(score)


def _rough(analysis: Analysis, plan: Plan, options: LayoutOptions, first: bool) -> _Rough:
    """A line of music as first drawn, and how far its staves must still move apart.

    Its staves are spaced by an estimate of how far their notes reach; they move where the ink
    of two of them came to touch, unless the file sets their distances
    (``alignment-distances``), which hold whatever the ink does, as in LilyPond.
    """
    drawer = SystemDrawer(analysis, plan, options, first)
    drawer.draw()
    if not options.measured_spacing or not drawer.free_staves:
        return _Rough(drawer, {}, prints=True)
    near = analysis.manner.near
    if near:
        drawer.draw_around()  # as near as can be told before the slurs are there
    needed = drawer.crowding()
    return _Rough(drawer, needed, prints=not needed and not near)


def _drawn(
    analysis: Analysis, plan: Plan, options: LayoutOptions, first: bool, rough: _Rough
) -> SystemDrawer:
    """A line of music as it prints: drawn once more where its staves' ink met.

    The second drawing pushes them apart by that much, and only by that much: nothing else
    moves, as it is drawn afresh.
    """
    if rough.prints:
        return rough.drawer
    again = SystemDrawer(analysis, plan, options, first, rough.needed)
    again.draw()
    return again


def _finished(analysis: Analysis, drawers: Sequence[SystemDrawer]) -> list[Drawn]:
    """The lines with their ties and slurs, and with what clears those.

    A slur may run from one line into the next. The words are moved off them first, or drawn
    clear of them where they stand as LilyPond's do; what stands outside a line comes last.
    """
    drawn = [drawer.drawn for drawer in drawers]
    draw_ties(analysis, drawn)
    ties = {id(item) for line in drawn for item in line.items if isinstance(item, Curve)}
    if analysis.manner.near:
        clear_ties(drawn, ties)
    settled = _slurs(analysis, drawn)
    if not analysis.manner.near:
        _nest_arcs(analysis, drawn, ties)
    _clear_slur_marks(drawn, settled)
    clear_slurs(drawn, settled)
    _move_outside(drawn, settled)
    if analysis.manner.near:
        for drawer in drawers:
            drawer.draw_around()
        move_tweaked(analysis, drawn)
    else:
        move_tweaked(analysis, drawn)
        _clear_words(drawn)
    for drawer in drawers:
        drawer.draw_outside()
    return drawn


NAME_SIZE = 1.7
"""The size of an instrument's name at the left of the first line, in staff spaces."""

NAME_GAP = 1.5
"""The room between an instrument's name and the start of its staff, in staff spaces."""


NAME_CLEAR = 0.6
"""The room kept between an instrument's name and a brace or bracket before the staves."""

NAME_SPLIT = 0.8
"""A name of several words is set on two lines when that makes its column this much narrower, or
less, than one line would."""

NAME_SAVES = 3.0
"""...and when it saves at least this many staff spaces: a short name stays on one line."""

NAME_LINE = 1.0
"""How far each line of a two-line name stands from the staff's middle, in staff spaces."""


def _split_name(name: str, width: Callable[[str], float]) -> tuple[list[str], float]:
    """The lines a name is set on and the width of the widest.

    The name stays on one line unless it has several words and the best place to break it
    makes the column clearly narrower.
    """
    whole = width(name)
    words = name.split()
    best: tuple[float, list[str]] = (whole, [name])
    for cut in range(1, len(words)):
        lines = [" ".join(words[:cut]), " ".join(words[cut:])]
        widest = max(width(line) for line in lines)
        if widest < best[0]:
            best = (widest, lines)
    if len(best[1]) > 1 and best[0] <= whole * NAME_SPLIT and whole - best[0] >= NAME_SAVES:
        return best[1], best[0]
    return [name], whole


def _group_reach(score: Score, options: LayoutOptions) -> float:
    """Estimate the leftmost group sign using the same lanes used to draw the signs."""
    tops = {
        staff.number: index * (4 + options.staff_distance)
        for index, staff in enumerate(score.staves)
    }
    return _sign_reach(group_signs(score, tops))


def _sign_reach(signs: Iterable[Primitive]) -> float:
    """The distance the leftmost group sign reaches before its staff lines."""
    reach = 0.0
    for sign in signs:
        if isinstance(sign, Glyph):
            reach = max(reach, -(sign.x + metrics.box(sign.name).left * sign.scale))
        elif isinstance(sign, Line):
            reach = max(reach, -min(sign.x1, sign.x2) + sign.width / 2)
    return reach


def name_size(staff: Staff, size: float) -> float:
    r"""The size a staff's full instrument name is set at, larger by its ``\fontsize``."""
    return size * magnified(staff.instrument_size)


def instrument_names(
    score: Score, options: LayoutOptions, *, short: bool = False
) -> list[tuple[int, str, float]]:
    r"""Each staff's instrument name (``instrumentName``) with its width: (staff, name, width).

    With ``short``, the names of the lines after the first (``shortInstrumentName``): none where
    the file gives none, as LilyPond prints them, unless the options repeat the full name there.
    A name set on two lines has them joined by a line break, and the width is the widest line's.
    """
    measure = options.text_width
    usual = _manner(score, options).instrument
    found = []
    for staff in score.staves:
        name = staff.short_instrument if short else staff.instrument
        full = not (short and name)
        if short and not name and options.repeat_instrument_names:
            name = staff.instrument
        size = name_size(staff, usual) if full else usual

        def width(text: str, size: float = size) -> float:
            if measure is not None:
                return measure(text, size)
            return len(text) * LETTER_WIDTH * size

        if name:
            lines, widest = _split_name(name, width)
            found.append((staff.number, "\n".join(lines), widest))
    return found


def _indent(
    score: Score,
    options: LayoutOptions,
    written_mm: float | None,
    names: list[tuple[int, str, float]],
    room: tuple[float, float],
) -> float:
    r"""How far a line starts in from the left margin, in staff spaces.

    What the file's ``indent`` or ``short-indent`` sets, as LilyPond sets it: the names stand
    in it, reaching into the margin if it is too narrow. Else room for the line's names and
    their gap (``room``), or for the brace's reach when it has none.
    """
    gap, reach = room
    if written_mm is not None:
        space_mm = options.space_mm
        if space_mm is None:
            # Imported here: page_scale imports this package.
            from euterpes.core.page_scale import staff_space_mm

            space_mm = staff_space_mm(score)
        return written_mm / space_mm
    if names:
        return max(width for _staff, _name, width in names) + gap
    return max(0.0, reach)


def _names_of_line(
    system: System,
    score: Score,
    names: list[tuple[int, str, float]],
    right: float,
    usual: float,
) -> System:
    """A line with its staves' names before it, as LilyPond sets them.

    The full names stand before the first line and the short ones before the others; ``names``
    holds the ones of this line, and ``usual`` is the size of one that asks for none.
    """
    if not names:
        return system
    full = system.index == 0
    named_staves = {staff for staff, _name, _width in names}
    braces = {
        group.staves[0]: group.staves[-1]
        for group in score.groups
        if group.kind is GroupKind.BRACE
        and len(group.staves) >= 2
        and group.staves[0] in named_staves
        and not any(staff in named_staves for staff in group.staves[1:])
    }
    sizes = {  # a full name, also one repeated where no short name was given, keeps its size
        staff.number: name_size(staff, usual) if full or not staff.short_instrument else usual
        for staff in score.staves
    }
    return _named(system, names, right, braces, sizes)


def _named(
    system: System,
    names: list[tuple[int, str, float]],
    right: float,
    braces: dict[int, int] | None = None,
    sizes: dict[int, float] | None = None,
) -> System:
    """A line with each shown staff's instrument name before it, set right.

    A shared name for a braced pair of staves (a piano) stands in the middle of the pair.
    ``sizes`` gives a name's size by staff, where it is not the usual one.
    """
    tops = dict(zip(system.staff_numbers, system.staff_tops, strict=False))
    words = []
    for number, name, _width in names:
        if number not in tops:
            continue
        lines = name.split("\n")
        middle = tops[number] + 2.6
        last = (braces or {}).get(number)
        if last in tops:
            middle = (middle + tops[last] + 2.6) / 2
        size = (sizes or {}).get(number, NAME_SIZE)
        step = NAME_LINE * size / NAME_SIZE
        first = middle - step * (len(lines) - 1) + (size - NAME_SIZE) * 0.35
        words += [
            Text(right, first + step * 2 * place, line, size, Anchor.RIGHT)
            for place, line in enumerate(lines)
        ]
    return replace(system, items=(*system.items, *words))


def _stems(system: System) -> Iterable[tuple[Box, int]]:
    """The stems of a line: its upright strokes of stem thickness that belong to a note."""
    for item in system.items:
        if (
            isinstance(item, Line)
            and item.event_id is not None
            and item.x1 == item.x2
            and abs(item.width - _STEM_WIDTH) < 1e-9
        ):
            top, bottom = sorted((item.y1, item.y2))
            yield Box(item.x1 - STEM_REACH, top, item.x1 + STEM_REACH, bottom), item.event_id


def pinned_signs(
    score: Score, system: System, position: Fraction
) -> tuple[tuple[Primitive, ...], float]:
    """What a view pins at the left of a line while the music slides under it.

    The clefs, key signatures and time signature in force at ``position``, the staff lines
    under them and the braces before them, placed where ``system`` begins. Returns them with
    the x where they end, in staff spaces of the layout.
    """
    by_number = {staff.number: staff for staff in score.staves}
    tops = {
        number: top
        for number, top in zip(system.staff_numbers, system.staff_tops, strict=False)
        if number in by_number
    }
    places = opening(score, position, with_time=True)
    shown = [by_number[number] for number in tops]
    signs = opening_signs(score, position, shown, tops, places, with_time=True)
    right = places.music
    items: list[Primitive] = [
        Line(0.0, top + line, right, top + line, _STAFF_LINE)
        for top in system.staff_tops
        for line in range(5)
    ]
    if len(system.staff_tops) > 1:
        bottom = system.staff_tops[-1] + 4
        items.append(Line(_THIN / 2, system.staff_tops[0], _THIN / 2, bottom, _THIN))
    items.extend(group_signs(score, tops))
    items.extend(signs)
    return tuple(item.moved(system.left, 0.0) for item in items), right + system.left


def _drop(
    score: Score,
    lines: Drawn,
    counted: tuple[float, float],
    last: tuple[float, float, float | None, float] | None,
    offset: float | None,
) -> float | None:
    r"""How far down a line of music goes as the file places it, or None as the program does.

    A Y-offset (``line-break-system-details``) is LilyPond's: the top of the line's ink stands
    that far below the top of the page's music area, whatever else the page holds, even the
    titles. So the first line stands at its Y-offset below the layout's 0, the top of the
    first page; and a line whose Y-offset is lower than the line before's, on the same page,
    stands that much below that line, ink to ink, exactly. Else, as ``system-system-spacing``
    asks: from the line before's last staff to this one's first, unless the ink would come
    closer than the padding to that line's ink. The ink is what LilyPond's skylines hold,
    ``counted`` here: the line's top and bottom as drawn, without the stems, beams and marks
    of a beam across two staves. ``last`` is the line before's counted top, last staff top,
    Y-offset and counted bottom; None for the first line.
    """
    if not lines.staff_tops:
        return None
    top = counted[0]
    if last is None:
        return offset - top if offset is not None else None
    last_top, last_staff, last_offset, last_bottom = last
    if offset is not None and last_offset is not None and offset > last_offset:
        return last_top + offset - last_offset - top
    if score.system_spacing is None:
        return None
    basic, padding = score.system_spacing
    return max(last_staff + basic - lines.staff_tops[0], last_bottom + padding - top)


def _system(
    number: int, plan: Plan, lines: Drawn, analysis: Analysis, offset: tuple[float, float]
) -> System:
    """A drawn line moved to its place on the page."""
    score, bars, (dx, dy) = analysis.score, plan.bars, offset
    items = tuple(item.moved(dx, dy) for item in lines.items)
    apart = lines.cross_staff or lines.roomless or lines.moved
    skyline = _extent(_counted(lines, items)) if apart else None
    if lines.moved:
        items = tuple(
            item.moved(*lines.moved[at]) if at in lines.moved else item
            for at, item in enumerate(items)
        )
    top, bottom = _extent(items)
    previous = score.bars[bars[0] - 1].start if bars[0] > 0 else None
    start = score.bars[bars[0]].start
    return System(
        new_page=score.opens_page
        if previous is None
        else any(previous < at <= start for at in score.page_breaks),
        stays=any(first <= start < last for first, last in score.fixed_pages),
        index=number,
        top=top,
        bottom=bottom,
        left=dx,
        right=plan.end + dx,
        start=start,
        end=score.bars[bars[-1]].end,
        bars=tuple(bars),
        staff_tops=tuple(top_line + dy for top_line in lines.staff_tops),
        stops=tuple(TimeStop(position, x + dx) for position, x in lines.stops),
        items=items,
        skyline=skyline,
        staff_numbers=tuple(lines.staff_numbers),
        tempos=lines.tempos,
    )


def _as_lilypond(score: Score, manner: Manner) -> bool:
    """Whether the titles stand as LilyPond's: in a file that places its lines, without pictures."""
    return manner.near and not any(name.startswith("image:") for name, _value in score.header)


def _header(score: Score, options: LayoutOptions, manner: Manner) -> list[Primitive]:
    """A dedication's picture or words on top, the title centred, the composer on the right."""
    margin = GROUP_MARGIN if score.groups else LEFT_MARGIN
    if _as_lilypond(score, manner):
        edges = margin, margin + options.width
        return [*title_block.titles(score, *edges, options.text_width)]
    middle = options.width / 2 + margin
    picture = _dedication_picture(score, middle)
    items = _titles(score, options, middle)
    if picture is None:
        return items
    drop = picture.height + PICTURE_GAP
    return [picture, *(item.moved(0.0, drop) for item in items)]


PICTURE_GAP = 0.6
"""Room between a picture in the header and the words under it, in staff spaces."""

PICTURE_WIDTH_RATIO = 0.75
"""What a picture sized by its width (``\\image #X``) is taken to be high, per unit of width."""


def _dedication_picture(score: Score, middle: float) -> Picture | None:
    r"""The picture of ``dedication = \markup \image #Y #16 "file.png"``, or None."""
    return _field_picture(score, "dedication", middle, Anchor.CENTRE)


TITLE_SIZE, SUBTITLE_SIZE, COMPOSER_SIZE = 3.0, 1.8, 1.6
"""The sizes of the title, the subtitle and the composer's name, in staff spaces."""

ASCENT, DESCENT = 0.8, 0.25
"""How far letters reach above and below their baseline, per unit of size."""

TITLE_BASELINE = 3.5
"""Where the title's baseline stands under the top of the header, in staff spaces."""

DEDICATION_SIZE = 1.6
"""The size of the dedication over the title, in staff spaces."""

DEDICATION_BASELINE = 1.4
"""Where the dedication's baseline stands under the top of the header, in staff spaces."""

LINE_STEP = 1.2
"""From one line of a wrapped title to the next, in multiples of its size."""

BOLD = 1.08
"""How much wider bold letters are than the plain ones their width is measured at."""

BOLD_STYLE = TextStyle.BOLD
"""The title is set in bold."""


def _wrapped(text: str, size: float, available: float) -> list[str]:
    """The words of a header line, cut where they would run past ``available``, in staff spaces."""
    lines: list[str] = []
    words: list[str] = []
    for word in text.split():
        if words and text_width(" ".join([*words, word])) * size / TEXT_SIZE > available:
            lines.append(" ".join(words))
            words = [word]
        else:
            words.append(word)
    return [*lines, " ".join(words)] if words else lines


def _centred(
    items: list[Primitive],
    text: str,
    size: float,
    available: float,
    middle: float,
    y: float,
    style: TextStyle,
) -> float:
    """Set a header line on as many centred lines as the page is wide; the last one's baseline."""
    for index, line in enumerate(_wrapped(text, size, available)):
        if index:
            y += size * LINE_STEP
        items.append(Text(middle, y, line, size, Anchor.CENTRE, style))
    return y


def _titles(score: Score, options: LayoutOptions, middle: float) -> list[Primitive]:
    """The title, the subtitles under it and the composer's name on the right, under them all.

    The free room between the title and the subtitle, and between them and the composer, is
    the layout options' ``title_gap`` and ``subtitle_gap``.
    """
    items: list[Primitive] = []
    y, size = TITLE_BASELINE - TITLE_SIZE * ASCENT, 0.0  # the foot of what is set so far
    dedication = score.header_field("dedication")
    if dedication:
        y, size = DEDICATION_BASELINE, DEDICATION_SIZE
        items.append(Text(middle, y, dedication, DEDICATION_SIZE, Anchor.CENTRE))
    if score.title:
        if dedication:
            y = y + size * DESCENT + options.title_gap + TITLE_SIZE * ASCENT
        else:
            y = TITLE_BASELINE
        y = _centred(items, score.title, TITLE_SIZE, options.width / BOLD, middle, y, BOLD_STYLE)
        size = TITLE_SIZE
    subtitle = score.header_field("subtitle")
    if subtitle:
        y = y + size * DESCENT + options.title_gap + SUBTITLE_SIZE * ASCENT
        y = _centred(items, subtitle, SUBTITLE_SIZE, options.width, middle, y, TextStyle.REGULAR)
        size = SUBTITLE_SIZE
    third = score.header_field("subsubtitle")
    if third:
        y = y + size * DESCENT + options.title_gap + DEDICATION_SIZE * ASCENT
        y = _centred(items, third, DEDICATION_SIZE, options.width, middle, y, TextStyle.REGULAR)
        size = DEDICATION_SIZE
    return items + _names(score, options, middle, y + size * DESCENT)


def _names(score: Score, options: LayoutOptions, middle: float, foot: float) -> list[Primitive]:
    """Who made the music, in rows under the titles, whose foot is at ``foot``.

    As LilyPond sets them: the poet, the instrument and the composer; the metre and the
    arranger; and the catalogue number, level with the piece's name. What does not fit in one
    row on narrow paper stands one under another.
    """
    left = GROUP_MARGIN if score.groups else LEFT_MARGIN
    right = options.width + left
    items: list[Primitive] = []
    picture = _field_picture(score, "composer", right, Anchor.CENTRE)
    gap = options.subtitle_gap
    for row in (("poet", "instrument", "composer"), ("meter", "", "arranger"), ("", "", "opus")):
        sides = zip(row, (left, middle, right), _ACROSS, strict=True)
        texts = [
            Text(x, 0.0, words, SUBTITLE_SIZE if name == "instrument" else COMPOSER_SIZE, anchor)
            for name, x, anchor in sides
            if name and (words := score.header_field(name))
        ]
        if not texts:
            continue
        for line in [texts] if _side_by_side(texts, options) else [[text] for text in texts]:
            size = max(text.size for text in line)
            y = foot + gap + size * ASCENT
            if picture is not None and row[-1] == "composer" and line[-1].anchor is Anchor.RIGHT:
                at = (middle, foot, y)
                drawn = _pictured_composer(score, options, picture, line.pop().text, right, at)
                items += drawn
                y = max(item.y for item in drawn if isinstance(item, Text))
            items += [replace(text, y=y) for text in line]
            foot, gap = y + size * DESCENT, OPUS_GAP
    return items


_ACROSS = (Anchor.LEFT, Anchor.CENTRE, Anchor.RIGHT)


def _side_by_side(texts: Sequence[Text], options: LayoutOptions) -> bool:
    """Whether texts at the left, in the middle and at the right of the page fit in one row."""
    edges = []
    for text in texts:
        width = _width(text.text, text.size, options)
        start = text.x - width * _ACROSS.index(text.anchor) / 2
        edges.append((start, start + width))
    return all(end + PICTURE_GAP <= start for (_, end), (start, _) in pairwise(edges))


def _above_music(
    score: Score, options: LayoutOptions, header: list[Primitive], margin: float, manner: Manner
) -> tuple[list[Primitive], float, tuple[Leaf, ...]]:
    """The header with the words written before the music and the piece's name under it.

    Returns it and where the first line of music begins.
    """
    near = _as_lilypond(score, manner)
    if options.title and not near and any(not line.later_only for line in score.head):
        header = [item.moved(0.0, HEAD_ROOM) for item in header]
    y = (_extent(header)[1] + 2.0) if header else TOP_MARGIN
    if not options.title:
        return header, y, ()
    earlier = [paragraph for paragraph in score.paragraphs if paragraph.before]
    pages = [0, *(at for at, each in enumerate(earlier) if at and each.new_page), len(earlier)]
    if earlier and earlier[-1].bare:  # a part of words alone keeps its last page too
        pages.append(len(earlier))
    leaves = []
    for start, stop in pairwise(pages[:-1]):  # all but the last page of words stand alone
        words, _foot = _paragraphs(
            score,
            margin,
            options.width,
            TOP_MARGIN - PARAGRAPH_LINE,
            options.text_width,
            earlier[start:stop],
            options.picture_ratio,
        )
        leaves.append(Leaf(tuple(words), all(each.bare for each in earlier[start:stop])))
    earlier = earlier[pages[-2] :]
    foot: float | None = None
    if earlier:
        # Words written before the music stand above it, under the titles, as LilyPond sets them.
        top = _extent(header)[1] if header else TOP_MARGIN - PARAGRAPH_LINE
        words, foot = _paragraphs(
            score, margin, options.width, top, options.text_width, earlier, options.picture_ratio
        )
        header = [*header, *words]
        y = foot + 2.0
    if near:
        end = title_block.foot_of(header) if foot is None else foot
        edges = margin, margin + options.width
        piece = title_block.piece(score, *edges, end, options.text_width)
    else:
        piece = _piece(score, header, margin, foot)
    if piece:
        header = [*header, *piece]
        y = max(y, _extent(header)[1] + 2.0)
    return header, y, tuple(leaves)


def _piece(score: Score, header: list[Primitive], left: float, foot: float | None) -> list[Text]:
    """The piece's name at the left over the music, as LilyPond sets each score's.

    It stands under the titles and the words written before the music (``foot`` is where
    they end, None if there are none), or on the catalogue number's line when nothing
    stands under that.
    """
    piece = score.header_field("piece")
    if not piece:
        return []
    opus = score.header_field("opus")
    if foot is None and opus:
        line = next(item for item in header if isinstance(item, Text) and item.text == opus)
        return [Text(left, line.y, piece, COMPOSER_SIZE, Anchor.LEFT)]
    if foot is None:
        foot = _extent(header)[1] if header else TOP_MARGIN - COMPOSER_SIZE
    return [
        Text(left, foot + PIECE_GAP + COMPOSER_SIZE * ASCENT, piece, COMPOSER_SIZE, Anchor.LEFT)
    ]


HEAD_ROOM = 2.6
"""The room the titles leave over them for a line the page's header prints, in staff spaces."""

PIECE_GAP = 0.8
"""The room above a piece's name over its music, in staff spaces."""


def _pictured_composer(
    score: Score,
    options: LayoutOptions,
    picture: Picture,
    composer: str,
    right: float,
    at: tuple[float, float, float],
) -> list[Primitive]:
    """The composer's picture over the name, both centred on one line at the right margin.

    The picture rises beside the titles when there is room for it; on narrow paper, where the
    titles would run into it, it stands under them. ``at`` is the titles' middle, their foot
    and the composer's baseline without a picture.
    """
    middle, foot, y = at
    ratio = options.picture_ratio(picture.path) if options.picture_ratio else PICTURE_RATIO
    picture_width = picture.height * ratio
    name_width = len(composer) * LETTER_WIDTH * COMPOSER_SIZE
    centre = right - max(picture_width, name_width) / 2
    titles = max((_width(words, size, options) for words, size in _title_lines(score)), default=0.0)
    if centre - picture_width / 2 < middle + titles / 2 + PICTURE_GAP:
        picture = replace(picture, y=foot + options.subtitle_gap)
    y = max(y, picture.y + picture.height + PICTURE_GAP + COMPOSER_SIZE * ASCENT)
    return [replace(picture, x=centre), Text(centre, y, composer, COMPOSER_SIZE, Anchor.CENTRE)]


def _title_lines(score: Score) -> list[tuple[str, float]]:
    """The title and the subtitle that are written, with their sizes."""
    lines = [
        (score.header_field("dedication"), DEDICATION_SIZE),
        (score.title, TITLE_SIZE),
        (score.header_field("subtitle"), SUBTITLE_SIZE),
    ]
    return [(words, size) for words, size in lines if words]


def _width(words: str, size: float, options: LayoutOptions) -> float:
    """How wide words of a size are, in staff spaces: measured when the font is known."""
    if options.text_width is not None:
        return options.text_width(words, size)
    return len(words) * LETTER_WIDTH * size


OPUS_GAP = 0.2
"""The room between the composer's name and the catalogue number under it."""

PICTURE_RATIO = 0.75
"""A picture's width per unit of height when it cannot be measured."""

LETTER_WIDTH = 0.52
"""About how wide a letter of a title is, per unit of its size."""


def _field_picture(score: Score, name: str, x: float, anchor: Anchor) -> Picture | None:
    r"""The picture of a header field (``\image`` in its markup), its top at the header's top."""
    written = score.header_field("image:" + name)
    if not written:
        return None
    axis, size, path = written.split(" ", 2)
    height = float(size) if axis == "Y" else float(size) * PICTURE_WIDTH_RATIO
    return Picture(x, TOP_MARGIN, height, path, anchor)


PARAGRAPH_SIZE = 2.2
"""The size of words set apart from the music, in staff spaces: LilyPond's 11 points to a
staff of 20, so a line written to fill a width fills it with the gaps the edition has."""

PARAGRAPH_LINE = 3.0
"""From one line of those words to the next, in staff spaces: LilyPond's ``baseline-skip``."""

FOOTER_SIZE = 1.2
"""The size of copyright and footer lines under the music, in staff spaces."""

FOOTER_LINE = 1.8
"""The distance between copyright and footer lines, in staff spaces."""


def _paragraphs(
    score: Score,
    left: float,
    width: float,
    top: float,
    measure: Callable[[str, float], float] | None = None,
    paragraphs: Sequence[Paragraph] | None = None,
    ratio: Callable[[str], float] | None = None,
) -> tuple[list[Primitive], float]:
    r"""Words set apart from the music, broken into lines of ``width``; and their foot.

    ``paragraphs`` are those to set, all the score's if None.

    A justified paragraph indents its first line and spreads every line but its last over the
    width. Paragraphs stand as far apart as ``\paper``'s ``markup-markup-spacing`` asks, so the
    page and LilyPond's PDF agree; the lines of one stay together.
    """
    items: list[Primitive] = []
    y = top
    size = PARAGRAPH_SIZE
    padding = MARKUP_PADDING if score.paragraph_padding is None else score.paragraph_padding
    for number, paragraph in enumerate(score.paragraphs if paragraphs is None else paragraphs):
        scale = magnified(paragraph.size)
        if paragraph.box is not None and paragraph.box.kind == "space":
            y += paragraph.box.amount * 2.0  # \vspace alone moves what follows, up or down
            continue
        if number:  # as LilyPond stacks markups: ink to ink, the padding between
            step = size * DESCENT + PARAGRAPH_SIZE * scale * ASCENT + padding
            y += step - PARAGRAPH_LINE * scale  # the paragraph's first line steps by its pitch
        if paragraph.box is not None:
            y += PARAGRAPH_LINE * scale
            made = set_box(
                paragraph.box,
                PARAGRAPH_SIZE * scale,
                PARAGRAPH_LINE * scale,
                measure or _rough_width,
                width,
                ratio,
            )
            lines, y = made.moved(left, y), y + max(made.bottom - size * DESCENT, 0.0)
        else:
            lines, y = _paragraph(paragraph, left, width, y, measure)
        items.extend(lines)
        size = PARAGRAPH_SIZE * scale
    return items, y + size * DESCENT


def _rough_width(text: str, size: float) -> float:
    """About how wide words are, where no font measures them."""
    return text_width(text) * size / TEXT_SIZE


def _paragraph(
    paragraph: Paragraph,
    left: float,
    width: float,
    y: float,
    measure: Callable[[str, float], float] | None,
) -> tuple[list[Primitive], float]:
    r"""One paragraph's lines, set from ``y`` down; and the baseline the next one follows.

    They are set in the paragraph's size and colour, and framed if it asks (``\box``).
    """
    scale = magnified(paragraph.size)
    size = PARAGRAPH_SIZE * scale
    style = text_style(paragraph.bold, paragraph.italic)
    if paragraph.spread:  # \justify-line: one line, its words spread to the width it is given
        x = left + paragraph.indent
        spread = max(min(paragraph.spread, width - paragraph.indent), 0.0)
        y += PARAGRAPH_LINE * scale
        line = " ".join(paragraph.text.split())
        words = Text(
            x,
            y,
            line,
            size,
            style=style,
            url=paragraph.url,
            justify=spread,
            colour=paragraph.colour,
        )
        return [words], y
    indent = paragraph.indent or (PARAGRAPH_INDENT if paragraph.justified else 0.0)
    items: list[Text] = []
    for index, (line, first, last) in enumerate(
        _broken(paragraph.text, width / scale, indent / scale, measure)
    ):
        y += PARAGRAPH_LINE * scale
        if index < len(paragraph.line_styles):
            italic, bold = paragraph.line_styles[index]
            style = text_style(bold, italic)
        if paragraph.centred:
            x, anchor, spread = left + width / 2, Anchor.CENTRE, 0.0
        elif paragraph.side == "right":
            x, anchor, spread = left + width, Anchor.RIGHT, 0.0
        else:
            shift = indent if first else 0.0
            x, anchor = left + shift, Anchor.LEFT
            spread = width - shift if paragraph.justified and not last else 0.0
        items.append(
            Text(
                x,
                y,
                line,
                size,
                anchor,
                style,
                url=paragraph.url,
                justify=spread,
                colour=paragraph.colour,
            )
        )
    if not paragraph.boxed or not items:
        return list(items), y
    return [*items, *_framed(items, measure)], y + BOX_PAD


def _framed(lines: Sequence[Text], measure: Callable[[str, float], float] | None) -> list[Line]:
    r"""A box around lines of words, as LilyPond's ``\box`` draws one round a markup."""
    lefts, rights = [], []
    for line in lines:
        wide = line.justify or (
            measure(line.text, line.size)
            if measure
            else text_width(line.text) * line.size / TEXT_SIZE
        )
        start = {Anchor.LEFT: line.x, Anchor.CENTRE: line.x - wide / 2}.get(
            line.anchor, line.x - wide
        )
        lefts.append(start)
        rights.append(start + wide)
    west, east = min(lefts) - BOX_PAD, max(rights) + BOX_PAD
    top = lines[0].y - lines[0].size * TEXT_CAP / TEXT_SIZE - BOX_PAD
    bottom = lines[-1].y + lines[-1].size * DESCENT + BOX_PAD
    return [
        Line(x1, y1, x2, y2, BOX_LINE)
        for x1, y1, x2, y2 in (
            (west, top, east, top),
            (east, top, east, bottom),
            (east, bottom, west, bottom),
            (west, bottom, west, top),
        )
    ]


def _footer(score: Score, left: float, width: float, top: float) -> tuple[list[Text], float]:
    """The copyright and footer lines written under the last system."""
    lines = [
        (score.header_field("copyright"), TextStyle.REGULAR),
        (score.header_field("footer"), TextStyle.REGULAR),
    ]
    # A copyright of several lines (Mutopia's) is drawn line by line; one that already names the
    # footer's reference is not followed by it.
    reference = score.header_field("footer")
    copyright_lines = score.header_field("copyright").splitlines()
    if reference and any(line.endswith(reference) for line in copyright_lines):
        lines = lines[:1]
    written = [(line, style) for text, style in lines for line in text.splitlines() if line.strip()]
    if not written:
        return [], top
    middle = left + width / 2
    items = [
        Text(
            middle,
            top + index * FOOTER_LINE + FOOTER_SIZE,
            text,
            FOOTER_SIZE,
            Anchor.CENTRE,
            style,
        )
        for index, (text, style) in enumerate(written)
    ]
    return items, items[-1].y + FOOTER_SIZE * DESCENT + PARAGRAPH_SIZE * DESCENT


MARKUP_PADDING = 0.5
"""LilyPond's own ``markup-markup-spacing.padding`` between two paragraphs, in staff spaces."""

PARAGRAPH_INDENT = 2.5
"""How far the first line of a justified paragraph is indented, in staff spaces."""


def _broken(
    text: str,
    width: float,
    indent: float = 0.0,
    measure: Callable[[str, float], float] | None = None,
) -> list[tuple[str, bool, bool]]:
    """Words set in lines no wider than ``width``, the first ``indent`` narrower.

    Each comes with whether it begins the paragraph, and whether it ends a line of the text
    (which a justified paragraph does not spread).
    """
    lines: list[tuple[str, bool, bool]] = []
    for written in text.split("\n"):
        line = ""
        room = width - (indent if not lines else 0.0)
        for word in written.split():
            longer = f"{line} {word}" if line else word
            wide = (
                measure(longer, PARAGRAPH_SIZE)
                if measure
                else text_width(longer) * PARAGRAPH_SIZE / TEXT_SIZE
            )
            if line and wide > room:
                lines.append((line, not lines, False))
                longer, room = word, width
            line = longer
        lines.append((line, not lines, True))
    return lines


_WORD_STEP = 0.5
"""How far a word that a slur crosses is moved at a time, in staff spaces."""

_WORD_MOST = 4.0
"""The furthest a word is moved to clear a slur."""

_CURVE_MOST = 4.0
"""The furthest a curve's controls may move to clear a mark."""


def _clear_words(lines: list[Drawn]) -> None:
    """Move the words a slur runs through to the nearest height where it does not.

    Slurs are drawn after the words, which could not know where they would go. A word is moved
    away from its staff first (the slur arches over it) and only to where it meets no ink.
    """
    for line in lines:
        curves = [item for item in line.items if isinstance(item, Curve)]
        if not curves:
            continue
        points = [point for curve in curves for point in along(curve)]
        for index, item in enumerate(line.items):
            if isinstance(item, Text):
                _clear_word(line, index, item, points)
                moved = line.items[index]
                if isinstance(moved, Text) and moved.y != item.y:
                    _carry_tuplet_number(line, item, moved.y - item.y)


def _carry_tuplet_number(line: Drawn, word: Text, rise: float) -> None:
    """Move a tuplet's numeral with the *sim.* beside it, so the two stay one mark."""
    for place, other in enumerate(line.items):
        if (
            isinstance(other, Glyph)
            and other.name.startswith("tuplet")
            and other.event_id == word.event_id
            and other.y == word.y
            and other.x < word.x
        ):
            line.items[place] = replace(other, y=other.y + rise)


def _clear_slur_marks(lines: list[Drawn], settled: Collection[int] = frozenset()) -> None:
    """Bend slurs and ties away from accidentals and ornaments inside their span.

    Those of the ids ``settled`` have found their way round them already.
    """
    tile = 16.0
    for line in lines:
        marks = [
            box
            for item in line.items
            if isinstance(item, Glyph)
            and (item.name.startswith("accidental") or item.name.startswith("ornament"))
            if (box := ink_box(item)) is not None
        ]
        if not marks:
            continue
        marked: dict[int, list[tuple[float, float, float, float]]] = {}
        for box in marks:
            for place in range(int(box[0] // tile), int(box[1] // tile) + 1):
                marked.setdefault(place, []).append(box)
        for index, item in enumerate(line.items):
            if not isinstance(item, Curve) or id(item) in settled:
                continue
            # As it is; and if that cannot clear a mark hanging by one of its ends, diving
            # steeper there, as LilyPond's slur does under an accidental near its start.
            for shape, samples in ((item, _COARSE_SAMPLES), (_dived(item), _CLEAR_SAMPLES)):
                cleared = _pushed_clear(shape, marked, tile, samples)
                if cleared is not None:
                    line.items[index] = cleared
                    break


def _pushed_clear(
    curve: Curve,
    marked: dict[int, list[tuple[float, float, float, float]]],
    tile: float,
    samples: int,
) -> Curve | None:
    """``curve`` bowed out by the least amount that keeps it off every box of ``marked``.

    None if no bow within the limit clears them. ``marked`` holds the boxes by the ``tile``
    columns of x they stand in; the curve is tested at ``samples`` points.
    """
    direction = bulge(curve)
    for _ in range(int(_CURVE_MOST / _WORD_STEP) + 1):
        points = along(curve, samples)
        left = min(point[0] for point in points) - 0.05
        right = max(point[0] for point in points) + 0.05
        nearby = (
            box
            for place in range(int(left // tile), int(right // tile) + 1)
            for box in marked.get(place, ())
            if box[1] + 0.05 > left and box[0] - 0.05 < right
        )
        if not any(_touches(box, 0.05, points) for box in nearby):
            return curve
        curve = replace(
            curve,
            control1=(curve.control1[0], curve.control1[1] + direction * _WORD_STEP),
            control2=(curve.control2[0], curve.control2[1] + direction * _WORD_STEP),
        )
    return None


def _dived(curve: Curve) -> Curve:
    """``curve`` with its controls drawn in toward its ends, so that it leaves them steeper."""
    span = curve.end[0] - curve.start[0]
    return replace(
        curve,
        control1=(curve.start[0] + span * _DIVE, curve.control1[1]),
        control2=(curve.end[0] - span * _DIVE, curve.control2[1]),
    )


_COARSE_SAMPLES = 14
"""Points of a slur tested against the marks near it, as a slur is first bowed out."""

_CLEAR_SAMPLES = 60
"""Points tested on a slur that dives: enough that no mark slips between two."""

_DIVE = 0.08
"""How far along a slur its controls stand when it must leave its ends steeply."""


_DIGIT_SAMPLES = 60  # points of a curve close enough that no digit slips between two
_DIGIT_STEP = 0.25
_DIGIT_MOST = 6.0


def _move_outside(lines: list[Drawn], settled: Collection[int] = frozenset()) -> None:
    """Move a fingering, accent or trill that a curve runs through to the far side of it.

    As LilyPond does: one with room inside a slur stays there. It is so already with those of
    the ids ``settled``.
    """
    for line in lines:
        marks = [
            index
            for index, item in enumerate(line.items)
            if isinstance(item, Glyph)
            and (item.name.startswith("fingering") or item.name in _OUTSIDE_SLUR)
        ]
        if not marks:
            continue
        curves = [c for c in line.items if isinstance(c, Curve) and id(c) not in settled]
        for curve in curves:
            points, away = along(curve, _DIGIT_SAMPLES), bulge(curve)
            # the nearest to its note first, so that what is stacked past it goes with it
            for index in sorted(marks, key=lambda at: away * _height(line.items[at])):
                if _runs_into(line.items[index], points):
                    _move_marks(line, marks, index, points, away)


def _height(mark: Primitive) -> float:
    assert isinstance(mark, Glyph)
    return mark.y


def _runs_into(mark: Primitive, points: list[tuple[float, float]]) -> bool:
    box = ink_box(mark)
    return box is not None and _touches(box, 0.05, points)


def _move_marks(
    line: Drawn, marks: list[int], index: int, points: list[tuple[float, float]], away: float
) -> None:
    """Move a mark, and those of its note stacked past it, to the far side of a curve."""
    met = line.items[index]
    assert isinstance(met, Glyph)
    stack = [
        other
        for other in marks
        if isinstance(found := line.items[other], Glyph)
        and found.event_id == met.event_id
        and (found.y - met.y) * away >= 0
    ]
    for step in range(1, int(_DIGIT_MOST / _DIGIT_STEP) + 1):
        shift = away * step * _DIGIT_STEP
        box = ink_box(met.moved(0.0, shift))
        if box is None or _touches(box, 0.1, points):
            continue
        near = min(points, key=lambda point: abs(point[0] - (box[0] + box[1]) / 2))
        if ((box[2] + box[3]) / 2 - near[1]) * away > 0:
            for other in stack:
                line.items[other] = line.items[other].moved(0.0, shift)
            return


def _clear_word(line: Drawn, index: int, item: Text, points: list[tuple[float, float]]) -> None:
    box = ink_box(item)
    if box is None or not _touches(box, 0.0, points):
        return
    group = (index, *line.word_lines.get(index, ()))
    group_boxes = [
        (ink, 0.0 if position == index else 0.05)
        for position in group
        if (ink := ink_box(line.items[position])) is not None
    ]
    others = [
        ink
        for position, other in enumerate(line.items)
        if position not in group and not isinstance(other, Curve)
        if (ink := ink_box(other))
    ]
    away = 1.0 if item.y < min(line.staff_tops, default=0.0) else -1.0
    if line.staff_tops and item.y > line.staff_tops[-1] + 2:
        away = 1.0  # under the last staff: further down
    elif line.staff_tops:
        nearest = min(line.staff_tops, key=lambda top: abs(top + 2 - item.y))
        away = -1.0 if item.y < nearest + 2 else 1.0
    for step in range(1, int(_WORD_MOST / _WORD_STEP) + 1):
        for sign in (away, -away):
            shift = sign * step * _WORD_STEP
            moved = [
                ((ink[0], ink[1], ink[2] + shift, ink[3] + shift), pad) for ink, pad in group_boxes
            ]
            if any(
                _touches(ink, pad, points) or any(_overlap(ink, other) for other in others)
                for ink, pad in moved
            ):
                continue
            for position in group:
                line.items[position] = line.items[position].moved(0.0, shift)
            return


def _touches(
    box: tuple[float, float, float, float], pad: float, points: Iterable[tuple[float, float]]
) -> bool:
    return any(
        box[0] - pad < x < box[1] + pad and box[2] - pad < y < box[3] + pad for x, y in points
    )


def _overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> bool:
    return a[1] > b[0] and a[0] < b[1] and a[3] > b[2] and a[2] < b[3]


def _slurs(analysis: Analysis, drawn: list[Drawn]) -> dict[int, Span]:
    """Draw every slur, in the program's own manner or as LilyPond does; LilyPond's by their ids."""
    spans = slur_spans(analysis, drawn)
    if analysis.manner.near:
        return set_slurs(analysis, drawn, spans)
    owned = [_by_event(line) for line in drawn]
    for span in spans:
        _slur(analysis, drawn, owned, span)
    return {}


def _by_event(line: Drawn) -> _Owned:
    """The signs and strokes of a line by the event they draw, in the order they were drawn."""
    found: _Owned = {}
    for item in line.items:
        if isinstance(item, Glyph | Line) and item.event_id is not None:
            found.setdefault(item.event_id, []).append(item)
    return found


def _nest_arcs(analysis: Analysis, drawn: list[Drawn], ties: set[int]) -> None:
    """Keep each slur outside the ties and shorter slurs of its voice. A tie stays put."""
    voice_of = {item.event.id: item.event.slur_voice or id(item.voice) for item in analysis.placed}
    for line in drawn:
        curves = [(at, item) for at, item in enumerate(line.items) if isinstance(item, Curve)]
        inner: dict[int, list[Curve]] = {}
        for at, curve in sorted(curves, key=lambda found: width(found[1])):
            done = inner.setdefault(voice_of.get(curve.event_id or 0, 0), [])
            done.append(curve if id(curve) in ties else outside(curve, done))
            line.items[at] = done[-1]


def _slur(analysis: Analysis, drawn: list[Drawn], owned: list[_Owned], span: Span) -> None:
    """One slur in the program's own manner, from the heads of one event to those of another.

    Each end stands at its own note, and the arc bows as far as the notes it passes over need.
    It sits on the head side (opposite the stems), from the outermost head of each end; across a
    line break it is drawn as two halves, like a tie. A slur from a grace note runs head to head
    below them, whichever way the stems point.
    """
    (first_line, starts), (last_line, ends) = span.source, span.landing
    event_id, last_id = span.ids
    below = span.below(analysis)
    pick = max if below else min
    start = pick(starts, key=lambda head: head.y)
    end = pick(ends, key=lambda head: head.y)
    centre_start, centre_end = (start.left + start.right) / 2, (end.left + end.right) / 2
    start_y, end_y = start.y, end.y
    # On the stems' side it starts and ends at their tips, or at the beam they reach.
    away = 1.0 if below else -1.0
    first_signs, last_signs = owned[first_line].get(event_id, ()), owned[last_line].get(last_id, ())
    first_stem = None if span.grace else _stem_tip(first_signs, start, below)
    last_stem = None if span.grace else _stem_tip(last_signs, end, below)
    if first_stem is not None:  # past the stem, and so past a fingering over the head
        centre_start = first_stem[0] + _STEM_ASIDE
        start_y = first_stem[1] - away * (_ARC_GAP - _STEM_GAP)
    if last_stem is not None:
        centre_end = last_stem[0]
        end_y = last_stem[1] - away * (_ARC_GAP - _STEM_GAP)
    start_y = _past_dots(first_signs, start_y, below)
    end_y = _past_dots(last_signs, end_y, below)
    if span.across and not span.side and end.y < start.y:  # it bows under
        below, start_y, end_y = True, start.y, end.y
    if first_line == last_line:
        line = drawn[first_line]
        over = [
            _reach(owned[number].get(each, ()), pick(heads, key=lambda head: head.y), below)
            for each, number, heads in span.passed
            if number == first_line
        ]
        arc = _arc(centre_start, centre_end, start_y, below, event_id, end_y)
        line.items.append(_over(arc, over, below))
        return
    for number in range(first_line, last_line + 1):  # a piece on every line it passes over
        line = drawn[number]
        left = centre_start if number == first_line else line.slurs[0]
        if number == last_line:
            left = min(left, centre_end - _BROKEN_REACH)
            right, y = centre_end, end_y
        else:
            right = line.slurs[1]
            y = start_y
        line.items.append(_arc(left, right, y, below, event_id))


type _Signs = Sequence[Glyph | Line]
"""The signs and the strokes that draw one event."""
type _Owned = dict[int, list[Glyph | Line]]
"""Those of a line of music, by the event."""

_BROKEN_REACH = 3.0
"""The least length of the piece of a slur on a line that it does not start on."""


def _reach(signs: _Signs, head: Head, below: bool) -> tuple[float, float]:
    """How far a note a slur passes over comes out on its side, as x and y."""
    stem = _stem_tip(signs, head, below)
    if stem is not None:
        return stem
    y = head.y + (_HEAD_HALF if below else -_HEAD_HALF)
    y = _past_dots(signs, y, below)
    return (head.left + head.right) / 2, y


def _over(arc: Curve, notes: Iterable[tuple[float, float]], below: bool) -> Curve:
    """The arc bowed further where it would otherwise run through a note it passes over."""
    side = 1.0 if below else -1.0
    (left, first), (_, one), (_, two), (right, last) = (
        arc.start,
        arc.control1,
        arc.control2,
        arc.end,
    )
    lift = 0.0
    for x, y in notes:
        along_it = (x - left) / (right - left) if right > left else 0.0  # thirds keep x even
        if not 0.1 < along_it < 0.9:  # by an end, which already stands clear of its own note
            continue
        rest = 1.0 - along_it
        here = rest**3 * first + 3 * rest**2 * along_it * one
        here += 3 * rest * along_it**2 * two + along_it**3 * last
        short = side * (y - here) + _ARC_CLEAR
        lift = max(lift, short / (3 * rest * along_it))
    lift = side * min(lift, _CURVE_MOST)
    return replace(
        arc,
        control1=(arc.control1[0], one + lift),
        control2=(arc.control2[0], two + lift),
    )


def _stem_tip(signs: _Signs, head: Head, below: bool) -> tuple[float, float] | None:
    """The end of the stem standing on a slur's side of a head, as x and y; None if none does.

    ``signs`` are those of the head's note.
    """
    if head.stem != (-1 if below else 1):
        return None
    for item in signs:
        if (
            isinstance(item, Line)
            and item.x1 == item.x2
            and abs(item.width - _STEM_WIDTH) < 1e-9
            and head.left - _STEM_WIDTH <= item.x1 <= head.right + _STEM_WIDTH
        ):
            return item.x1, (max if below else min)(item.y1, item.y2)
    return None


def _past_dots(signs: _Signs, y: float, below: bool) -> float:
    """The height a slur is measured from: past the dot or dash by the head, if one is there.

    ``signs`` are those of its note.

    LilyPond keeps staccato and tenuto inside a slur, so the arc ends clear of them.
    """
    side = 1.0 if below else -1.0
    for item in signs:
        if not isinstance(item, Glyph):
            continue
        if item.name not in _INSIDE_SLUR[below] or (box := ink_box(item)) is None:
            continue
        clear = (box[3] if below else box[2]) - side * (_ARC_GAP - _DOT_GAP)
        y = max(y, clear) if below else min(y, clear)
    return y


def _arc(
    left: float,
    right: float,
    y: float,
    below: bool,
    event_id: int,
    end_y: float | None = None,
) -> Curve:
    """A slur from ``left`` to ``right``: higher the longer it is, clear of the heads.

    ``end_y`` is the height of the note it ends on, where that differs from where it starts.
    """
    side = 1.0 if below else -1.0
    base = y + side * _ARC_GAP
    last = base if end_y is None else end_y + side * _ARC_GAP
    height = min(0.7 + 0.08 * max(right - left, 0.0), 2.4)
    third = (right - left) / 3
    slope = (last - base) / 3
    first_lift = base + slope + side * height
    last_lift = last - slope + side * height
    return Curve(
        (left, base),
        (left + third, first_lift),
        (right - third, last_lift),
        (right, last),
        TIE_THICKNESS,
        event_id,
    )


def _counted(lines: Drawn, items: Iterable[Primitive]) -> Iterator[Primitive]:
    """The items of a drawn line that count for where it stands, as LilyPond counts them.

    Words that take no room are left out, wherever they are written.

    A beam that crosses two staves is placed after the staves are, so LilyPond leaves it, its
    stems and the fingerings, marks and words on its notes out of the line's skyline: the line
    stands as if they were not there, and they may reach past its ink. The heads keep their
    staves' places and count.
    """
    for index, item in enumerate(items):
        if index in lines.roomless:
            continue
        if item.event_id is not None and item.event_id in lines.cross_staff:
            if isinstance(item, Polygon | Text):
                continue
            if isinstance(item, Line) and item.x1 == item.x2:
                continue
            if isinstance(item, Glyph) and item.name.startswith(("fingering", "artic")):
                continue
        yield item


def _extent(items: Iterable[Primitive]) -> tuple[float, float]:
    """The top and the bottom of what a list of primitives draws."""
    top, bottom = float("inf"), float("-inf")
    for item in items:
        for y in _ys(item):
            top, bottom = min(top, y), max(bottom, y)
    return (top, bottom) if top <= bottom else (0.0, 0.0)


def _ys(item: Primitive) -> tuple[float, ...]:
    if isinstance(item, Glyph):  # measured as LilyPond measures it, so a Y-offset lands alike
        box = metrics.layout_box(item.name)
        return (item.y + box.top * item.scale, item.y + box.bottom * item.scale)
    if isinstance(item, Line):
        return (item.y1, item.y2)
    if isinstance(item, Polygon):
        return tuple(y for _, y in item.points)
    if isinstance(item, Curve):
        return (item.start[1], item.control1[1], item.end[1])
    if isinstance(item, Picture):
        return (item.y, item.y + item.height)
    return (item.y - item.size * 0.8, item.y + item.size * 0.25)
