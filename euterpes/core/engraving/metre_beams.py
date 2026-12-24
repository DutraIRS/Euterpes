"""Beaming by the metre: which notes LilyPond joins when no beam is written by hand.

The rules are those of LilyPond 2.14 and later (``scm/auto-beam.scm``, the table in
``scm/time-signature-settings.scm`` and ``lily/auto-beam-engraver.cc``). A beam ends at the
places the shortest note under it asks for: a bar of 4/4 joins plain quavers by the half bar, but
once a semiquaver is among them the beam ends at every beat, and so does what was joined before it.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from itertools import accumulate, pairwise

from euterpes.core.bars import is_continuation
from euterpes.core.model import BeamMark, BeatSettings, Event, Score, TimeSignature

LONGEST = Fraction(1, 4)
"""What a beam's shortest note is taken to be before it has one: no beamed note is as long."""


@dataclass(frozen=True, slots=True)
class BeamRule:
    """Where beams end within a bar.

    Attributes:
        beat: The length the groups of ``structure`` are counted in (``beatBase``).
        structure: How many of them each beat of the bar holds (``beatStructure``).
        exceptions: For beams whose shortest note is no longer than a length, how many notes of
            that length each beam holds instead (``beamExceptions``), the shortest first.
    """

    beat: Fraction
    structure: tuple[Fraction, ...]
    exceptions: tuple[tuple[Fraction, tuple[int, ...]], ...] = ()

    def ends(self, position: Fraction, shortest: Fraction) -> bool:
        """Whether a beam whose shortest note is ``shortest`` must end at a place in the bar."""
        period = self.beat * sum(self.structure)
        within = position % period if period else Fraction(0)
        return within == 0 or within in self._ends_of(shortest)

    def is_beat(self, position: Fraction) -> bool:
        """Whether a beat starts at a place in the bar, or the bar ends there."""
        period = self.beat * sum(self.structure)
        within = position % period if period else Fraction(0)
        return within == 0 or within in {self.beat * at for at in accumulate(self.structure)}

    def _ends_of(self, shortest: Fraction) -> set[Fraction]:
        """The places in the bar where a beam of notes this short ends."""
        for length, groups in self.exceptions:
            if shortest <= length:
                return {length * at for at in accumulate(groups)}
        return {self.beat * at for at in accumulate(self.structure)}


_EIGHTH, _TRIPLET, _SIXTEENTH = Fraction(1, 8), Fraction(1, 12), Fraction(1, 16)
_THIRTY_SECOND = Fraction(1, 32)

_EXCEPTIONS: dict[tuple[int, int], tuple[tuple[Fraction, tuple[int, ...]], ...]] = {
    (2, 2): ((_THIRTY_SECOND, (8,) * 4),),
    (2, 8): ((_EIGHTH, (2,)),),
    (3, 2): ((_THIRTY_SECOND, (8,) * 6),),
    (3, 4): ((_TRIPLET, (3,) * 3), (_EIGHTH, (6,))),
    (3, 8): ((_EIGHTH, (3,)),),
    (4, 2): ((_SIXTEENTH, (4,) * 8),),
    (4, 4): ((_TRIPLET, (3,) * 4), (_EIGHTH, (4, 4))),
    (6, 4): ((_SIXTEENTH, (4,) * 6),),
    (9, 4): ((_THIRTY_SECOND, (8,) * 8),),
    (12, 4): ((_THIRTY_SECOND, (8,) * 12),),
}
_STRUCTURES = {(4, 8): (2, 2), (5, 8): (3, 2), (8, 8): (3, 3, 2)}


