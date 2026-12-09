"""Android recording into notation: notes played, timed on the app's clock, written as a score.

The desktop's recorder (:class:`~euterpes.services.recorder.Recorder`) collects what is played
and :func:`~euterpes.core.recording.take_to_score` notates it, as the desktop's Record window
does. The app sounds the metronome and the notes itself, so it keeps the time: every call says
what time it is on the app's clock, and every key and every frame the microphone heard comes
with its own time on that clock. Notes are kept in memory only; the score written from them is
unsaved until the player saves it, the app keeping a draft of it meanwhile.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.frames import PitchFrame
from euterpes.core.importers.writing import write_score
from euterpes.core.model import TimeSignature
from euterpes.core.practice import Segmenter
from euterpes.core.recording import GRIDS, MAX_SECONDS, beat_seconds, take_to_score
from euterpes.core.tuning import DEFAULT_REFERENCE
from euterpes.mobile_library import open_text
from euterpes.mobile_runtime import state
from euterpes.services.app_practice import HEARD_VELOCITY
from euterpes.services.player import Player
from euterpes.services.recorder import Recorder


class _AppClock:
    """The app's clock: the time it gave with its last call, in seconds."""

    def __init__(self, time: float) -> None:
        self.time = time

    def now(self) -> float:
        """The time the app gave last."""
        return self.time


class _Silent:
    """A synthesiser that makes no sound: the app sounds the clicks and the notes itself."""

    def note_on(self, pitch: int, velocity: int, channel: int, at: float) -> None:
        """Sound nothing."""

    def note_off(self, pitch: int, channel: int, at: float) -> None:
        """Sound nothing."""

    def click(self, accent: bool, at: float) -> None:
        """Sound nothing."""

    def silence(self) -> None:
        """Sound nothing."""

    def use_sounds(self, sounds: Mapping[int, int]) -> None:
        """Sound nothing."""


@dataclass(slots=True)
class Recording:
    """A recording going on: the desktop's recorder on the app's clock, and its choices.

    Attributes:
        clock: The app's clock, set at every call.
        recorder: What collects the notes.
        ears: What finds the notes in the microphone's frames.
        tempo: Crotchets a minute.
        time: The time signature.
        grid: The note value positions are rounded to.
        title: The title of the score it makes.
    """

    clock: _AppClock
    recorder: Recorder
    ears: Segmenter
    tempo: int
    time: TimeSignature
    grid: Fraction
    title: str


def record_start(options: str) -> str:
    """Begin recording what is played; a recording going on is thrown away.

    ``options`` is JSON: ``tempo`` (crotchets a minute), ``time`` (``[upper, lower]``),
    ``count_in`` (whole bars of clicks first), ``metronome`` (without it the first note starts
    the first bar), ``microphone`` (one voice, which tells when notes begin but not when they
    end), ``grid`` (the lower number of the note value to round to: 8, 16 or 32), ``reference``
    (A4 in hertz, to name what the microphone hears), ``title`` (of the score it makes) and
    ``now``, the time on the app's clock.

    Returns JSON with ``origin``, the time of the metronome's first click on the app's clock,
    where the app's clicks begin, and ``per_minute``, its clicks a minute.

    Raises:
        ValueError: If the tempo, time signature or grid is not one a recording can have.
    """
    record_cancel()
    chosen = json.loads(options)
    tempo = int(chosen["tempo"])
    if tempo <= 0:
        raise ValueError(f"not a tempo: {tempo}")
    upper, lower = (int(number) for number in chosen["time"])
    time = TimeSignature(upper, lower)
    grid = Fraction(1, int(chosen.get("grid", 16)))
    if grid not in GRIDS:
        raise ValueError(f"not a note value a recording is rounded to: {grid}")
    metronome = bool(chosen.get("metronome", True))
    clock = _AppClock(float(chosen.get("now", 0.0)))
    player = Player(clock, _Silent())
    recorder = Recorder(player)
    recorder.start(
        tempo,
        time,
        int(chosen.get("count_in", 1)),
        metronome,
        single_voice=bool(chosen.get("microphone")),
    )
    ears = Segmenter(reference=float(chosen.get("reference", DEFAULT_REFERENCE)))
    title = str(chosen.get("title", ""))
    state().recording = Recording(clock, recorder, ears, tempo, time, grid, title)
    return json.dumps(
        {
            "origin": player.pulse_origin if metronome else clock.time,
            "per_minute": 60.0 / beat_seconds(tempo, time),
        }
    )


def record_tick(played: str = "[]", frames: str = "[]", now: float = 0.0) -> str:
    """Take in what was played since the last tick, and say where the recording is.

    ``played`` rows are keys, ``[pitch, velocity, time]`` with velocity 0 for a release;
    ``frames`` what the microphone heard, ``[time, frequency, level]`` in time order with
    frequency 0 for no pitch. Their times are on the app's clock, and ``now`` is the time of
    this tick.

    Returns JSON: ``active`` (false once the recording reached its limit, which the app ends
    as Stop does), ``counting_in``, and the ``bar`` and ``beat`` being played.

    Raises:
        RuntimeError: If nothing is being recorded.
    """
    recording = _recording()
    recording.clock.time = now
    _take_in(recording, json.loads(played), json.loads(frames))
    progress = recording.recorder.tick()
    return json.dumps(
        {
            "active": recording.recorder.active,
            "counting_in": progress.counting_in,
            "bar": progress.bar,
            "beat": progress.beat,
        }
    )


def record_stop(played: str = "[]", frames: str = "[]", now: float = 0.0) -> str:
    """End the recording, write it down and open it as the score shown, unsaved.

    ``played``, ``frames`` and ``now`` are the last of what was played, as
    :func:`record_tick` takes them.

    Returns JSON: ``opened``, what :func:`~euterpes.mobile_library.open_text` returns of the
    new score, or null when nothing was played; ``truncated``, whether playing went on past
    the limit, and that limit in ``minutes``.

    Raises:
        RuntimeError: If nothing is being recorded.
    """
    recording = _recording()
    recording.clock.time = now
    _take_in(recording, json.loads(played), json.loads(frames))
    take = recording.recorder.stop()
    state().recording = None
    opened = None
    if take.notes:
        score = take_to_score(
            take, recording.tempo, recording.time, recording.grid, title=recording.title
        )
        opened = json.loads(open_text(write_score(score)))
    return json.dumps(
        {"opened": opened, "truncated": take.truncated, "minutes": MAX_SECONDS // 60},
        ensure_ascii=False,
    )


def record_cancel() -> str:
    """Throw a recording away, as when its window is closed; nothing happens without one."""
    recording = state().recording
    state().recording = None
    if recording is not None:
        recording.recorder.stop()
    return ""


def _recording() -> Recording:
    recording = state().recording
    if recording is None:
        raise RuntimeError("nothing is being recorded")
    return recording


def _take_in(
    recording: Recording, played: Sequence[Sequence[float]], frames: Sequence[Sequence[float]]
) -> None:
    """Give the recorder the keys played and the notes heard in the frames, in time order.

    A note heard ends the one before it, as the recorder does for one voice, so the keys and
    the microphone's notes are merged by their times, not taken one source after the other.
    """
    notes = [(float(at), int(pitch), int(velocity)) for pitch, velocity, at in played]
    heard = recording.ears.feed(
        PitchFrame(float(at), float(hertz) or None, float(level)) for at, hertz, level in frames
    )
    notes += [(note.time, note.pitch, HEARD_VELOCITY) for note in heard]
    for at, pitch, velocity in sorted(notes, key=lambda note: note[0]):
        recording.recorder.note(pitch, velocity, at)
