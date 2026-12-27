"""Android score and staff editing operations."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator
from dataclasses import replace
from fractions import Fraction

from euterpes.core.editing.armed import BAR_TOOLS, ArmedTools
from euterpes.core.editing.bar_tools import handle_at, handles
from euterpes.core.editing.writing import (
    drag_target,
    dragged_pitch,
    goes_sideways,
    pitch_steps,
    writing_at,
)
from euterpes.core.engraving import (
    Hit,
    Layout,
    Place,
)
from euterpes.core.engraving.drawing import LYRIC_TOP
from euterpes.core.importers.writing import write_score
from euterpes.core.instruments import INSTRUMENTS, by_name, guess_instrument, out_of_range_notes
from euterpes.core.lilypond import parse
from euterpes.core.lilypond.editing import (
    insert_staff,
    move_staff,
    note_language,
    part_text,
    remove_staff,
    staff_text,
)
from euterpes.core.lilypond.header_edits import TITLE_FIELDS, TITLE_LABELS, set_titles
from euterpes.core.lilypond.instrument_edits import assign_instrument, rename_staff
from euterpes.core.lilypond.note_edits import TRANSPOSE_INTERVALS, EditError, key_interval
from euterpes.core.lilypond.note_edits import transpose as transpose_notes
from euterpes.core.lilypond.words import tonic_of
from euterpes.core.model import Score, Staff
from euterpes.core.parts import extract_part
from euterpes.core.pitch import Interval, Key
from euterpes.core.symbols import GROUPS, KEYS, short_name
from euterpes.core.tuning import (
    note_name,
)
from euterpes.i18n import _, n_
from euterpes.mobile_library import open_text
from euterpes.mobile_runtime import state
from euterpes.mobile_score import Sheets, _current, _named, _Open, _r

SOON = ("scribble",)
FINGER_REACH = 1.8
"""How far from a note a tap still takes it, in staff spaces; a phone zoomed out asks for more."""

LEDGER_REACH = 14


_KEY_LETTER = re.compile(r"(?<![A-Za-z])[A-G](?![A-Za-z])")
"""A note letter standing alone in a key's tip: the C of "C major or A minor"."""


def _is_key(command: str) -> bool:
    return command.startswith("key ") and command != "key other"


def _symbol(command: str, glyph: str, tip: str) -> list[str]:
    """A symbol as the ribbon shows it, its tip translated and a key named as Options chose.

    Its name alone, for the line that says which tool is in hand, comes last.
    """
    tip = _(tip)
    if _is_key(command):
        glyph = _named(glyph)
        tip = _KEY_LETTER.sub(lambda letter: _named(letter.group()), tip)
    return [command, glyph, tip, short_name(tip)]


def palette() -> str:
    """The desktop's palette: each ribbon tab's captioned groups of symbols, and every key.

    Captions and names are translated, and keys named in letters or solfège, as Options says
    (:func:`euterpes.mobile_score.score_look`), as the desktop's palette does. Android keeps
    note groups on Write. Symbols that do nothing yet are left out.
    """
    groups = [
        {
            "caption": _(group.caption),
            "tab": "write" if group.tab == "notes" else group.tab,
            "symbols": [_symbol(s.command, s.glyph, s.tip) for s in group if s.command not in SOON],
        }
        for group in GROUPS
    ]
    keys = [[_named(name), command] for name, command in KEYS]
    return json.dumps({"groups": groups, "keys": keys}, ensure_ascii=False)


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
                x = (box.left + box.right) / 2 + sheets.dx(number)
                return json.dumps([number, _r(x), _r(staff + LYRIC_TOP - 1.6 + sheets.dy(number))])
    return "[]"


def staff_stop() -> str:
    """Put the armed tool down and forget the selection, as :func:`staff_tool` tells it."""

    def stop(held: ArmedTools) -> None:
        held.stop()
        held.sweep(())

    return _staff(stop)


def _units(text: str, index: int) -> int:
    """A place in ``text`` counted in UTF-16 code units, as Kotlin counts it."""
    return index + sum(1 for char in text[:index] if ord(char) > 0xFFFF)


