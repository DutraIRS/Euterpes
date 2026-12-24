r"""Slurs that begin in one voice and end in another, as an imported file may have them.

LilyPond draws no slur between two voices, and one left open keeps the later ones of its voice
from being drawn. What such a slur becomes depends on what its two voices play:

- A run that one voice begins on a staff and another ends on the other staff, neither playing
  while the other does, is one voice that crosses the staves (``\change Staff``).
- Where one of the two voices has a note at both moments, the slur is that voice's.
- Otherwise it is ended in the voice it began in, at the last note before a silence or before
  the next slur, and its end in the other voice is left out: there it would close a slur of that
  voice's own.
- Where that voice has no note after the first, or its first still sounds where the slur ends,
  the slur is that of the voice it ends in, from the first note that is under it there.

A slur may go over a rest, but no voice is slurred across a time it is not there.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import pairwise

from euterpes.core.importers.beaming import beams_shown
from euterpes.core.model import Event, EventKind, grace_slurs

VoiceName = tuple[int, int, str]
"""A voice's part, its staff and its name."""
Voices = dict[VoiceName, list[Event]]


@dataclass(frozen=True, slots=True)
class SlurMark:
    """One end of a slur: which slur, at which event of which voice."""

    onset: Fraction
    grace: int
    """Which grace note it is at, after the one before; 0 for a note with a length."""
    begins: bool
    number: str
    event: int
    voice: VoiceName
    side: int = 0
    """Which side of its notes a slur that begins there is on: 1 over them, -1 under them."""

    @property
    def when(self) -> tuple[Fraction, bool, int, bool]:
        """Its turn: grace notes come before their note, and a slur ends before one begins."""
        return self.onset, not self.grace, self.grace, self.begins


def slur_marks(ends: Iterable[tuple[str, str]], event: Event, voice: VoiceName) -> list[SlurMark]:
    """The slurs that ``start`` or ``stop`` at an event, each given by its type and number."""
    grace = event.id + 1 if event.grace else 0
    return [
        SlurMark(event.onset, grace, kind == "start", number, event.id, voice, event.slur_side)
        for kind, number in ends
        if kind in ("start", "stop")
    ]


def settle(voices: Voices, marks: Iterable[SlurMark], crossing: Collection[int]) -> None:
    """Make each slur begin and end in what is written as one voice.

    ``crossing`` are the notes known to cross between two staves: they are in one voice with
    those around them.
    """
    for lane in voices.values():
        lane.sort(key=lambda each: each.onset)
    begins, ends = _loose(voices, marks, crossing)
    for begin in begins:
        _count(voices[begin.voice], begin.event, starts=-1)
    for end in ends:
        _count(voices[end.voice], end.event, ends=-1)
    for begin in reversed(begins):  # the last first: a slur ends where a later one begins
        fellow = next((each for each in ends if _same_slur(begin, each)), None)
        if fellow is not None:
            ends.remove(fellow)
        _begin(voices, begin, fellow)


def _loose(
    voices: Voices, marks: Iterable[SlurMark], crossing: Collection[int]
) -> tuple[list[SlurMark], list[SlurMark]]:
    """The slurs' beginnings and ends that have no fellow in their own voice, in time order.

    A stop ends the last slur of its number begun in its voice, unless a silence lies between
    and a run from the other staff ends there: those two are joined.
    """
    begun: list[SlurMark] = []
    ends = []
    for mark in sorted(marks, key=lambda each: each.when):
        if mark.begins:
            begun.append(mark)
            continue
        own = [
            each
            for each in begun
            if each.number == mark.number and _in_one_voice(each, mark, crossing)
        ]
        if own and _unbroken(voices, own[-1], mark):
            begun.remove(own[-1])
        elif not _crossed(voices, begun, mark):
            if own and _plays_on(voices[mark.voice], own[-1].onset, mark.onset, resting=True):
                begun.remove(own[-1])
            else:
                ends.append(mark)
    return begun, ends


def _unbroken(voices: Voices, begin: SlurMark, end: SlurMark) -> bool:
    """Whether a voice plays on from where a slur begins to where it ends, with no silence."""
    if begin.voice != end.voice:
        return True  # known to be one voice by the beam that joins its notes
    return _plays_on(voices[begin.voice], begin.onset, end.onset)


