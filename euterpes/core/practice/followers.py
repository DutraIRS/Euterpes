"""Followers compare played notes with the expected ones as the music goes on.

A follower is told each note the player plays (:meth:`Follower.play`) and how far the music has
got (:meth:`Follower.reach`). It answers with judgements, and says where the music must wait for
the player (:meth:`Follower.gate`). Positions are performance seconds at the written tempo.
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from typing import Protocol

from euterpes.core.practice.expected import CHORD_SPREAD, Chord, Expected
from euterpes.core.practice.judging import Attempt, Judgement, Verdict

WINDOW = 0.3
"""How far from its due time, in seconds of real time, a played note may still match it."""

ON_TIME = 0.1
"""How far from its due time, in seconds of real time, a note still counts as on time."""

SHORTEST_HELD = 0.45
"""The shortest note, in seconds of real time, whose length is judged: shorter notes, an
eighth note at most tempos, are judged by where they begin alone."""

LET_GO_EARLY = 0.2
LET_GO_EARLY_SHARE = 0.35
"""How long before its end a note may be let go: this many seconds of real time, or this share
of its length when that is more, so a long note may breathe before the next."""

LET_GO_LATE = 0.25
"""How long past its end, in seconds of real time, a note may still be held: legato overlaps."""


class Follower(Protocol):
    """Compares what is played with what is expected while the music goes on."""

    def gate(self) -> float | None:
        """Where the music must wait for the player, or None to let it run."""
        ...

    def awaited(self) -> Chord | None:
        """The chord the player should play next, or None when nothing is awaited."""
        ...

    def play(self, attempt: Attempt) -> list[Judgement]:
        """Judge a played note."""
        ...

    def release(self, attempt: Attempt) -> list[Judgement]:
        """Judge where a played note was let go."""
        ...

    def reach(self, position: float) -> list[Judgement]:
        """The music has got to ``position``: judge what can no longer be played in time."""
        ...

    @property
    def finished(self) -> bool:
        """Whether every expected note has been judged."""
        ...

    @property
    def stood_in(self) -> int:
        """Expected notes passed by with a wrong note played in their place, so far.

        Each was judged wrong where it was played and is not called missed as well.
        """
        ...


def _key(pitch: int, octave_free: bool) -> int:
    """What two pitches must share to match: the pitch, or its pitch class."""
    return pitch % 12 if octave_free else pitch


def _in_ornament(
    ornamented: Sequence[Expected], attempt: Attempt, octave_free: bool, slack: float = 0.0
) -> bool:
    """Whether a played note is one of the quick notes of an ornament going on.

    Nobody is asked for those, and they are not wrong: every player trills at their own speed.

    Args:
        ornamented: The expected notes with an ornament.
        attempt: The played note.
        octave_free: Whether any octave counts.
        slack: How many performance seconds before and after the ornament still count as it.
    """
    key = _key(attempt.pitch, octave_free)
    return any(
        key in {_key(pitch, octave_free) for pitch in note.ornament}
        for note in ornamented
        if note.end is not None and note.start - slack <= attempt.position <= note.end + slack
    )


class WaitFollower:
    """Waits at every chord until the player has played all its notes.

    Notes match by pitch alone: the music waits, so timing does not matter. A pitch the awaited
    chord does not have is wrong and does not count. Playing a note of the chord again does no
    harm. With ``octave_free`` a note matches in any octave, which suits the microphone.

    A note counts only once the music has got to the awaited chord, or within :data:`WINDOW` of
    it: notes played while the music is still on its way are neither right nor wrong, so a run
    of keys struck ahead does not play the chords after this one for the player, nor fail them.
    The quick notes of an ornament are neither as well: its written note counts, once.
    """

    def __init__(
        self, chords: Sequence[Chord], octave_free: bool = False, window: float = WINDOW
    ) -> None:
        self._chords = tuple(chords)
        self._ornamented = [note for chord in chords for note in chord.notes if note.ornament]
        self._octave_free = octave_free
        self._window = window
        self.rate = 1.0
        """Performance seconds per second of real time: the speed the music is played at."""
        self._index = 0
        self._left = self._keys(0)

    def _keys(self, index: int) -> set[int]:
        if index >= len(self._chords):
            return set()
        return {_key(pitch, self._octave_free) for pitch in self._chords[index].pitches}

    def gate(self) -> float | None:
        """The due time of the awaited chord."""
        chord = self.awaited()
        return chord.start if chord is not None else None

    def awaited(self) -> Chord | None:
        """The first chord not yet played in full."""
        return self._chords[self._index] if self._index < len(self._chords) else None

    def play(self, attempt: Attempt) -> list[Judgement]:
        """Count an awaited-chord note, call it wrong, or ignore a note struck too early."""
        chord = self.awaited()
        window = self._window * self.rate
        if chord is None or attempt.position < chord.start - window:
            return []
        key = _key(attempt.pitch, self._octave_free)
        if attempt.position < chord.start - ON_TIME * self.rate and self._in_ornament(attempt):
            return []
        if key not in self._left:
            if key in self._keys(self._index) or self._in_ornament(attempt, window):
                return []
            event = chord.notes[0].event_id
            return [Judgement(Verdict.WRONG, attempt.pitch, attempt.position, event)]
        self._left.discard(key)
        found = [
            Judgement(Verdict.CORRECT, note.pitch, attempt.position, note.event_id)
            for note in chord.notes
            if _key(note.pitch, self._octave_free) == key
        ]
        if not self._left:
            self._index += 1
            self._left = self._keys(self._index)
        return found

    def _in_ornament(self, attempt: Attempt, slack: float = 0.0) -> bool:
        return _in_ornament(self._ornamented, attempt, self._octave_free, slack)

    def release(self, attempt: Attempt) -> list[Judgement]:
        """How long a note is held does not count while the music waits for each one."""
        return []

    def reach(self, position: float) -> list[Judgement]:
        """Nothing is missed while the music waits."""
        return []

    @property
    def finished(self) -> bool:
        """Whether every chord has been played."""
        return self._index >= len(self._chords)

    @property
    def stood_in(self) -> int:
        """Nothing is passed by while the music waits."""
        return 0


class TempoFollower:
    """Lets the music run and judges each played note by its timing.

    A played note matches the nearest unjudged expected note of its pitch within :data:`WINDOW`
    of its due time: on time within :data:`ON_TIME`, otherwise early or late. A note that
    matches nothing is wrong. An expected note the music passes by more than the window is
    missed, unless a wrong note was played in its place: that one mistake is counted once, as
    wrong (:attr:`stood_in`). The windows are in real time; :attr:`rate` scales them to the
    performance.

    The quick notes of an ornament are not judged, nor how long a note with one is held: its
    written note counts, once.

    With ``any_pitch`` every pitch matches every note, so only the timing is judged: the rhythm
    game asks for that.

    With ``lengths``, a note found is judged again where it is let go (:meth:`release`): short
    when let go well before its end, long when held well past it, into the next note or a rest
    (then judged as soon as the music gets there). Notes shorter than :data:`SHORTEST_HELD` are
    left alone, and a note let go near its end gets no second verdict.
    """

    def __init__(
        self,
        expected: Sequence[Expected],
        window: float = WINDOW,
        on_time: float = ON_TIME,
        octave_free: bool = False,
        any_pitch: bool = False,
        lengths: bool = False,
    ) -> None:
        self._lengths = lengths
        self._held: dict[int, list[int | None]] = {}
        """The notes the keys still held have found, by the pitch played, oldest first: two keys
        can send one pitch (the rhythm game's taps), and the first let go ends the first note.
        None stands for a note already judged held too long whose key is still down."""
        self._notes = sorted(expected, key=lambda note: (note.start, note.pitch))
        self._starts = [note.start for note in self._notes]
        self._ornamented = [note for note in self._notes if note.ornament]
        self._judged = [False] * len(self._notes)
        self._tried: set[int] = set()
        """The unjudged notes a wrong note has been played in place of."""
        self._stood_in = 0
        self._next = 0
        self._window = window
        self._on_time = on_time
        self._octave_free = octave_free
        self._any_pitch = any_pitch
        self.rate = 1.0
        """Performance seconds per second of real time: the speed the music is played at."""

    def gate(self) -> float | None:
        """The music never waits."""
        return None

    def awaited(self) -> Chord | None:
        """Nothing is awaited: the music runs on."""
        return None

    def play(self, attempt: Attempt) -> list[Judgement]:
        """Match a played note to an expected one and judge its timing."""
        reach = self._window * self.rate
        nearby = range(
            bisect_left(self._starts, attempt.position - reach),
            bisect_right(self._starts, attempt.position + reach),
        )
        best = self._nearest_match(nearby, attempt)
        if best is None:
            return [] if self._in_ornament(attempt, reach) else [self._wrong(nearby, attempt)]
        early = attempt.position < self._starts[best] - self._on_time * self.rate
        if early and self._in_ornament(attempt):  # still trilling, not yet at the next note
            return []
        found = []
        if self._lengths and self._judged_for_length(self._notes[best]):
            self._held.setdefault(attempt.pitch, []).append(best)
        for index in self._unisons(nearby, best):
            self._judged[index] = True
            note = self._notes[index]
            offset = (attempt.position - note.start) / self.rate
            if abs(offset) <= self._on_time:
                verdict = Verdict.CORRECT
            else:
                verdict = Verdict.EARLY if offset < 0 else Verdict.LATE
            found.append(Judgement(verdict, note.pitch, attempt.position, note.event_id, offset))
        return found

    def _in_ornament(self, attempt: Attempt, slack: float = 0.0) -> bool:
        return _in_ornament(self._ornamented, attempt, self._octave_free, slack)

    def _wrong(self, nearby: range, attempt: Attempt) -> Judgement:
        """A note that matches nothing: wrong, in place of the nearest note not yet tried."""

        def distance(index: int) -> float:
            return abs(self._starts[index] - attempt.position)

        untried = [i for i in nearby if not self._judged[i] and i not in self._tried]
        near = min(untried, key=distance, default=None)
        if near is not None:
            self._tried.add(near)
        else:
            near = min(nearby, key=distance, default=None)
        event = None if near is None else self._notes[near].event_id
        return Judgement(Verdict.WRONG, attempt.pitch, attempt.position, event)

    def _unisons(self, nearby: range, best: int) -> list[int]:
        """``best`` and every note the same key plays with it: two voices or staves in unison."""
        wanted = self._notes[best]
        return [
            index
            for index in nearby
            if not self._judged[index]
            and self._notes[index].pitch == wanted.pitch
            and abs(self._starts[index] - wanted.start) <= CHORD_SPREAD
        ]

    def _nearest_match(self, nearby: range, attempt: Attempt) -> int | None:
        key = _key(attempt.pitch, self._octave_free)
        matching = [
            index
            for index in nearby
            if not self._judged[index]
            and (self._any_pitch or _key(self._notes[index].pitch, self._octave_free) == key)
        ]
        return min(
            matching, key=lambda index: abs(self._starts[index] - attempt.position), default=None
        )

    def _judged_for_length(self, note: Expected) -> bool:
        """Whether the note is long enough, and plain enough, for where it is let go to count."""
        if note.end is None or note.ornament:
            return False
        return (note.end - note.start) / self.rate >= SHORTEST_HELD

    def release(self, attempt: Attempt) -> list[Judgement]:
        """Judge a note let go: short when well before its end; else nothing more to say."""
        held = self._held.get(attempt.pitch)
        if not held:
            return []
        index = held.pop(0)
        if not held:
            del self._held[attempt.pitch]
        if index is None:  # already judged held too long
            return []
        note = self._notes[index]
        assert note.end is not None  # only notes judged for length are held
        early = max(LET_GO_EARLY, LET_GO_EARLY_SHARE * (note.end - note.start) / self.rate)
        if (note.end - attempt.position) / self.rate <= early:
            return []
        return [Judgement(Verdict.SHORT, note.pitch, attempt.position, note.event_id)]

    def _held_too_long(self, position: float) -> list[Judgement]:
        """The notes still held well past their end, each judged long once."""
        found = []
        for held in self._held.values():
            for place, index in enumerate(held):
                if index is None:
                    continue
                note = self._notes[index]
                assert note.end is not None
                if (position - note.end) / self.rate > LET_GO_LATE:
                    held[place] = None  # judged, but its key is still down: it keeps its turn
                    found.append(Judgement(Verdict.LONG, note.pitch, position, note.event_id))
        return found

    def reach(self, position: float) -> list[Judgement]:
        """Call missed the notes passed by more than the window, long those held past their end.

        A note still held as the run ends (``position`` infinite) is not judged.
        """
        limit = position - self._window * self.rate
        found = self._held_too_long(position) if self._held and position != math.inf else []
        while self._next < len(self._notes) and self._starts[self._next] < limit:
            if not self._judged[self._next]:
                self._judged[self._next] = True
                note = self._notes[self._next]
                if self._next in self._tried:  # already judged wrong where it was played
                    self._stood_in += 1
                else:
                    found.append(Judgement(Verdict.MISSED, note.pitch, note.start, note.event_id))
            self._tried.discard(self._next)
            self._next += 1
        return found

    @property
    def finished(self) -> bool:
        """Whether the music has passed every expected note."""
        return self._next >= len(self._notes)

    @property
    def stood_in(self) -> int:
        """Expected notes passed by with a wrong note played in their place, so far."""
        return self._stood_in