def _index(text: str, units: int) -> int:
    """The place in ``text`` that is ``units`` UTF-16 code units in."""
    counted = 0
    for index, char in enumerate(text):
        if counted >= units:
            return index
        counted += 2 if ord(char) > 0xFFFF else 1
    return len(text)


def text_event(offset: int) -> str:
    """The note written where the text panel's cursor stands, as the desktop's score follows it.

    ``offset`` is in UTF-16 code units. Returns the event's id, the innermost whose text holds
    the cursor (a chord's, for a cursor on one of its notes), or ``-1`` for none.
    """
    opened = _current()
    at = _index(opened.text, offset)
    best: tuple[int, int] | None = None
    for event in opened.score.events():
        for span in (event.span, *(note.span for note in event.notes)):
            if span is not None and span.contains(at):
                size = span.end - span.start
                if best is None or size < best[0]:
                    best = (size, event.id)
    return str(best[1] if best else -1)


def event_text(event_id: int) -> str:
    """Where a note is written in the text, as the desktop's editor selects a note clicked.

    Returns JSON ``[start, end]`` in UTF-16 code units, or ``[]`` for a note the text does not
    hold.
    """
    opened = _current()
    event = next((e for e in opened.score.events() if e.id == event_id), None)
    if event is None or event.span is None:
        return "[]"
    text = opened.text
    return json.dumps([_units(text, event.span.start), _units(text, event.span.end)])


def staff_tap(
    page: int, x: float, y: float, hold: bool = False, reach: float = FINGER_REACH
) -> str:
    """A tap on a sheet, in its staff spaces; with ``hold`` it adds a note to the selection.

    ``reach`` is how far from a note the tap still takes it. Answers as :func:`staff_tool` does.
    A tap is read against the sheets last engraved.
    """
    return _staff(lambda held: tap_on(held, state().laid, page, x, y, hold, reach))


def staff_aim(page: int, x: float, y: float) -> str:
    """Where the note value in hand would be written under a finger held on a sheet.

    Returns JSON as :func:`staff_drag` does while a note is held: the ``ghost``, its ``name`` and
    ``sound``, or an empty object where nothing would be written.
    """
    state().tools.open(_current().text)
    return aim_on(state().tools, state().laid, page, x, y)


def tap_on(
    held: ArmedTools,
    laid: tuple[Layout, Sheets] | None,
    page: int,
    x: float,
    y: float,
    hold: bool = False,
    reach: float = FINGER_REACH,
) -> None:
    """A tap on a sheet of ``laid``, in its staff spaces, given to the tools ``held``.

    It works as on the Write page's staff: with ``hold`` it adds a note to the selection.
    Nothing happens without sheets to read the tap against.
    """
    found = _point(laid, page, x, y)
    if found is None:
        return
    layout, shown, at_x, at_y = found
    if held.armed in BAR_TOOLS and not hold and _tap_sign(held, layout, at_x, at_y, reach):
        return
    hit = layout.event_at(at_x, at_y)
    if hit is not None and hit.note is None and held.writes():
        hit = None  # writing: a tap on a rest puts the note into it, at the tap's pitch
    if hit is None and not held.writes():
        hit = _near(layout, at_x, at_y, reach)
    if hit is not None:
        held.press(hit.event_id, -1 if hit.note is None else hit.note, extend=hold)
    elif not hold or held.armed in BAR_TOOLS:
        held.place(_place(held, layout, shown, at_x, at_y), extend=hold)


def aim_on(
    held: ArmedTools, laid: tuple[Layout, Sheets] | None, page: int, x: float, y: float
) -> str:
    """The note the tools ``held`` would write at a point of a sheet, as :func:`staff_aim` says."""
    found = _point(laid, page, x, y)
    if laid is None or found is None or not held.writes():
        return "{}"
    layout, shown, at_x, at_y = found
    place = _place(held, layout, shown, at_x, at_y)
    at = None if place is None else layout.cursor(place.position)
    staves = held.score.staves
    if place is None or at is None or place.staff >= len(staves):
        return "{}"
    written = writing_at(staves[place.staff], place, held.value)
    if written is None:
        return "{}"
    system = layout.systems[place.system]
    numbers = system.staff_numbers or tuple(range(len(system.staff_tops)))
    top = system.staff_tops[numbers.index(place.staff)]
    name, octave = note_name(written.pitch.midi)
    named = f"{_named(name)}{octave}"
    return _ghost(laid, place.system, at.x, top + 2 - place.step / 2, named, written.pitch.midi)


