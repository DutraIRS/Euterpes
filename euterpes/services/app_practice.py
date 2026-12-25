"""Practice for the Android app: the desktop's practice service, run without its sound.

The desktop's :class:`~euterpes.services.practice.Practice` judges what is played and says where
the music waits, on a player whose synthesiser here is silent: the app sounds the run itself, from
a MIDI file of the parts it should hear, and keeps that sound where the player's transport is.
Everything given and taken is plain values, for :mod:`euterpes.mobile` to pass as JSON.
"""

from __future__ import annotations

import time
from bisect import bisect_right
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from typing import Any

from euterpes.core.frames import PitchFrame
from euterpes.core.general_midi import holds_its_sound
from euterpes.core.looping import Ramp, bars_region
from euterpes.core.model import Score
from euterpes.core.ports import Clock
from euterpes.core.practice import Calibration, Judgement, Segmenter, Suggestion
from euterpes.core.tuning import DEFAULT_REFERENCE
from euterpes.services.player import Player
from euterpes.services.practice import PEDAL, Played, Practice, PracticeMode, PracticeOptions
from euterpes.services.progress import Progress
from euterpes.services.staff_names import staff_labels
from euterpes.services.takes import RunInfo, TakeRecorder, TakeStore

HEARD_VELOCITY = 80
"""The loudness given to notes heard through the microphone, as on the desktop."""

CALIBRATION_CLICKS = tuple(0.6 + number * 0.6 for number in range(16))
"""When the calibration's clicks are counted, in seconds from the first: 100 a minute, the
first one not counted."""


def calibration(taps: Sequence[float]) -> dict[str, Any]:
    """What taps (seconds from the first click) say of the input delay.

    Returns ``counted``, the taps that answered a click, and ``delay_ms``, the delay measured
    once there are enough, else None.
    """
    state = Calibration(CALIBRATION_CLICKS)
    for at in taps:
        state.tap(float(at))
    delay = state.measure()
    return {
        "counted": state.counted,
        "delay_ms": None if delay is None else round(delay * 1000),
    }


class _SystemClock:
    def now(self) -> float:
        return time.monotonic()


class _Silent:
    """A synthesiser that makes no sound: the app sounds the run from a file."""

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        pass

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        pass

    def click(self, accent: bool, at: float) -> None:
        pass

    def silence(self) -> None:
        pass

    def use_sounds(self, sounds: Mapping[int, int]) -> None:
        pass


