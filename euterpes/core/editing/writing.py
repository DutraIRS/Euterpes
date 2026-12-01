"""Which note is meant on the staff: the pitch a letter, a drag or a click writes, and where."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.engraving import Layout, Place
from euterpes.core.engraving.notation import MIDDLE_LINE, TOP_LINE, pitch_at
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.note_edits import add_to_chord, fill_rest, insert_after
from euterpes.core.model import Event, EventKind, GroupKind, Score, Staff, Voice
from euterpes.core.pitch import Pitch

LEDGER_REACH = 14
"""How far from the middle line a dragged note may go, in half spaces: five ledger lines."""

SHIFT_MINIMUM = 1.5
"""How far sideways, in staff spaces, a drag must go to move a note to another beat."""


def goes_sideways(across: float, down: float) -> bool:
    """Whether a drag by so many staff spaces moves the note in time.

    It does when it goes well across, over a note's width; one mostly up or down changes only
    the pitch.
    """
    return abs(across) >= SHIFT_MINIMUM and 2 * abs(across) >= abs(down)


def pitch_steps(sideways: bool, down: float, steps: int) -> int:
    """The steps of pitch a drag asks for.

    A move in time that strays up or down by less than a staff space keeps the pitch.
    """
    return 0 if sideways and abs(down) < 1 else steps


def drag_target(
    score: Score,
    layout: Layout,
    note_of: tuple[int, int],
    staff_of: tuple[int, int],
    steps: int,
    selected: frozenset[int],
) -> tuple[int | None, int, int]:
    """Where a dragged note lands: the other staff of its instrument, its steps and its place.

    The pitch follows the pointer a step at a time. Once another staff under the same brace
    (a piano's two hands) shows that pitch with fewer ledger lines than the note's own, the
    note goes there, as written music would have it. No staff takes it further than five
    ledger lines. Several notes dragged together stay on their staves.

    Args:
        score: The score.
        layout: How it is laid out.
        note_of: The event dragged, and which of its notes.
        staff_of: The number of the staff it is on, and the line of music.
        steps: How many half spaces it has been dragged up.
        selected: The events selected.

    Returns:
        The other staff or None, the steps to move by, and where the note then stands on the
        staff it is on or goes to: half spaces above the middle line.
    """
    (event_id, note), (staff, system) = note_of, staff_of
    event = next((e for e in score.events() if e.id == event_id), None)
    staves = {item.number: item for item in score.staves}
    if event is None or not 0 <= note < len(event.notes) or staff not in staves:
        return None, steps, 0
    target = event.notes[note].pitch.diatonic + steps

    def middle(number: int) -> int:
        return MIDDLE_LINE[staves[number].clef_at(event.onset)]

    def ledgers(number: int) -> int:
        return max(abs(target - middle(number)) - TOP_LINE, 0)

    if event_id in selected and len(selected) > 1:
        return None, steps, target - middle(staff)
    family = _braced_with(score, layout, staff, system)
    best = min(family, key=lambda number: (ledgers(number), number != staff))
    position = target - middle(best)
    reached = min(max(position, -LEDGER_REACH), LEDGER_REACH)
    return (best if best != staff else None), steps + reached - position, reached


def _braced_with(score: Score, layout: Layout, staff: int, system: int) -> list[int]:
    """The staves of the line under the same brace as ``staff``; itself when unbraced."""
    shown = layout.systems[system].staff_numbers if 0 <= system < len(layout.systems) else ()
    for group in score.groups:
        if group.kind is GroupKind.BRACE and staff in group.staves:
            return [number for number in group.staves if number in shown] or [staff]
    return [staff]


def home_voice(score: Score, event_id: int) -> tuple[int, int] | None:
    """Which staff and voice (their indices) hold an event, or None."""
    return next(
        (
            (staff_index, voice_index)
            for staff_index, staff in enumerate(score.staves)
            for voice_index, voice in enumerate(staff.voices)
            if any(e.id == event_id for e in voice.events)
        ),
        None,
    )


def beat_target(score: Score, event_id: int, position: Fraction) -> Event | None:
    """The note or rest of a dragged note's own voice that sounds at a position, or None."""
    home = home_voice(score, event_id)
    if home is None:
        return None
    events = score.staves[home[0]].voices[home[1]].events
    return next(
        (e for e in events if not e.grace and e.onset <= position < e.onset + e.length), None
    )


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
