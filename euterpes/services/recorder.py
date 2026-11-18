"""Recording what is played: notes from any input, timed against the metronome.

The recorder collects notes with :meth:`Recorder.note` from the keyboard, a MIDI port or the
microphone (any thread may call it) and stamps them on the player's clock. The metronome is the
player's stand-alone pulse, with a count-in of whole bars before the first bar. Notes are kept
in memory only, never more than :data:`~euterpes.core.recording.MAX_SECONDS` of playing, and
nothing is written anywhere: the take goes out of :meth:`Recorder.stop` and is notated by the
caller. Without the metronome there is no count-in and the first note is the first beat.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from euterpes.core.model import TimeSignature
from euterpes.core.recording import MAX_NOTES, MAX_SECONDS, Take, TakenNote, beat_seconds
from euterpes.services.player import Player

INBOX_LIMIT = 4096
"""The most key events kept between two ticks."""


@dataclass(frozen=True, slots=True)
class RecordingProgress:
    """Where a recording is, for the display.

    Attributes:
        counting_in: Whether the count-in is still going.
        bar: The bar being played, from 1; 0 during the count-in.
        beat: The beat in that bar, from 1.
        seconds: How long it has run, count-in excluded.
    """

    counting_in: bool
    bar: int
    beat: int
    seconds: float


class Recorder:
    """Records notes against the player's clock and metronome."""

    def __init__(self, player: Player) -> None:
        self._player = player
        self._inbox: deque[tuple[int, int, float]] = deque(maxlen=INBOX_LIMIT)
        self._active = False
        self._notes: list[TakenNote] = []
        self._held: dict[int, tuple[float, int]] = {}
        self._beat = 0.5
        self._time = TimeSignature(4, 4)
        self._origin = 0.0
        self._first_note = True
        self._metronome = True
        self._voice = False
        self._stopped_at = 0.0
        self._started = 0.0
        self._truncated = False

    @property
    def active(self) -> bool:
        """Whether a recording is going on."""
        return self._active

    @property
    def truncated(self) -> bool:
        """Whether the last recording hit its limit and dropped what came after."""
        return self._truncated

    def start(
        self,
        tempo: float,
        time: TimeSignature,
        count_in: int = 1,
        metronome: bool = True,
        single_voice: bool = False,
    ) -> None:
        """Begin recording.

        Args:
            tempo: Crotchets a minute.
            time: The time signature, which sets the metronome's accents.
            count_in: Whole bars of clicks before the first bar. Needs the metronome.
            metronome: Whether to click. Without it the first note starts the first bar.
            single_voice: Whether a note ends the one before it, as with a microphone, which
                tells when notes begin but not when they end.
        """
        self._inbox.clear()
        self._notes, self._held = [], {}
        self._time, self._beat = time, beat_seconds(tempo, time)
        self._metronome, self._voice = metronome, single_voice
        self._truncated = False
        self._first_note = True
        self._active = True
        if metronome:
            self._player.start_pulse(60.0 / self._beat, time.numerator)
            self._origin = (
                self._player.pulse_origin + max(count_in, 0) * time.numerator * self._beat
            )
        else:
            self._origin = self._player.now()
        self._stopped_at = self._origin
        self._started = self._player.pulse_origin if metronome else self._origin

    def note(self, pitch: int, velocity: int, at: float | None = None) -> None:
        """A key was pressed, or released with velocity 0. Safe to call from any thread.

        Args:
            pitch: The MIDI number.
            velocity: How hard, 1 to 127; 0 for a release.
            at: When it happened on the player's clock; now if None.
        """
        if self._active:
            self._inbox.append((pitch, velocity, self._player.now() if at is None else at))

    def tick(self) -> RecordingProgress:
        """Take in the notes that arrived, and report where the recording is."""
        self._drain()
        now = self._player.now()
        if self._active and now - self._started > MAX_SECONDS:
            self._truncated = True
            self._halt(now)
        return self._progress(now)

    def stop(self) -> Take:
        """End the recording and hand over the notes, timed from the first beat."""
        now = self._player.now()
        if self._active:
            self._drain()
            self._halt(now)
        return self._take()

    def _halt(self, now: float) -> None:
        """Close the notes still held and stop the metronome."""
        for pitch in list(self._held):
            self._release(pitch, now)
        self._active = False
        self._stopped_at = now
        if self._metronome:
            self._player.stop_pulse()

    def _drain(self) -> None:
        while self._inbox:
            pitch, velocity, at = self._inbox.popleft()
            if velocity <= 0:
                self._release(pitch, at)
            else:
                self._press(pitch, velocity, at)

    def _press(self, pitch: int, velocity: int, at: float) -> None:
        if self._first_note and not self._metronome:
            self._origin = at
        if at < self._origin - self._beat / 2 or at - self._started > MAX_SECONDS:
            return
        self._first_note = False
        if self._voice:
            for held in list(self._held):
                self._release(held, at)
        if pitch in self._held:
            self._release(pitch, at)
        self._held[pitch] = (at, velocity)

    def _release(self, pitch: int, at: float) -> None:
        held = self._held.pop(pitch, None)
        if held is None:
            return
        if len(self._notes) >= MAX_NOTES:
            self._truncated = True
            return
        start, velocity = held
        self._notes.append(TakenNote(pitch, start, max(at, start), velocity))

    def _take(self) -> Take:
        notes = sorted(self._notes, key=lambda note: (note.start, note.pitch))
        return Take(
            tuple(
                TakenNote(
                    note.pitch,
                    max(note.start - self._origin, 0.0),
                    max(note.end - self._origin, 0.0),
                    note.velocity,
                )
                for note in notes
            ),
            self._truncated,
        )

    def _progress(self, now: float) -> RecordingProgress:
        if not self._active:
            return RecordingProgress(False, 0, 1, max(self._stopped_at - self._origin, 0.0))
        elapsed = now - self._origin
        if elapsed < 0 and self._metronome:
            return RecordingProgress(True, 0, 1, 0.0)
        beats = int(max(elapsed, 0.0) // self._beat)
        per_bar = self._time.numerator
        return RecordingProgress(
            False, beats // per_bar + 1, beats % per_bar + 1, max(elapsed, 0.0)
        )