@lru_cache(maxsize=64)
def rule_of(time: TimeSignature) -> BeamRule:
    """The beams of a metre when the score sets no others.

    An upper number that is a multiple of three, from six on, counts beats of three.
    """
    metre = (time.numerator, time.denominator)
    size = 3 if time.numerator > 3 and time.numerator % 3 == 0 else 1
    structure = _STRUCTURES.get(metre, (size,) * (time.numerator // size))
    return BeamRule(
        Fraction(1, time.denominator),
        tuple(Fraction(beat) for beat in structure),
        _EXCEPTIONS.get(metre, ()),
    )


def by_the_metre(run: Sequence[Event], score: Score) -> list[list[Event]]:
    r"""The beams of notes that follow one another, each shorter than a crotchet.

    A note under ``\autoBeamOff`` or with ``\noBeam`` parts them. It still counts among the
    shortest notes of the beam after it, as in LilyPond. A group of one note is given too: it
    takes a flag.
    """
    groups: list[list[Event]] = []
    beam: list[Event] = []
    shortest = LONGEST
    for event in run:
        if event.beam is BeamMark.OFF:
            groups.append(beam)
            beam, shortest = [], min(LONGEST if beam else shortest, event.length)
            continue
        rule, place = metre_at(event, score)
        if beam and (_parted(beam[-1], event, score) or rule.ends(place, shortest)):
            groups.append(beam)
            beam, shortest = [], LONGEST
        shorter = event.length < shortest
        shortest = min(shortest, event.length)
        if beam and rule.ends(place, shortest):  # LilyPond forgets here how short this one is
            groups.append(beam)
            beam, shortest = [], LONGEST
        beam.append(event)
        if shorter:
            *done, beam = _cut_again(beam, rule, place, shortest)
            groups.extend(done)
    return [group for group in (*groups, beam) if group]


def _parted(before: Event, event: Event, score: Score) -> bool:
    """Whether a silence, a breath or a bar line, seen or not, parts two notes of a beam."""
    if "breathe" in before.articulations or before.end < event.onset:
        return True
    if event.onset in score.lines_at:
        return True
    bar = score.bar_at(event.onset)
    return bar is not None and before.onset < bar.start


def _cut_again(
    beam: list[Event], rule: BeamRule, place: Fraction, shortest: Fraction
) -> list[list[Event]]:
    """A beam cut where it should have ended, now that a shorter note has joined it."""
    parts: list[list[Event]] = [[]]
    for event, following in pairwise(beam):
        parts[-1].append(event)
        if rule.ends(place - (beam[-1].onset - following.onset), shortest):
            parts.append([])
    parts[-1].append(beam[-1])
    return parts


def metre_at(event: Event, score: Score) -> tuple[BeamRule, Fraction]:
    """The beam rule in force at an event, and how far into its bar the event starts."""
    bar = score.bar_at(event.onset)
    time = score.time_at(event.onset if bar is None else bar.start)
    return _as_set(rule_of(time), event, score), place_in_bar(event, score)


def place_in_bar(event: Event, score: Score) -> Fraction:
    """How far into its bar an event starts, as the metre counts it."""
    bar = score.bar_at(event.onset)
    if bar is None:
        return Fraction(0)
    time = score.time_at(bar.start)
    lead = time.bar_length - bar.length if bar.number == 0 else bar.lead
    if is_continuation(score.bars, bar.index):  # counted from where the whole bar began
        lead = bar.start - score.bars[bar.index - 1].start
    return lead + _timed(bar.start, event.onset, score)


def _as_set(rule: BeamRule, event: Event, score: Score) -> BeamRule:
    r"""A metre's rule with what ``\set`` changes of it for the score, a staff or a voice."""
    if not score.beats and event.beats is None:
        return rule
    found = bisect_right(score.beats, event.onset, key=lambda each: each[0])
    beats = score.beats[found - 1][1] if found else BeatSettings()
    beats = beats.then(event.beats or BeatSettings())
    return BeamRule(
        beats.beat or rule.beat,
        rule.structure if beats.structure is None else tuple(map(Fraction, beats.structure)),
        rule.exceptions if beats.exceptions is None else beats.exceptions,
    )


def _timed(start: Fraction, end: Fraction, score: Score) -> Fraction:
    r"""How long it is between two places, leaving out what is under ``\cadenzaOn``."""
    spans = ((max(start, begin), min(end, stop)) for begin, stop in score.untimed)
    return end - start - sum((stop - begin for begin, stop in spans if stop > begin), Fraction(0))
