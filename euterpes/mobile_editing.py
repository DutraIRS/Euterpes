"""Android score and staff editing operations."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator
from dataclasses import replace

from euterpes.core.editing.armed import BAR_TOOLS, ArmedTools
from euterpes.core.editing.bar_tools import handle_at, handles
from euterpes.core.editing.writing import drag_target, dragged_pitch, goes_sideways, pitch_steps
from euterpes.core.engraving import (
    Hit,
    Layout,
    Place,
)
from euterpes.core.engraving.drawing import LYRIC_TOP
from euterpes.core.importers.writing import write_score
from euterpes.core.instruments import INSTRUMENTS, by_name, out_of_range_notes
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.editing import (
    insert_staff,
    move_staff,
    note_language,
    part_text,
    staff_text,
)
from euterpes.core.lilypond.instrument_edits import assign_instrument, rename_staff
from euterpes.core.lilypond.note_edits import EditError
from euterpes.core.lilypond.note_edits import transpose as transpose_notes
from euterpes.core.model import Score
from euterpes.core.parts import extract_part
from euterpes.core.pitch import Interval
from euterpes.core.symbols import GROUPS, KEYS
from euterpes.core.tuning import (
    note_name,
)
from euterpes.mobile_library import open_text
from euterpes.mobile_runtime import state
from euterpes.mobile_score import _current, _named, _Open, _r

SOON = ("scribble",)
FINGER_REACH = 1.8
LEDGER_REACH = 14


def palette() -> str:
    """The desktop's palette: each ribbon tab's captioned groups of symbols, and every key.

    Android keeps note groups on Write. Symbols that do nothing yet are left out.
    """
    groups = [
        {
            "caption": group.caption,
            "tab": "write" if group.tab == "notes" else group.tab,
            "symbols": [[s.command, s.glyph, s.tip] for s in group if s.command not in SOON],
        }
        for group in GROUPS
    ]
    return json.dumps({"groups": groups, "keys": [list(key) for key in KEYS]}, ensure_ascii=False)


def set_text(text: str) -> str:
    """The score's text as typed in the text panel: read it again, as :func:`open_text` does."""
    owner = state().owner
    opened = state().opened
    folder = opened.folder if opened is not None else None
    shown = open_text(text, str(folder) if folder is not None else "")
    state().owner = owner
    return shown


def staff_tool(command: str) -> str:
    """A palette symbol or a button of the ribbon: arm it, stop it, or do it to the selection.

    Returns JSON with whether the text ``changed``, the ``chosen`` events, the ``armed`` tool's
    command (or null), whether a span tool is ``waiting`` for its last note, a ``message`` to
    show, a ``sound`` (a MIDI pitch, or null) and, when the text changed, the new ``text`` and
    what :func:`open_text` tells of the score.
    """
    return _staff(lambda held: held.tool(command))


def staff_word(text: str, hyphen: bool = False, step: int = 0) -> str:
    """Write what the box open on a note holds, then go on ``step`` notes (0: close it).

    Answers as :func:`staff_tool` does.
    """
    return _staff(lambda held: held.type_word(text, hyphen, step))


def staff_entry_place() -> str:
    """Where the box for words stands on the sheets last engraved, as JSON.

    ``[page, x, y]`` is the middle of its top, in staff spaces, under the note's staff as the
    desktop opens it; ``[]`` with no box open.
    """
    state().tools.open(_current().text)
    entry = state().tools.entry
    laid = state().laid
    if entry is None or laid is None:
        return "[]"
    layout, sheets = laid
    box = layout.box_of(entry.event)
    event = next((e for e in state().tools.score.events() if e.id == entry.event), None)
    if box is None or event is None:
        return "[]"
    middle = (box.top + box.bottom) / 2
    for number, systems in enumerate(sheets.pages):
        for system in systems:
            if system.start <= event.onset <= system.end and system.staff_tops:
                # The note's staff: the lowest top line not far below the note itself.
                above = [top for top in system.staff_tops if top <= middle + 3]
                if middle > system.staff_tops[-1] + 12:
                    continue
                staff = max(above) if above else system.staff_tops[0]
                x = (box.left + box.right) / 2 + sheets.dx
                return json.dumps([number, _r(x), _r(staff + LYRIC_TOP - 1.6 + sheets.dy(number))])
    return "[]"


