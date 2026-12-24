"""The time grid of a bar: when each column of its notes begins, over all the staves at once.

Notes that stand at one x across the staves of a system begin together, and time runs from left
to right. A voice is continuous: each of its notes begins when the one before it ends, on
whichever staff it is written. So the columns of a bar are timed from the left: the next column
begins when some note of the ones before it ends. Where several readings of a bar are possible,
the one that leaves the fewest voices broken is taken.
"""

from __future__ import annotations

import heapq
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import count, pairwise
from typing import NamedTuple

from euterpes.core.reading.notes import Chord

_TOGETHER = 0.3
"""Spaces: chords this near stand in one column, whatever their stems."""
_DISPLACED = 2.1
"""Spaces: how far a chord may be moved aside in its column, by a second or another voice."""
_TWICE_DISPLACED = 3.4
"""Spaces: how far, when it stands beside one already moved aside."""
_ASIDE_TWICE = 0.2
"""What it costs that a chord is so moved."""
_MOST_STEPS = 4000
"""How many partial readings of a bar are looked at before it is given up."""

STOPS = 1.0
"""What a voice that ends inside a bar with no rest printed costs a reading."""
ENTERS = 1.0
"""What a voice that begins inside a bar with no rest before it costs a reading."""
_ALONG = 0.5
"""What it costs that one more voice begins together with it."""
_SHARED_REST = 0.2
"""What it costs that a voice stops or enters by a rest printed once for it and another."""
_UNLED = 0.3
"""What it costs besides that no note ends where it begins."""
_FOLLOWING = 1
"""How many notes or beams after its first a voice may enter with, none leading to it; or it
enters with all it has to the end of the bar, a whole note at most: a line may have no bar line."""
_OTHER_STAFF = 0.5
_OTHER_STEM = 0.25
_OVERLAID = 0.3
_ACROSS_A_BEAM = 0.1
"""What it costs that a beam goes on after a note, stem the other way, that is not under it."""
SHORT_BAR = 2.0
"""What it costs that a bar ends before its metre says."""
CUT_BAR = 1.25
"""The same for a bar that may well do so: the first one, or one that a repeat sign cuts."""
GUESSED_BAR = 0.25
"""The same where no time signature is printed, and how long the bars are is a guess."""
_BACKWARD = 0.5
_TOUCHING = 0.3
"""What it costs that a chord touching the one before it begins later."""
_OVERLAPPING = 1.0
"""The same where their heads that touch are at one height, or one right over the other."""
_APART = 0.2
"""Spaces: two notes nearer than this touch."""
_UNLIKE = 2.7
"""How many times as wide one of two steps equal in time may be as the other."""


@dataclass(frozen=True, slots=True)
class Timed:
    """The times of a bar's chords.

    Attributes:
        onsets: When each chord begins, in the order the chords were given.
        end: When the bar ends.
        cost: How much the reading asks to be taken on trust: 0 when every voice is continuous
            from the bar's start to its end.
    """

    onsets: tuple[Fraction, ...]
    end: Fraction
    cost: float


class _State(NamedTuple):
    """A reading of a bar's chords up to one of them, its times counted in ticks.

    Tens of thousands are made for a dense bar: a tuple is made in a fraction of the time.
    """

    placed: tuple[int, ...]
    column: tuple[int, ...] = ()  # the chords that begin at the time reached
    ended: tuple[int, ...] = ()  # the chords that end at the time reached
    running: tuple[int, ...] = ()  # the chords that end later
    step: tuple[float, int] | None = None  # how wide and how long the last column was

    @property
    def now(self) -> int:
        return self.placed[-1] if self.placed else 0


