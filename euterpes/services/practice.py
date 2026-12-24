"""Practicing a part: the player plays the other staves, and a follower judges what you play.

Notes come in from any input (a MIDI keyboard, the on-screen keyboard, the microphone) through
:meth:`Practice.note`, which may be called from any thread. The interface calls
:meth:`Practice.tick` often: it judges what came in, moves the music on in wait mode, and calls
notes missed in tempo mode. The marks and the summary stay after a run, until the next one.
"""

from __future__ import annotations

import math
from collections import Counter, deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from euterpes.core.practice import (
    Attempt,
    Follower,
    Judgement,
    Summary,
    TempoFollower,
    Verdict,
    WaitFollower,
    chords,
    counted,
    expected_notes,
    worse,
)
from euterpes.core.transport import TransportState
from euterpes.services.player import Player

PLAYED_LIMIT = 512
"""The most played notes kept to draw as a shadow; the oldest are dropped."""

INBOX_LIMIT = 256
"""The most played notes kept between two ticks; older ones are dropped, so memory stays flat."""


@dataclass(frozen=True, slots=True)
class Played:
    """A note you played, for its shadow on the score.

    Attributes:
        pitch: The MIDI number.
        start: Where on the page it was played.
        end: Where it was let go, or None while the key is still held.
    """

    pitch: int
    start: Fraction
    end: Fraction | None = None


class PracticeMode(Enum):
    """How the music behaves while you play."""

    WAIT = "wait"
    """The music waits at each note until you have played it."""
    TEMPO = "tempo"
    """The music keeps its tempo, and each note is judged on time, early, late or missed."""


@dataclass(frozen=True, slots=True)
class PracticeOptions:
    """What to practice, and how.

    Attributes:
        staves: The numbers of the staves you play. The player plays the others.
        mode: Whether the music waits for you.
        hear_part: Whether the player plays your part as well, as a guide.
        octave_free: Whether a note counts in any octave, which suits the microphone.
        delay: How many seconds your input reaches the program late, taken off every note.
        any_pitch: Whether any pitch counts for any note in Keep tempo, so only the timing is
            judged: the rhythm game.
        lengths: Whether, in Keep tempo, where each note is let go is judged too: from keys,
            and from the microphone when the instrument holds its sound.
    """

    staves: frozenset[int]
    mode: PracticeMode = PracticeMode.WAIT
    hear_part: bool = False
    octave_free: bool = False
    delay: float = 0.0
    any_pitch: bool = False
    lengths: bool = False


PEDAL = -1
"""The pitch the inbox gives the sustain pedal: pressed holds every key let go, lifted lets
them go."""