def staff_stop() -> str:
    """Put the armed tool down and forget the selection, as :func:`staff_tool` tells it."""

    def stop(held: ArmedTools) -> None:
        held.stop()
        held.sweep(())

    return _staff(stop)


def staff_tap(page: int, x: float, y: float, hold: bool = False) -> str:
    """A tap on a sheet, in its staff spaces; with ``hold`` it adds a note to the selection.

    Answers as :func:`staff_tool` does. A tap is read against the sheets last engraved.
    """

    def tap(held: ArmedTools) -> None:
        found = _on_layout(page, x, y)
        if found is None:
            return
        layout, shown, at_x, at_y = found
        if held.armed in BAR_TOOLS and not hold and _tap_sign(held, layout, at_x, at_y):
            return
        hit = layout.event_at(at_x, at_y)
        if hit is not None and hit.note is None and held.writes():
            hit = None  # writing: a tap on a rest puts the note into it, at the tap's pitch
        if hit is None and not held.writes():
            hit = _near(layout, at_x, at_y)
        if hit is not None:
            held.press(hit.event_id, -1 if hit.note is None else hit.note, extend=hold)
        elif not hold or held.armed in BAR_TOOLS:
            held.place(_place(held, layout, shown, at_x, at_y), extend=hold)

    return _staff(tap)


def _tap_sign(held: ArmedTools, layout: Layout, x: float, y: float) -> bool:
    """Whether a tap fell on a âŠ• of the Bar tool armed, which then adds its bar."""
    signs = handles(layout, held.score.bars, held.armed == "bar one")
    sign = handle_at(signs, x, y, FINGER_REACH)
    if sign is not None:
        held.insert_bar(sign.index, sign.staff)
    return sign is not None


def _place(held: ArmedTools, layout: Layout, shown: set[int], x: float, y: float) -> Place | None:
    """The place on the staff under a tap on a sheet showing those lines, or None off the music.

    With a Bar tool it is in the bar under the finger: near a bar's end the nearest moment is
    the next bar's.
    """
    place = layout.place_at(x, y)
    if place is None or place.system not in shown or abs(place.step) > LEDGER_REACH:
        return None
    position = layout.position_at(x, y) if held.armed in BAR_TOOLS else None
    return place if position is None else replace(place, position=position)


def staff_box(page: int, x1: float, y1: float, x2: float, y2: float) -> str:
    """A box drawn on a sheet from one corner to the other, as :func:`staff_tool` tells it.

    An armed tool works on every note it touches; at rest they are added to the selection.
    """

    def box(held: ArmedTools) -> None:
        first, second = _on_layout(page, x1, y1), _on_layout(page, x2, y2)
        if first is None or second is None:
            return
        layout = first[0]
        left, right = sorted((first[2], second[2]))
        top, bottom = sorted((first[3], second[3]))
        mine = {
            event_id
            for box, event_id, _note in layout.targets
            if box.right >= left and box.left <= right and box.bottom >= top and box.top <= bottom
        }
        held.sweep(sorted(mine), extend=True)

    return _staff(box)


