"""The Android app's exercises on the Practice page: rhythm, sight-reading and dictation.

As on the desktop, a game makes a few bars never seen before (:mod:`euterpes.core.exercises`),
shows them, plays them to be heard and judges a run of them, every note as it is played. Its
bars are a document of their own, kept in :attr:`MobileState.game`: the open piece is never
touched, and a game's runs are not remembered among the piece's practice.

Dictation plays a melody to be written down on a staff of its own, with the Write page's tools,
and marks the answer six ways (:mod:`euterpes.core.exercises.marking`). The melody and the answer
are kept in :attr:`MobileState.dictation`, apart from the open piece too, and the answer staff is
silent, as on the desktop: hearing the notes written would give the answer away.
"""

from __future__ import annotations

import json
import random
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any

from euterpes.core.editing.armed import ArmedTools
from euterpes.core.editing.tools import STEPS
from euterpes.core.engraving import Layout
from euterpes.core.exercises import (
    DIMENSIONS,
    POINTS_OF,
    Marking,
    Melody,
    Rhythm,
    mark,
    melody,
    rhythm,
)
from euterpes.core.exercises.dictation import RANGES, SIGHT_TEMPOS
from euterpes.core.exercises.levels import (
    ANSWER_COMMANDS,
    ANSWER_TOOLS,
    DIMENSION_NAMES,
    MELODY_LEVELS,
    RHYTHM_LEVELS,
    TIE,
)
from euterpes.core.exercises.rhythm import LEVELS, TEMPOS, level_of
from euterpes.core.lilypond import parse
from euterpes.core.model import Clef, Score
from euterpes.core.symbols import GROUPS
from euterpes.core.text import N_
from euterpes.core.timing import Timeline
from euterpes.core.tuning import DEFAULT_REFERENCE
from euterpes.i18n import _, n_
from euterpes.mobile_editing import FINGER_REACH, _key_name, _symbol, aim_on, tap_on
from euterpes.mobile_practice import _shadow, hearing, write_heard
from euterpes.mobile_runtime import state
from euterpes.mobile_score import Measurer, Paper, Sheets, _engraved, _Open
from euterpes.paths import default_takes_dir, local_data_dir
from euterpes.services.app_practice import Session
from euterpes.services.staff_names import CLEF_NAMES

RHYTHM = "rhythm"
SIGHT = "sight"
KINDS = (RHYTHM, SIGHT)

TAP_PITCH = 71
"""The note the Tap button plays: B4, the rhythm's own, as on the desktop."""

GAME_WORDS = {
    "practice": N_("Practice"),
    "rhythm": N_("Rhythm"),
    "sight": N_("Sight-reading"),
    "level": N_("Level"),
    "bars": N_("Bars"),
    "tempo": N_("Tempo"),
    "beat": N_("Click the beat"),
    "listen": N_("Listen"),
    "new_rhythm": N_("New rhythm"),
    "new_bars": N_("New bars"),
    "tap": N_("Tap"),
    "start": N_("Start"),
    "stop": N_("Stop"),
    "perfect": N_(
        "Every note right, in time and held its length. Try new bars, or the next level."
    ),
    "again": N_("The colours on the staff show each note. Start to try again."),
    "dictation": N_("Dictation"),
}
"""The words of the games on the phone: the desktop's own, already in every language."""

DICTATION_WORDS = {
    "level": N_("Level"),
    "bars": N_("Bars"),
    "clef": N_("Clef"),
    "melody": N_("Melody"),
    "answer": N_("Answer"),
    "play": N_("Play"),
    "play_tip": N_("Hear the melody, after a bar of count-in"),
    "stop": N_("Stop"),
    "new_melody": N_("New melody"),
    "first_note": N_("Give the first note"),
    "first_note_tip": N_("The answer staff begins with the melody's first note"),
    "check": N_("Check"),
    "check_tip": N_("Mark the answer against the melody"),
    "play_yours": N_("Play yours"),
    "play_yours_tip": N_("Hear your answer, once it is checked"),
    "undo": N_("Undo"),
    "undo_tip": N_("Take back the last change to the answer"),
    "clear": N_("Clear"),
    "clear_tip": N_("Start the answer again"),
    "the_melody": N_("The melody"),
    "ready": N_(
        "Press Play to hear the melody, as often as you like; write it on the staff below."
    ),
    "perfect": N_("All of it right. Try a new melody, or the next level."),
    "marked": N_(
        "Under your answer, the melody as written: its notes in green you have at the right "
        "pitch and moment, those in red not."
    ),
}
"""The words of dictation on the phone: the desktop's own, already in every language."""


