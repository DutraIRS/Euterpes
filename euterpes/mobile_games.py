"""The Android app's games on the Practice page: rhythm and sight-reading, as on the desktop.

A game makes a few bars never seen before (:mod:`euterpes.core.exercises`), shows them, plays
them to be heard and judges a run of them, every note as it is played. Its bars are a document of
their own, kept in :attr:`MobileState.game`: the open piece is never touched, and a game's runs
are not remembered among the piece's practice.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field, replace
from typing import Any

from euterpes.core.engraving import Layout
from euterpes.core.exercises import Melody, Rhythm, melody, rhythm
from euterpes.core.exercises.dictation import RANGES, SIGHT_TEMPOS
from euterpes.core.exercises.levels import MELODY_LEVELS, RHYTHM_LEVELS
from euterpes.core.exercises.rhythm import LEVELS, TEMPOS
from euterpes.core.lilypond import parse
from euterpes.core.model import Clef
from euterpes.core.text import N_
from euterpes.core.timing import Timeline
from euterpes.core.tuning import DEFAULT_REFERENCE
from euterpes.i18n import _, n_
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
}
"""The words of the games on the phone: the desktop's own, already in every language."""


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
