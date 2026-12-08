"""Writing down the one voice heard in a recording.

The pitch frames of a sound file become notes the way the microphone's do in practice
(:mod:`euterpes.core.practice.segment`): a note begins when a pitch holds for a few frames, or
when the same pitch is struck again. It ends at the next note, or where the sound stops; a
short gap before the next note is closed, as a player's legato. The tempo is the one, between
:data:`SLOWEST` and :data:`FASTEST`, that puts the notes nearest a grid of semiquavers,
preferring tempos near :data:`USUAL`. The notes are then notated like a recording from the
keyboard (:func:`euterpes.core.recording.take_to_score`), with the key guessed, in 3/4 when the
long and loud notes fall every third beat (:func:`guess_time`), else in 4/4.
"""

from __future__ import annotations

import itertools
import math
from collections import Counter, deque
from collections.abc import Sequence
from dataclasses import dataclass, field

from euterpes.core.frames import PitchFrame
from euterpes.core.model import DEFAULT_TIME, Score, TimeSignature
from euterpes.core.practice.segment import FLOOR, STEADY_FRAMES, Segmenter
from euterpes.core.recording import Take, TakenNote, take_to_score
from euterpes.core.text import N_, MarkedError
from euterpes.core.tuning import midi_of

SLOWEST = 60.0
FASTEST = 180.0
USUAL = 110.0
"""The tempo preferred when several fit the notes as well: a moderate walking pace."""

QUIET_FRAMES = 3
"""How many quiet frames in a row end a note."""

LEGATO = 0.35
"""A gap before the next note shorter than this share of the time between their starts is
closed: the note is held until the next begins."""

RISE = 1.5
"""A held note is struck again when its level grows this many times above its recent low."""

ATTACK = 0.15
"""A held note is struck again when a frame's spectral flux reaches this: a fresh attack."""

HOLDS = 0.9
"""An attack is a stroke only if the level then holds at this share of its level or more."""

RISE_FRAMES = 6
"""How many frames back the recent low is looked for: about 70 ms."""

SHORTEST = 0.08
"""The least time, in seconds, between two strokes of one pitch."""

WALTZ = TimeSignature(3, 4)

THREE_STANDS_OUT = 1.15
"""How much more every third beat must stand out than every fourth for 3/4 to be chosen."""

FEWEST_BEATS = 8
"""Below this many beats with a note on them, the metre is left at 4/4."""

_ON_THE_BEAT = 0.15
"""How far from a beat, in beats, a note may start and still count as on it."""

_PREFERENCE = 0.02
_OFF_QUAVER = 0.1
_OFF_BEAT = 0.03


class NothingHeardError(MarkedError, ValueError):
    """A recording in which no note is heard. The message is marked for translation."""


def heard_notes(frames: Sequence[PitchFrame]) -> list[TakenNote]:
    """The notes in a stream of pitch frames, in seconds from the first frame."""
    listener = _Listener()
    for frame in frames:
        listener.take(frame)
    return listener.notes(frames[-1].time if frames else 0.0)


@dataclass(slots=True)
class _Heard:
    """A note being heard: its pitch is the one most of its frames hear."""

    start: float
    level: float
    votes: Counter[int] = field(default_factory=Counter)
    end: float = math.inf

    @property
    def held(self) -> bool:
        return math.isinf(self.end)

    @property
    def pitch(self) -> int:
        return self.votes.most_common(1)[0][0]


class _Listener:
    """Follows the frames, beginning and ending notes."""

    def __init__(self) -> None:
        self._segmenter = Segmenter()
        self._notes: list[_Heard] = []
        self._quiet = 0
        self._quiet_since = 0.0
        self._recent: deque[float] = deque(maxlen=RISE_FRAMES)
        self._attack: tuple[float, float, int] | None = None  # time, level, frames it held

    def take(self, frame: PitchFrame) -> None:
        """Follow one more frame."""
        if frame.frequency is None or frame.level < FLOOR:
            self._quiet_since = self._quiet_since if self._quiet else frame.time
            self._quiet += 1
            if self._quiet == QUIET_FRAMES and self._held():
                self._notes[-1].end = self._quiet_since
        else:
            self._quiet = 0
            pitch = round(midi_of(frame.frequency))
            self._struck_again(frame, pitch)
            if self._held():
                self._notes[-1].votes[pitch] += 1
        for heard in self._segmenter.feed([frame]):
            self._begin(heard.pitch, heard.time, heard.level)

    def _held(self) -> bool:
        return bool(self._notes) and self._notes[-1].held

    def _struck_again(self, frame: PitchFrame, pitch: int) -> None:
        """A held note struck afresh (its sound swells, or a new attack holds) is repeated."""
        if not self._held() or pitch != self._notes[-1].pitch:
            self._recent.clear()
            self._attack = None
            return
        late = frame.time - self._notes[-1].start > SHORTEST
        swells = len(self._recent) == RISE_FRAMES and frame.level >= RISE * min(self._recent)
        self._recent.append(frame.level)
        if frame.attack >= ATTACK and late and self._attack is None:
            self._attack = (frame.time, frame.level, 0)
        if self._attack is not None:
            time, level, held = self._attack
            self._attack = (time, level, held + 1)
            if frame.level < HOLDS * level:
                self._attack = None  # the sound fades: a note let go, not struck
            elif held + 1 >= STEADY_FRAMES:
                self._begin(pitch, time, level)
        elif swells and late:
            self._begin(pitch, frame.time, frame.level)

    def _begin(self, pitch: int, time: float, level: float) -> None:
        last = self._notes[-1] if self._notes else None
        if last is not None and last.pitch == pitch and time - last.start < SHORTEST:
            return  # the same attack, heard twice
        if last is not None and last.held:
            last.end = time
        self._notes.append(_Heard(time, level, Counter({pitch: 1})))
        self._recent.clear()
        self._attack = None

    def notes(self, last: float) -> list[TakenNote]:
        """The notes heard, the last one ending at ``last`` if it is still held."""
        if self._held():
            self._notes[-1].end = last
        _close_gaps(self._notes)
        return [
            TakenNote(
                note.pitch,
                note.start,
                max(note.end, note.start + 0.01),
                max(1, min(127, round(note.level * 400))),
            )
            for note in self._notes
        ]


