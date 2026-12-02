"""The staff's tools as the desktop shows them: :mod:`euterpes.core.editing.tools` and hints."""

from __future__ import annotations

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
from euterpes.i18n import _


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
    if is_span(command):
        return _("Click the note it starts on, then the one it ends on (Esc to cancel)")
    return _("Armed: {tool} — click notes to apply (Esc or the icon to stop)").format(tool=command)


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
