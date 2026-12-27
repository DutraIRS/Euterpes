r"""Which notes a beam joins where the file writes none: the beams of the metre.

How these rules were found. LilyPond 2.26.0 was run on thousands of short pieces with no beam
written, and it told which notes each beam it drew joins (``tools/probes/beaming.py``). The rules
here are the simplest that give those answers. Some hundreds of the pieces are kept with its
answers in ``tests/fixtures/lilypond/beaming.json``, and
``tests/core/engraving/test_beaming_measured.py`` holds this module to them. None of LilyPond's
source was read for it: what is here is what it does, seen from outside. Known to differ: the
last beam before ``\fine``, a ``\partial`` in the middle of a bar, and a ``beatStructure`` or
``beamExceptions`` that is not a list of the form the manual gives.

The beats. A metre is counted in the note of its lower number. Its beats hold one such note
each, or three where the upper number is a multiple of three greater than three (6/8, 9/8,
12/16, 6/4); 4/8, 5/8 and 8/8 have beats of their own (:data:`_BEATS`). A file changes the
length counted in with ``beatBase`` and the beats with ``beatStructure`` or ``\time 2,2,3 7/8``.
Beats shorter than the bar begin again when they have all gone by. The metre is that of the last
``\time``: numbers that are only shown (``timeSignatureFraction``) count nothing, and bars set
to another length (``measureLength``) keep its beats. In a bar longer than the metre, and in a
pickup longer than a bar, all of this begins again each time the metre's length has gone by.

Where a beam ends. A beam ends where a beat begins, and at each bar line. Some metres end
beams of short notes elsewhere (:data:`_EXCEPTIONS`, or the file's ``beamExceptions``): a rule
is for beams whose shortest note is no longer than its length, and says how many notes of that
length each beam of the bar holds. Of the rules a beam's shortest note is short enough for, the
one of the shortest length is followed, and then the beats count for nothing; after the beams it
lists there is no end before the bar line. So eighths in 4/4 go four and four, in 3/4 six; a
sixteenth among them puts the beam under the next rule, that of triplet eighths, which ends at
every quarter.

Note by note. The notes are taken in order, each at its place in the bar. A note at a place
where the open beam ends, by the shortest note it has so far, closes it and opens the next. A
note shorter than all before it closes the beam if a beam with so short a note ends at its
place; if not, it joins, and the beam is parted at each of its earlier notes that stands where
such a beam ends. A beam can only end where a note begins: a dotted note that sounds through a
beat hides it.

What ends a beam besides. A rest, a skip, a note with no flag, ``\noBeam``, a breath, a bar line
written inside a bar, and silence in the voice. Between ``\cadenzaOn`` and ``\cadenzaOff`` the
place in the bar stands still, so the notes there are beamed as that one place has it.

A beam left open. A beam still open where its voice ends is not drawn at all, unless it ends
where a beam of its notes may end, at a bar line or before a breath: three eighths that end a
piece in 4/4 keep their flags. A voice ends where it falls silent, unless others take its place
at that moment: one that comes in is enough for the first voice of the staff, the one a staff's
music in a row is in; any other needs two, as where it splits in two for a while. A voice
written beside another for some notes (``<< { } \\ { } >>``) ends with them.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from functools import lru_cache
from itertools import accumulate

from euterpes.core.bars import gone_by
from euterpes.core.model import (
    DEFAULT_TIME,
    BeamMark,
    BeatSettings,
    Event,
    Score,
    Staff,
    TimeSignature,
    Voice,
    change_at,
)

_Counts = tuple[int, ...]

_BEATS: dict[tuple[int, int], _Counts] = {(4, 8): (2, 2), (5, 8): (3, 2), (8, 8): (3, 3, 2)}
"""The beats of the metres that have their own, counted in the note of the lower number."""

_EXCEPTIONS: dict[tuple[int, int], tuple[tuple[Fraction, _Counts], ...]] = {
    (2, 2): ((Fraction(1, 32), (8,) * 4),),
    (3, 2): ((Fraction(1, 32), (8,) * 6),),
    (4, 2): ((Fraction(1, 16), (4,) * 8),),
    (3, 4): ((Fraction(1, 12), (3,) * 3), (Fraction(1, 8), (6,))),
    (4, 4): ((Fraction(1, 12), (3,) * 4), (Fraction(1, 8), (4, 4))),
    (6, 4): ((Fraction(1, 16), (4,) * 6),),
    (9, 4): ((Fraction(1, 32), (8,) * 9),),
    (12, 4): ((Fraction(1, 32), (8,) * 12),),
    (2, 8): ((Fraction(1, 8), (2,)),),
    (3, 8): ((Fraction(1, 8), (3,)),),
}
"""The metres whose beams do not all end with the beats: for beams whose shortest note is no
longer than a length, how many notes of that length each beam of the bar holds."""


@dataclass(frozen=True, slots=True)
class BeamRule:
    """Where the beams of a metre end.

    Attributes:
        metre: How long a bar of the metre is. Where the bar is longer, the rule begins again
            each time so much of it has gone by.
        cycle: How long the beats last together; they begin again after that.
        beats: Where in that stretch a beat begins.
        exceptions: For beams whose shortest note is no longer than a length, the places in the
            bar where they end instead, the shortest length first.
    """

    metre: Fraction
    cycle: Fraction
    beats: frozenset[Fraction]
    exceptions: tuple[tuple[Fraction, frozenset[Fraction]], ...] = ()

    def is_beat(self, place: Fraction) -> bool:
        """Whether a beat begins at a place in the bar."""
        if self.cycle <= 0:
            return place == 0
        return place % self.cycle in self.beats

    def ends(self, place: Fraction, shortest: Fraction) -> bool:
        """Whether a beam whose shortest note has this length ends at a place in the bar."""
        place %= self.metre
        if place == 0:
            return True
        for length, places in self.exceptions:
            if length >= shortest:
                return place in places
        return self.is_beat(place)


@lru_cache(maxsize=256)
def _rule(over: int, under: int, settings: BeatSettings) -> BeamRule:
    """The rule of a metre, with what the file sets of it."""
    beat = settings.beat or Fraction(1, under)
    counts = settings.structure or _BEATS.get((over, under)) or _beats(over)
    listed = settings.exceptions
    if listed is None:
        listed = _EXCEPTIONS.get((over, under), ())
    exceptions = sorted(
        ((length, _ends(length, groups)) for length, groups in listed), key=lambda each: each[0]
    )
    beats = _ends(beat, (0, *counts[:-1]))
    return BeamRule(Fraction(over, under), sum(counts) * beat, beats, tuple(exceptions))


def _beats(over: int) -> _Counts:
    """The beats of a metre that has none of its own: threes where its upper number has them."""
    return (3,) if over > 3 and over % 3 == 0 else (1,)


def _ends(length: Fraction, counts: _Counts) -> frozenset[Fraction]:
    """Where groups of so many notes of a length end, one after another."""
    return frozenset(length * count for count in accumulate(counts))


def metre_at(event: Event, score: Score) -> tuple[BeamRule, Fraction]:
    """The rule that beams are made by where an event stands, and its place in its bar."""
    time = _counted_time(score, event.onset)
    rule = _rule(time.numerator, time.denominator, _settings(event, score))
    return rule, place_in_bar(event, score)


def place_in_bar(event: Event, score: Score) -> Fraction:
    r"""How far into its bar an event begins, as the metre counts it.

    A pickup bar holds the end of a bar, and so does one that ``\partial`` begins late. No time
    of the bar passes between ``\cadenzaOn`` and ``\cadenzaOff``.
    """
    position = event.onset
    bar = score.bar_at(position)
    if bar is None:
        change = change_at(score.times, position)
        return (position - change.position) % change.time.bar_length
    gone = gone_by(score.bars, bar.index, score.time_at(bar.start).bar_length)
    return gone + position - bar.start - _untimed(score, bar.start, position)


def _untimed(score: Score, start: Fraction, end: Fraction) -> Fraction:
    """How much of a stretch no time of the bar passes in."""
    nothing = Fraction(0)
    return sum(
        (max(min(end, stop) - max(start, begin), nothing) for begin, stop in score.untimed), nothing
    )


def _counted_time(score: Score, position: Fraction) -> TimeSignature:
    """The metre whose beats are counted at a position: not one whose sign alone is printed."""
    times = score.times
    index = 0
    if len(times) > 1:
        index = max(bisect_right(times, position, key=lambda change: change.position) - 1, 0)
    while index > 0 and not times[index].counted:
        index -= 1
    return times[index].time if times[index].counted else DEFAULT_TIME


def _settings(event: Event, score: Score) -> BeatSettings:
    """What the file sets of the beats where an event stands: its voice's over the score's."""
    settings = BeatSettings()
    if score.beats:
        index = bisect_right(score.beats, event.onset, key=lambda each: each[0]) - 1
        if index >= 0:
            settings = score.beats[index][1]
    return settings.then(event.beats) if event.beats is not None else settings


@dataclass(frozen=True, slots=True)
class _Stem:
    """A note that may go under a beam, with the rule and the place it is beamed by."""

    event: Event
    rule: BeamRule
    place: Fraction
    bar: int


@dataclass(slots=True)
class _Beams:
    """The beams of a run of notes as they are made, note by note."""

    score: Score
    done: list[list[Event]] = field(default_factory=list)
    open: list[_Stem] = field(default_factory=list)
    shortest: Fraction = Fraction(0)

    def close(self) -> None:
        """End the beam that is open, if one is."""
        if self.open:
            self.done.append([stem.event for stem in self.open])
        self.open = []

    def leave(self) -> None:
        """End the open beam where no note follows it: it is not drawn if its voice ends there."""
        if len(self.open) > 1 and _lost(self.open[-1], self.shortest, self.score):
            self.open = []
        self.close()

    def take(self, stem: _Stem) -> None:
        """Join a note to the beam that is open, or end that one and begin another with it."""
        length = stem.event.length
        if self.open:
            if stem.bar != self.open[-1].bar or stem.rule.ends(stem.place, self.shortest):
                self.close()
            elif length < self.shortest:
                if stem.rule.ends(stem.place, length):
                    self.close()
                else:
                    self._part(length)
        self.shortest = min(self.shortest, length) if self.open else length
        self.open.append(stem)

    def _part(self, shortest: Fraction) -> None:
        """End the open beam wherever a beam with a note this short ends."""
        stems, self.open = self.open, []
        for stem in stems:
            if self.open and stem.rule.ends(stem.place, shortest):
                self.close()
            self.open.append(stem)


def by_the_metre(run: Sequence[Event], score: Score) -> list[list[Event]]:
    r"""The beams LilyPond gives notes that follow one another with no beam written by hand.

    Args:
        run: Notes of one voice, each shorter than a quarter, in order.
        score: The score they are in.

    Returns:
        The groups of notes joined; a group of one note is one left with its flag.
    """
    beams = _Beams(score)
    before: Event | None = None
    for event in run:
        if before is not None and before.end < event.onset:
            beams.leave()
        elif before is not None and _parted(before, event, score):
            beams.close()
        if event.beam is BeamMark.OFF:
            beams.close()
        else:
            rule, place = metre_at(event, score)
            bar = score.bar_at(event.onset)
            beams.take(_Stem(event, rule, place, -1 if bar is None else bar.index))
        before = event
    beams.leave()
    return beams.done


def _parted(before: Event, event: Event, score: Score) -> bool:
    """Whether a bar line or a breath between two notes ends a beam."""
    return event.onset in score.lines_at or "breathe" in before.articulations


def _lost(last: _Stem, shortest: Fraction, score: Score) -> bool:
    """Whether a beam left open after its last note is not drawn at all.

    That is so where its voice ends, unless the note ends before a breath, at a bar line or
    where a beam with so short a note ends by the metre.
    """
    note = last.event
    if "breathe" in note.articulations or note.end in score.lines_at:
        return False
    return not _group_ends(last, shortest, score) and _voice_ends(note, score)


def _group_ends(last: _Stem, shortest: Fraction, score: Score) -> bool:
    """Whether a beam may end where its last note does: at a new bar or the end of a group."""
    note = last.event
    bar = score.bar_at(note.onset)
    if bar is None or (note.end >= bar.end and bar.index + 1 < len(score.bars)):
        return True
    place = last.place + note.length - _untimed(score, note.onset, note.end)
    return place >= score.time_at(bar.start).bar_length or last.rule.ends(place, shortest)


def _voice_ends(note: Event, score: Score) -> bool:
    """Whether the voice of a note ends where the note does.

    It does not if it has anything there, a rest or a skip too, on whatever staff. Nor if it only
    steps aside: other voices of its staff come in at that moment, one for the staff's first
    voice, two for another.
    """
    home = _home(note, score)
    if home is None:
        return False
    staff, voice = home
    if _goes_on(note, voice, score):
        return False
    first = staff.voices[0]
    own = first is voice or (bool(first.events) and _of(first, 0, voice, note.slur_voice))
    return _come_in(staff, note, voice) < (1 if own else 2)


def _home(note: Event, score: Score) -> tuple[Staff, Voice] | None:
    """The staff and the voice that hold a note."""
    for staff in score.staves:
        for voice in staff.voices:
            index = _entry(voice, note.onset)
            while 0 <= index < len(voice.events) and voice.events[index].onset == note.onset:
                if voice.events[index].id == note.id:
                    return staff, voice
                index += 1
    return None


def _entry(voice: Voice, moment: Fraction) -> int:
    """The index of the first event of a voice that begins at a moment, or -1."""
    index = bisect_left(voice.events, moment, key=lambda event: event.onset)
    return index if index < len(voice.events) and voice.events[index].onset == moment else -1


def _of(other: Voice, index: int, voice: Voice, key: int) -> bool:
    """Whether an event of some voice is in a given voice, or in a part of it on another staff."""
    return other is voice or (key != 0 and other.events[index].slur_voice == key)


def _goes_on(note: Event, voice: Voice, score: Score) -> bool:
    """Whether a voice has something where a note of it ends."""
    for staff in score.staves:
        for other in staff.voices:
            index = _entry(other, note.end)
            if index >= 0 and _of(other, index, voice, note.slur_voice):
                return True
    return False


def _come_in(staff: Staff, note: Event, voice: Voice) -> int:
    """How many other voices of a staff begin where a note ends, having been silent before."""
    count = 0
    for other in staff.voices:
        index = _entry(other, note.end)
        if index < 0 or _of(other, index, voice, note.slur_voice):
            continue
        count += index == 0 or other.events[index - 1].end < note.end
    return count
