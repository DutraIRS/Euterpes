"""Every palette symbol does something when its tool is armed and used on notes (2026-12-01).

Trill lines and tremolos between notes once did nothing, silently: a tool left out of one list is
not caught by testing the tools that are in it, so this walks the palette itself.
"""

import pytest

from euterpes.core.editing.armed import ArmedTools
from euterpes.core.lilypond import parse
from euterpes.core.symbols import GROUPS

TEXT = r"\relative c' { \time 4/4 c4 d e f | g a b c | d2 e | f1 }"

DIALOGS = {"text", "emoji", "tempo", "scribble"}
"""Opened from the palette as a box or a picker, not as an armed tool; scribble is not done yet."""

COMMANDS = [symbol.command for group in GROUPS for symbol in group if symbol.command not in DIALOGS]


def _used(command: str, first: int, last: int) -> str:
    tools = ArmedTools()
    tools.open(TEXT)
    ids = [event.id for event in tools.score.events() if event.notes]
    tools.tool(command)
    tools.press(ids[first], 0)
    if last != first:
        tools.press(ids[last], 0)
    return tools.done().text


@pytest.mark.parametrize("command", COMMANDS)
def test_a_palette_tool_changes_the_score(command):
    """On one note, on a run, or on two notes side by side, and the result is still a score."""
    results = [_used(command, 2, 2), _used(command, 1, 6), _used(command, 0, 1)]
    written = next((text for text in results if text != TEXT), None)
    assert written is not None, f"{command!r} changes nothing"
    assert parse(written).score.staves


def test_a_tremolo_between_two_notes_is_made_from_the_first_to_the_second():
    assert r"\repeat tremolo 4 { c16 d }" in _used("twin", 0, 1)


@pytest.mark.parametrize(
    ("command", "start", "stop"),
    [
        ("line trill", "startTrillSpan", "stopTrillSpan"),
        ("line pedal", "sustainOn", "sustainOff"),
    ],
)
def test_a_line_from_the_first_note_to_the_last_is_written(command, start, stop):
    written = _used(command, 0, 3)
    assert written.index(start) < written.index(stop)
