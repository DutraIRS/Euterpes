"""Shared state wiring for the focused Android facade modules."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from euterpes import i18n
from euterpes.core import quest
from euterpes.core.editing.armed import ArmedTools
from euterpes.core.engraving import Layout
from euterpes.core.metronome import TapTempo
from euterpes.core.model import Score
from euterpes.core.take import Take
from euterpes.core.timing import Timeline
from euterpes.core.tuning import TuningLog
from euterpes.services.app_practice import Session

if TYPE_CHECKING:
    from euterpes.mobile_recording import Recording
    from euterpes.mobile_score import ScoreLook, Sheets, _Open


def _translated_tools() -> ArmedTools:
    """The staff's tools, telling the player in the app's language."""
    return ArmedTools(i18n._, i18n.n_)


def _default_look() -> ScoreLook:
    from euterpes.mobile_score import ScoreLook

    return ScoreLook()


@dataclass(slots=True)
class MobileState:
    """Mutable state owned by the process-wide mobile facade."""

    opened: _Open | None = None
    owner: str | None = None
    laid: tuple[Layout, Sheets] | None = None
    taps: TapTempo = field(default_factory=TapTempo)
    tuning: TuningLog = field(default_factory=TuningLog)
    practice: Session | None = None
    tools: ArmedTools = field(default_factory=_translated_tools)
    journey: quest.Journey = field(default_factory=quest.Journey)
    look: ScoreLook = field(default_factory=_default_look)
    replay: tuple[Take, Score, tuple[Layout, Sheets], Timeline] | None = None
    recording: Recording | None = None
    game: Any = None
    """The game shown on the Practice page (:mod:`euterpes.mobile_games`), apart from the piece."""
    dictation: Any = None
    """The dictation shown on the Practice page (:mod:`euterpes.mobile_games`), apart from the
    piece."""


_state_getter: Callable[[], MobileState] | None = None


def bind_state(getter: Callable[[], MobileState]) -> None:
    """Set the facade-owned state lookup used by extracted modules."""
    global _state_getter
    _state_getter = getter


def state() -> MobileState:
    """Return the one mutable Android facade state container."""
    if _state_getter is None:
        raise RuntimeError("the mobile facade state is not bound")
    return _state_getter()


def current() -> _Open:
    """Return the open score, or fail when no score is open."""
    opened = state().opened
    if opened is None:
        raise RuntimeError("no score is open")
    return opened