def _tap_sign(held: ArmedTools, layout: Layout, x: float, y: float, reach: float) -> bool:
    """Whether a tap fell on a ⊕ of the Bar tool armed, which then adds its bar."""
    signs = handles(layout, held.score.bars, held.armed == "bar one")
    sign = handle_at(signs, x, y, reach)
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
    laid = state().laid
    if laid is None or found is None or end is None or hit is None or hit.note is None:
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
        return _ghost(laid, at.system, at.x, y, "", None)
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
    named = f"{_named(name)}{octave}"
    return _ghost(laid, start.system, x, top + 2 - landing / 2, named, pitch.midi)


def _ghost(
    laid: tuple[Layout, Sheets], system: int, x: float, y: float, name: str, sound: int | None
) -> str:
    """Where a note held under a finger shows, on its sheet."""
    _layout, sheets = laid
    page = next(
        number
        for number, systems in enumerate(sheets.pages)
        if any(item.index == system for item in systems)
    )
    shown = [page, _r(x + sheets.dx(page)), _r(y + sheets.dy(page))]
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

    ``handles`` are the ⊕ signs ``[page, x, y]``, and ``tint`` the bars chosen as rectangles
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
            signs.append([page, _r(sign.x + sheets.dx(page)), _r(sign.y + sheets.dy(page))])
        for system, left, top, right, bottom in _chosen_bands(layout, state().tools):
            page = pages[system]
            dx, dy = sheets.dx(page), sheets.dy(page)
            tint.append([page, _r(left + dx), _r(top + dy), _r(right + dx), _r(bottom + dy)])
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
    """A point of a sheet of the score shown, as :func:`_point` finds it."""
    return _point(state().laid, page, x, y)


def _point(
    laid: tuple[Layout, Sheets] | None, page: int, x: float, y: float
) -> tuple[Layout, set[int], float, float] | None:
    """A point of a sheet in the layout: it, the lines on that sheet, and the point's x and y."""
    if laid is None:
        return None
    layout, sheets = laid
    if not 0 <= page < len(sheets.pages):
        return None
    shown = {system.index for system in sheets.pages[page]}
    return layout, shown, x - sheets.dx(page), y - sheets.dy(page)


def _near(layout: Layout, x: float, y: float, reach: float = FINGER_REACH) -> Hit | None:
    """The note head or rest nearest a point, within a finger's reach."""
    best: tuple[float, Hit] | None = None
    for box, event_id, note in layout.targets:
        distance = (x - (box.left + box.right) / 2) ** 2 + (y - (box.top + box.bottom) / 2) ** 2
        if distance < reach**2 and (best is None or distance < best[0]):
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


def _staff_label(staff: Staff) -> str:
    """How a staff is named on the page: its instrument, its name, or its number."""
    return staff.instrument or staff.name or _("Staff {number}").format(number=staff.number + 1)


