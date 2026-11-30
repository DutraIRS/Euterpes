"""Which note is meant on the staff: the pitch a letter, a drag or a click writes, and where."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.engraving import Place
from euterpes.core.engraving.notation import pitch_at
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import add_to_chord, fill_rest, insert_after
from euterpes.core.model import Event, EventKind, Score, Staff, Voice
from euterpes.core.pitch import STEP_NAMES, Pitch
from euterpes.ui import names


def shown(pitch: Pitch) -> str:
    """A pitch's name as people read it: ``F♯5``, ``B♭4``."""
    signs = {-2: "♭♭", -1: "♭", 0: "", 1: "♯", 2: "♯♯"}
    return names.display(f"{STEP_NAMES[pitch.step]}{signs[pitch.alter]}{pitch.octave}")


def letter_pitch(staff: Staff, event: Event, letter: str) -> Pitch:
    """The pitch a typed letter writes after an event: the one nearest to its note."""
    key = staff.key_at(event.onset)
    step = "cdefgab".index(letter)
    near = event.notes[0].pitch if event.notes else Pitch(step, 0, 4)
    diatonic = min(
        (near.octave + shift) * 7 + step
        for shift in (-1, 0, 1)
        if abs((near.octave + shift) * 7 + step - near.diatonic) <= 3
    )
    return Pitch.from_diatonic(diatonic, key.alteration(step))


def dragged_pitch(staff: Staff, event: Event, current: Pitch, steps: int) -> Pitch:
    """The pitch a note of an event takes, dragged some steps along its staff."""
    if steps % 7 == 0:
        return Pitch(current.step, current.alter, current.octave + steps // 7)
    diatonic = current.diatonic + steps
    key = staff.key_at(event.onset)
    return Pitch.from_diatonic(diatonic, key.alteration(diatonic % 7))


def sounding_at(score: Score, place: Place) -> Event | None:
    """The event of the clicked staff that sounds at the place, the nearest voice first."""
    if place.staff >= len(score.staves):
        return None
    staff = score.staves[place.staff]
    found = [e for v in staff.voices if (e := _event_at(v.events, place.position))]
    return found[0] if found else None


@dataclass(frozen=True, slots=True)
class Writing:
    """The edit a click on the staff makes.

    Attributes:
        make: The edit of :mod:`note_edits`.
        arguments: What it takes after the document.
        pitch: The note written, to be heard.
        cut_short: Whether the note asked for is longer than the rest it fills.
    """

    make: Callable[..., TextEdit]
    arguments: tuple[object, ...]
    pitch: Pitch
    cut_short: bool = False


def writing_at(staff: Staff, place: Place, duration: Duration) -> Writing | None:
    """A note at a place on the staff: into a rest there, onto a note there, or at the end.

    None when the staff has no note written in the text to go by.
    """
    shift = next(
        (
            e.ottava
            for v in staff.voices
            if (e := _event_at(v.events, place.position)) is not None and e.ottava
        ),
        0,
    )  # under an octave sign a note sounds an octave from where it is clicked
    pitch = pitch_at(
        place.step + 7 * shift,
        staff.clef_at(place.position),
        staff.key_at(place.position),
    )
    voices = [v for v in staff.voices if any(e.span is not None for e in v.events)]
    if not voices:
        return None
    here = _target(voices, place.position, pitch, place.step)
    if here is not None and here.kind is EventKind.NOTE:
        return Writing(add_to_chord, (here.id, pitch), pitch)
    if here is not None:
        longer = duration.length > here.length
        return Writing(fill_rest, (here.id, pitch, duration), pitch, cut_short=longer)
    # Past the end: after the last note of the voice that goes furthest.
    ends = [[e for e in v.events if e.span is not None][-1] for v in voices]
    last = max(ends, key=lambda e: e.end)
    return Writing(insert_after, (last.id, pitch, duration), pitch)


def _target(voices: list[Voice], position: Fraction, pitch: Pitch, step: int) -> Event | None:
    """The event a note written at a position goes into, of the voice it most likely belongs to.

    A rest sounding there is filled first: the upper voice's for a note on or above the middle
    line, the lower voice's below it. Otherwise the note joins the chord nearest it in pitch.
    None when no voice has music there.
    """
    here = [e for v in voices if (e := _event_at(v.events, position)) is not None]
    rests = [e for e in here if e.kind is not EventKind.NOTE]
    if rests:
        return rests[0] if step >= 0 else rests[-1]
    if not here:
        return None
    return min(here, key=lambda e: min(abs(n.pitch.midi - pitch.midi) for n in e.notes))


def _event_at(events: tuple[Event, ...], position: Fraction) -> Event | None:
    """The event sounding at a position, or None past the end."""
    return next(
        (e for e in events if e.span is not None and e.onset <= position < e.end),
        None,
    )
