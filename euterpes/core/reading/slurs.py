"""The slurs of a score, each written between two notes of one voice."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from functools import partial

from euterpes.core.importers.partwise import Bar, Sounding
from euterpes.core.reading.curves import Joins


@dataclass(frozen=True, slots=True)
class _Place:
    """Where a note stands: its bar, its voice, when it begins in the piece, its place there."""

    bar: int
    voice: str
    time: Fraction
    index: int
    sound: Sounding

    @property
    def when(self) -> tuple[Fraction, int]:
        """What puts the notes of a voice in order: grace notes take no time."""
        return self.time, self.index


@dataclass(slots=True)
class _Line:
    """The slurs of a line of music.

    Attributes:
        slurs: The numbers of the chords each begins and ends at; None for an end on another line.
        loose: The chords that a level curve from the line before leads to, the last first: the
            rest of a tie or, when more of them come in than ties went out, of a slur.
        ties: How many ties go over the end of the line.
        sides: The side of its notes each slur is on, by the chord it begins at: 1 over them, -1
            under them, 0 for two that differ.
    """

    slurs: list[tuple[int | None, int | None]] = field(default_factory=list)
    loose: list[int] = field(default_factory=list)
    ties: int = 0
    sides: dict[int, int] = field(default_factory=dict)

    def ends(self, waiting: int, ties: int) -> list[int]:
        """The chords that slurs begun before end at, so many of them being open, and ties."""
        ends = [stop for start, stop in self.slurs if start is None and stop is not None]
        left = waiting - len(ends) - self.slurs.count((None, None))
        return ends + self.loose[: max(min(left, len(self.loose) - ties), 0)]

    def resumed(self, waiting: int, ties: int) -> list[int]:
        """The chords a tie comes to from nowhere: a second ending's, from before the first."""
        return [] if waiting or ties else self.loose


@dataclass
class Slurs:
    """The slurs of the lines read so far.

    Attributes:
        chords: How many chords those lines hold: a chord's number in the whole file is this
            plus its number in its line, from 1.
        found: What each line holds of them.
    """

    chords: int = 0
    found: list[_Line] = field(default_factory=list)

    def add_line(self, joins: Joins, chords: int) -> None:
        """Take in the slurs of a line of so many chords, numbered from 0 in it."""
        first = self.chords + 1
        line = _Line()
        self.found.append(line)
        line.slurs += [
            (None if start is None else first + start, None if stop is None else first + stop)
            for start, stop in joins.slurs
        ]
        for (start, _stop), side in zip(line.slurs, joins.sides, strict=False):
            if start is not None:
                line.sides[start] = side if line.sides.get(start, side) == side else 0
        line.loose += [first + chord for chord in sorted(joins.loose, reverse=True)]
        line.ties += len(joins.ties - set(joins.tied.values()))
        self.chords += chords

    def write(self, bars: Sequence[Bar]) -> None:
        """Mark the slurs on the notes of the bars.

        A slur of LilyPond begins and ends in one voice, and one left open keeps the later ones
        from being drawn. A printed one may lead to a note that was sorted into another voice:
        it then ends at the note of its own voice that is nearest in time, or begins at the
        nearest one of the voice it ends in.
        """
        notes = _Notes(bars)
        for chord in self._resumed():
            for place in notes.played(chord, chord):
                sound = place[0].sound
                sound.marks = tuple(sorted({*sound.marks, "repeat-tie"}))
        sides = {chord: side for line in self.found for chord, side in line.sides.items()}
        for start, stop in self._whole(notes):
            for first, last in notes.played(start, stop):
                one = first.voice == last.voice
                ends = (first, last) if one else notes.in_one_voice(first, last)
                if ends is not None:
                    ends[0].sound.slur_starts += 1
                    ends[0].sound.slur_side = sides.get(start, 0)
                    ends[1].sound.slur_stops += 1

    def _resumed(self) -> Iterator[int]:
        """The chords at the start of a line that a tie comes to with nothing open before it."""
        waiting = ties = 0
        for line in self.found:
            yield from line.resumed(waiting, ties)
            waiting = sum(1 for start, stop in line.slurs if start is not None and stop is None)
            waiting += line.slurs.count((None, None))
            ties = line.ties

    def _whole(self, notes: _Notes) -> Iterator[tuple[int, int]]:
        """The slurs, the two halves of one that a line's end cuts put together.

        The second half is on the next line, or past lines that the slur goes over whole.
        """
        waiting: list[int] = []
        ties = 0
        for line in [*self.found, _Line()]:
            for end in line.ends(len(waiting), ties):
                if waiting:
                    begun = min(waiting, key=partial(notes.apart, stop=end))
                    waiting.remove(begun)
                    yield begun, end
            over = len(waiting) - line.slurs.count((None, None))
            for left in waiting[: max(over, 0)]:  # its other half was not found: it ends here
                place = notes.by_chord.get(left)
                after = notes.line_end(place) if place is not None else None
                if after is not None:
                    yield left, after
            waiting = waiting[max(over, 0) :]
            ties = line.ties
            for start, stop in line.slurs:
                if start is not None and stop is not None:
                    yield start, stop
                elif start is not None:
                    waiting.append(start)


