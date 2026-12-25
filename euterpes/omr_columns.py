"""A bar that does not come out whole, timed by those of its voices that do.

One note missed, or one length misread, and a bar's voices no longer fill it together. The others
are none the worse for it: a staff or a voice that fills the bar by itself says when each of its
columns begins, and what stands in a column begins with it, whatever was read before. The notes
between two columns are placed from the left: each begins when the one before it ends, under its
beam or, with none, in its voice.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction
from itertools import product

from euterpes.core.reading.lanes import Placed, deal
from euterpes.core.reading.notes import Chord
from euterpes.core.reading.timing import is_whole_rest
from euterpes.omr_timing import Place, TimedBar, TimedChord

Voice = tuple[int, tuple[TimedChord, ...]]
"""A voice of a bar, with the staff it is on."""
Voices = tuple[Voice, ...]
"""Voices that fill a bar together."""

TOGETHER = 0.5
"""How near one another chords stand that begin together, in staff spaces."""
ASIDE = 2.1
"""How far a second or another voice moves a chord aside in its column at most."""


@dataclass(frozen=True, slots=True)
class Loose:
    """A chord, or a rest, of a voice that does not fill its bar.

    Attributes:
        chord: The chord as it is seen on the page.
        voice: The voice it was read in, one number for each voice of the bar.
        places: Where its notes are.
        tuplet: The number of the tuplet it is in, of those that have all of their notes; else -1.
        seen: Whether it is known to stand there; else its voice alone tells when it begins.
    """

    chord: Chord
    voice: int
    places: tuple[Place, ...]
    tuplet: int = -1
    seen: bool = True


@dataclass(slots=True)
class _Columns:
    """The columns of a bar as far as they are timed, and the chords placed by them.

    Attributes:
        length: How long the bar is.
        space: The staff space.
        known: Where each column stands, and when it begins.
        placed: The loose chords timed so far, from the left, each with its place among them.
    """

    length: Fraction
    space: float
    known: list[tuple[float, Fraction]] = field(default_factory=list)
    placed: list[tuple[Loose, Placed]] = field(default_factory=list)

    def place(self, number: int, loose: Loose) -> None:
        """Time the next chord from the left.

        One before it in its voice that sounds on beside it with its dots, and not without them,
        has none: what was read as such is a staccato's, or dirt.
        """
        onset = self._begins(loose)
        for at, (other, placed) in enumerate(self.placed):
            plain = replace(placed, chord=replace(placed.chord, dots=0))
            if _in_one_voice(loose, other) and plain.end <= onset < placed.end:
                self.placed[at] = other, plain
        self.placed.append((loose, Placed(number, loose.chord, onset)))
        self.known.append((loose.chord.x, onset))

    def _begins(self, loose: Loose) -> Fraction:
        """When a chord begins: with its column, or as the chord before it ends.

        In a tuplet, notes that begin apart by the third of a quaver all but share a column: there
        each of them follows the one before it.
        """
        chord = loose.chord
        same = _in_one_tuplet if loose.seen else _read_as_one_voice
        told = self._end_before(loose, same)
        if told is not None and told < self.length:
            return told
        away, onset = min((abs(x - chord.x), onset) for x, onset in self.known)
        if away <= TOGETHER * self.space:
            return onset
        before = max((onset for x, onset in self.known if x < chord.x), default=Fraction(0))
        after = min((onset for x, onset in self.known if x > chord.x), default=self.length)
        beside = {onset for x, onset in self.known if abs(x - chord.x) <= ASIDE * self.space}
        for same in (_under_one_beam, _of_one_direction, _read_as_one_voice):
            end = self._end_before(loose, same)
            if end is not None and (before <= end < after or end in beside):
                return end
        end = self._end_before(loose, _in_one_voice, dotted=False)
        if end is not None and before < end < after:
            return end
        if before < after - chord.length:
            return after - chord.length  # it leads to the next column
        if away <= ASIDE * self.space:
            return onset
        return (before + after) / 2

    def _end_before(
        self, loose: Loose, same: Callable[[Loose, Loose], bool], *, dotted: bool = True
    ) -> Fraction | None:
        """When the last chord before one ends that goes with it; without its dots, if so asked."""
        for other, placed in reversed(self.placed):
            if same(loose, other):
                chord = placed.chord if dotted else replace(placed.chord, dots=0)
                return placed.onset + chord.length
        return None


def _in_one_tuplet(one: Loose, other: Loose) -> bool:
    return one.tuplet == other.tuplet >= 0


def _under_one_beam(one: Loose, other: Loose) -> bool:
    if other.chord.rest is not None and _read_as_one_voice(one, other):
        return True  # a beam passes over the rests between its notes
    return one.chord.group == other.chord.group >= 0


def _of_one_direction(one: Loose, other: Loose) -> bool:
    return one.chord.staff == other.chord.staff and one.chord.stem == other.chord.stem != 0


def _read_as_one_voice(one: Loose, other: Loose) -> bool:
    return one.voice == other.voice


def _in_one_voice(one: Loose, other: Loose) -> bool:
    return _read_as_one_voice(one, other) and _of_one_direction(one, other)


def by_columns(
    sure: Iterable[Voices], loose: Sequence[Loose], length: Fraction, space: float
) -> TimedBar | None:
    """A bar with the voices that fill it, and the others timed by their columns.

    Args:
        sure: Voices that fill the bar, those together that were timed together, the surest first.
            Of those that do not agree the ones that most others bear out are taken; the rest are
            loose as well.
        loose: The chords of all other voices.
        length: How long the bar is.
        space: The staff space.
    """
    voices, apart = _agreed(list(sure), space)
    left = list(loose)
    for number, (staff, voice) in enumerate(apart, 1):
        for each in voice:
            chord = replace(each.chord, staff=staff)
            left.append(Loose(chord, -number, each.places, seen=each.seen))
    columns = _Columns(length, space)
    columns.known = [
        (each.chord.x, each.onset)
        for _staff, voice in voices
        for each in voice
        if each.seen and not _is_empty_bar(each.chord, length)
    ]
    if not columns.known:
        return None
    for at in sorted(range(len(left)), key=lambda at: left[at].chord.x):
        if _is_empty_bar(left[at].chord, length):
            whole = TimedChord(left[at].places, Fraction(0), length, left[at].chord)
            voices.append((left[at].chord.staff, (whole,)))
        else:
            columns.place(at, left[at])
    staves: dict[int, list[Placed]] = defaultdict(list)
    for of, placed in columns.placed:
        staves[of.chord.staff].append(placed)
    for staff, own_placed in staves.items():
        for lane in deal(own_placed):
            timed = [
                TimedChord(
                    left[each.number].places,
                    each.onset,
                    min(each.chord.length, length - each.onset),
                    each.chord,
                )
                for each in lane
            ]
            voices.append((staff, tuple(timed)))
    return TimedBar(tuple(sorted(voices, key=lambda voice: voice[0])))


def _agreed(sure: Sequence[Voices], space: float) -> tuple[list[Voice], list[Voice]]:
    """The voices that agree, begun with those that most others agree with; and all the others."""
    agree = [
        [
            all(
                _agree(each, other, space)
                for (_, voice), (_, beside) in product(one, two)
                for each, other in product(voice, beside)
            )
            for two in sure
        ]
        for one in sure
    ]
    taken: list[int] = []
    for number in sorted(range(len(sure)), key=lambda number: -sum(agree[number])):
        if all(agree[number][other] for other in taken):
            taken.append(number)
    voices = [voice for number in taken for voice in sure[number]]
    apart = [voice for number, own in enumerate(sure) if number not in taken for voice in own]
    return voices, apart


def _is_empty_bar(chord: Chord, length: Fraction) -> bool:
    """Whether the chord is the rest of a whole bar, which stands in the middle of it."""
    return chord.rest is not None and (is_whole_rest(chord) or chord.length == length)


def _agree(one: TimedChord, other: TimedChord, space: float) -> bool:
    """Whether two chords are timed as they stand: together, or one after the other.

    A tuplet's note all but shares the column of one that begins a little before or after it.
    """
    if is_whole_rest(one.chord) or is_whole_rest(other.chord) or not (one.seen and other.seen):
        return True
    apart = (one.chord.x - other.chord.x) / space
    if abs(apart) <= TOGETHER:
        between = abs(one.onset - other.onset)
        return not between or (
            one.chord.ratio != other.chord.ratio and 2 * between < min(one.length, other.length)
        )
    if abs(apart) <= ASIDE:
        return one.onset == other.onset or (one.onset > other.onset) == (apart > 0)
    return one.onset != other.onset and (one.onset > other.onset) == (apart > 0)
