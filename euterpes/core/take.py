"""A take: one recorded practice run, kept to be watched again, heard and exported.

Everything is timed on one clock, in seconds from the moment the run started: the sound the
program made (the other staves and the metronome), the keys you played and how each note was
judged, where the music was at each moment, and when the microphone's recording begins. A take
keeps the score's text as it was, so it replays right after the piece has been edited.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

from euterpes.core.practice import Verdict, worse

FORMAT = 1
"""The version of the take file this program writes."""

ON, OFF, CLICK, SILENCE = "on", "off", "click", "silence"
"""The kinds of sound a take keeps."""

FIRST_SAMPLE = 0.2
"""The most the music may have moved, in seconds, before the first sample of a run or of a loop's
pass: a place that near before the sample was played too."""


@dataclass(frozen=True, slots=True)
class SoundEvent:
    """Something the program sounded.

    Attributes:
        time: Seconds from the start of the run.
        kind: ``on``, ``off``, ``click`` or ``silence``.
        pitch: The MIDI number of a note.
        velocity: How loud a note started, 1 to 127.
        channel: The synthesiser channel: the staff's number for the score's notes.
        accent: Whether a click is the first of its bar.
    """

    time: float
    kind: str
    pitch: int = 0
    velocity: int = 0
    channel: int = 0
    accent: bool = False


@dataclass(frozen=True, slots=True)
class PlayedKey:
    """A key you pressed, or released with velocity 0."""

    time: float
    pitch: int
    velocity: int


@dataclass(frozen=True, slots=True)
class Mark:
    """How one note went.

    Attributes:
        time: When it was judged.
        verdict: Correct, early, late, wrong or missed.
        pitch: The MIDI number played, or the one expected for a missed note.
        position: Where on the performance it was played or due, in seconds.
        event_id: The written event it concerns, or None.
    """

    time: float
    verdict: Verdict
    pitch: int
    position: float
    event_id: int | None = None


@dataclass(frozen=True, slots=True)
class Take:
    """A recorded practice run.

    Attributes:
        title: The piece's title.
        created: When the run started, as ``2026-11-26 18:30:05``.
        score: The score's text as it was.
        staves: The staves you played.
        mode: ``wait`` or ``tempo``.
        duration: How long the run lasted, in seconds.
        track: Where the music was: (time, performance seconds) pairs in time order.
        sounds: What the program sounded.
        keys: The keys you played.
        marks: How your notes were judged, in time order.
        microphone: When the microphone's recording begins, or None if there is none.
        name: A name you gave the take, or empty.
    """

    title: str
    created: str
    score: str
    staves: tuple[int, ...]
    mode: str
    duration: float
    track: tuple[tuple[float, float], ...] = ()
    sounds: tuple[SoundEvent, ...] = ()
    keys: tuple[PlayedKey, ...] = ()
    marks: tuple[Mark, ...] = ()
    microphone: float | None = None
    name: str = ""


def position_at(take: Take, time: float) -> float:
    """Where the music was at a moment of the take, in performance seconds.

    Between two samples it moves evenly; before the first and after the last it holds.
    """
    track = take.track
    if not track:
        return 0.0
    index = bisect_right(track, time, key=lambda sample: sample[0])
    if index == 0:
        return track[0][1]
    if index == len(track):
        return track[-1][1]
    (early, here), (later, there) = track[index - 1], track[index]
    share = (time - early) / (later - early) if later > early else 0.0
    return here + (there - here) * share


def time_at(take: Take, position: float) -> float:
    """The first moment of the take at which the music reached a performance time."""
    return next((time for time, here in take.track if here >= position), take.duration)


def times_at(take: Take, position: float) -> tuple[float, ...]:
    """Every moment of the take at which the music came to a performance time, in time order.

    A loop comes to it once a pass; a run that began after it or ended before it never does.
    """
    found = []
    before = None
    for time, here in take.track:
        if before is None or here < before[1]:  # the run begins, or its loop goes back
            if here - FIRST_SAMPLE <= position <= here:
                found.append(time)
        elif before[1] < position <= here:
            share = (position - before[1]) / (here - before[1])
            found.append(before[0] + (time - before[0]) * share)
        before = time, here
    return tuple(found)


def verdicts_until(take: Take, time: float) -> Mapping[int, Verdict]:
    """The worst verdict of each written event judged up to a moment, as the score coloured it."""
    found: dict[int, Verdict] = {}
    for mark in take.marks:
        if mark.time > time:
            break
        if mark.event_id is not None:
            before = found.get(mark.event_id)
            found[mark.event_id] = mark.verdict if before is None else worse(before, mark.verdict)
    return found


def marks_between(take: Take, after: float, until: float) -> tuple[Mark, ...]:
    """The marks given after one moment and up to another, for their effects."""
    return tuple(mark for mark in take.marks if after < mark.time <= until)


def mistakes(take: Take) -> tuple[Mark, ...]:
    """Every note that did not go right: early, late, wrong or missed."""
    return tuple(mark for mark in take.marks if mark.verdict is not Verdict.CORRECT)


def keys_until(take: Take, time: float) -> tuple[tuple[int, float, float | None], ...]:
    """The keys pressed up to a moment: pitch, when pressed, and when released or None."""
    held: list[tuple[int, float, float | None]] = []
    for key in take.keys:
        if key.time > time:
            break
        if key.velocity > 0:
            held.append((key.pitch, key.time, None))
            continue
        for index in range(len(held) - 1, -1, -1):
            pitch, start, end = held[index]
            if pitch == key.pitch and end is None:
                held[index] = (pitch, start, key.time)
                break
    return tuple(held)


LIVE_CHANNEL = 127
"""The channel the program sounds your keys on, as an echo: a mix adds your keys itself."""


def sounded_notes(take: Take, with_keys: bool) -> tuple[tuple[float, float, int, int], ...]:
    """The notes to be heard in a take, as (start, end, pitch, velocity) in the take's seconds.

    The program's own notes, and with ``with_keys`` (there is no recording of a microphone) the
    keys you played. A silence ends what sounds, as does the end of the take.
    """
    changes = [
        (event.time, event.kind, event.pitch, event.velocity, event.channel)
        for event in take.sounds
        if event.channel != LIVE_CHANNEL and event.kind != CLICK
    ]
    if with_keys:
        changes += [
            (key.time, ON if key.velocity else OFF, key.pitch, key.velocity, -1)
            for key in take.keys
        ]
    found = []
    held: dict[tuple[int, int], tuple[float, int]] = {}
    for time, kind, pitch, velocity, channel in sorted(changes, key=lambda change: change[0]):
        if kind == SILENCE:
            ended = list(held)
        else:
            ended = [(channel, pitch)] if (channel, pitch) in held else []
        for key in ended:
            start, loudness = held.pop(key)
            found.append((start, time, key[1], loudness))
        if kind == ON:
            held[channel, pitch] = (time, velocity)
    found += [(start, take.duration, key[1], loudness) for key, (start, loudness) in held.items()]
    return tuple(sorted(found))


def to_data(take: Take) -> dict[str, Any]:
    """The take as plain values, ready to be written as JSON."""
    data = asdict(take)
    data["format"] = FORMAT
    data["marks"] = [{**item, "verdict": item["verdict"].value} for item in data["marks"]]
    return data


def from_data(data: Mapping[str, Any]) -> Take:
    """A take read back from :func:`to_data`'s values.

    Raises:
        ValueError: If the values are not a take this program can read.
    """
    try:
        if data["format"] != FORMAT:
            raise ValueError("this take was written by another version of the program")
        microphone = data["microphone"]
        return Take(
            title=str(data["title"]),
            created=str(data["created"]),
            score=str(data["score"]),
            staves=tuple(int(number) for number in data["staves"]),
            mode=str(data["mode"]),
            duration=float(data["duration"]),
            track=tuple((float(time), float(here)) for time, here in data["track"]),
            sounds=tuple(SoundEvent(**item) for item in data["sounds"]),
            keys=tuple(PlayedKey(**item) for item in data["keys"]),
            marks=tuple(
                Mark(**{**item, "verdict": Verdict(item["verdict"])}) for item in data["marks"]
            ),
            microphone=None if microphone is None else float(microphone),
            name=str(data.get("name", "")),
        )
    except (KeyError, TypeError) as error:
        raise ValueError(f"not a take: {error!r}") from error