class Session:
    """The app's practice: one run at a time, and what is remembered of past ones."""

    def __init__(
        self,
        folder: Path,
        takes: Path,
        clock: Clock | None = None,
        gettext: Callable[[str], str] = lambda text: text,
        ngettext: Callable[[str, str, int], str] | None = None,
        history: bool = True,
    ) -> None:
        self._player = Player(clock or _SystemClock(), _Silent())
        self._gettext, self._ngettext = gettext, ngettext
        """What puts the suggestions into the interface's language; English without them."""
        self._practice = Practice(self._player)
        self._progress = Progress(folder) if history else None
        """The runs remembered, to suggest what to practice; none for a game's bars, whose
        session does not even read the history kept."""
        self.takes = TakeStore(takes)
        """The recorded runs."""
        self._recorder = TakeRecorder(self._player, self._practice, self.takes)
        self._score: Score | None = None
        self._running = False
        self._ears = Segmenter()
        self._onsets: list[float] = []
        self._sounding: list[list[int]] = []
        self._singing: int | None = None
        """The note the microphone hears, not yet ended."""

    # What can be chosen ---------------------------------------------------------------------

    def about(self, score: Score) -> dict[str, Any]:
        """The parts of a score, its first and last bar numbers, and what to practice next."""
        numbers = [bar.number for bar in score.bars]
        return {
            "parts": staff_labels(score, self._gettext),
            "first_bar": min(numbers, default=0),
            "last_bar": max(numbers, default=0),
            "suggestions": self.suggestions(score),
        }

    def suggestions(self, score: Score) -> list[dict[str, Any]]:
        """Up to three things to practice next, in words, with the bars to loop if any."""
        if self._progress is None:
            return []
        parts = staff_labels(score, self._gettext)
        return [
            _suggestion(item, parts, self._gettext, self._ngettext)
            for item in self._progress.suggestions(score)
        ]

    def forget(self) -> None:
        """Delete the practice history (a session that keeps none leaves it alone)."""
        if self._progress is not None:
            self._progress.forget()

    # A run ----------------------------------------------------------------------------------

    def start(self, score: Score, options: Mapping[str, Any]) -> dict[str, Any]:
        """Begin a run from the top (or the loop's start); a run going on is not counted.

        ``options``: ``staves`` (numbers), ``mode`` (``wait`` or ``tempo``), ``hear_part``,
        ``octave_free``, ``any_pitch`` (the rhythm game: only the timing counts), ``keys`` (true
        when keys are played, which tell where a note is let
        go), ``delay_ms``, ``percent`` (of the written tempo), ``count_in`` (bars),
        ``reference`` (A4 in hertz, to name what the microphone hears), and ``loop``: null or
        ``from``, ``to`` (bar numbers), ``slower``, ``start``, ``step``. ``record``: null, or the
        ``title`` and ``text`` of the score, to keep the run (with ``microphone`` true when the
        app records the microphone's sound).
        """
        self._running = False
        self._recorder.discard()  # a run begun again is not kept
        self._practice.stop()
        player = self._player
        self._score = score
        player.load(score)
        player.set_count_in(int(options.get("count_in", 0)))
        player.set_rate(int(options.get("percent", 100)) / 100)
        loop = options.get("loop")
        region = bars_region(score.bars, int(loop["from"]), int(loop["to"])) if loop else None
        ramp = None
        if loop and region is not None and loop.get("slower"):
            ramp = Ramp(int(loop["start"]), int(loop["step"]))
        player.set_loop(region, ramp)
        self._ears = Segmenter(reference=float(options.get("reference", DEFAULT_REFERENCE)))
        self._singing = None
        at: dict[float, list[int]] = {}
        for note in player.notes:
            at.setdefault(note.start, []).append(note.event_id)
        self._onsets = sorted(at)
        self._sounding = [at[onset] for onset in self._onsets]
        staves = frozenset(int(number) for number in options["staves"])
        # How long a note is held is judged as on the desktop: from keys always, and from the
        # microphone only for an instrument that holds its sound, a flute or a voice.
        chosen_staves = [staff for staff in score.staves if staff.number in staves]
        lengths = bool(options.get("keys")) or (
            bool(chosen_staves) and all(holds_its_sound(s.program) for s in chosen_staves)
        )
        chosen = PracticeOptions(
            staves,
            PracticeMode(options.get("mode", PracticeMode.WAIT.value)),
            hear_part=bool(options.get("hear_part")),
            octave_free=bool(options.get("octave_free")),
            any_pitch=bool(options.get("any_pitch")),
            delay=int(options.get("delay_ms", 0)) / 1000,
            lengths=lengths,
        )
        record = options.get("record")
        if record:
            self._recorder.start(
                RunInfo(
                    title=str(record.get("title", "")),
                    created=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    score=str(record.get("text", "")),
                    staves=tuple(sorted(chosen.staves)),
                    mode=chosen.mode.value,
                    delay=chosen.delay,
                    microphone=bool(record.get("microphone")),
                )
            )
        self._practice.start(chosen)
        self._running = True
        return self._state([], with_marks=True)

    def tick(
        self, played: Sequence[Sequence[float]], frames: Sequence[Sequence[float]] = ()
    ) -> dict[str, Any]:
        """Judge what was played since the last tick and move the music on.

        ``played`` rows are keys, ``[pitch, velocity, age]``: velocity 0 releases the key, and
        age is how many seconds ago it happened. The pitch -1 is the sustain pedal, pressed with
        any velocity but 0. ``frames`` are what the microphone heard,
        ``[age, frequency, level]`` in time order, with frequency 0 for no pitch.
        """
        now = self._player.now()
        for pitch, velocity, age in played:
            at = now - float(age)
            if pitch == PEDAL:
                self._practice.pedal(velocity > 0, at)
            else:
                self._practice.note(int(pitch), int(velocity), at)
        if frames:
            self._hear(
                [PitchFrame(now - age, hertz or None, level) for age, hertz, level in frames]
            )
        self._player.tick()
        judged = self._practice.tick()
        self._recorder.judged(judged)
        if self._practice.active:
            self._recorder.sample()
        ended = self._running and not self._practice.active
        if ended:
            self._record()
        return self._state(judged, with_marks=ended or bool(judged))

    @property
    def played(self) -> tuple[Played, ...]:
        """The notes played in this run, each with where on the page it began and ended."""
        return self._practice.played

    @property
    def staves(self) -> frozenset[int]:
        """The staves practiced."""
        return self._practice.options.staves

    @property
    def cursor(self) -> Fraction:
        """Where on the page the music is."""
        return self._player.written_position()

    def stop(self) -> dict[str, Any]:
        """Stop the run where it is; what was played is counted."""
        self._practice.stop()
        if self._running:
            self._record()
        return self._state([], with_marks=True)

    def keep(self, microphone: Path | None = None, age: float = 0.0) -> Path | None:
        """Keep the recording of the run that ended, if one was made.

        ``microphone`` is the app's recording of the microphone, begun ``age`` seconds ago.
        Returns the take's folder, or None if nothing was recorded or played.
        """
        if not self._recorder.recording or self._practice.active:
            return None
        recorded = None if microphone is None else (microphone, self._player.now() - age)
        return self._recorder.stop(recorded)

    def clear(self) -> None:
        """Drop the run and its marks, as when the Practice page is left."""
        if self._running:
            self.stop()
        self._recorder.discard()
        self._practice = Practice(self._player)
        self._recorder = TakeRecorder(self._player, self._practice, self.takes)

    def _hear(self, frames: Sequence[PitchFrame]) -> None:
        """Play the notes found in the microphone's frames.

        A microphone tells only where notes
        begin, so a note ends when the next one begins, or when the sound falls quiet.
        """
        notes = self._ears.feed(frames)
        for note in notes:
            self._release(note.time)
            self._practice.note(note.pitch, HEARD_VELOCITY, note.time)
            self._singing = note.pitch
        if not notes and frames[-1].frequency is None:
            self._release(None)

    def _release(self, at: float | None) -> None:
        if self._singing is not None:
            self._practice.note(self._singing, 0, at)
            self._singing = None

    def _record(self) -> None:
        self._running = False
        if self._score is not None and self._progress is not None:
            self._progress.record(self._score, self._practice.marks.items())

    def _state(self, judged: Sequence[Judgement], with_marks: bool) -> dict[str, Any]:
        practice, player = self._practice, self._player
        position = player.position()
        awaited = practice.awaited
        found: dict[str, Any] = {
            "active": practice.active,
            "position": round(position, 4),
            "percent": round(player.rate * 100),
            "waiting": practice.active and bool(awaited) and self._held(position),
            "awaited": sorted(awaited),
            "hints": sorted(practice.hints),
            "judged": [[item.verdict.value, item.event_id] for item in judged],
            "summary": self._summary(),
        }
        onset = bisect_right(self._onsets, position) - 1
        if practice.active and onset >= 0:
            # The notes that sound now, and for how long they have, for their pulse.
            found["sounding"] = self._sounding[onset]
            found["since"] = round((position - self._onsets[onset]) / player.rate, 3)
        if judged:
            last = judged[-1]
            found["last"] = [last.verdict.value, round(abs(last.offset) * 1000)]
        if with_marks:
            found["marks"] = {str(key): value.value for key, value in practice.marks.items()}
        if not practice.active and self._score is not None:
            found["suggestions"] = self.suggestions(self._score)
        return found

    def _held(self, position: float) -> bool:
        """Whether the music has come to the awaited chord and waits there."""
        follower_gate = self._practice.gate
        return follower_gate is not None and position >= follower_gate - 1e-4

    def _summary(self) -> dict[str, Any]:
        summary = self._practice.summary()
        return {
            "expected": summary.expected,
            "found": summary.found,
            "accuracy": round(summary.accuracy * 100),
            "on_time": round(summary.on_time * 100),
            "correct": summary.correct,
            "early": summary.early,
            "late": summary.late,
            "wrong": summary.wrong,
            "missed": summary.missed,
            "short": summary.short,
            "long": summary.long,
            "perfect": summary.perfect,
        }


def _suggestion(
    item: Suggestion,
    parts: Sequence[str],
    gettext: Callable[[str], str],
    ngettext: Callable[[str, str, int], str] | None,
) -> dict[str, Any]:
    staff = item.staff
    part = parts[staff] if staff is not None and 0 <= staff < len(parts) else ""
    return {
        "text": item.words(part, gettext, ngettext),
        "first_bar": item.first_bar,
        "last_bar": item.last_bar,
        "staff": staff,
    }
