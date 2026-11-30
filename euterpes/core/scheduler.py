"""Handing the performance to the synthesiser, a little ahead of time.

The interface thread ticks about sixty times a second, which is far too coarse for rhythm. So
each tick asks the transport what will be played in the next tenth of a second and gives the
synthesiser everything that starts in it, each with its exact clock time. The synthesiser
places it on the right sample. Playback is exact however late or irregular the ticks are, as
long as they come more often than the look-ahead.
"""

from __future__ import annotations

from bisect import bisect_left
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import Enum
from fractions import Fraction

from euterpes.core.metronome import Click
from euterpes.core.playback import PlayedNote
from euterpes.core.ports import Synth
from euterpes.core.transport import Stretch, StretchEnd, Transport


class CueKind(Enum):
    """What a :class:`Cue` asks the synthesiser to do."""

    NOTE_OFF = 0
    CLICK = 1
    NOTE_ON = 2


@dataclass(frozen=True, slots=True)
class Cue:
    """One thing for the synthesiser to do at a position of the performance."""

    position: float
    kind: CueKind
    pitch: int = 0
    velocity: int = 0
    channel: int = 0
    accent: bool = False


def voice_channel(note: PlayedNote) -> int:
    """A synthesiser channel per staff and voice, so a note-off releases the right note."""
    return note.staff * 8 + note.voice


def sounds_of(
    notes: Sequence[PlayedNote],
    channel_of: Callable[[PlayedNote], int] = voice_channel,
) -> dict[int, int]:
    """The General MIDI sound of each channel whose staff asks for one."""
    return {channel_of(note): note.program for note in notes if note.program is not None}


def cues(
    notes: Sequence[PlayedNote],
    clicks: Sequence[Click] = (),
    channel_of: Callable[[PlayedNote], int] = voice_channel,
) -> tuple[Cue, ...]:
    """The cues of a performance, sorted by position; at one position releases come first."""
    found = [Cue(click.time, CueKind.CLICK, accent=click.accent) for click in clicks]
    for note in notes:
        channel = channel_of(note)
        found.append(Cue(note.start, CueKind.NOTE_ON, note.pitch, note.velocity, channel))
        found.append(Cue(note.end, CueKind.NOTE_OFF, note.pitch, 0, channel))
    return tuple(sorted(found, key=lambda cue: (cue.position, cue.kind.value)))


class Scheduler:
    """Sends the cues of a performance to a synthesiser as the transport approaches them."""

    def __init__(
        self,
        transport: Transport,
        synth: Synth,
        material: Sequence[Cue] = (),
        lookahead: float = 0.1,
    ) -> None:
        if not lookahead > 0:
            raise ValueError(f"the look-ahead must be positive, got {lookahead}")
        self._transport = transport
        self._synth = synth
        self._lookahead = lookahead
        self._generation = transport.generation
        self._frontier: Fraction | None = None
        self._sounding: Counter[tuple[int, int]] = Counter()
        self._cues: tuple[Cue, ...] = ()
        self._positions: list[float] = []
        self._load(material)

    def set_cues(self, material: Sequence[Cue]) -> None:
        """Replace what is played, from now on. What sounds is faded out."""
        self._load(material)
        self._restart(self._transport.now())

    def tick(self) -> None:
        """Send everything that will be played within the look-ahead and was not sent yet."""
        if self._transport.generation != self._generation:
            self._generation = self._transport.generation
            self._restart(None)
        for stretch in self._transport.upcoming(self._lookahead, self._frontier):
            self._play(stretch)

    def _load(self, material: Sequence[Cue]) -> None:
        self._cues = tuple(sorted(material, key=lambda cue: (cue.position, cue.kind.value)))
        self._positions = [cue.position for cue in self._cues]

    def _restart(self, frontier: Fraction | None) -> None:
        """Forget what was sent and fade out what sounds."""
        self._synth.silence()
        self._sounding.clear()
        self._frontier = frontier

    def _play(self, stretch: Stretch) -> None:
        """Send the cues of one stretch, and release what sounds where playing jumps or ends."""
        first = bisect_left(self._positions, stretch.start)
        last = bisect_left(self._positions, stretch.end)
        for cue in self._cues[first:last]:
            self._send(cue, float(stretch.clock_of(cue.position)))
        if stretch.stop in (StretchEnd.WRAP, StretchEnd.END):
            self._release_all(float(stretch.clock_end))
        self._frontier = stretch.clock_end

    def _send(self, cue: Cue, at: float) -> None:
        key = (cue.pitch, cue.channel)
        if cue.kind is CueKind.CLICK:
            self._synth.click(cue.accent, at)
        elif cue.kind is CueKind.NOTE_ON:
            self._synth.note_on(cue.pitch, cue.velocity, cue.channel, at)
            self._sounding[key] += 1
        elif self._sounding[key] > 0:
            self._synth.note_off(cue.pitch, cue.channel, at)
            self._sounding[key] -= 1

    def _release_all(self, at: float) -> None:
        for (pitch, channel), count in self._sounding.items():
            for _ in range(count):
                self._synth.note_off(pitch, channel, at)
        self._sounding.clear()
