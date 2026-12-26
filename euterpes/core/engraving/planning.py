"""Cutting the bars into lines of music and placing every column along its line."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from fractions import Fraction

from euterpes.core.engraving.analysis import (
    BARLINE_WIDTHS,
    Analysis,
    Column,
)
from euterpes.core.engraving.options import LayoutOptions, Spacing
from euterpes.core.engraving.prefatory import (
    BAR_AFTER_PADDING,
    LINE_START_PADDING,
    Signs,
    changed,
    opening,
)
from euterpes.core.model import Bar, Barline, Score

BAR_PADDING = 1.0
"""The room between a bar line and the first note head after it."""

BARLINE_GAP = 0.9
"""The least room between the last note of a bar and its bar line."""

CLOSING_CLEF = 0.45, 0.7
"""The room before a clef that ends a bar, after the bar's last note, and between it and the bar
line: as LilyPond leaves them."""

CLOSING_ROOM = 0.8
"""The room beside such a clef at constant speed, with the gap two columns keep there."""

STRETCH_LIMIT = 0.6
"""The last line is stretched to the full width only if it is fuller than this."""

CLOSING_BAR = 9.0
"""The width of the last bar of a piece, one chord after a repeat sign, at natural spacing:
the median of 33 such bars in Hanon's edition, from the bar line to the next."""

COLUMN_GAP = 0.4
"""At constant speed, the least free room between two neighbouring columns."""

_TIE_CLEAR = 0.16
"""Between a tie that a line break cuts and what opens the line, or the bar line that ends it."""
_PAST_THE_END = 0.6
"""How far a tie or a slur that goes on reaches past the end of its line, in the house's manner."""

_AT_LINE_END = {
    Barline.REPEAT_START: Barline.NORMAL,
    Barline.REPEAT_END_START: Barline.REPEAT_END,
    Barline.REPEAT_END_START_THICK: Barline.REPEAT_END,
}
"""What a repeat sign that opens a repeat is at the end of a line: its opening half goes to
the start of the next, after the clef and key, as LilyPond splits ``.|:`` and ``:|.|:``."""


def at_line_end(barline: Barline) -> Barline:
    """The bar line drawn where a line ends: a repeat sign keeps its closing half only."""
    return _AT_LINE_END.get(barline, barline)


def opens_repeat(score: Score, index: int) -> bool:
    """Whether a line beginning with bar ``index`` begins with the opening half of a repeat."""
    if index == 0:
        return score.opens_with_repeat
    return score.bars[index - 1].barline in _AT_LINE_END


@dataclass
class Plan:
    """One line of music, placed along x.

    Attributes:
        bars: The indices of its bars.
        prefix: The width of its clef, key signature and time signature.
        time_at_start: Whether it starts with a time signature.
        centres: The x of each column's note-head centre line, by onset.
        bar_starts: Where each bar begins, after the bar line before it, by bar index.
        barlines: Where each bar line begins, by the index of the bar it ends.
        right: Where the music of the line ends, with its last bar line.
        warning: The room after it for the key and the time the next line changes to.
        signs: Where the signs that open it stand.
        final_x: Where the cursor is at the end of the line.
    """

    bars: list[int]
    prefix: float
    time_at_start: bool
    centres: dict[Fraction, float] = field(default_factory=dict)
    bar_starts: dict[int, float] = field(default_factory=dict)
    openings: dict[int, float] = field(default_factory=dict)
    """Where the signs end that each bar opens with, by bar index: a rest of the whole bar stands
    midway from there to its bar line."""
    barlines: dict[int, float] = field(default_factory=dict)
    right: float = 0.0
    warning: float = 0.0
    signs: Signs = field(default_factory=Signs)
    final_x: float = 0.0

    @property
    def end(self) -> float:
        """Where the staves end."""
        return self.right + self.warning

    @property
    def ties(self) -> tuple[float, float]:
        """Where a tie from the line before begins, and where one to the next line ends."""
        if self.signs.near:
            return self.signs.last + _TIE_CLEAR, self.final_x - _TIE_CLEAR
        return self.prefix, self.final_x + _PAST_THE_END

    @property
    def slurs(self) -> tuple[float, float]:
        """Where a slur from the line before begins, and where one to the next line ends."""
        if self.signs.near:
            return self.signs.carried, self.final_x
        return self.prefix, self.final_x + _PAST_THE_END


