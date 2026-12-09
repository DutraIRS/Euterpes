"""The staff's tools as the desktop shows them: :mod:`euterpes.core.editing.tools` and hints."""

from __future__ import annotations

import re

from euterpes.core.editing.tools import (
    SPANS,
    STEPS,
    Edit,
    armable,
    click_edit,
    is_span,
    marking_edit,
    span_edit,
    stamp_edit,
    sweepable,
    tempo_of,
)
from euterpes.core.symbols import GROUPS
from euterpes.i18n import N_, _


def hint(command: str) -> str:
    """The hint line for an armed tool: what is armed and how to stop it (ADR 9 §3)."""
    if command == "move":
        return _("Move armed: grab a note and drag it (Esc or the icon to stop)")
    if command == "bar one":
        return _("Bars, this staff armed: click a bar to select it (Esc or the icon to stop)")
    if command == "bar all":
        return _("Bars, every staff armed: click a bar to select it (Esc or the icon to stop)")
    if command.startswith("value "):
        return _(
            "Placing notes: click a place to write, or a note to rewrite its length "
            "(Esc or the icon to stop)"
        )
    if command in _HINTS:
        return _(_HINTS[command])
    if is_span(command):
        return _("Click the note it starts on, then the one it ends on (Esc to cancel)")
    return _("Armed: {tool} — click notes to apply (Esc or the icon to stop)").format(
        tool=tool_name(command)
    )


def second_click(command: str) -> str:
    """What a span tool asks for once its first note is clicked."""
    if command == "repeat":
        return _("Now click the last note to repeat (Esc to cancel)")
    if command == "endings":
        return _("Now click a note in the bar that becomes the first ending (Esc to cancel)")
    return _("Now click the note it ends on (Esc to cancel)")


def tool_name(command: str) -> str:
    """A tool's name as its button's tip gives it, without the key or the explanation."""
    for group in GROUPS:
        for symbol in group:
            if symbol.command == command:
                return re.split(r" \(|: ", _(symbol.tip))[0]
    return command


_HINTS = {
    "repeat": N_(
        "Repeat: click the first note of the passage, then its last; their bars play twice "
        "(Esc to cancel)"
    ),
    "endings": N_(
        "Two endings: click the first note of the passage, then a note in its last bar, the "
        "first ending; the bar after it is the second (Esc to cancel)"
    ),
    "barline ||": N_(
        "Double bar line: click a note to end its bar with one; click again to take it away "
        "(Esc or the icon to stop)"
    ),
    "barline |.": N_(
        "Final bar line: click a note to end its bar with one; click again to take it away "
        "(Esc or the icon to stop)"
    ),
}
"""The hints of tools whose working is not plain from their button."""


__all__ = [
    "SPANS",
    "STEPS",
    "Edit",
    "armable",
    "click_edit",
    "hint",
    "is_span",
    "marking_edit",
    "span_edit",
    "stamp_edit",
    "sweepable",
    "tempo_of",
]