def _plays_on(
    lane: Sequence[Event], first: Fraction, last: Fraction, resting: bool = False
) -> bool:
    """Whether a voice has no silence between two moments, or, ``resting``, but for its rests."""
    kinds = (EventKind.NOTE, EventKind.REST) if resting else (EventKind.NOTE,)
    played = [each for each in lane if first <= each.onset <= last and each.kind in kinds]
    return all(after.onset <= before.end for before, after in pairwise(played))


def _in_one_voice(begin: SlurMark, end: SlurMark, crossing: Collection[int]) -> bool:
    """Whether a slur begins and ends in what is written as one voice."""
    if begin.voice == end.voice:
        return True
    crosses = begin.event in crossing or end.event in crossing
    return crosses and begin.voice[0] == end.voice[0] and begin.voice[2] == end.voice[2]


def _same_slur(begin: SlurMark, end: SlurMark) -> bool:
    """Whether a slur may end where another voice of its part has an end of its number."""
    return (begin.number, begin.voice[0]) == (end.number, end.voice[0]) and begin.when < end.when


def _crossed(voices: Voices, begins: list[SlurMark], end: SlurMark) -> bool:
    """Join the run that a slur ends to the one it began on the other staff; whether there is one.

    The number tells nothing here: an engine numbers a slur by the staff it sees each end on.
    """
    for begin in reversed(begins):
        if begin.when >= end.when or begin.voice[0] != end.voice[0]:
            continue
        run = _relay(voices, begin, end)
        if run is None:
            continue
        group = 1 + max(each.slur_voice for lane in voices.values() for each in lane)
        for voice in (begin.voice, end.voice):
            voices[voice][:] = [
                replace(each, slur_voice=group) if each.id in run else each
                for each in voices[voice]
            ]
        begins.remove(begin)
        return True
    return False


def _relay(voices: Voices, begin: SlurMark, end: SlurMark) -> set[int] | None:
    """The notes of a run handed from a voice of one staff to one of the other; None if no run.

    From the slur's first note to its last the two play in turn, with no silence between. A beam
    is not cut: the run holds the whole of the one it begins in, and of the one it ends in.
    """
    if begin.voice[1] == end.voice[1]:
        return None
    leaves = _in_its_beam(voices[begin.voice], begin.event)
    arrives = _in_its_beam(voices[end.voice], end.event)
    if not leaves or not arrives:  # a note past the end of its bar, which was cut
        return None
    first, until = leaves[0].onset, arrives[-1].end
    played = [
        (each, voice)
        for voice in (begin.voice, end.voice)
        for each in voices[voice]
        if (first <= each.onset or first < each.end)
        and (each.onset <= end.onset or each.onset < until)
        and each.kind is not EventKind.SKIP
    ]
    played.sort(key=lambda each: (each[0].onset, not each[0].grace, each[0].id))
    turns = [voice for _event, voice in played]
    changes = sum(one != other for one, other in pairwise(turns))
    whole = all(
        after.onset == before.end and after.kind is EventKind.NOTE
        for (before, _), (after, _) in pairwise(played)
    )
    if turns[:1] != [begin.voice] or turns[-1:] != [end.voice] or changes != 1 or not whole:
        return None
    if any(event.slur_voice for event, _voice in played):
        return None
    return {event.id for event, _voice in played}


def _in_its_beam(lane: Sequence[Event], note: int) -> list[Event]:
    """The notes of the beam that a note of a voice stands in, or the note alone if it is there."""
    beam = next((beam for beam in beams_shown(lane) if note in beam), (note,))
    return [each for each in lane if each.id in beam]


def _begin(voices: Voices, begin: SlurMark, end: SlurMark | None) -> None:
    """Write a slur in the voice that has a note where it begins and where it ends, or a part."""
    if end is not None:
        for lane in (voices[end.voice], voices[begin.voice]):
            first, last = _note_at(lane, begin.onset), _note_at(lane, end.onset)
            whole = _plays_on(lane, begin.onset, end.onset)
            if first is not None and last is not None and first != last and whole:
                _count(lane, first, starts=1, side=begin.side)
                _count(lane, last, ends=1)
                return
    lane = voices[begin.voice]
    index = next((index for index, each in enumerate(lane) if each.id == begin.event), None)
    under = None if index is None else last_under(lane, index)
    held = index is not None and end is not None and end.onset < lane[index].end
    if under is not None and not held:
        _count(lane, begin.event, starts=1)
        _count(lane, lane[under].id, ends=1)
    elif end is not None:
        lane = voices[end.voice]
        first = _first_under(lane, begin.onset, end)
        if first is not None:
            _count(lane, first, starts=1, side=begin.side)
            _count(lane, end.event, ends=1)


