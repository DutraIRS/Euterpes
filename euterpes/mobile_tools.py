"""Android metronome and tuning operations."""

from __future__ import annotations

import json
from typing import Any

from euterpes.core.metronome import marking
from euterpes.core.tuning import (
    STRINGS,
    SessionSummary,
    frequency_of,
    note_name,
    plain_first,
)
from euterpes.mobile_runtime import state
from euterpes.mobile_score import _named, _r

_DIGITS = 3


def tap(seconds: float) -> float:
    """Record a tap on the Tap button at a time in seconds; the tempo found, or 0 after one."""
    return state().taps.tap(seconds) or 0.0


def tempo_word(per_minute: float) -> str:
    """The Italian word for a tempo, such as ``Andante``."""
    return marking(per_minute)


def tuner_strings(reference: float = 440.0) -> str:
    """Each instrument's open strings, with their names and frequencies at a tuning of A4."""
    return json.dumps(
        {key: [_note(midi, reference) for midi in strings] for key, strings in STRINGS.items()},
        ensure_ascii=False,
    )


def note(midi: int, reference: float = 440.0) -> str:
    """A note's name, octave and frequency at a tuning of A4, as JSON."""
    return json.dumps(_note(midi, reference), ensure_ascii=False)


def note_names() -> str:
    """Every MIDI note's names with their octaves, the one without an accidental first."""
    return json.dumps(
        [[f"{_named(name)}{octave}" for name, octave in plain_first(m)] for m in range(128)],
        ensure_ascii=False,
    )


def tuning_add(readings: str, unfolded: bool = False) -> str:
    """Add readings (JSON rows ``[seconds, cents]``) to the tuning session.

    ``unfolded`` says the cents are the distance to a goal note. Returns the session's chart as
    JSON: ``slice`` (seconds a point stands for), ``readings`` and the ``summary`` or null.
    """
    for seconds, cents in json.loads(readings):
        state().tuning.add(float(seconds), float(cents), unfolded=unfolded)
    return json.dumps(
        {
            "slice": state().tuning.slice_seconds,
            "readings": [[_r(at), _r(cents)] for at, cents in state().tuning.readings],
            "summary": _summary(state().tuning.summary()),
        }
    )


def tuning_end() -> str:
    """End the tuning session: its summary as JSON (or null), and start afresh."""
    summary = state().tuning.summary()
    state().tuning.clear()
    return json.dumps(_summary(summary))


def _summary(summary: SessionSummary | None) -> dict[str, Any] | None:
    if summary is None:
        return None
    return {
        "minutes": _r(summary.minutes),
        "share": _r(summary.in_tune_share),
        "drift": _r(summary.drift_per_minute),
        "trend": summary.trend,
    }


def _note(midi: int, reference: float) -> dict[str, Any]:
    name, octave = note_name(midi)
    hertz = _r(frequency_of(midi, reference))
    return {"midi": midi, "name": _named(name), "octave": octave, "hz": hertz}