@dataclass(slots=True)
class _Games:
    """The games' run, and the bars shown."""

    session: Session
    kind: str = ""
    piece: Rhythm | Melody | None = None
    opened: _Open | None = None
    laid: tuple[Layout, Sheets] | None = None
    seeds: random.Random = field(default_factory=random.Random)
    running: bool = False
    """A run begun and not yet told as ended."""


def _games() -> _Games:
    if state().game is None:
        session = Session(
            local_data_dir(), default_takes_dir(), gettext=_, ngettext=n_, history=False
        )
        state().game = _Games(session)
    games: _Games = state().game
    return games


def _shown() -> _Games:
    games = _games()
    if games.opened is None:
        raise ValueError("no game is shown")
    return games


def game_choices(kind: str) -> str:
    """What can be chosen for a game: its levels in words, each level's tempo, and the clefs.

    Returns JSON with ``levels`` (``[level, name]``), ``tempos`` (a tempo for each level, in
    order), for sight-reading ``clefs`` (``[name, words]``; the rhythm game has none), and the
    ``words`` of the games' buttons and results, in the desktop's translations.
    """
    names = RHYTHM_LEVELS if kind == RHYTHM else MELODY_LEVELS
    tempos = TEMPOS if kind == RHYTHM else SIGHT_TEMPOS
    clefs = [] if kind == RHYTHM else [[name, _(CLEF_NAMES[Clef(name)])] for name in RANGES]
    return json.dumps(
        {
            "levels": [[level, _(names[level])] for level in LEVELS],
            "tempos": [tempos[level] for level in LEVELS],
            "clefs": clefs,
            "words": {key: _(text) for key, text in GAME_WORDS.items()},
        },
        ensure_ascii=False,
    )


def game_new(kind: str, level: int, bars: int, tempo: int, clef: str = "treble") -> str:
    """Make new bars for a game at a level, and show them at a tempo (beats a minute).

    Returns JSON with the ``kind`` and the ``tempo``.
    """
    if kind not in KINDS:
        raise ValueError(f"no such game: {kind}")
    games = _games()
    games.session.clear()
    games.running = False
    seed = games.seeds.randrange(2**31)
    made: Rhythm | Melody = (
        rhythm(level, bars, seed=seed)
        if kind == RHYTHM
        else melody(level, bars, seed=seed, clef=clef if clef in RANGES else "treble")
    )
    games.kind = kind
    _use(games, replace(made, tempo=tempo))
    return json.dumps({"kind": kind, "tempo": tempo})


def game_tempo(tempo: int) -> str:
    """Show the same bars at another tempo. Returns ``{}``."""
    games = _shown()
    games.session.clear()
    games.running = False
    assert games.piece is not None
    _use(games, replace(games.piece, tempo=tempo))
    return "{}"


def _use(games: _Games, made: Rhythm | Melody) -> None:
    text = made.text()
    score = parse(text).score
    games.piece = made
    games.opened = _Open(text, score, Timeline(score), None)
    games.laid = None


def game_engrave(
    width_mm: float,
    height_mm: float,
    margin_mm: float,
    measurer: Measurer | None = None,
    view: str = "pages",
    line: float = 0.0,
) -> str:
    """Engrave the game's bars, as :func:`euterpes.mobile_score.engrave` engraves the piece."""
    games = _shown()
    assert games.opened is not None
    shown, games.laid = _engraved(
        games.opened,
        Paper(width_mm, height_mm, margin_mm),
        measurer,
        view,
        line,
        cached_views=False,
    )
    return shown


def game_midi(path: str, metronome: bool = True, bars: bool = True) -> str:
    """Write the game's bars, after a bar of count-in, to a MIDI file.

    ``metronome`` clicks every beat too. Without ``bars`` only the clicks are written: the
    sound of a run, whose notes the person plays. Returns JSON as
    :func:`euterpes.mobile_practice.write_midi_file` does.
    """
    games = _shown()
    silent = "" if bars else "[0]"
    return write_heard(path, hearing(100, metronome, 1, silent, opened=games.opened))


def game_start(options: str) -> str:
    """Begin a run of the game's bars: a bar of count-in, then every note is judged.

    ``options`` is JSON: ``keys`` (true when keys are played), ``octave_free``, ``delay_ms`` and
    ``reference`` (the tuner's A4 in hertz, to name what the microphone hears).
    Returns the run's state as :func:`game_tick` does.
    """
    games = _shown()
    assert games.opened is not None
    chosen = json.loads(options)
    run = {
        "reference": float(chosen.get("reference", DEFAULT_REFERENCE)),
        "staves": [0],
        "mode": "tempo",
        "count_in": 1,
        "any_pitch": games.kind == RHYTHM,
        "keys": bool(chosen.get("keys", True)),
        "octave_free": bool(chosen.get("octave_free")),
        "delay_ms": int(chosen.get("delay_ms", 0)),
    }
    started = games.session.start(games.opened.score, run)
    games.running = True
    return _with_result(games, started)