def _first_under(lane: Sequence[Event], onset: Fraction, end: SlurMark) -> int | None:
    """The first note of a voice under a slur it ends, from a moment on and after any silence."""
    first, before = None, None
    for each in lane:
        if each.id == end.event:
            return first
        if each.onset < onset or each.grace or each.kind is EventKind.SKIP:
            continue
        if each.kind is not EventKind.NOTE:
            first = None
        elif first is None or before is None or each.onset > before.end:
            first = each.id
        before = each
    return None


def _note_at(lane: Sequence[Event], onset: Fraction) -> int | None:
    """The note, not a grace note, that a voice has at a moment."""
    return next(
        (
            each.id
            for each in lane
            if each.onset == onset and each.kind is EventKind.NOTE and not each.grace
        ),
        None,
    )


def _count(lane: list[Event], event: int, starts: int = 0, ends: int = 0, side: int = 0) -> None:
    """Add to how many slurs begin and end at an event of a voice, those that begin on a side."""
    for index, each in enumerate(lane):
        if each.id == event:
            lane[index] = replace(
                each,
                slur_starts=max(0, each.slur_starts + starts),
                slur_ends=max(0, each.slur_ends + ends),
                slur_side=side or each.slur_side,
            )


def with_sung_slurs(events: Sequence[Event]) -> list[Event]:
    r"""The events of a voice, its slurs over notes sung each on a syllable made phrasing slurs.

    LilyPond holds one syllable over the notes of a slur, and none over those of ``\(`` ... ``\)``,
    which is drawn alike. Two of these are never open at a time.
    """
    made = list(events)
    open_at: list[int] = []
    past = -1  # the last note under a phrasing slur so far
    for index, event in enumerate(events):
        for _ in range(min(event.slur_ends, len(open_at))):
            start = open_at.pop()
            sung = any(each.lyrics and not each.grace for each in events[start + 1 : index + 1])
            if not sung or start < past:
                continue
            past = index
            first, last = made[start], made[index]
            made[start] = replace(
                first,
                slur_starts=first.slur_starts - 1,
                phrase_starts=first.phrase_starts + 1,
            )
            made[index] = replace(
                last, slur_ends=last.slur_ends - 1, phrase_ends=last.phrase_ends + 1
            )
        open_at += [index] * event.slur_starts
    return made


def with_told_graces(events: Sequence[Event], told: Collection[int]) -> list[Event]:
    r"""The events of a voice, the slurs of some grace notes written out as slurs of their own.

    The slur of ``\acciaccatura`` takes no ``^`` or ``_``: one ``told``, by the id of the note it
    begins at, to be on another side than LilyPond's is ``\slashedGrace d'8^( c'4)``.
    """
    made = list(events)
    place = {event.id: index for index, event in enumerate(made)}
    for first, last in grace_slurs(events):
        if first in told:
            start, end = made[place[first]], made[place[last]]
            made[place[first]] = replace(start, grace_slur=False, slur_starts=1)
            made[place[last]] = replace(end, slur_ends=end.slur_ends + 1)
    return made


def with_ended_slurs(events: Sequence[Event]) -> list[Event]:
    """The events of a voice, a slur that none of its notes ends ended all the same."""
    made = list(events)
    ends = 0
    for index in range(len(made) - 1, -1, -1):
        event = made[index]
        starts = event.slur_starts + event.phrase_starts
        if starts > ends and (last := last_under(made, index)) is not None:
            made[last] = replace(made[last], slur_ends=made[last].slur_ends + starts - ends)
        ends = max(0, ends - starts) + event.slur_ends + event.phrase_ends
    return made


def last_under(events: Sequence[Event], first: int) -> int | None:
    """The last note of a voice that a slur begun at a note can end at; None if it has none.

    It is the last that follows without a silence before the next slur begins, or the note that
    one begins at when no other lies between.
    """
    last = None
    for index, (before, event) in enumerate(pairwise(events[first:]), first + 1):
        if event.onset > before.end or event.kind is not EventKind.NOTE:
            break
        if event.slur_starts and last is not None:
            break
        last = index
        if event.slur_starts:
            break
    return last