def staff_drag(page: int, x1: float, y1: float, x2: float, y2: float, drop: bool = False) -> str:
    """A note dragged on a sheet from one point to another with the Move tool.

    While it is held, returns JSON with the ``ghost`` where the note would land, ``[page, x, y]``,
    and its ``name`` and ``sound``, or an empty object. With ``drop``, the note moves, and the
    answer is :func:`staff_tool`'s.
    """
    found, end = _on_layout(page, x1, y1), _on_layout(page, x2, y2)
    opened = _current()
    hit = (
        None
        if found is None
        else found[0].event_at(found[2], found[3]) or _near(found[0], found[2], found[3])
    )
    if found is None or end is None or hit is None or hit.note is None:
        return _staff(lambda held: None) if drop else "{}"
    layout = found[0]
    note = hit.note
    start = layout.place_at(found[2], found[3])
    across, down = x2 - x1, y2 - y1
    steps = round(-down * 2)
    cross, landing = None, 0
    if start is not None:
        state().tools.open(opened.text)
        cross, steps, landing = drag_target(
            state().tools.score,
            layout,
            (hit.event_id, hit.note),
            (start.staff, start.system),
            steps,
            frozenset(state().tools.chosen),
        )
    if cross is None and goes_sideways(across, down):
        place = layout.place_at(end[2], end[3])
        if drop:
            if place is None:
                return _staff(lambda held: None)
            kept = pitch_steps(True, down, steps)
            return _staff(lambda held: held.shift(hit.event_id, place.position, note, kept))
        if place is None or start is None:
            return "{}"
        at = layout.cursor(place.position)
        if at is None:
            return "{}"
        system = layout.systems[at.system]
        y = found[3] + system.staff_tops[0] - layout.systems[start.system].staff_tops[0]
        return _ghost(at.system, at.x, y, "", None)
    if drop:
        return _staff(lambda held: held.drag(hit.event_id, note, steps, cross))
    if start is None:
        return "{}"
    system = layout.systems[start.system]
    numbers = system.staff_numbers or tuple(range(len(system.staff_tops)))
    top = system.staff_tops[numbers.index(start.staff if cross is None else cross)]
    event = next(e for e in opened.score.events() if e.id == hit.event_id)
    staff = next(s for s in opened.score.staves if any(event in v.events for v in s.voices))
    pitch = dragged_pitch(staff, event, event.notes[hit.note].pitch, steps)
    box = layout.box_of(hit.event_id)
    x = found[2] if box is None else (box.left + box.right) / 2
    name, octave = note_name(pitch.midi)
    return _ghost(start.system, x, top + 2 - landing / 2, f"{_named(name)}{octave}", pitch.midi)


def _ghost(system: int, x: float, y: float, name: str, sound: int | None) -> str:
    """Where a dragged note shows, on its sheet."""
    laid = state().laid
    assert laid is not None
    _layout, sheets = laid
    page = next(
        number
        for number, systems in enumerate(sheets.pages)
        if any(item.index == system for item in systems)
    )
    shown = [page, _r(x + sheets.dx), _r(y + sheets.dy(page))]
    return json.dumps({"ghost": shown, "name": name, "sound": sound}, ensure_ascii=False)


def staff_bar_drag(page: int, x1: float, y1: float, x2: float, y2: float) -> str:
    """A bar dragged onto another with a Bar tool, as :func:`staff_tool` tells it."""

    def drop(held: ArmedTools) -> None:
        start, end = _on_layout(page, x1, y1), _on_layout(page, x2, y2)
        if start is None or end is None:
            return
        layout = start[0]
        place = layout.place_at(start[2], start[3])
        source = _bar_under(held.score, layout, start[2], start[3])
        target = _bar_under(held.score, layout, end[2], end[3])
        if place is not None and source is not None and target is not None and source != target:
            held.drop_bar(source, target, place.staff)

    return _staff(drop)


def _bar_under(score: Score, layout: Layout, x: float, y: float) -> int | None:
    """The index of the bar under a point of the layout, or None off the music."""
    position = layout.position_at(x, y)
    if position is None:
        place = layout.place_at(x, y)
        if place is None:
            return None
        position = place.position
    return next((i for i, bar in enumerate(score.bars) if bar.start <= position < bar.end), None)


