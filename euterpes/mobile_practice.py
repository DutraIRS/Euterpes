"""Android practice, playback, and recording operations."""

from __future__ import annotations

import json
from collections.abc import Collection, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path
from typing import cast

from euterpes.core.engraving import (
    Layout,
)
from euterpes.core.engraving.played import PlayedPlaces, bar_end
from euterpes.core.lilypond import parse
from euterpes.core.looping import bars_region, loop_seconds
from euterpes.core.metronome import Click, clicks
from euterpes.core.midifile import write_midi
from euterpes.core.model import Score
from euterpes.core.playback import PlayedNote, performance
from euterpes.core.practice import Verdict
from euterpes.core.take import (
    CLICK,
    Take,
    keys_until,
    marks_between,
    mistakes,
    position_at,
    sounded_notes,
    time_at,
    verdicts_until,
)
from euterpes.core.timing import Timeline
from euterpes.core.tuning import (
    note_name,
)
from euterpes.i18n import _, n_
from euterpes.mobile_runtime import state
from euterpes.mobile_score import Measurer, Paper, Sheets, _current, _engraved, _named, _Open, _r
from euterpes.paths import (
    default_takes_dir,
    local_data_dir,
)
from euterpes.services.app_practice import Session, calibration
from euterpes.services.practice import Played

_DIGITS = 3

_PLACES = PlayedPlaces()
"""Where the notes of a run or a recording are drawn, kept between frames."""


def write_midi_file(
    path: str,
    percent: int = 100,
    metronome: bool = False,
    count_in: int = 0,
    silent: str = "",
    solo: int = -1,
) -> str:
    """Write the score shown as a MIDI file to play, at a tempo in per cent of the written one.

    ``metronome`` writes a click on every beat of the score; ``count_in`` bars of clicks come
    before the music (with or without the metronome, as on the desktop). ``silent`` (a JSON
    list of staff numbers) leaves those staves out: the part the player practices. ``solo``, a
    staff's number, leaves out every other staff, as the desktop's Solo menu does.

    Returns JSON with the length of the performance at that tempo, in seconds; ``lead``, the
    seconds of count-in at the start of the file; and the ``clicks`` heard, each as
    ``[seconds of the file, accented, beat of its bar, beats in that bar]``.
    """
    return write_heard(path, hearing(percent, metronome, count_in, silent, solo))


def write_heard(path: str, heard: Hearing) -> str:
    """Write music as it is to be heard to a MIDI file; returns :meth:`Hearing.about` as JSON."""
    percent = round(100 / heard.stretch)
    with Path(path).open("wb") as target:
        if percent == 100 and not heard.clicks:
            write_midi(heard.notes, target, score=heard.score)
        else:  # moved in time, with no tempo marks of its own to contradict it
            write_midi(
                heard.moved_notes(),
                target,
                clicks=heard.knocks(),
            )
    return json.dumps(heard.about())


@dataclass(frozen=True, slots=True)
class Hearing:
    """The score shown as it is to be heard, MIDI file or rendered sound alike.

    Attributes:
        score: The score.
        notes: The notes heard, at the written tempo, from the music's start.
        clicks: The clicks heard: the count-in (before zero) and the metronome's.
        lead: The written seconds of count-in before the music.
        stretch: What every time is multiplied by: 100 / the tempo in per cent.
        duration: The written seconds of the music.
    """

    score: Score
    notes: list[PlayedNote]
    clicks: list[Click]
    lead: float
    stretch: float
    duration: float

    def moved_notes(self) -> list[PlayedNote]:
        """The notes in seconds of the file: after the count-in, at the tempo."""
        return [_moved(item, self.lead, self.stretch) for item in self.notes]

    def knocks(self) -> list[tuple[float, bool]]:
        """Each click as ``(seconds of the file, accented)``."""
        return [((click.time + self.lead) * self.stretch, click.accent) for click in self.clicks]

    def about(self) -> dict[str, object]:
        """The length, the lead and the clicks, as the player is told them."""
        return {
            "seconds": round(self.duration * self.stretch, _DIGITS),
            "lead": round(self.lead * self.stretch, _DIGITS),
            "clicks": [
                [_r(at), accent, click.beat, click.per_bar]
                for (at, accent), click in zip(self.knocks(), self.clicks, strict=True)
            ],
        }