def _close_gaps(notes: list[_Heard]) -> None:
    for note, following in itertools.pairwise(notes):
        if 0 <= following.start - note.end < LEGATO * (following.start - note.start):
            note.end = following.start


def guess_tempo(starts: Sequence[float]) -> float:
    """The tempo, in crotchets a minute, at which these note starts fall nearest semiquavers.

    Of tempos that fit as well, the one that puts more notes on quavers and on beats wins,
    then the one nearest :data:`USUAL`.
    """
    if len(starts) < 2:
        return USUAL
    best, best_cost = USUAL, math.inf
    for step in range(int(SLOWEST * 2), int(FASTEST * 2) + 1):
        tempo = step / 2
        cost = _misfit(starts, 15.0 / tempo)
        cost += _OFF_QUAVER * _off_grid(starts, 30.0 / tempo)
        cost += _OFF_BEAT * _off_grid(starts, 60.0 / tempo)
        cost += _PREFERENCE * abs(math.log2(tempo / USUAL))
        if cost < best_cost:
            best, best_cost = tempo, cost
    return best


def _misfit(starts: Sequence[float], step: float) -> float:
    """How far the starts fall from a grid, on average, in grid steps."""
    places = [(start - starts[0]) / step for start in starts]
    return sum(abs(place - round(place)) for place in places) / len(places)


def _off_grid(starts: Sequence[float], step: float) -> float:
    """The share of starts more than a fifth of a step off a grid."""
    return sum(1 for start in starts if _misfit((starts[0], start), step) * 2 > 0.2) / len(starts)


def guess_time(notes: Sequence[TakenNote], tempo: float) -> TimeSignature:
    """The metre of notes played at a tempo: 3/4 or 4/4, the first note on a downbeat.

    Each note on a beat weighs as much as it is loud and long. A metre's downbeats stand out
    by how much more they weigh, on average, than all the beats; 3/4 is chosen only when its
    downbeats stand out :data:`THREE_STANDS_OUT` times more than 4/4's.
    """
    if not notes:
        return DEFAULT_TIME
    beat = 60.0 / tempo
    first = notes[0].start
    weights: dict[int, float] = {}
    for note in notes:
        place = (note.start - first) / beat
        if abs(place - round(place)) <= _ON_THE_BEAT:
            weight = note.velocity * min(note.end - note.start, 4 * beat)
            weights[round(place)] = weights.get(round(place), 0.0) + weight
    if len(weights) < FEWEST_BEATS:
        return DEFAULT_TIME
    beats = max(weights) + 1
    average = sum(weights.values()) / beats

    def standing_out(bar: int) -> float:
        downbeats = sum(weight for place, weight in weights.items() if place % bar == 0)
        return downbeats / math.ceil(beats / bar) / average

    return WALTZ if standing_out(3) > THREE_STANDS_OUT * standing_out(4) else DEFAULT_TIME


def transcribe(frames: Sequence[PitchFrame], title: str = "") -> Score:
    """The score of the voice heard in the frames.

    Raises:
        NothingHeardError: If no note is heard.
    """
    notes = heard_notes(frames)
    if not notes:
        raise NothingHeardError(N_("no notes were heard"))
    first = notes[0].start
    moved = tuple(
        TakenNote(note.pitch, note.start - first, note.end - first, note.velocity) for note in notes
    )
    tempo = guess_tempo([note.start for note in moved])
    return take_to_score(Take(moved), tempo, guess_time(moved, tempo), title=title)
