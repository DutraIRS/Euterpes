"""The staff's tools as the desktop shows them: :mod:`euterpes.core.editing.tools` and hints."""

from __future__ import annotations

from collections.abc import Callable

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
from euterpes.core.lilypond.bar_edits import (
    clear_bars,
    delete_bars,
    duplicate_bars,
    insert_bar,
    move_bars,
)
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.symbols import GROUPS, short_name
from euterpes.i18n import N_, _


def situation(reading: bool, armed: str | None, waiting: bool) -> str:
    """What a click on the staff does now (ADR 9 §3).

    Args:
        reading: Whether the score is in Read, where nothing changes it.
        armed: The tool in hand, if any.
        waiting: Whether a span tool has its first note and waits for its last.
    """
    if armed is not None:
        return second_click(armed) if waiting else hint(armed)
    if reading:
        return _("Read: a click sets where Play starts; E edits")
    return _("Edit: a click selects; E returns to Read")


def annotating(mode: str) -> str:
    """What the mouse does with an annotation tool in hand."""
    return _(_ANNOTATING.get(mode, ""))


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
            "{tool}: click a place to write, or a note to change its length "
            "(Esc or the icon to stop)"
        ).format(tool=tool_name(command))
    if command in _HINTS:
        return _(_HINTS[command])
    if is_span(command):
        return _(
            "{tool}: click the note it starts on, then the one it ends on (Esc to cancel)"
        ).format(tool=tool_name(command))
    return _("Armed: {tool} — click notes to apply (Esc or the icon to stop)").format(
        tool=tool_name(command)
    )


def second_click(command: str) -> str:
    """What a span tool asks for once its first note is clicked."""
    if command == "repeat":
        return _("Now click the last note to repeat (Esc to cancel)")
    if command == "endings":
        return _("Now click a note in the bar that becomes the first ending (Esc to cancel)")
    return _("{tool}: now click the note it ends on (Esc to cancel)").format(
        tool=tool_name(command)
    )


def tool_name(command: str) -> str:
    """A tool's name as its button's tip gives it, without the key or the explanation.

    A text or tempo of one's own has the name of the button it was typed at.
    """
    tips = {symbol.command: symbol.tip for group in GROUPS for symbol in group}
    word, _space, argument = command.partition(" ")
    if word == "time" and command not in tips:
        return f"{_('Time signature')} {argument}"  # one typed in, such as 7/16
    tip = tips.get(command) or tips.get(word)
    return short_name(_(tip)) if tip else command


def deed(make: Callable[..., TextEdit], command: str) -> str:
    """What an edit made for a command did, in a word or two, for Undo to say.

    Args:
        make: The function that worked the edit out.
        command: The command or the armed tool it was made for.
    """
    word = command.partition(" ")[0]
    if command in STEPS:
        word = "move"
    elif command == "rest":  # the Delete key; "rest 4" writes a sixteenth rest
        word = "delete"
    found = _BAR_DEEDS.get(make) or _DEEDS.get(word)
    return _(found) if found else tool_name(command)


_BAR_DEEDS: dict[Callable[..., TextEdit], str] = {
    insert_bar: N_("Add a bar"),
    duplicate_bars: N_("Duplicate bars"),
    clear_bars: N_("Empty bars"),
    delete_bars: N_("Delete bars"),
    move_bars: N_("Move bars"),
}
"""What the edits of whole bars do: the same one is made by a key, the menu and a click."""

_DEEDS = {
    "move": N_("Move"),
    "delete": N_("Delete"),
    "cut": N_("Cut"),
    "paste": N_("Paste"),
    "duplicate": N_("Duplicate"),
    "transpose": N_("Transpose"),
    "add": N_("Note"),
}
"""What the commands that are not in the palette do, by their first word."""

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
    "lyrics": N_("Lyrics: click a note, then type its words (Esc or the icon to stop)"),
    "chord": N_("Chord name: click a note, then type a name like Am7 (Esc or the icon to stop)"),
}
"""The hints of tools whose working is not plain from their button."""

_ANNOTATING = {
    "ink": N_("Freehand: draw on the score (Esc or the icon to stop)"),
    "text": N_("Text block: click where it goes (Esc or the icon to stop)"),
    "latex": N_("LaTeX block: click where it goes (Esc or the icon to stop)"),
    "select": N_(
        "Annotations: click one to choose it, drag to move it, Del removes it "
        "(Esc or the icon to stop)"
    ),
}
"""What the mouse does with each annotation tool in hand."""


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