SQUEEZE_LIMIT = 0.5
"""The least share of its room a column may keep when a lone bar is packed into a line."""
SQUEEZED_COLUMN = 1.35
"""The nearest two columns of a packed bar come: a note head and a little air, in staff spaces."""
HAND_BREAK_SQUEEZE = 0.75
r"""How close the bars of a line laid out by hand, up to its ``\break``, may come to stay one
line: this share of their natural room, and no less than the notes need."""


class Planner:
    """Lays bars out in lines, for one score and one set of options."""

    MIN_SPEED = 2.0
    """The least staff spaces a second may buy: a floor against crushed lines."""

    def __init__(
        self,
        analysis: Analysis,
        options: LayoutOptions,
        seconds_at: Callable[[Fraction], float] | None,
        indent: float | tuple[float, float] = 0.0,
    ) -> None:
        self._analysis = analysis
        self._score = analysis.score
        self._changes_cache: dict[tuple[int, bool], Signs] = {}
        self._options = options
        self._near = analysis.manner.near and not options.single_line
        """Whether the signs stand as LilyPond sets them. Not on the editing staff, whose signs
        stay in view as the music goes by."""
        self._indents = indent if isinstance(indent, tuple) else (indent, indent)
        """How much narrower the first line is, and the others: room for the names at their
        left, or what the file's ``indent`` and ``short-indent`` ask."""
        self._seconds_at = seconds_at
        self._time_changes = {change.position for change in self._score.times if change.printed}
        self._needs: dict[int, float] = {}
        self._speed: float | None = None

    def plans(self) -> list[Plan]:
        """The lines of music, each with its columns placed."""
        by_time = self._options.spacing is Spacing.CONSTANT_SPEED
        lines = self._break_by_time() if by_time else self._break_lines()
        plans = []
        for number, bars in enumerate(lines):
            plan = Plan(
                bars,
                self._prefix(bars[0]),
                self._time_starts(bars[0]),
                signs=self._opening(bars[0]),
            )
            edges = None if by_time else self._edges(bars)
            if by_time:
                self._place_by_time(plan, self._room(number))
            elif edges is not None:
                self._place_at_edges(plan, edges, self._room(number))
            else:
                last = number == len(lines) - 1
                self._place_engraved(plan, self._justify(plan, last, self._room(number)))
            plans.append(plan)
        return plans

    def _edges(self, bars: list[int]) -> tuple[float, ...] | None:
        r"""Where the file puts the bar lines of a line (``\euterpes-bars``), or None.

        Only a count that is the line's bars is followed: the line is then laid out as its
        author measured it, not justified. The single line of the editing staff keeps its own
        spacing.
        """
        if self._options.single_line:
            return None
        place = self._score.system_place(self._score.bars[bars[0]].start)
        if place is None or len(place.bar_edges) != len(bars):
            return None
        return place.bar_edges

    # Line breaking ------------------------------------------------------------------------

    def _room(self, line: int) -> float:
        """The width a line's music may fill: narrower by its indent.

        As LilyPond sets it, the first line carries the full instrument names and the others
        the short ones, if any, so the first has an indent of its own.
        """
        return self._options.width - self._indents[0 if line == 0 else 1]

    def _break_lines(self) -> list[list[int]]:
        r"""Fill lines with whole bars while they fit; a bar too wide stands alone.

        A pickup keeps the bar after it on its line, closer together if need be, as long as
        no two notes touch: alone, its note or two would be all the first line held. Lines the
        options count out come first, as they are, however full.

        Where the score breaks its lines by hand, the bars up to the next ``\break`` are one
        line as the author laid it out, packed closer if they fit so: wrapped, the last of them
        would stand alone, stretched across the page. A bar a ``\noBreak`` stands before
        never begins a line. With ``\autoBreaksOff`` no other begins one either, unless bars
        were written into the line until its notes would all but touch.
        """
        if self._options.single_line:
            return [[bar.index for bar in self._score.bars]]
        lines: list[list[int]] = []
        left = [bar.index for bar in self._score.bars]
        for count in self._options.lines:
            if not left:
                break
            if count > 0:
                lines.append(left[:count])
                left = left[count:]
        current: list[int] = []
        used = 0.0
        forced = self._forced_starts()
        held = {bar.index for bar in self._score.bars if bar.start in set(self._score.held)}
        for bar in (self._score.bars[index] for index in left):
            first = not current
            width = self._bar_width(bar, first=first)
            start = self._prefix(bar.index) + LINE_START_PADDING if first else 0.0
            room = self._room(len(lines)) - self._warning(bar.index)
            full = used + width > room and self._goes_down(current, bar, forced, room)
            if bar.index in held:  # \noBreak: it stays on the line, the line squeezed
                full = False
            if current and (full or bar.index in forced):
                lines.append(current)
                current, used = [], 0.0
                width = self._bar_width(bar, first=True)
                start = self._prefix(bar.index) + LINE_START_PADDING
            current.append(bar.index)
            used += start + width
        if current:
            lines.append(current)
        return lines

    def _goes_down(self, current: list[int], bar: Bar, forced: set[int], room: float) -> bool:
        """Whether a bar too much for a line begins the next one, and not packed into this."""
        if self._joins_pickup(current, bar, room):
            return False
        if current and self._laid_out(current, bar.index, forced, room):
            return False
        # The syllables of a line the file fixes may touch, as they may in print: its notes count.
        return not self._is_fixed(bar) or not self._fits(
            [*current, bar.index], room, -SQUEEZE_LIMIT
        )

    def _forced_starts(self) -> set[int]:
        r"""The bars a ``\break`` or ``\pageBreak`` begins a line with.

        Each is the first bar that starts at or after it.
        """
        starts = [bar.start for bar in self._score.bars]
        return {bisect_left(starts, at) for at in self._score.breaks} - {len(starts)}

    def _laid_out(self, current: list[int], bar: int, forced: set[int], room: float) -> bool:
        r"""Whether ``bar`` and the rest before the next ``\break`` fit on the line, packed.

        Only a score that breaks its lines by hand is held to them; its last bars run to the
        end of the score as to a break.
        """
        if not forced or bar in forced:
            return False
        ahead = [at for at in forced if at > bar]
        end = min(ahead) if ahead else len(self._score.bars)
        line = [*current, *range(bar, end)]
        if self._edges(line) is not None:
            return True  # its bar lines are given: laid out whatever its natural width
        return self._fits(line, room, HAND_BREAK_SQUEEZE)

    def _is_fixed(self, bar: Bar) -> bool:
        r"""Whether the file alone says if a bar begins a line, by ``\autoBreaksOff``."""
        return any(start <= bar.start < end for start, end in self._score.fixed_lines)

    def _fits(self, bars: list[int], room: float, squeeze: float) -> bool:
        """Whether bars fit on one line, their notes that much closer than they stand alone."""
        plan = Plan(bars, self._prefix(bars[0]), self._time_starts(bars[0]))
        return self._engraved_width(plan, squeeze) <= room

    def _is_pickup_line(self, bars: list[int]) -> bool:
        """Whether a line holds the pickup bar alone."""
        return bars == [0] and self._score.bars[0].number == 0

    def _joins_pickup(self, current: list[int], bar: Bar, room: float) -> bool:
        """Whether ``bar`` fits on the line of the pickup before it, at the least room."""
        if not self._is_pickup_line(current):
            return False
        together = Plan([0, bar.index], self._prefix(0), self._time_starts(0))
        return self._engraved_width(together, 0.0) <= room

    def _bar_width(self, bar: Bar, first: bool) -> float:
        """The natural width of a bar: what it needs at its natural spacing."""
        columns = self._analysis.columns[bar.index]
        prefix = self._prefix(bar.index) + LINE_START_PADDING if first else 0.0
        padding = LINE_START_PADDING if first else BAR_AFTER_PADDING
        lead = self._first(bar, padding, first=first) - prefix
        return lead + _gaps(columns, 1.0) + BARLINE_WIDTHS[bar.barline]

    # Widths of the signs at the start of a line or a bar ------------------------------------

    def _opening(self, bar_index: int) -> Signs:
        """Where the clefs, key signatures, time signature and repeat sign that start a line are."""
        start, with_time = self._score.bars[bar_index].start, self._time_starts(bar_index)
        repeat = opens_repeat(self._score, bar_index)
        return opening(self._score, start, with_time=with_time, repeat=repeat, near=self._near)

    def _prefix(self, bar_index: int) -> float:
        """The width of what starts a line: those signs, and a repeat sign after them."""
        return self._opening(bar_index).music

    def _first(self, bar: Bar, padding: float, *, first: bool) -> float:
        """How far its first column stands from where a bar starts, or from where its line does.

        ``padding`` is the room between a bar line, or the signs after it, and that column.
        """
        column = self._analysis.columns[bar.index][0]
        signs = self._opening(bar.index) if first else self._changes(bar)
        return signs.first(column, padding)

    def _opens(self, bar: Bar, *, first: bool) -> float:
        """How far the signs a bar opens with reach, from where it starts."""
        if not first:
            signs = self._changes(bar)
            return signs.last or signs.music
        signs = self._opening(bar.index)
        return signs.last - signs.music if signs.last else 0.0

    def _time_starts(self, bar_index: int) -> bool:
        if not self._score.time_signatures:
            return False
        return bar_index == 0 or self._score.bars[bar_index].start in self._time_changes

    def _changes(self, bar: Bar, ended: bool = False) -> Signs:
        """Where the signs stand that a bar starts with when it does not start a line."""
        known = self._changes_cache.get((bar.index, ended))
        if known is None:
            timed = self._score.time_signatures and bar.index > 0
            with_time = timed and bar.start in self._time_changes
            known = changed(
                self._score, bar.start, with_time=with_time, ended=ended, near=self._near
            )
            self._changes_cache[bar.index, ended] = known
        return known

    def _changes_width(self, bar: Bar) -> float:
        """The width of those signs."""
        return self._changes(bar).music

    def _warning(self, index: int) -> float:
        """The room of the new key and time after the last bar line of a line that a bar ends."""
        if index + 1 >= len(self._score.bars):
            return 0.0
        return self._changes(self._score.bars[index + 1], ended=True).end

    # Placing columns ----------------------------------------------------------------------

    def _justify(self, plan: Plan, last: bool, target: float) -> float:
        """The factor that stretches a line's spacing to the full ``target`` width."""
        if self._options.single_line:
            return 1.0
        natural = self._engraved_width(plan, 1.0)
        if natural > target:
            # A cadenza too wide, a pickup and its bar, or a line counted out too full.
            return self._squeezed(plan, target)
        if natural >= target or (last and natural < STRETCH_LIMIT * target):
            return 1.0
        if self._is_pickup_line(plan.bars):
            return 1.0  # a pickup with no room for its bar: as it is, not spread over the line
        low, high = 1.0, 64.0
        for _ in range(40):
            middle = (low + high) / 2
            if self._engraved_width(plan, middle) > target:
                high = middle
            else:
                low = middle
        return low

    def _squeezed(self, plan: Plan, target: float) -> float:
        """The factor that packs a line too wide into ``target``, no tighter than notes allow.

        Such a line is a lone bar too wide for any, a pickup kept with the bar after it, or a
        line whose bars the options counted out.
        """
        if self._engraved_width(plan, 0.0) >= target:
            return -self._tightest(plan, target)  # not even at the least room: tighter still
        low, high = 0.0, 1.0
        for _ in range(40):
            middle = (low + high) / 2
            if self._engraved_width(plan, middle) > target:
                high = middle
            else:
                low = middle
        return low

    def _tightest(self, plan: Plan, target: float) -> float:
        """How much of the least room each column keeps (0.5 to 1) for the bar to fit."""
        low, high = SQUEEZE_LIMIT, 1.0
        if self._engraved_width(plan, -low) > target:
            return low  # as tight as is allowed, and it still runs over
        for _ in range(40):
            middle = (low + high) / 2
            if self._engraved_width(plan, -middle) > target:
                high = middle
            else:
                low = middle
        return low

    def _engraved_width(self, plan: Plan, factor: float) -> float:
        width = 0.0
        for number, index in enumerate(plan.bars):
            bar = self._score.bars[index]
            columns = self._analysis.columns[index]
            lead = columns[0].lead
            padding = BAR_AFTER_PADDING if number else LINE_START_PADDING
            width += self._first(bar, padding, first=not number) - lead
            barline = at_line_end(bar.barline) if index == plan.bars[-1] else bar.barline
            content = lead + _gaps(columns, factor)
            width += content + self._closing_room(index, content, factor) + BARLINE_WIDTHS[barline]
        return width + self._warning(plan.bars[-1])

    def _closing_room(self, index: int, content: float, factor: float) -> float:
        """The room a closing bar takes beyond its notes' ``content``; 0 for any other bar.

        The last bar of a piece, one chord after a repeat sign, is as wide as Hanon's edition
        sets it, its chord in the middle: 9 spaces, the median of 33 such bars measured, or
        what its chord needs if more; less only on a line packed tighter than natural.
        """
        if not self._is_closing(index):
            return 0.0
        room = max(CLOSING_BAR - BAR_AFTER_PADDING - content, 0.0)
        return room * min(max(factor, 0.0), 1.0)

    def _is_closing(self, index: int) -> bool:
        """Whether a bar is a piece's closing bar: its last, one chord after a repeat sign."""
        bars = self._score.bars
        if index != len(bars) - 1 or index == 0 or len(self._analysis.columns[index]) != 1:
            return False
        return at_line_end(bars[index - 1].barline) is Barline.REPEAT_END

    def _place_engraved(self, plan: Plan, factor: float) -> None:
        x = plan.prefix
        for number, index in enumerate(plan.bars):
            bar = self._score.bars[index]
            columns = self._analysis.columns[index]
            plan.bar_starts[index] = x
            plan.openings[index] = x + self._opens(bar, first=not number)
            padding = BAR_AFTER_PADDING if number else LINE_START_PADDING
            x = (x if number else 0.0) + self._first(bar, padding, first=not number)
            for column, following in zip(columns, [*columns[1:], None], strict=True):
                plan.centres[column.onset] = x
                x += _gap(column, following, factor)
            content = columns[0].lead + _gaps(columns, factor)
            closing = self._closing_room(index, content, factor)
            if closing:  # the chord in the middle of its bar
                x += closing
                plan.centres[columns[0].onset] = max(
                    (plan.bar_starts[index] + x) / 2, plan.centres[columns[0].onset]
                )
            plan.barlines[index] = x
            x += BARLINE_WIDTHS[at_line_end(bar.barline) if index == plan.bars[-1] else bar.barline]
        plan.right = x
        plan.warning = self._warning(plan.bars[-1])
        plan.final_x = plan.barlines[plan.bars[-1]]

    def _place_at_edges(self, plan: Plan, edges: tuple[float, ...], room: float) -> None:
        r"""Place the columns so that each bar line begins where ``\euterpes-bars`` puts it.

        The edges are in staff spaces from the left end of the line's staff lines, after the
        indent, as the file gives them; a line that would run past its room is scaled into it.
        Inside a bar the columns keep their natural proportions, stretched or packed to the
        bar's width, and no tighter than a lone bar too wide for a line is packed. A closing
        chord stands in the middle of its bar, as in the editions. Where ``\euterpes-places``
        says where the notes of a bar stand, they stand there. The key and the time that the next
        line changes to are said after the last bar line where the file leaves them room.
        """
        last = plan.bars[-1]
        end = BARLINE_WIDTHS[at_line_end(self._score.bars[last].barline)]
        plan.warning = self._warning(last)
        if room - end - edges[-1] < plan.warning / 2:  # the page has none there
            plan.warning = 0.0
        most = room - end - plan.warning
        scale = min(1.0, most / edges[-1]) if edges[-1] > 0 and most > 0 else 1.0
        x = plan.prefix
        for number, (index, given) in enumerate(zip(plan.bars, edges, strict=True)):
            edge = given * scale
            bar = self._score.bars[index]
            columns = self._analysis.columns[index]
            plan.bar_starts[index] = x
            plan.openings[index] = x + self._opens(bar, first=not number)
            x = (x if number else 0.0) + self._first(bar, BAR_PADDING, first=not number)
            factor = _factor_for(columns, edge - x)
            for column, following in zip(columns, [*columns[1:], None], strict=True):
                plan.centres[column.onset] = x
                x += _gap(column, following, factor)
            told = self._told_places(plan.bars, number)
            if told:
                for column, place in zip(columns, told, strict=True):
                    plan.centres[column.onset] = place * scale
            elif self._is_closing(index):  # the chord in the middle of its bar
                first = columns[0].onset
                plan.centres[first] = max((plan.bar_starts[index] + edge) / 2, plan.centres[first])
            plan.barlines[index] = edge
            x = edge + BARLINE_WIDTHS[at_line_end(bar.barline) if index == last else bar.barline]
        plan.right = plan.barlines[last] + end
        plan.final_x = plan.barlines[last]

    def _told_places(self, bars: list[int], number: int) -> tuple[float, ...]:
        r"""Where ``\euterpes-places`` puts the columns of a line's bar; none where it does not."""
        place = self._score.system_place(self._score.bars[bars[0]].start)
        if place is None or len(place.columns) != len(bars):
            return ()
        told = place.columns[number]
        left, right = place.bar_edges[number - 1] if number else 0.0, place.bar_edges[number]
        if len(told) != len(self._analysis.columns[bars[number]]):
            return ()
        return told if left < told[0] and told[-1] < right else ()

    # Constant speed ------------------------------------------------------------------------

    def _constant_speed(self) -> float:
        """The one speed of the whole piece: the nominal speed, or what its busiest bar needs.

        The speed is the same on every line, so the cursor never speeds up or slows down
        between lines of a piece at one tempo (PL2): this is the speed the single-line view
        already uses.
        """
        if self._speed is None:
            self._speed = max(
                self._options.speed,
                self.MIN_SPEED,
                *(self._need(bar.index) for bar in self._score.bars),
            )
        return self._speed

    def _break_by_time(self) -> list[list[int]]:
        """Fill lines with whole bars while they fit at the piece's one speed."""
        bars = [bar.index for bar in self._score.bars]
        if self._options.single_line:
            return [bars]
        speed = self._constant_speed()
        lines: list[list[int]] = []
        current: list[int] = []
        for index in bars:
            wide = self._time_width(current[0], index, speed) if current else 0.0
            if current and wide > self._room(len(lines)):  # no line without a bar, however narrow
                lines.append(current)
                current = []
            current.append(index)
        if current:
            lines.append(current)
        return lines

    def _need(self, index: int) -> float:
        """The speed at which no two columns of a bar touch, nor its last column the bar line.

        Dense bars ask for more staff spaces a second, so a piece holding one spreads out
        instead of crushing the bar's notes into the room a sparse bar would take.
        """
        if index not in self._needs:
            bar = self._score.bars[index]
            columns = self._analysis.columns[index]
            need = 0.0
            for column, following in zip(columns, [*columns[1:], None], strict=True):
                if following is None:
                    after = self._after(index)
                    room = column.tail + (COLUMN_GAP + after if after else BARLINE_GAP)
                    room += column.closing + CLOSING_ROOM if column.closing else 0.0
                    end = bar.end
                else:
                    room, end = column.tail + following.lead + COLUMN_GAP, following.onset
                seconds = self._seconds(end) - self._seconds(column.onset)
                if seconds > 0:
                    need = max(need, room / seconds)
            self._needs[index] = need
        return self._needs[index]

    def _after(self, index: int) -> float:
        """The room from a bar line to the time it stands for: the next bar's first head.

        The first note of a bar sits at the bar's own time, so its bar line, the signs a bar
        starts with and the note's own room to the left come before that time. A bar line takes
        no time, so it is given only the gap two notes keep, not the engraved padding. Zero
        after the last bar.
        """
        if index + 1 >= len(self._score.bars):
            return 0.0
        following = self._score.bars[index + 1]
        return (
            BARLINE_WIDTHS[self._score.bars[index].barline]
            + self._changes_width(following)
            + COLUMN_GAP
            + self._analysis.columns[following.index][0].lead
        )

    def _origin(self, index: int) -> float:
        """Where the first head of a line starting with this bar stands."""
        return self._prefix(index) + BAR_PADDING + self._analysis.columns[index][0].lead

    def _time_width(self, first: int, last: int, speed: float) -> float:
        """How wide a line from one bar to another is at a speed."""
        start, end = self._score.bars[first], self._score.bars[last]
        seconds = self._seconds(end.end) - self._seconds(start.start)
        width = self._origin(first) + speed * seconds + BARLINE_WIDTHS[end.barline]
        return width + self._warning(last)

    def _place_by_time(self, plan: Plan, target: float) -> None:
        """Place columns so that x grows with seconds at the piece's one speed.

        Every line uses the speed of :meth:`_constant_speed`, so the cursor's speed is the
        same on the last line as on the first; only a lone bar too long for any line is
        squeezed rather than cut off, the one place the speed may bend.
        """
        first = self._score.bars[plan.bars[0]]
        last = self._score.bars[plan.bars[-1]]
        origin = self._origin(first.index)
        seconds = self._seconds(last.end) - self._seconds(first.start)
        plan.warning = self._warning(last.index)
        room = target - origin - BARLINE_WIDTHS[at_line_end(last.barline)] - plan.warning
        room = max(room, 0.0)
        speed = self._constant_speed()
        if seconds > 0 and speed * seconds > room and not self._options.single_line:
            speed = max(room / seconds, self.MIN_SPEED)
        start_seconds = self._seconds(first.start)

        def x_of(position: Fraction) -> float:
            return origin + speed * (self._seconds(position) - start_seconds)

        for index in plan.bars:
            bar = self._score.bars[index]
            lead = self._analysis.columns[index][0].lead
            if index == first.index:
                plan.bar_starts[index] = x_of(bar.start) - BAR_PADDING - lead
            else:
                padding = COLUMN_GAP + self._changes_width(bar)
                plan.bar_starts[index] = x_of(bar.start) - padding - lead
            opens = plan.bar_starts[index]
            opens += 0.0 if index == first.index else self._changes_width(bar)
            plan.openings[index] = opens
            for column in self._analysis.columns[index]:
                plan.centres[column.onset] = x_of(column.onset)
            after = BARLINE_GAP if index == last.index else self._after(index)
            plan.barlines[index] = x_of(bar.end) - after
        plan.final_x = x_of(last.end)
        end = BARLINE_WIDTHS[at_line_end(last.barline)]
        plan.right = plan.barlines[last.index] + end
        if not plan.warning:
            plan.right = max(plan.final_x, plan.right)

    def _seconds(self, position: Fraction) -> float:
        assert self._seconds_at is not None
        return self._seconds_at(position)