def game_tick(played: str = "[]", frames: str = "[]") -> str:
    """Judge what was played since the last tick and move the run on.

    ``played`` and ``frames`` are JSON, as :meth:`Session.tick` takes them. Returns the run's
    state, with the notes played drawn on the bars (``shadow``) and, once the run has ended,
    its ``result``: the ``accuracy`` in per cent and whether it was ``perfect``.
    """
    games = _shown()
    assert games.opened is not None
    session = games.session
    shown = session.tick(json.loads(played), json.loads(frames))
    notes = session.played
    if games.kind == RHYTHM:
        # Any key or note counts in the rhythm game, so each is drawn on the rhythm's own line.
        notes = tuple(replace(note, pitch=TAP_PITCH) for note in notes)
    shown["shadow"] = _shadow(games.laid, games.opened.score, session.staves, notes, session.cursor)
    return _with_result(games, shown)


def _with_result(games: _Games, shown: dict[str, Any]) -> str:
    """The state as JSON, with the result once the run has come to its end by itself."""
    summary = shown.get("summary") or {}
    if games.running and not shown.get("active"):
        games.running = False
        if summary.get("expected"):
            shown["result"] = {"accuracy": summary["accuracy"], "perfect": summary["perfect"]}
    return json.dumps(shown, ensure_ascii=False)


def game_stop() -> str:
    """Stop the run where it is, without a result, as on the desktop. Returns its state."""
    games = _shown()
    games.running = False
    return json.dumps(games.session.stop(), ensure_ascii=False)


def game_leave() -> str:
    """Stop any run and drop its marks, as when the game is left; its bars stay."""
    if state().game is not None:
        games = _games()
        games.running = False
        games.session.clear()
    return ""


# Dictation -----------------------------------------------------------------------------------


@dataclass(slots=True)
class _Dictation:
    """The melody to write down, the answer written so far, and how it was marked."""

    seeds: random.Random = field(default_factory=random.Random)
    tools: ArmedTools = field(default_factory=lambda: ArmedTools(_, n_))
    """The answer staff's own tools, apart from the Write page's."""
    melody: Melody | None = None
    tune: _Open | None = None
    """The melody's text, score and timeline."""
    first_given: bool = True
    answer: _Open | None = None
    """The answer's text, score and timeline."""
    laid: tuple[Layout, Sheets] | None = None
    """The answer as last engraved: taps are read against it."""
    melody_lines: tuple[int, ...] = ()
    """How many bars each line of the melody as last engraved holds: the answer's lines too."""
    undo: list[str] = field(default_factory=list)
    redo: list[str] = field(default_factory=list)
    marking: Marking | None = None


def _dictation() -> _Dictation:
    if state().dictation is None:
        state().dictation = _Dictation()
    made: _Dictation = state().dictation
    return made


def _made() -> _Dictation:
    made = _dictation()
    if made.melody is None:
        raise ValueError("no dictation is made")
    return made


def _opened(text: str) -> _Open:
    score = parse(text).score
    return _Open(text, score, Timeline(score), None)


def _set_answer(made: _Dictation, text: str) -> None:
    """Make ``text`` the answer; until it is engraved again, a tap on the staff does nothing."""
    made.answer = _opened(text)
    made.laid = None


def _reply(made: _Dictation, changed: bool, message: str = "") -> str:
    """What the answer staff shows after a change or none: never a sound, as on the desktop."""
    if made.answer is not None:
        made.tools.open(made.answer.text)  # a text changed elsewhere forgets the notes chosen
    done = made.tools.done()
    return json.dumps(
        {
            "changed": changed,
            "chosen": done.chosen,
            "armed": done.armed,
            "waiting": done.waiting,
            "message": message,
            "can_undo": bool(made.undo),
            "can_redo": bool(made.redo),
            "begun": bool(made.undo),
            "checked": made.marking is not None,
        },
        ensure_ascii=False,
    )


def _answer(act: Callable[[ArmedTools], None]) -> str:
    """Do something with the tools to the answer, and tell what came of it."""
    made = _made()
    assert made.answer is not None
    before = made.answer.text
    made.tools.open(before)
    act(made.tools)
    done = made.tools.done()
    changed = done.text != before
    if changed:
        made.undo.append(before)
        made.redo.clear()
        _set_answer(made, done.text)
    return _reply(made, changed, done.message)