def hearing(
    percent: int = 100,
    metronome: bool = False,
    count_in: int = 0,
    silent: str = "",
    solo: int = -1,
    opened: _Open | None = None,
) -> Hearing:
    """The score shown (or ``opened``) as it is to be heard.

    The other arguments are :func:`write_midi_file`'s.
    """
    opened = opened or _current()
    left_out = set(json.loads(silent)) if silent else set()
    if solo >= 0:
        left_out |= {staff.number for staff in opened.score.staves if staff.number != solo}
    notes = [
        note for note in performance(opened.score, opened.timeline) if note.staff not in left_out
    ]
    heard = [
        click
        for click in clicks(opened.score, opened.timeline, count_in)
        if metronome or click.time < 0
    ]
    lead = max([0.0, *(-click.time for click in heard)])
    return Hearing(opened.score, notes, heard, lead, 100.0 / percent, opened.timeline.duration)


def play_loop(chosen: str, first: int = -1, last: int = -1) -> str:
    """The bars the Loop button repeats: those of the chosen notes, or of numbers given.

    ``chosen`` is a JSON list of note ids; with none chosen, the bars numbered ``first`` to
    ``last`` are taken, as the loop is found again after an edit. Returns JSON with the
    ``first`` and ``last`` bar numbers and the written seconds where the loop ``start``s and
    ``end``s, the first time it is played; ``{}`` when no note is chosen, the bars are gone or
    they are never played.
    """
    opened = _current()
    wanted = set(json.loads(chosen))
    bars = opened.score.bars
    if wanted:
        onsets = [event.onset for event in opened.score.events() if event.id in wanted]
        found = [bar.number for bar in bars for onset in onsets if bar.start <= onset < bar.end]
        first, last = (min(found), max(found)) if found else (-1, -1)
    region = bars_region(bars, first, last) if min(first, last) >= 0 else None  # a pickup is 0
    seconds = loop_seconds(opened.timeline, region) if region is not None else None
    if seconds is None:
        return "{}"
    low, high = sorted((first, last))
    return json.dumps({"first": low, "last": high, "start": _r(seconds[0]), "end": _r(seconds[1])})


def _moved(played: PlayedNote, lead: float, factor: float) -> PlayedNote:
    start, end = (played.start + lead) * factor, (played.end + lead) * factor
    return replace(played, start=start, end=end)


def _session() -> Session:

    if state().practice is None:
        state().practice = Session(local_data_dir(), default_takes_dir(), gettext=_, ngettext=n_)
    return cast(Session, state().practice)


def practice_about() -> str:
    """The parts and bars of the score shown, and what to practice next, as JSON."""
    return json.dumps(_session().about(_current().score), ensure_ascii=False)


def practice_bars(replay: bool = False) -> str:
    """A bar after every note head, as long as its note lasts.

    On the sheets last engraved, or with ``replay`` on those of the recording shown.

    Returns JSON rows ``[event, page, x, end, y]`` in staff spaces of the sheet.
    """
    if replay:
        replayed = state().replay
        if replayed is None:
            return "[]"
        score, laid = replayed[1], replayed[2]
    else:
        current_laid = state().laid
        if current_laid is None:
            return "[]"
        score, laid = _current().score, current_laid
    layout, sheets = laid
    events = {event.id: event for event in score.events() if not event.grace}
    rows = []
    for box, event_id, note in layout.targets:
        event = events.get(event_id)
        end = None if note is None or event is None else bar_end(layout, event)
        if event is None or end is None or end - box.right < 0.4:
            continue
        index = layout.system_of(event.onset)
        if index is None:
            continue
        page, dy = _on_sheet(sheets, index)
        x, y = box.right + sheets.dx(page), (box.top + box.bottom) / 2 + dy
        rows.append([event_id, page, _r(x), _r(end + sheets.dx(page)), _r(y)])
    return json.dumps(rows)