@dataclass
class _Clock:
    """The search for the times of one bar's chords, taken from the left."""

    chords: Sequence[Chord]
    lengths: Sequence[int]
    limit: int
    whole: int
    """How long a whole note is."""
    space: float
    early: float = SHORT_BAR
    before: dict[int, int] = field(default_factory=dict)
    """For a chord under a beam, the one before it under that beam."""
    more: set[int] = field(default_factory=set)
    """The chords whose beam goes on to a later one."""
    runs: list[list[int]] = field(default_factory=list)
    """How long each chord lasts with the rest of its beam, and with the next few of its line."""
    stops: list[float] = field(default_factory=list)
    """What it costs that each chord's voice stops at its end."""

    def __post_init__(self) -> None:
        last: dict[int, int] = {}
        for k, chord in enumerate(self.chords):
            if chord.group < 0:
                continue
            if chord.group in last:
                self.before[k] = last[chord.group]
                self.more.add(last[chord.group])
            last[chord.group] = k
        self.runs = [self._runs(k) for k in range(len(self.chords))]
        self.stops = [STOPS if chord.rest is None else STOPS * 0.6 for chord in self.chords]

    def end(self, state: _State, k: int) -> int:
        return state.placed[k] + self.lengths[k]

    def options(self, state: _State) -> list[tuple[float, _State]]:
        """The ways to place the next chord, each with what it costs."""
        k = len(state.placed)
        chord = self.chords[k]
        if not state.placed:
            return self._begun(_State(()), k, 0, 0.0)
        width = chord.x - self.chords[state.column[0]].x
        nearest = min(abs(chord.x - self.chords[c].x) for c in state.column)
        found: list[tuple[float, _State]] = []
        if nearest <= _TOGETHER * self.space:
            return self._begun(state, k, state.now, 0.0)
        if width <= _DISPLACED * self.space:
            aside = any(self.chords[c].staff == chord.staff for c in state.column)
            found += self._begun(state, k, state.now, 0.0 if aside else 0.5)
        elif width <= _TWICE_DISPLACED * self.space and self._beside_one_aside(state, chord):
            found += self._begun(state, k, state.now, _ASIDE_TWICE)
        ends = {self.end(state, c) for c in state.running}
        led_to = self._led_to(state, k) - ends
        latest = self.limit - self.lengths[k]
        times = [(time, 0.0) for time in sorted(ends)[:4]] + [(t, _UNLED) for t in sorted(led_to)]
        if any(time <= latest for time, _ in times):
            done = self.settled(state) + self._touching(state, k)
            for time, unled in times:
                if time <= latest:
                    cost, moved = self._moved(state, time, width)
                    found += self._begun(moved, k, time, done + cost + unled)
        return found

    def _beside_one_aside(self, state: _State, chord: Chord) -> bool:
        """Whether a chord touches another of its staff that is in the column.

        Three or four voices of a staff may need three columns of heads.
        """
        return any(
            mate.staff == chord.staff
            and chord.x - mate.x - mate.sign.box.width < _APART * self.space
            for mate in (self.chords[c] for c in state.column)
        )

    def _touching(self, state: _State, k: int) -> float:
        """What it costs that a chord follows the column before it, when it touches one of it.

        Notes that follow one another stand apart; those that touch are moved aside. Only notes
        of two voices far apart in height may be so close for want of room.
        """
        chord = self.chords[k]
        apart = {
            c: chord.x - self.chords[c].x - self.chords[c].sign.box.width
            for c in state.column
            if self.chords[c].staff == chord.staff
        }
        touched = [self.chords[c] for c, gap in apart.items() if gap < _APART * self.space]
        if any(_side_by_side(mate, chord) for mate in touched):
            return _OVERLAPPING
        return _TOUCHING if touched else 0.0

    def _led_to(self, state: _State, k: int) -> set[int]:
        """When a voice that no note leads to may enter: so that it ends as another note ends.

        A voice may be silent, with nothing printed, until its first note. Those that follow
        may be its own: the chords of a waltz, on the second beat and the third over a bass.
        """
        if self.before.get(k) is not None:
            return set()
        ends = {self.end(state, c) for c in state.running} | {self.limit}
        latest = max(ends)
        return {
            end - long for end in ends for long in self.runs[k] if state.now < end - long < latest
        }

    def _runs(self, k: int) -> list[int]:
        """How long a chord lasts with the rest of its beam, the next few of its line, or all.

        A few are always said, and all when there are no more or they last a whole note at most.
        """
        first = self.chords[k]
        long = self.lengths[k]
        found: list[int] = []
        for j in range(k + 1, len(self.chords)):
            chord = self.chords[j]
            if chord.staff != first.staff or chord.stem != first.stem:
                continue
            if chord.group < 0 or chord.group != self.chords[k].group:
                found += [long] if len(found) <= _FOLLOWING else []
                k = j
            long += self.lengths[j]
        return [*found, long] if long <= self.whole or not found else found

    def _begun(self, state: _State, k: int, time: int, cost: float) -> list[tuple[float, _State]]:
        """The state with chord ``k`` begun at ``time``; none when it cannot begin then."""
        chord = self.chords[k]
        if time + self.lengths[k] > self.limit:
            return []
        for other in state.column:
            mate = self.chords[other]
            if chord.group >= 0 and mate.group == chord.group and mate.stem == chord.stem:
                return []
            if mate.staff == chord.staff and chord.stem != 0 and mate.stem == chord.stem:
                cost += _OVERLAID / 2
        for other in state.running:
            mate = self.chords[other]
            if other in state.column or mate.staff != chord.staff:
                continue
            cost += _OVERLAID if chord.stem != 0 and mate.stem == chord.stem else 0.0
        return [
            (
                cost,
                _State(
                    (*state.placed, time),
                    (*state.column, k),
                    state.ended,
                    (*state.running, k),
                    state.step,
                ),
            )
        ]

    def _moved(self, state: _State, time: int, width: float) -> tuple[float, _State]:
        """The state with the time moved on, and what is lost on the way."""
        cost = 0.0
        ended, running = [], []
        for k in state.running:
            end = self.end(state, k)
            if end > time:
                running.append(k)
            elif end == time:
                ended.append(k)
            else:
                cost += self.stops[k]
        step = (width, time - state.now)
        if state.step is not None and _backward(state.step, step):
            cost += _BACKWARD
        return cost, _State(state.placed, (), tuple(ended), tuple(running), step)

    def settled(self, state: _State) -> float:
        """What the breaks of the voices cost where the column stands.

        Each chord that begins there takes up the voice of one that ends there, the pairs that
        fit best first; those left over are voices that enter or stop.
        """
        if not state.column or state.now == 0:
            return 0.0
        pairs = sorted(
            (cost, earlier, later)
            for later in state.column
            for earlier in state.ended
            if (cost := self._link(state, earlier, later)) is not None
        )
        total = 0.0
        ends, starts = set(state.ended), set(state.column)
        for cost, earlier, later in pairs:
            if earlier in ends and later in starts:
                ends.discard(earlier)
                starts.discard(later)
                total += cost
        for k in ends:
            total += _SHARED_REST if self._at_a_rest(k, state.column) else self.stops[k]
        entering = 0
        for k in starts:
            if self._at_a_rest(k, state.ended):
                total += _SHARED_REST
            else:
                total += ENTERS if entering == 0 else _ALONG
                entering += 1
        return total

    def _at_a_rest(self, k: int, others: Sequence[int]) -> bool:
        """Whether one of the others is a rest on a chord's staff: it stands for both voices.

        Two voices that are silent together are given one rest, as if they were one.
        """
        return any(
            self.chords[other].rest is not None and self.chords[other].staff == self.chords[k].staff
            for other in others
            if other != k
        )

    def _beamed_before(self, state: _State, k: int) -> int | None:
        """The chord before ``k`` under its beam that began earlier."""
        earlier = self.before.get(k)
        while earlier is not None and state.placed[earlier] == state.placed[k]:
            earlier = self.before.get(earlier)
        return earlier

    def _link(self, state: _State, earlier: int, later: int) -> float | None:
        """What it costs that ``later`` follows ``earlier`` in one voice; None when it cannot."""
        one, two = self.chords[earlier], self.chords[later]
        before = self._beamed_before(state, later)
        if before == earlier:
            return 0.0
        strays = before is not None and one.rest is None
        if strays or (earlier in self.more and two.rest is None):
            # A beam goes on from its own notes, or from a rest under it. The one note it may
            # pass by is another line's, crossed as strings are, its stem the other way.
            crossed = one.stem * two.stem < 0 and one.staff == two.staff
            return _ACROSS_A_BEAM if crossed else None
        cost = _OTHER_STAFF if one.staff != two.staff else 0.0
        if one.stem * two.stem < 0:
            cost += _OTHER_STEM
        if before is not None or earlier in self.more:
            cost += 0.1
        return cost

    def finished(self, state: _State) -> tuple[float, int]:
        """What the end of the bar costs, and when it comes."""
        ends = [self.end(state, k) for k in state.running]
        last = max(ends, default=self.limit)
        cost = self.settled(state)
        cost += sum(self.stops[k] for k in state.running if self.end(state, k) < last)
        return cost + (self.early if last < self.limit else 0.0), last