def staff_marks() -> str:
    """What a Bar tool shows on the sheets last engraved, as JSON.

    ``handles`` are the âŠ• signs ``[page, x, y]``, and ``tint`` the bars chosen as rectangles
    ``[page, left, top, right, bottom]``, in staff spaces. Both are empty without a Bar tool.
    """
    state().tools.open(_current().text)
    signs: list[list[float]] = []
    tint: list[list[float]] = []
    laid = state().laid
    if laid is not None and state().tools.armed in BAR_TOOLS:
        layout, sheets = laid
        pages = {s.index: number for number, systems in enumerate(sheets.pages) for s in systems}
        for sign in handles(layout, state().tools.score.bars, state().tools.armed == "bar one"):
            page = pages[sign.system]
            signs.append([page, _r(sign.x + sheets.dx), _r(sign.y + sheets.dy(page))])
        for system, left, top, right, bottom in _chosen_bands(layout, state().tools):
            page = pages[system]
            dy = sheets.dy(page)
            tint.append(
                [page, _r(left + sheets.dx), _r(top + dy), _r(right + sheets.dx), _r(bottom + dy)]
            )
    return json.dumps({"handles": signs, "tint": tint})


def _chosen_bands(
    layout: Layout, held: ArmedTools
) -> Iterator[tuple[int, float, float, float, float]]:
    """The chosen bars as (line, left, top, right, bottom), on their one staff if they have one."""
    scope = held.bars.scope
    chosen = None if scope is None else held.bars.chosen()
    if scope is None or chosen is None:
        return
    start, end = held.score.bars[chosen[0]].start, held.score.bars[chosen[1]].end
    lines = [s for s in layout.systems if s.end > start and s.start < end and s.staff_tops]
    for system, band in zip(lines, layout.bands(start, end), strict=True):
        left, top, right, bottom = band
        if scope >= 0:
            numbers = system.staff_numbers or tuple(range(len(system.staff_tops)))
            if scope not in numbers:
                continue
            line = system.staff_tops[numbers.index(scope)]
            top, bottom = line - 1.5, line + 5.5
        yield system.index, left, top, right, bottom


def _on_layout(page: int, x: float, y: float) -> tuple[Layout, set[int], float, float] | None:
    """A point of a sheet in the layout: it, the lines on that sheet, and the point's x and y."""
    laid = state().laid
    if laid is None:
        return None
    layout, sheets = laid
    if not 0 <= page < len(sheets.pages):
        return None
    shown = {system.index for system in sheets.pages[page]}
    return layout, shown, x - sheets.dx, y - sheets.dy(page)


def _near(layout: Layout, x: float, y: float) -> Hit | None:
    """The note head or rest nearest a point, within a finger's reach."""
    best: tuple[float, Hit] | None = None
    for box, event_id, note in layout.targets:
        distance = (x - (box.left + box.right) / 2) ** 2 + (y - (box.top + box.bottom) / 2) ** 2
        if distance < FINGER_REACH**2 and (best is None or distance < best[0]):
            best = (distance, Hit(event_id, note))
    return None if best is None else best[1]


def _staff(act: Callable[[ArmedTools], None]) -> str:
    """Do something with the tools to the score shown, and tell what came of it."""
    opened = _current()
    state().tools.open(opened.text)
    act(state().tools)
    done = state().tools.done()
    changed = done.text != opened.text
    shown = json.loads(set_text(done.text)) if changed else {}
    shown.update(
        changed=changed,
        chosen=done.chosen,
        armed=done.armed,
        waiting=done.waiting,
        message=done.message,
        sound=done.sound,
        entry=None
        if done.entry is None
        else {"kind": done.entry.kind, "event": done.entry.event, "text": done.entry.text},
    )
    return json.dumps(shown, ensure_ascii=False)


def instruments() -> str:
    """The instruments a staff can be given, and the staves of the score shown, as JSON."""
    staves = [
        {
            "number": staff.number,
            "label": staff.instrument or staff.name or f"Staff {staff.number + 1}",
            "instrument": staff.instrument,
            "range": (
                None
                if not (
                    instrument := next(
                        (item for item in INSTRUMENTS if item.name == staff.instrument), None
                    )
                )
                else {
                    "lowest": str(instrument.lowest),
                    "highest": str(instrument.highest),
                    "out": len(out_of_range_notes(staff, instrument)),
                }
            ),
        }
        for staff in _current().score.staves
    ]
    return json.dumps(
        {"instruments": [item.name for item in INSTRUMENTS], "staves": staves}, ensure_ascii=False
    )


