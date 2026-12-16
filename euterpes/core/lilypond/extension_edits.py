r"""The block that defines Euterpes' silent commands, written into a file (ADR 12).

A file that calls ``\euterpes-bars`` must define it, or LilyPond cannot run the file. The
block between ``% euterpes-commands: begin`` and ``% euterpes-commands: end`` holds one no-op
definition per command the file uses; Euterpes writes it after ``\version`` and adds to it,
and never takes anything out of it.
"""

from __future__ import annotations

from collections.abc import Iterable

from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.extensions import BLOCK, COMMANDS, block_text, definition
from euterpes.core.lilypond.lexer import significant, tokenize
from euterpes.core.lilypond.paper_edits import after_version


def ensure_block(text: str, names: Iterable[str]) -> TextEdit | None:
    r"""The edit that makes a text's block define the named commands; None when it does.

    A missing block goes after ``\version``; a block lacking a command gets its definition
    before the closing marker and keeps whatever else it holds. Raises ValueError for a name
    that is no silent command.
    """
    wanted = set(names)
    unknown = wanted - COMMANDS.keys()
    if unknown:
        raise ValueError(f"not a silent command: {', '.join(sorted(unknown))}")
    found = BLOCK.search(text)
    if found is None:
        at = after_version(text, significant(tokenize(text)))
        lead = "\n" if at and text[at - 1] != "\n" else ""
        block = block_text(wanted)
        if text[at : at + 1] == "\n" or text[at : at + 2] == "\r\n":
            return TextEdit(at, at, f"{lead}\n{block}")  # the blank line there follows the block
        return TextEdit(at, at, f"{lead}{block}\n")
    defined = {name for name in COMMANDS if name in found.group("body")}
    missing = wanted - defined
    if not missing:
        return None
    at = found.start("end")
    return TextEdit(at, at, "".join(definition(COMMANDS[name]) for name in sorted(missing)))
