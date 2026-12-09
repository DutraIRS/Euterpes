"""Followers compare played notes with the expected ones as the music goes on.

A follower is told each note the player plays (:meth:`Follower.play`) and how far the music has
got (:meth:`Follower.reach`). It answers with judgements, and says where the music must wait for
the player (:meth:`Follower.gate`). Positions are performance seconds at the written tempo.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from typing import Protocol

from euterpes.core.practice.expected import CHORD_SPREAD, Chord, Expected
from euterpes.core.practice.judging import Attempt, Judgement, Verdict

WINDOW = 0.3
"""How far from its due time, in seconds of real time, a played note may still match it."""

ON_TIME = 0.1
"""How far from its due time, in seconds of real time, a note still counts as on time."""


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

    def reach(self, position: float) -> list[Judgement]:
        """The music has got to ``position``: judge what can no longer be played in time."""
        ...

    @property
    def finished(self) -> bool:
        """Whether every expected note has been judged."""
        ...


def _key(pitch: int, octave_free: bool) -> int:
    """What two pitches must share to match: the pitch, or its pitch class."""
    return pitch % 12 if octave_free else pitch


class WaitFollower:
    """Waits at every chord until the player has played all its notes.

    Notes match by pitch alone: the music waits, so timing does not matter. A pitch the awaited
    chord does not have is wrong and does not count. Playing a note of the chord again does no
    harm. With ``octave_free`` a note matches in any octave, which suits the microphone.

    A note counts only once the music has got to the awaited chord, or within :data:`WINDOW` of
    it: notes played while the music is still on its way are neither right nor wrong, so a run
    of keys struck ahead does not play the chords after this one for the player, nor fail them.
    """

    def __init__(
        self, chords: Sequence[Chord], octave_free: bool = False, window: float = WINDOW
    ) -> None:
        self._chords = tuple(chords)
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
        if chord is None or attempt.position < chord.start - self._window * self.rate:
            return []
        key = _key(attempt.pitch, self._octave_free)
        if key not in self._left:
            if key in self._keys(self._index):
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

    def reach(self, position: float) -> list[Judgement]:
        """Nothing is missed while the music waits."""
        return []

    @property
    def finished(self) -> bool:
        """Whether every chord has been played."""
        return self._index >= len(self._chords)


class TempoFollower:
    """Lets the music run and judges each played note by its timing.

    A played note matches the nearest unjudged expected note of its pitch within :data:`WINDOW`
    of its due time: on time within :data:`ON_TIME`, otherwise early or late. A note that
    matches nothing is wrong. An expected note the music passes by more than the window is
    missed. The windows are in real time; :attr:`rate` scales them to the performance.

    With ``any_pitch`` every pitch matches every note, so only the timing is judged: the rhythm
    game asks for that.
    """

    def __init__(
        self,
        expected: Sequence[Expected],
        window: float = WINDOW,
        on_time: float = ON_TIME,
        octave_free: bool = False,
        any_pitch: bool = False,
    ) -> None:
        self._notes = sorted(expected, key=lambda note: (note.start, note.pitch))
        self._starts = [note.start for note in self._notes]
        self._judged = [False] * len(self._notes)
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
            near = min(nearby, key=lambda i: abs(self._starts[i] - attempt.position), default=None)
            event = None if near is None else self._notes[near].event_id
            return [Judgement(Verdict.WRONG, attempt.pitch, attempt.position, event)]
        found = []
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

    def reach(self, position: float) -> list[Judgement]:
        """Call missed every expected note the music has passed by more than the window."""
        limit = position - self._window * self.rate
        found = []
        while self._next < len(self._notes) and self._starts[self._next] < limit:
            if not self._judged[self._next]:
                self._judged[self._next] = True
                note = self._notes[self._next]
                found.append(Judgement(Verdict.MISSED, note.pitch, note.start, note.event_id))
            self._next += 1
        return found

    @property
    def finished(self) -> bool:
        """Whether the music has passed every expected note."""
        return self._next >= len(self._notes)