def _place(chord: Chord) -> float:
    """Where a chord stands: a head set aside by a second is left of a stem that goes down."""
    if chord.stem >= 0 or len(chord.heads) < 2:
        return chord.x
    return max(chord.x, max(head.glyph.box.left for head in chord.heads))


def _side_by_side(one: Chord, other: Chord) -> bool:
    """Whether some heads of two chords are at one height, or one right over the other."""
    return any(abs(a.position - b.position) <= 2 for a in one.heads for b in other.heads)


def _backward(one: tuple[float, int], two: tuple[float, int]) -> bool:
    """Whether the longer in time of two columns side by side, or one as long, is far narrower."""
    one_is_long = one[1] > two[1] or (one[1] == two[1] and one[0] <= two[0])
    long, short = (one, two) if one_is_long else (two, one)
    return short[0] > _UNLIKE * long[0]


def timed(
    chords: Sequence[Chord],
    limit: Fraction,
    space: float,
    most: float = math.inf,
    early: float = SHORT_BAR,
) -> Timed | None:
    """When each chord of a bar begins, all its staves together; None when no reading fits.

    The bar lasts ``limit`` at most, and less when its notes all end sooner. The chords stand
    in any order; a rest of the whole bar should be left out. A reading that would cost
    ``most`` or more is not looked for; one that ends before ``limit`` costs ``early`` for that.
    """
    chords = [replace(chord, x=_place(chord)) for chord in chords]
    order = sorted(range(len(chords)), key=lambda k: (chords[k].x, chords[k].staff))
    lengths = [chords[k].length for k in order]
    parts = math.lcm(limit.denominator, *(length.denominator for length in lengths))
    clock = _Clock(
        [chords[k] for k in order],
        [int(length * parts) for length in lengths],
        int(limit * parts),
        parts,
        space,
        early,
    )
    ticket = count()
    waiting: list[tuple[float, int, int, _State | int]] = [(0.0, 0, next(ticket), _State(()))]
    last: dict[int, _State] = {}
    seen: set[object] = set()
    for _step in range(_MOST_STEPS):
        if not waiting:
            return None
        cost, _left, number, state = heapq.heappop(waiting)
        if cost >= most:
            return None
        if isinstance(state, int):
            onsets = [Fraction(0)] * len(order)
            for place, k in enumerate(order):
                onsets[k] = Fraction(last[number].placed[place], parts)
            return Timed(tuple(onsets), Fraction(state, parts), cost)
        done = len(state.placed)
        key = _key(clock, state)
        if key in seen:
            continue
        seen.add(key)
        if done == len(order):
            more, end = clock.finished(state)
            made = next(ticket)
            last[made] = state
            heapq.heappush(waiting, (cost + more, 0, made, end))
            continue
        for more, after in clock.options(state):
            heapq.heappush(waiting, (cost + more, -done, next(ticket), after))
    return None


