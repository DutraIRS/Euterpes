"""Practising a part: the player plays the other staves, and a follower judges what you play.

Notes come in from any input (a MIDI keyboard, the on-screen keyboard, the microphone) through
:meth:`Practice.note`, which may be called from any thread. The interface calls
:meth:`Practice.tick` often: it judges what came in, moves the music on in wait mode, and calls
notes missed in tempo mode. The marks and the summary stay after a run, until the next one.
"""

from __future__ import annotations

import math
from collections import Counter, deque
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum

from euterpes.core.practice import (
    Attempt,
    Follower,
    Judgement,
    Summary,
    TempoFollower,
    Verdict,
    WaitFollower,
    chords,
    expected_notes,
    worse,
)
from euterpes.core.transport import TransportState
from euterpes.services.player import Player

INBOX_LIMIT = 256
"""The most played notes kept between two ticks; older ones are dropped, so memory stays flat."""


class PracticeMode(Enum):
    """How the music behaves while you play."""

    WAIT = "wait"
    """The music waits at each note until you have played it."""
    TEMPO = "tempo"
    """The music keeps its tempo, and each note is judged on time, early, late or missed."""


@dataclass(frozen=True, slots=True)
class PracticeOptions:
    """What to practise, and how.

    Attributes:
        staves: The numbers of the staves you play. The player plays the others.
        mode: Whether the music waits for you.
        hear_part: Whether the player plays your part as well, as a guide.
        octave_free: Whether a note counts in any octave, which suits the microphone.
        delay: How many seconds your input reaches the program late, taken off every note.
    """

    staves: frozenset[int]
    mode: PracticeMode = PracticeMode.WAIT
    hear_part: bool = False
    octave_free: bool = False
    delay: float = 0.0


class Practice:
    """One practice run at a time, over the score loaded in the player."""

    def __init__(self, player: Player) -> None:
        self._player = player
        self._inbox: deque[tuple[int, float]] = deque(maxlen=INBOX_LIMIT)
        self._options = PracticeOptions(frozenset())
        self._follower: Follower | None = None
        self._gate: float | None = None
        self._counts: Counter[Verdict] = Counter()
        self._marks: dict[int, Verdict] = {}
        self._expected = 0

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
        expected = expected_notes(self._player.notes, options.staves)
        follower: Follower
        if options.mode is PracticeMode.WAIT:
            follower = WaitFollower(chords(expected), options.octave_free)
        else:
            follower = TempoFollower(expected, octave_free=options.octave_free)
        self._options, self._follower, self._expected = options, follower, len(expected)
        self._counts, self._marks = Counter(), {}
        self._take_inbox()
        self._player.stop()
        self._player.set_muted_staves(() if options.hear_part else options.staves)
        self._gate = follower.gate()
        self._player.hold_at(self._gate)
        self._player.play()

    def stop(self) -> None:
        """End the run where it is. Notes not played yet are left unjudged."""
        self._finish(judge_rest=False)

    def note(self, pitch: int, velocity: int, at: float | None = None) -> None:
        """A key was pressed, or released with velocity 0. Safe to call from any thread.

        Args:
            pitch: The MIDI number.
            velocity: How hard, 1 to 127; 0 for a release, which practice ignores.
            at: When it happened on the player's clock; now if None.
        """
        if velocity > 0:
            self._inbox.append((pitch, self._player.now() if at is None else at))

    def tick(self) -> list[Judgement]:
        """Judge what was played since the last tick and move the music on. Call it often."""
        follower = self._follower
        if follower is None:
            self._take_inbox()
            return []
        if isinstance(follower, TempoFollower):
            follower.rate = self._player.rate
        found: list[Judgement] = []
        for pitch, at in self._take_inbox():
            position = self._player.position_at(at - self._options.delay)
            found += follower.play(Attempt(pitch, position))
        found += follower.reach(self._player.position())
        gate = follower.gate()
        if gate != self._gate:
            self._gate = gate
            self._player.hold_at(gate)
        self._record(found)
        if self._player.state is TransportState.STOPPED:
            found += self._finish(judge_rest=True)
        return found

    def _finish(self, judge_rest: bool) -> list[Judgement]:
        """End the run; with ``judge_rest``, call missed whatever was not played."""
        follower, self._follower = self._follower, None
        if follower is None:
            return []
        rest = follower.reach(math.inf) if judge_rest else []
        self._record(rest)
        self._gate = None
        self._player.hold_at(None)
        self._player.set_muted_staves(())
        self._player.stop()
        return rest

    def _take_inbox(self) -> list[tuple[int, float]]:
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
    def hints(self) -> frozenset[int]:
        """The MIDI numbers of the chord the music waits for, to show on a keyboard."""
        chord = self._follower.awaited() if self._follower is not None else None
        return chord.pitches if chord is not None else frozenset()

    def summary(self) -> Summary:
        """The figures of the current or last run."""
        counts = self._counts
        return Summary(
            correct=counts[Verdict.CORRECT],
            early=counts[Verdict.EARLY],
            late=counts[Verdict.LATE],
            wrong=counts[Verdict.WRONG],
            missed=counts[Verdict.MISSED],
            expected=self._expected,
        )