def dictation_choices() -> str:
    """What dictation offers, as on the desktop, as JSON.

    ``levels`` (``[level, name]``) and ``clefs`` (``[name, words]``) to choose from; the
    writing ``tools`` in captioned groups, each symbol ``[command, glyph, tip, name]``; the six
    ``dimensions`` an answer is marked in, ``[key, name, tip, most points]``; and the ``words``
    of its buttons and lines, in the desktop's translations.
    """
    tools = [
        {
            "caption": _(group.caption),
            "symbols": [
                _symbol(s.command, s.glyph, s.tip)
                for s in group
                if s.command in ANSWER_TOOLS[group.caption]
            ]
            + ([_symbol(TIE.command, TIE.glyph, TIE.tip)] if group.caption == "Note" else []),
        }
        for group in GROUPS
        if group.caption in ANSWER_TOOLS
    ]
    return json.dumps(
        {
            "levels": [[level, _(MELODY_LEVELS[level])] for level in LEVELS],
            "clefs": [[name, _(CLEF_NAMES[Clef(name)])] for name in RANGES],
            "tools": tools,
            "dimensions": [
                [key, _(name), _(tip), POINTS_OF[key]]
                for key, (name, tip) in DIMENSION_NAMES.items()
            ],
            "words": {key: _(text) for key, text in DICTATION_WORDS.items()},
        },
        ensure_ascii=False,
    )


def dictation_new(level: int, bars: int, clef: str = "treble", first_note: bool = True) -> str:
    """Make a melody of ``bars`` bars (1 to 8) at a level, and an answer staff to write it on.

    With ``first_note`` the staff begins with the melody's first note. Returns JSON with what it
    is ``about`` (its key and time), its ``tempo``, and the answer staff as :func:`dictation_tool`
    tells it.
    """
    made = _dictation()
    tune = melody(
        level_of(level),
        max(1, min(bars, 8)),
        seed=made.seeds.randrange(2**31),
        clef=clef if clef in RANGES else "treble",
    )
    made.melody = tune
    made.tune = _opened(tune.text())
    made.first_given = first_note
    _set_answer(made, tune.answer_sheet(first_note))
    made.undo.clear()
    made.redo.clear()
    made.marking = None
    made.melody_lines = ()  # the old melody's: this one's come when it is engraved
    made.tools.stop()
    made.tools.open(made.answer.text if made.answer is not None else "")
    made.tools.sweep(())
    about = _("{key} · {time}").format(key=_key_name(tune.key), time=str(tune.meter))
    return json.dumps(
        {"about": about, "tempo": tune.tempo, **json.loads(_reply(made, True))},
        ensure_ascii=False,
    )


def dictation_engrave(
    which: str,
    width_mm: float,
    height_mm: float,
    margin_mm: float,
    measurer: Measurer | None = None,
    view: str = "scroll",
    line: float = 0.0,
) -> str:
    """Engrave the ``answer`` or the ``melody``, as :func:`game_engrave` engraves a game's bars.

    Taps on the answer staff are read against its sheets engraved last. The answer takes the
    line breaks of the melody engraved last (the app engraves the melody first), so its bars
    stand over the melody's, however much more room its notes and rests would like.
    """
    if which not in ("answer", "melody"):
        raise ValueError(f"no such staff: {which}")
    made = _made()
    opened = made.answer if which == "answer" else made.tune
    assert opened is not None
    shown, laid = _engraved(
        opened,
        Paper(width_mm, height_mm, margin_mm),
        measurer,
        view,
        line,
        cached_views=False,
        lines=made.melody_lines if which == "answer" else (),
    )
    if which == "answer":
        made.laid = laid
    else:
        made.melody_lines = tuple(len(system.bars) for system in laid[0].systems)
    return shown


def dictation_tool(command: str) -> str:
    """A writing tool of the answer staff: arm it, put it down, or ``delete`` the notes chosen.

    Returns JSON with whether the answer ``changed``, the ``chosen`` notes, the ``armed`` tool
    (or null), whether a span tool is ``waiting`` for its last note, a ``message`` to show,
    whether there is a change to undo (``can_undo``, also ``begun``) or redo (``can_redo``),
    and whether the answer was ``checked``.
    """
    if command not in ANSWER_COMMANDS:
        raise ValueError(f"no such tool on the answer staff: {command}")
    return _answer(lambda held: held.tool(command))