def _gap(column: Column, following: Column | None, factor: float) -> float:
    """The distance from a column's centre line to the next one, or to the bar line."""
    if following is not None:
        least = column.tail + following.lead
    elif column.closing:
        least = column.tail + sum(CLOSING_CLEF) + column.closing
    else:
        least = column.tail + BARLINE_GAP
    if factor < 0:  # a bar packed tighter than the columns ask: -factor of their least room
        return max(least * -factor, min(least, SQUEEZED_COLUMN))
    return max(column.room * factor, least)


def _gaps(columns: Sequence[Column], factor: float) -> float:
    return sum(
        _gap(column, following, factor)
        for column, following in zip(columns, [*columns[1:], None], strict=True)
    )


def _factor_for(columns: Sequence[Column], target: float) -> float:
    """The factor at which the columns' gaps fill ``target``: first centre to bar line.

    Stretched past their natural room, or packed below their least as a lone bar too wide
    for a line is, and no tighter than that: then the notes run over the bar line.
    """
    if _gaps(columns, 0.0) > target:  # not even at the least room: a share of it
        low, high = SQUEEZE_LIMIT, 1.0
        if _gaps(columns, -low) > target:
            return -low
        for _ in range(40):
            middle = (low + high) / 2
            if _gaps(columns, -middle) > target:
                high = middle
            else:
                low = middle
        return -low
    low, high = 0.0, 64.0
    for _ in range(40):
        middle = (low + high) / 2
        if _gaps(columns, middle) > target:
            high = middle
        else:
            low = middle
    return low
