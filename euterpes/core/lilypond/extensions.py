r"""Euterpes' silent commands: what a score's text says to Euterpes alone (ADR 12).

A page is set with LilyPond's own settings first, and Euterpes' engraver follows them. What
LilyPond has no spelling for, a score says with a *silent command*: a no-op LilyPond function
with plain-string arguments (ADR 10), defined in a block at the top of the file that Euterpes
writes and owns, so the file compiles on any LilyPond with no include. LilyPond runs the call
and does nothing; Euterpes' parser reads it and its engraver follows it.

This module is the registry of the commands, the grammar of their arguments and the text of
their block. The parser reads a call of a registered command into an
:class:`~euterpes.core.lilypond.syntax.ExtensionNode`; the interpreter puts what it says into
the score model; :mod:`.extension_edits` writes the block into a file.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SilentCommand:
    r"""One of Euterpes' silent commands.

    Attributes:
        name: Its name, as it is called: ``euterpes-bars`` for ``\euterpes-bars``.
        parameter: The name of its one plain-string parameter, as the block defines it.
        since: The version of Euterpes that first read it.
        doc: What the argument holds, in a few words, as the block's docstring says it.
    """

    name: str
    parameter: str
    since: str
    doc: str


BARS = "euterpes-bars"
r"""``\euterpes-bars "e1 e2 … en"``: where the bar lines of the line beginning here stand.

It is written where the line's first bar begins, in the first voice of the first staff, as
``line-break-system-details`` is. ``e_k`` is where the bar line ending the line's k-th bar
begins, in staff spaces from the left end of the line's staff lines (after the indent), and
there are as many numbers as the line has bars. The line's notes are spaced to those widths.
"""

PLACES = "euterpes-places"
r"""``\euterpes-places "x1 x2 | x3 … xn"``: where the notes of the line beginning here stand.

It is written beside ``\euterpes-bars``, whose bars it fills: ``|`` parts them. ``x_k`` is the
middle of the note heads that begin together, or of the rest, in staff spaces from the left end
of the line's staff lines, one number for each moment of the bar at which something begins on
any staff. A bar with other than that many numbers is spaced as if none were given.
"""

SPACE = "euterpes-space"
r"""``\euterpes-space "n"``: ``n`` staff spaces more between two blocks of a page, or fewer.

It is written at the top level, between scores and markups, where Euterpes' page and LilyPond's
need different room: ``\vspace`` moves both, this moves Euterpes' alone. ``n`` may be negative.
"""

COMMANDS: Mapping[str, SilentCommand] = {
    BARS: SilentCommand(
        BARS,
        "edges",
        "1.3.0",
        "where the bar lines of the line beginning here stand, in staff spaces from its left end",
    ),
    PLACES: SilentCommand(
        PLACES,
        "places",
        "1.3.0",
        "where the notes of the line beginning here stand, bar by bar, in staff spaces from its"
        " left end",
    ),
    SPACE: SilentCommand(
        SPACE,
        "room",
        "1.3.0",
        "staff spaces added here between two blocks of the page, or taken if negative",
    ),
}
"""Every silent command Euterpes reads, by name."""

BEGIN = "% euterpes-commands: begin"
"""The line that opens the block Euterpes owns: the only comments it writes (ADR 10)."""

END = "% euterpes-commands: end"
"""The line that closes it."""

BLOCK = re.compile(
    rf"^{re.escape(BEGIN)}[ \t]*\r?\n(?P<body>.*?)^(?P<end>{re.escape(END)})[ \t]*(?:\r?\n|\Z)",
    re.MULTILINE | re.DOTALL,
)
"""The block in a file, from its first marker to its last, with the lines between as ``body``."""

DEFINED = re.compile(r"^([A-Za-z][\w-]*)\s*=\s*#\(define-void-function\b", re.MULTILINE)
"""A definition in the block, its name first on its line."""

_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def definition(command: SilentCommand) -> str:
    """The lines that define a command in the block: a no-op LilyPond function."""
    return (
        f"{command.name} =\n"
        f"#(define-void-function ({command.parameter}) (string?)\n"
        f'   "Euterpes\' own: {command.doc}. LilyPond does nothing."\n'
        "   #t)\n"
    )


def block_text(names: Iterable[str]) -> str:
    """The whole block defining the named commands, markers included."""
    body = "".join(definition(COMMANDS[name]) for name in sorted(set(names)))
    return f"{BEGIN}\n{body}{END}\n"


def defined_in(text: str) -> set[str]:
    """The commands a text's block defines; none without a block."""
    found = BLOCK.search(text)
    return set() if found is None else set(DEFINED.findall(found.group("body")))


def numbers_by_bar(argument: str) -> tuple[tuple[float, ...], ...] | None:
    """The numbers of each bar in an argument, ``|`` between bars; None when it holds more."""
    bars = [numbers(part) for part in argument.split("|")]
    return None if None in bars else tuple(bar for bar in bars if bar is not None)


def numbers(argument: str) -> tuple[float, ...] | None:
    """The numbers an argument holds, separated by spaces; None when it holds anything else."""
    parts = argument.split()
    if not all(_NUMBER.fullmatch(part) for part in parts):
        return None
    return tuple(float(part) for part in parts)