def _on_sheet(sheets: Sheets, system: int) -> tuple[int, float]:
    """The sheet a line of music is on, and what is added to its heights there."""
    page = next(
        number
        for number, systems in enumerate(sheets.pages)
        if any(line.index == system for line in systems)
    )
    return page, sheets.dy(page)


def _shadow(
    laid: tuple[Layout, Sheets] | None,
    score: Score,
    practiced: Collection[int],
    played: Sequence[Played],
    cursor: Fraction,
) -> list[list[float | None]]:
    """The notes played, as ``[page, x, y, end or null, ledger]`` on the sheets laid out.

    A key still held reaches where the music is, the ``cursor``.
    """
    if laid is None:
        return []
    layout, sheets = laid
    staves = [staff for staff in score.staves if staff.number in practiced]
    rows: list[list[float | None]] = []
    on: dict[int, tuple[int, float]] = {}  # each line's sheet, looked up once a frame
    for note in played:
        end = note.end
        if end is None and cursor > note.start:
            end = cursor
        place = _PLACES.place(layout, staves, note.pitch, note.start, end, held=note.end is None)
        if place is None:
            continue
        if place.system not in on:
            on[place.system] = _on_sheet(sheets, place.system)
        page, dy = on[place.system]
        dx = sheets.dx(page)
        reach = None if place.end is None else _r(place.end + dx)
        ledger = int(abs(place.steps) > 5)
        rows.append([page, _r(place.x + dx), _r(place.y + dy), reach, ledger])
    return rows


def practice_start(options: str) -> str:
    """Begin a practice run of the score shown, with the choices given.

    ``options`` is JSON: see
    :meth:`~euterpes.services.app_practice.Session.start`. Returns the run's state as JSON.
    """
    return json.dumps(_session().start(_current().score, json.loads(options)), ensure_ascii=False)


def practice_tick(played: str = "[]", frames: str = "[]") -> str:
    """Judge what was played since the last tick and move the run on.

    ``played`` and ``frames`` are JSON, as :meth:`~euterpes.services.app_practice.Session.tick`
    takes them. Returns the run's state as JSON.
    """
    session = _session()
    shown = session.tick(json.loads(played), json.loads(frames))
    shown["shadow"] = _shadow(
        state().laid, _current().score, session.staves, session.played, session.cursor
    )
    return json.dumps(shown, ensure_ascii=False)


def practice_calibration(taps: str) -> str:
    """What taps along with the calibration's clicks (JSON seconds) say of the input delay."""
    return json.dumps(calibration(json.loads(taps)))


def practice_keep(microphone: str = "", age: float = 0.0) -> str:
    """Keep the recording of the run that ended, if one was made.

    ``microphone`` is the app's recording of it, a WAV file begun ``age`` seconds ago, or empty.
    Returns whether a take was kept, as JSON.
    """
    kept = _session().keep(Path(microphone) if microphone else None, age)
    return json.dumps(kept is not None)


def _take_folder(name: str) -> Path:
    root = _session().takes.root
    folder = root / name
    if folder.parent.parent != root:
        raise ValueError(f"not a recording: {name}")
    return folder


def recordings() -> str:
    """The recorded runs, the newest first, as JSON."""
    store = _session().takes
    found = [
        {
            "folder": folder.relative_to(store.root).as_posix(),
            "name": take.name or take.title,
            "created": take.created,
            "duration": _r(take.duration),
        }
        for folder, take in store.folders()
    ]
    return json.dumps(found, ensure_ascii=False)