def dictation_command(command: str) -> str:
    """Move the notes chosen at once, whatever is armed, as the desktop's arrows do.

    ``up`` and ``down`` move them a step, ``octave up`` and ``octave down`` an octave, as
    :func:`euterpes.mobile_editing.staff_command` does on the Write page. Answers as
    :func:`dictation_tool` does.
    """
    if command not in STEPS:
        raise ValueError(f"no such command on the answer staff: {command}")
    return _answer(lambda held: held.command(command))


def dictation_stop() -> str:
    """Put the tool down and choose no note; answers as :func:`dictation_tool` does."""

    def stop(held: ArmedTools) -> None:
        held.stop()
        held.sweep(())

    return _answer(stop)


def dictation_tap(
    page: int, x: float, y: float, hold: bool = False, reach: float = FINGER_REACH
) -> str:
    """A tap on the answer staff, as on the Write page's; answers as :func:`dictation_tool` does.

    A tap is read against the answer engraved last, and does nothing until a change is engraved.
    """
    made = _made()
    return _answer(lambda held: tap_on(held, made.laid, page, x, y, hold, reach))


def dictation_aim(page: int, x: float, y: float) -> str:
    """Where the note value in hand would be written on the answer, as on the Write page's staff."""
    made = _made()
    assert made.answer is not None
    made.tools.open(made.answer.text)
    return aim_on(made.tools, made.laid, page, x, y)


def dictation_undo() -> str:
    """Take back the last change to the answer; answers as :func:`dictation_tool` does."""
    return _step(back=True)


def dictation_redo() -> str:
    """Make the change last taken back again; answers as :func:`dictation_tool` does."""
    return _step(back=False)


def _step(back: bool) -> str:
    made = _made()
    assert made.answer is not None
    source, target = (made.undo, made.redo) if back else (made.redo, made.undo)
    if not source:
        return _reply(made, False)
    target.append(made.answer.text)
    _set_answer(made, source.pop())
    return _reply(made, True)


def dictation_clear() -> str:
    """Start the answer again on an empty staff, forgetting the marks; the tool stays armed."""
    made = _made()
    assert made.melody is not None
    _set_answer(made, made.melody.answer_sheet(made.first_given))
    made.undo.clear()
    made.redo.clear()
    made.marking = None
    return _reply(made, True)


def dictation_first_note(given: bool) -> str:
    """Give the first note or not: a staff not yet written on is put out again, a begun one stays.

    Answers as :func:`dictation_tool` does.
    """
    made = _dictation()
    made.first_given = given
    if made.melody is None:
        return _reply(made, False)
    if not made.undo:
        return dictation_clear()
    return _reply(made, False)


def dictation_check() -> str:
    """Mark the answer against the melody, six ways, as on the desktop.

    Returns JSON with the ``total`` points out of the ``maximum``, whether it is ``perfect``,
    the ``points`` of each way (``[key, name, tip, points, most]``), the melody's notes
    heard at the right pitch and moment (``right``) and the others (``wrong``), by event id,
    and what to ``say``.
    """
    made = _made()
    assert made.tune is not None and made.answer is not None
    marking = mark(made.tune.score, made.answer.score, made.first_given)
    made.marking = marking
    ids = _note_ids(made.tune.score)
    perfect = marking.total == marking.maximum
    return json.dumps(
        {
            "total": marking.total,
            "maximum": marking.maximum,
            "perfect": perfect,
            "points": [
                [
                    key,
                    _(DIMENSION_NAMES[key][0]),
                    _(DIMENSION_NAMES[key][1]),
                    marking.points(key),
                    POINTS_OF[key],
                ]
                for key in DIMENSIONS
            ],
            "right": [i for i in ids if i in marking.right],
            "wrong": [i for i in ids if i not in marking.right],
            "say": _(DICTATION_WORDS["perfect" if perfect else "marked"]),
        },
        ensure_ascii=False,
    )


def _note_ids(score: Score) -> list[int]:
    """The ids of the notes of the first staff, as the desktop marks them."""
    if not score.staves:
        return []
    return [event.id for voice in score.staves[0].voices for event in voice.events if event.notes]


def dictation_midi(path: str, which: str = "melody") -> str:
    """Write the ``melody``, or the ``answer`` once checked, to a MIDI file.

    A bar of count-in comes first, with no clicks after it, as on the desktop. Returns JSON as
    :func:`euterpes.mobile_practice.write_midi_file` does, with the ``lead``.
    """
    if which not in ("answer", "melody"):
        raise ValueError(f"no such staff: {which}")
    made = _made()
    if which == "answer" and made.marking is None:
        raise ValueError("the answer is heard once it is checked")
    opened = made.tune if which == "melody" else made.answer
    assert opened is not None
    return write_heard(path, hearing(100, False, 1, "", opened=opened))