class Practice:
    """One practice run at a time, over the score loaded in the player."""

    def __init__(self, player: Player) -> None:
        self._player = player
        self._inbox: deque[tuple[int, float, bool]] = deque(maxlen=INBOX_LIMIT)
        self._played: deque[Played] = deque(maxlen=PLAYED_LIMIT)
        self._options = PracticeOptions(frozenset())
        self._follower: Follower | None = None
        self._gate: float | None = None
        self._counts: Counter[Verdict] = Counter()
        self._stood_in = 0
        """The wrong notes played in place of a note, counted by the passes already over."""
        self._marks: dict[int, Verdict] = {}
        self._expected = 0
        self._pass_size = 0
        self._lap = 0
        self._pedal_down = False
        self._sustained: list[int] = []
        """The keys let go while the pedal is down: still sounding, so still held."""
        self.recorder: Callable[[int, int, float], None] | None = None
        """Told of every key as it comes in: pitch, velocity and clock time."""

    # Running ------------------------------------------------------------------------------

    @property
    def active(self) -> bool:
        """Whether a run is going on."""
        return self._follower is not None

    @property
    def options(self) -> PracticeOptions:
        """The options of the current or last run."""
        return self._options

    def start(self, options: PracticeOptions) -> None:
        """Begin a run from the top. The music starts at once, after a count-in if one is set."""
        self._finish(judge_rest=False)
        self._options = options
        follower, self._pass_size = self._new_pass()
        self._follower, self._expected = follower, self._pass_size
        self._lap = 0
        self._sustained = []  # the pedal's place is kept: it may be down as the run starts
        self._counts, self._marks, self._stood_in = Counter(), {}, 0
        self._played.clear()
        self._take_inbox()
        self._player.stop()
        self._player.set_muted_staves(() if options.hear_part else options.staves)
        self._gate = follower.gate()
        self._player.hold_at(self._gate)
        self._player.play()

    def _new_pass(self) -> tuple[Follower, int]:
        """A follower for one pass over the notes to play, and how many notes that is.

        With a loop, only the notes inside it are expected.
        """
        options = self._options
        expected = expected_notes(self._player.written_notes, options.staves)
        span = self._player.loop_seconds
        if span is not None:
            expected = tuple(note for note in expected if span[0] <= note.start < span[1])
        if options.mode is PracticeMode.WAIT:
            return WaitFollower(chords(expected), options.octave_free), len(expected)
        follower = TempoFollower(
            expected,
            octave_free=options.octave_free,
            any_pitch=options.any_pitch,
            lengths=options.lengths,
        )
        return follower, len(expected)

    def _pass_over(self, follower: Follower) -> bool:
        """Whether a loop's pass is done and the next one should begin."""
        if self._player.loop_seconds is None or not self._pass_size:
            return False
        if self._options.mode is PracticeMode.WAIT:
            return follower.finished
        return self._player.laps != self._lap

    def _next_pass(self, follower: Follower) -> tuple[Follower, list[Judgement]]:
        """Call the notes left in this pass missed, forget its marks, and begin the next one."""
        rest = follower.reach(math.inf)
        self._counts.update(judgement.verdict for judgement in rest)
        self._stood_in += follower.stood_in
        self._marks = {}
        self._lap = self._player.laps
        fresh, self._pass_size = self._new_pass()
        self._follower = fresh
        self._expected += self._pass_size
        return fresh, rest

    def stop(self) -> None:
        """End the run where it is. Notes not played yet are left unjudged."""
        self._finish(judge_rest=False)

    def note(self, pitch: int, velocity: int, at: float | None = None) -> None:
        """A key was pressed, or released with velocity 0. Safe to call from any thread.

        Args:
            pitch: The MIDI number.
            velocity: How hard, 1 to 127; 0 for a release, which ends the note's shadow.
            at: When it happened on the player's clock; now if None.
        """
        when = self._player.now() if at is None else at
        recorder = self.recorder
        if recorder is not None:
            recorder(pitch, velocity, when)
        self._inbox.append((pitch, when, velocity > 0))

    def pedal(self, down: bool, at: float | None = None) -> None:
        """The sustain pedal was pressed or lifted. Safe to call from any thread.

        While it is down, a key let go still sounds, so it is held until the pedal lifts.
        """
        self._inbox.append((PEDAL, self._player.now() if at is None else at, down))

    def tick(self) -> list[Judgement]:
        """Judge what was played since the last tick and move the music on. Call it often."""
        follower = self._follower
        if follower is None:
            self._take_inbox()
            return []
        if isinstance(follower, (TempoFollower, WaitFollower)):
            follower.rate = self._player.rate
        played = [
            (pitch, self._player.position_at(at - self._options.delay), pressed)
            for pitch, at, pressed in self._take_inbox()
        ]
        follower, found, rest, played = self._wrap_in_time(follower, played)
        for pitch, position, pressed in played:
            found += self._take(follower, pitch, position, pressed)
        if self._pass_over(follower):
            follower, rest = self._next_pass(follower)
        found += follower.reach(self._player.position())
        gate = follower.gate()
        if gate != self._gate:
            self._gate = gate
            self._player.hold_at(gate)
        self._record(found)
        found += rest
        if self._player.state is TransportState.STOPPED:
            found += self._finish(judge_rest=True)
        return found

    def _wrap_in_time(
        self, follower: Follower, played: list[tuple[int, float, bool]]
    ) -> tuple[Follower, list[Judgement], list[Judgement], list[tuple[int, float, bool]]]:
        """Begin the next pass if the loop came round in Keep tempo, before judging the keys.

        What was played near the loop's end belongs to the pass that ends and is judged here;
        what was played near its start is left for the next pass, which is returned with the
        judgements, the notes the ended pass left missed, and the keys still to judge.
        """
        span = self._player.loop_seconds
        tempo = self._options.mode is PracticeMode.TEMPO
        if span is None or not tempo or not self._pass_over(follower):
            return follower, [], [], played
        middle = (span[0] + span[1]) / 2
        found = [
            judgement
            for pitch, position, pressed in played
            if position >= middle
            for judgement in self._take(follower, pitch, position, pressed)
        ]
        follower, rest = self._next_pass(follower)
        return follower, found, rest, [item for item in played if item[1] < middle]

    def _take(
        self, follower: Follower, pitch: int, position: float, pressed: bool
    ) -> list[Judgement]:
        """Judge a key pressed or let go, or the pedal pressed or lifted."""
        if pitch == PEDAL:
            self._pedal_down = pressed
            if pressed:
                return []
            sustained, self._sustained = self._sustained, []
            return [j for held in sustained for j in follower.release(Attempt(held, position))]
        self._remember(pitch, position, pressed)
        if pressed:
            ended: list[Judgement] = []
            if pitch in self._sustained:  # struck again: the sound the pedal held ends here
                self._sustained.remove(pitch)
                ended = follower.release(Attempt(pitch, position))
            return ended + follower.play(Attempt(pitch, position))
        if self._pedal_down:
            self._sustained.append(pitch)
            return []
        return follower.release(Attempt(pitch, position))

    def _finish(self, judge_rest: bool) -> list[Judgement]:
        """End the run; with ``judge_rest``, call missed whatever was not played."""
        follower, self._follower = self._follower, None
        if follower is None:
            return []
        rest = follower.reach(math.inf) if judge_rest else []
        self._record(rest)
        self._stood_in += follower.stood_in
        self._gate = None
        self._player.hold_at(None)
        self._player.set_muted_staves(())
        self._player.stop()
        return rest

    def _remember(self, pitch: int, seconds: float, pressed: bool) -> None:
        """Keep a played note for the shadow: where it was pressed, then where it was let go.

        A key pressed before the music starts (during a count-in) has no place on the page
        and is left out, so such notes do not pile up on the first one.
        """
        timeline = self._player.timeline
        if timeline is None:
            return
        position = timeline.locate(max(seconds, 0.0)).position
        if pressed:
            if seconds >= 0.0:
                self._played.append(Played(pitch, position))
            return
        for index in range(len(self._played) - 1, -1, -1):
            note = self._played[index]
            if note.pitch == pitch and note.end is None:
                self._played[index] = Played(pitch, note.start, max(position, note.start))
                return

    @property
    def played(self) -> tuple[Played, ...]:
        """The notes played in this run, the latest few, each with where it was let go."""
        return tuple(self._played)

    def _take_inbox(self) -> list[tuple[int, float, bool]]:
        taken = []
        while self._inbox:
            taken.append(self._inbox.popleft())
        return taken

    def _record(self, judgements: list[Judgement]) -> None:
        """Count the verdicts and keep the worst of each event: memory never grows with time."""
        self._counts.update(judgement.verdict for judgement in judgements)
        for judgement in judgements:
            if judgement.event_id is not None:
                before = self._marks.get(judgement.event_id)
                self._marks[judgement.event_id] = (
                    judgement.verdict if before is None else worse(before, judgement.verdict)
                )

    # Results ----------------------------------------------------------------------------

    @property
    def marks(self) -> Mapping[int, Verdict]:
        """The worst verdict of each written event of the current or last run."""
        return self._marks

    @property
    def awaited(self) -> frozenset[int]:
        """The events of the chord the music waits for; empty when it waits for nothing."""
        chord = self._follower.awaited() if self._follower is not None else None
        return chord.event_ids if chord is not None else frozenset()

    @property
    def gate(self) -> float | None:
        """Where the music waits for the player, in performance seconds, or None."""
        return self._gate

    @property
    def hints(self) -> frozenset[int]:
        """The MIDI numbers of the chord the music waits for, to show on a keyboard."""
        chord = self._follower.awaited() if self._follower is not None else None
        return chord.pitches if chord is not None else frozenset()

    def summary(self) -> Summary:
        """The figures of the current or last run."""
        follower = self._follower
        stood_in = self._stood_in + (follower.stood_in if follower is not None else 0)
        return counted(self._counts, self._expected, stood_in)