def instruments() -> str:
    """The instruments a staff can be given, and the staves of the score shown, as JSON.

    ``instruments`` are their names as the core knows them, ``shown`` the same translated; each
    staff gives its ``number``, ``label``, ``instrument`` and its instrument's ``range``.
    """
    staves = [
        {
            "number": staff.number,
            "label": _staff_label(staff),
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
    # Instrument names are shown as the desktop's menus and the score's text have them, not
    # translated: through _() "Piano" would borrow the dynamic's translation.
    names = [item.name for item in INSTRUMENTS]
    return json.dumps(
        {"instruments": names, "shown": names, "staves": staves},
        ensure_ascii=False,
    )


def add_instrument(name: str) -> str:
    """Add a staff for an instrument beside the score's staves, as :func:`edit` tells it."""
    opened = _current()
    staff = staff_text(by_name(name), opened.score, note_language(opened.text))
    text = insert_staff(opened.text, staff).apply(opened.text)
    return _edited(opened, text, _("Added a staff for {name}").format(name=name))


def change_instrument(staff: int, name: str) -> str:
    """Make a staff played by an instrument (name, sound, clef, transposition), as :func:`edit`."""
    opened = _current()
    change = assign_instrument(opened.text, staff, len(opened.score.staves), by_name(name))
    if change is None:
        refusal = _("That staff's instrument cannot be changed safely in this text.")
        return _edited(opened, opened.text, refusal)
    done = _("The staff now plays the {name}.").format(name=name)
    return _edited(opened, change.apply(opened.text), done)


def rename_instrument(staff: int, name: str) -> str:
    """Set the displayed title of a staff without changing its music or instrument."""
    opened = _current()
    change = rename_staff(opened.text, staff, len(opened.score.staves), name.strip())
    if change is None:
        return _edited(opened, opened.text, _("That staff could not be found in the text."))
    done = _("Named the staff {name}.").format(name=name.strip())
    return _edited(opened, change.apply(opened.text), done)


def move_instrument(staff: int, step: int) -> str:
    """Move one staff up or down in the score."""
    opened = _current()
    change = move_staff(opened.text, staff, step, len(opened.score.staves))
    if change is None:
        refusal = _("That staff cannot move: it is written in several places.")
        return _edited(opened, opened.text, refusal)
    return _edited(opened, change.apply(opened.text), _("Moved the staff."))


def remove_instrument(staff: int) -> str:
    """Take a staff out of the score, keeping its last one, as :func:`edit` tells it."""
    opened = _current()
    change = remove_staff(opened.text, staff, len(opened.score.staves))
    if change is None:
        return _edited(opened, opened.text, _("The score keeps its last staff."))
    return _edited(opened, change.apply(opened.text), _("Took the staff out."))


def range_check(staff: int, name: str = "") -> str:
    """Check a staff's notes against an instrument's range, as the desktop's Instruments window.

    The instrument is ``name``, else the one the staff's instrument or name speaks of. Returns
    JSON with the ``instrument`` checked against (empty when there is none), a ``message``, and
    the ``notes`` out of range in the order they are played, each ``[event, words]``.
    """
    score = _current().score
    checked = next((each for each in score.staves if each.number == staff), None)
    known = {item.name: item for item in INSTRUMENTS}
    instrument = known.get(name) or (guess_instrument(checked) if checked is not None else None)
    if checked is None or instrument is None:
        return json.dumps({"instrument": "", "message": "", "notes": []})
    found = sorted(
        out_of_range_notes(checked, instrument),
        key=lambda pair: (pair[0].onset, pair[1].pitch.midi),
    )
    shown = instrument.name  # untranslated, as the desktop's window has it
    if not found:
        message = _("Every note fits {instrument}'s range.").format(instrument=shown)
    elif len(found) == 1:
        message = _("One note falls outside {instrument}'s range. Tap it to see it.").format(
            instrument=shown
        )
    else:
        message = n_(
            "{count} note falls outside {instrument}'s range. Tap one to see it.",
            "{count} notes fall outside {instrument}'s range. Tap one to see it.",
            len(found),
        ).format(count=len(found), instrument=shown)

    def bar_of(onset: Fraction) -> int:
        numbered = enumerate(score.bars, 1)
        return next((n for n, bar in numbered if bar.start <= onset < bar.end), len(score.bars))

    notes = [
        [
            event.id,
            _("{pitch} in bar {bar}").format(
                pitch=_named(note.pitch.name()), bar=bar_of(event.onset)
            ),
        ]
        for event, note in found
    ]
    return json.dumps(
        {"instrument": instrument.name, "message": message, "notes": notes}, ensure_ascii=False
    )


def staff_choose(ids: str) -> str:
    """Choose these events (a JSON list of ids) at rest, putting any tool down.

    Answers as :func:`staff_tool` does.
    """
    wanted = [int(each) for each in json.loads(ids)]

    def choose(held: ArmedTools) -> None:
        held.stop()
        held.sweep(wanted)

    return _staff(choose)


def staff_command(command: str) -> str:
    """Do a selection command at once, as the desktop's keys do, whatever is armed.

    ``up`` and ``down`` move the chosen notes a step, ``octave up`` and ``octave down`` an
    octave, and ``select all`` chooses every note of the score. Answers as :func:`staff_tool`.
    """
    if command == "select all":
        return staff_choose(json.dumps([event.id for event in _current().score.events()]))
    return _staff(lambda held: held.command(command))


def titles() -> str:
    """The header's fields the Titles dialog asks for: ``[field, label, value]`` rows, as JSON."""
    score = _current().score
    return json.dumps(
        [[name, _(TITLE_LABELS[name]), score.header_field(name)] for name in TITLE_FIELDS],
        ensure_ascii=False,
    )


def set_score_titles(fields: str) -> str:
    """Write the header's fields (a JSON object) as one edit, as :func:`edit` tells it."""
    opened = _current()
    given = {name: str(value).strip() for name, value in json.loads(fields).items()}
    change = set_titles(opened.text, {k: v for k, v in given.items() if k in TITLE_FIELDS})
    text = opened.text if change is None else change.apply(opened.text)
    return _edited(opened, text, "")


def extract_instrument_part(staff: int) -> str:
    """Return one staff as standalone LilyPond text."""
    opened = _current()
    cut = part_text(opened.text, staff, len(opened.score.staves))
    if cut is not None:
        return json.dumps({"error": "", "text": cut})
    try:
        return json.dumps({"error": "", "text": write_score(extract_part(opened.score, staff))})
    except ValueError as error:
        return json.dumps({"error": _(str(error)), "text": ""}, ensure_ascii=False)


_SIGNS = {-2: "𝄫", -1: "♭", 0: "", 1: "♯", 2: "𝄪"}


def _key_name(key: Key) -> str:
    """A key's name for a list, ``G major`` or ``E♭ minor``, named as Options chose.

    The tonic's sign is the symbol, as on the desktop: it reads the same in every language,
    and goes with the letter, so German letters can call B♭ B.
    """
    tonic = tonic_of(key)
    mode = _("minor") if key.mode == "minor" else _("major")
    return f"{_named('CDEFGAB'[tonic.step] + _SIGNS[tonic.alter])} {mode}"


def _music_key() -> Key:
    score = _current().score
    return score.staves[0].key_at(Fraction(0)) if score.staves else Key(0)


def transpose_choices() -> str:
    """What the Transpose dialog offers, as the desktop's, as JSON.

    ``intervals`` are ``[name, steps, semitones]``; ``keys`` are ``[name, fifths]`` of the music's
    own mode, ``key`` the index of the music's key among them.
    """
    current = _music_key()
    mode = "minor" if current.mode in ("minor", "aeolian") else "major"
    keys = [Key(fifths, mode) for fifths in range(-7, 8)]
    return json.dumps(
        {
            "intervals": [
                [_(name), steps, semitones] for name, steps, semitones in TRANSPOSE_INTERVALS
            ],
            "keys": [[_key_name(key), key.fifths] for key in keys],
            "key": keys.index(current) if current in keys else 7,
        },
        ensure_ascii=False,
    )


def transpose_by(steps: int, semitones: int, chosen: str = "[]") -> str:
    """Transpose by an interval the notes chosen (a JSON list of ids), or the whole score.

    Answers as :func:`edit` does, or with an ``error``.
    """
    return _transpose(Interval(steps, semitones), json.loads(chosen))


def transpose_to(fifths: int, chosen: str = "[]") -> str:
    """Transpose the chosen notes, or the whole score, the nearest way to a key of its mode."""
    current = _music_key()
    mode = "minor" if current.mode in ("minor", "aeolian") else "major"
    return _transpose(key_interval(current, Key(fifths, mode)), json.loads(chosen))


def _transpose(interval: Interval, chosen: list[int]) -> str:
    opened = _current()
    try:
        change = transpose_notes(parse(opened.text), interval, chosen or None)
    except (ValueError, KeyError, EditError) as error:
        return json.dumps({"error": _(str(error))}, ensure_ascii=False)
    return _edited(opened, change.apply(opened.text), "")


def _edited(opened: _Open, text: str, message: str) -> str:
    """Show a changed text, with nothing chosen, and say what was done."""
    changed = text != opened.text
    # An unchanged text is not read again: that would drop the engraving taps are read against,
    # and the app engraves only what changed.
    shown = json.loads(set_text(text)) if changed else {}
    shown.update(chosen=[], message=message, changed=changed)
    return json.dumps(shown, ensure_ascii=False)