class _Notes:
    """The notes of a score by the number of their chord and by voice."""

    def __init__(self, bars: Sequence[Bar]) -> None:
        self.by_chord: dict[int, _Place] = {}
        self._again: dict[int, list[_Place]] = {}
        self._voices: dict[str, list[_Place]] = {}
        self._lines = [number for number, bar in enumerate(bars) if bar.new_line]
        begins = Fraction(0)
        for number, bar in enumerate(bars):
            ends = begins
            for name, sounds in bar.voices.items():
                now = begins
                for index, sound in enumerate(sounds):
                    place = _Place(number, name, now, index, sound)
                    now += sound.length
                    if sound.chord:
                        self.by_chord.setdefault(sound.chord, place)
                        self._again.setdefault(sound.chord, []).append(place)
                    if sound.pitches:
                        self._voices.setdefault(name, []).append(place)
                ends = max(ends, now)
            begins = ends

    def played(self, start: int, stop: int) -> list[tuple[_Place, _Place]]:
        """The notes a slur is between, each time they are played: a sign may repeat them."""
        first, last = self._again.get(start, []), self._again.get(stop, [])
        return list(zip(first, last, strict=False))

    def apart(self, start: int, stop: int) -> tuple[bool, bool, int]:
        """How little a note begun before looks like the start of a slur that ends at a note."""
        first, last = self.by_chord.get(start), self.by_chord.get(stop)
        if first is None or last is None:
            return True, True, start
        return first.sound.staff != last.sound.staff, first.voice != last.voice, start

    def line_end(self, place: _Place) -> int | None:
        """The last chord of a note's voice on its line, or the first of the next line."""
        next_line = next((bar for bar in self._lines if bar > place.bar), None)
        after = [each for each in self._voices.get(place.voice, []) if each.when > place.when]
        here = [each for each in after if next_line is None or each.bar < next_line]
        chosen = here[-1:] or after[:1]
        return chosen[0].sound.chord if chosen else None

    def in_one_voice(self, first: _Place, last: _Place) -> tuple[_Place, _Place] | None:
        """The ends of a slur between two voices, one of them moved to the other's voice.

        It stays in its bar if it can, or else goes to the next one, and as near in time as it
        can. Where either end would leave its bar, the slur begins where it is seen to begin.
        """
        ways = [
            (_moved(last, each, False), (first, each))
            for each in self._voices.get(first.voice, [])
            if each.when > first.when
        ]
        ways += [
            (_moved(first, each, True), (each, last))
            for each in self._voices.get(last.voice, [])
            if each.when < last.when
        ]
        return min(ways, key=lambda way: way[0])[1] if ways else None


def _moved(printed: _Place, other: _Place, start: bool) -> tuple[int, bool, Fraction]:
    """How far the end of a slur is moved: in bars, whether out of its bar at the start, in time."""
    bars = abs(other.bar - printed.bar)
    return bars, start and bars > 0, abs(other.time - printed.time)