def _key(clock: _Clock, state: _State) -> object:
    """What two readings must share for the rest of the bar to be the same for both."""
    return (
        len(state.placed),
        state.now,
        state.column,
        frozenset(state.ended),
        frozenset((k, state.placed[k]) for k in state.running),
    )


def agree(placed: Iterable[tuple[Chord, Fraction]], space: float) -> bool:
    """Whether times found staff by staff fit the page.

    Chords in one column begin together, those that begin together stand in one column, a
    chord that begins later stands farther to the right, and columns as far apart in time do not
    stand at very different distances.
    """
    columns: dict[Fraction, list[float]] = {}
    for chord, start in placed:
        columns.setdefault(start, []).append(chord.x)
    lefts = [min(columns[start]) for start in sorted(columns)]
    rights = [max(columns[start]) for start in sorted(columns)]
    if any(right - left > _DISPLACED * space for left, right in zip(lefts, rights, strict=True)):
        return False
    times = sorted(columns)
    steps = [
        (then - now, after - before)
        for now, then, before, after in zip(times, times[1:], lefts, lefts[1:], strict=False)
    ]
    if any(
        one[0] == two[0] and max(one[1], two[1]) > _UNLIKE * min(one[1], two[1])
        for one, two in pairwise(steps)
    ):
        return False
    return all(after - before > _TOGETHER * space for before, after in pairwise(lefts)) and all(
        right < after for right, after in zip(rights, lefts[2:], strict=False)
    )