def recording_open(folder: str, width_mm: float, height_mm: float, measurer: Measurer) -> str:
    """Show a recording: its score engraved on sheets, its length and what did not go right.

    Returns JSON with ``sheets`` (as :func:`engrave` gives them), ``duration`` and ``mistakes``,
    each with the ``time`` to go to, the ``note`` name, the ``verdict`` and the ``bar`` or null.
    """
    take = _session().takes.load(_take_folder(folder))
    score = parse(take.score).score
    opened = _Open(take.score, score, Timeline(score), None)
    margin = width_mm * 20.0 / 210.0 if width_mm >= 150 else 6.0
    shown, laid = _engraved(opened, Paper(width_mm, height_mm, margin), measurer)
    state().replay = (take, score, laid, opened.timeline)
    wrong = []
    for mark in mistakes(take):
        bar = score.bar_at(opened.timeline.locate(max(mark.position, 0.0)).position)
        name, octave = note_name(mark.pitch)
        when = mark.time
        if mark.verdict is Verdict.MISSED:  # judged late: go to where it was due
            when = time_at(take, mark.position)
        wrong.append(
            {
                "time": _r(when),
                "note": f"{_named(name)}{octave}",
                "verdict": mark.verdict.value,
                "bar": None if bar is None else bar.number,
            }
        )
    return json.dumps(
        {"sheets": json.loads(shown), "duration": _r(take.duration), "mistakes": wrong},
        ensure_ascii=False,
    )


def recording_show(now: float, since: float = -1.0) -> str:
    """The recording as it was at ``now``, in its seconds.

    Returns JSON with ``seconds`` (where the music was), ``marks`` so far, the notes ``judged``
    after ``since`` (for their effects; none when ``since`` is negative) and the ``shadow`` of
    what was played.
    """
    if state().replay is None:
        raise RuntimeError("no recording is shown")
    replay = cast(tuple[Take, Score, tuple[Layout, Sheets], Timeline], state().replay)
    take, score, laid, timeline = replay

    def written(seconds: float) -> Fraction:
        return timeline.locate(max(seconds, 0.0)).position

    played = []
    for pitch, start, end in keys_until(take, now):
        begin = position_at(take, start)
        if begin < 0:
            continue  # pressed during the count-in: it has no place on the page
        released = None if end is None else written(position_at(take, end))
        played.append(Played(pitch, written(begin), released))
    seconds = position_at(take, now)
    fresh = () if since < 0 else marks_between(take, since, now)
    return json.dumps(
        {
            "seconds": _r(seconds),
            "marks": {str(key): value.value for key, value in verdicts_until(take, now).items()},
            "judged": [[mark.verdict.value, mark.event_id] for mark in fresh],
            "shadow": _shadow(laid, score, take.staves, played, written(seconds)),
        }
    )


def recording_sound(folder: str) -> str:
    """What a recording sounds like, for the app to render.

    Returns JSON with ``notes`` ``[start, end, pitch, velocity]``, ``clicks`` ``[time,
    accented]``, the ``microphone`` recording's path (or empty) and when it begins (``offset``).
    """
    store = _session().takes
    where = _take_folder(folder)
    take = store.load(where)
    microphone = store.microphone(where) if take.microphone is not None else None
    return json.dumps(
        {
            "notes": [
                [_r(start), _r(end), pitch, velocity]
                for start, end, pitch, velocity in sounded_notes(take, microphone is None)
            ],
            "clicks": [[_r(e.time), e.accent] for e in take.sounds if e.kind == CLICK],
            "duration": _r(take.duration),
            "microphone": "" if microphone is None else str(microphone),
            "offset": take.microphone or 0.0,
        }
    )


def recording_rename(folder: str, name: str) -> str:
    """Give a recording a name of the player's own."""
    _session().takes.rename(_take_folder(folder), name)
    return ""


def recording_delete(folder: str) -> str:
    """Delete a recording."""
    _session().takes.delete(_take_folder(folder))
    return ""


def practice_stop() -> str:
    """Stop the run where it is. Returns its state as JSON."""
    return json.dumps(_session().stop(), ensure_ascii=False)


def practice_leave() -> str:
    """Stop any run and drop its marks, as when the Practice page is left."""
    _session().clear()
    return ""


def practice_forget() -> str:
    """Delete the practice history; returns what :func:`practice_about` does."""
    _session().forget()
    return practice_about()