def add_instrument(name: str) -> str:
    """Add a staff for an instrument beside the score's staves, as :func:`edit` tells it."""
    opened = _current()
    staff = staff_text(by_name(name), opened.score, note_language(opened.text))
    text = insert_staff(opened.text, staff).apply(opened.text)
    return _edited(opened, text, f"Added a staff for {name}")


def change_instrument(staff: int, name: str) -> str:
    """Make a staff played by an instrument (name, sound, clef, transposition), as :func:`edit`."""
    opened = _current()
    change = assign_instrument(opened.text, staff, len(opened.score.staves), by_name(name))
    if change is None:
        refusal = "That staff's instrument cannot be changed safely in this text."
        return _edited(opened, opened.text, refusal)
    return _edited(opened, change.apply(opened.text), f"The staff now plays the {name}.")


def rename_instrument(staff: int, name: str) -> str:
    """Set the displayed title of a staff without changing its music or instrument."""
    opened = _current()
    change = rename_staff(opened.text, staff, len(opened.score.staves), name.strip())
    if change is None:
        return _edited(opened, opened.text, "That staff could not be renamed safely.")
    return _edited(opened, change.apply(opened.text), f"Named the staff {name.strip()}.")


def move_instrument(staff: int, step: int) -> str:
    """Move one staff up or down in the score."""
    opened = _current()
    change = move_staff(opened.text, staff, step, len(opened.score.staves))
    if change is None:
        return _edited(opened, opened.text, "That staff cannot move.")
    return _edited(opened, change.apply(opened.text), "Moved the staff.")


def extract_instrument_part(staff: int) -> str:
    """Return one staff as standalone LilyPond text."""
    opened = _current()
    cut = part_text(opened.text, staff, len(opened.score.staves))
    if cut is not None:
        return json.dumps({"error": "", "text": cut})
    try:
        return json.dumps({"error": "", "text": write_score(extract_part(opened.score, staff))})
    except ValueError as error:
        return json.dumps({"error": str(error), "text": ""})


def transpose_score(interval: str) -> str:
    """Transpose the open score by a written interval."""
    opened = _current()
    try:
        change = transpose_notes(parse(opened.text), _parse_interval(interval))
    except (ValueError, KeyError, EditError) as error:
        return json.dumps({"error": str(error)})
    return _edited(opened, change.apply(opened.text), "Transposed the score.")


def _parse_interval(written: str) -> Interval:
    """Read the compact interval form used by the desktop transpose dialog."""
    qualities = {"P": 0, "M": 0, "m": -1, "A": 1, "d": -1}
    spoken = written.strip()
    for word, sign in (("up ", "+"), ("down ", "-")):
        if spoken.lower().startswith(word):
            spoken = sign + spoken[len(word) :].strip()
    found = re.fullmatch(r"([+-]?)([PMmAd])(\d{1,2})", spoken)
    if found is None:
        raise ValueError(f"{written!r} is not an interval such as +M3, -P5 or m2")
    sign, quality, number_text = found.groups()
    number = int(number_text)
    steps = number - 1
    perfect = steps % 7 in {0, 3, 4}
    if number < 1 or (quality in "Mm" and perfect) or (quality == "P" and not perfect):
        raise ValueError(f"{written!r} is not a valid interval")
    base = (0, 2, 4, 5, 7, 9, 11)[steps % 7] + 12 * (steps // 7)
    shift = qualities[quality] + (-1 if quality == "d" and not perfect else 0)
    direction = -1 if sign == "-" else 1
    return Interval(direction * steps, direction * (base + shift))


def _edited(opened: _Open, text: str, message: str) -> str:
    """Show a changed text, with nothing chosen, and say what was done."""
    shown = json.loads(set_text(text))
    shown.update(chosen=[], message=message, changed=text != opened.text)
    return json.dumps(shown, ensure_ascii=False)
