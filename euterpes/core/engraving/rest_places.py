"""Where the rests of a score stand between and beside the notes of other voices."""

from __future__ import annotations

from euterpes.core.engraving.analysis import Analysis, Placed, positions
from euterpes.core.engraving.beam_quanting import unbeamed_stem_end
from euterpes.core.engraving.notation import beam_count, has_stem, staff_position
from euterpes.core.engraving.rests import HEAD, WHOLE, clear_place, hung, usual_place
from euterpes.core.model import Event, EventKind


def rest_place(analysis: Analysis, item: Placed) -> int:
    """Where a rest stands: where the file sets it, else on its voice's side, clear of notes.

    Only notes that begin with it are in its way; the rest of a whole bar, set in its middle,
    gives way to none. In a voice that has no side the stem direction asked for is the way.
    Found once, however often its line is drawn.
    """
    places = analysis.rest_places
    if item.event.id not in places:
        places[item.event.id] = _found_place(analysis, item)
    return places[item.event.id]


def _found_place(analysis: Analysis, item: Placed) -> int:
    event, staff = item.event, item.staff
    whole_bar = event.kind is EventKind.MEASURE_REST
    log = WHOLE if whole_bar else event.duration.log2
    given = event.place("MultiMeasureRest.staff-position" if whole_bar else "Rest.staff-position")
    if event.rest_pitch is not None:
        return hung(staff_position(event.rest_pitch, staff.clef_at(event.onset)), log)
    if given:
        return hung(given[0], log)
    side = 0 if item.number == 0 else (1 if item.number % 2 else -1)
    place = usual_place(log, side)
    beside = [] if whole_bar else _begun_with(analysis, item)
    if not beside:
        return place
    ends: list[float] = []
    for other in beside:
        heads = positions(other, staff)
        up = analysis.up.get(other.id, True)
        ends += (min(heads) - HEAD, max(heads) + HEAD)
        if has_stem(other.duration):
            flags = beam_count(other.duration)
            ends.append(unbeamed_stem_end((min(heads), max(heads)), up, flags))
    return clear_place(log, place, side or event.stem or -1, (min(ends), max(ends)))


def _begun_with(analysis: Analysis, item: Placed) -> list[Event]:
    """The notes of the other voices of a rest's staff that begin when it does."""
    event = item.event
    return [
        each.event
        for each in analysis.events_between(item.staff.number, event.onset, event.end)
        if each.event.onset == event.onset
        and each.event.kind is EventKind.NOTE
        and not each.event.grace
        and each.voice is not item.voice
    ]
