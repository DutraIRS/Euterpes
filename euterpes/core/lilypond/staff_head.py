r"""The head of a staff in the text: ``\new Staff``, its name, its ``\with``, then its music.

Found from the tokens, so a setting is written into the staff meant and into no other.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from euterpes.core.lilypond.lexer import Token, TokenKind

_OPENING = (TokenKind.OPEN_BRACE, TokenKind.OPEN_SIMULTANEOUS)
_CLOSING = (TokenKind.CLOSE_BRACE, TokenKind.CLOSE_SIMULTANEOUS)

Replacement = tuple[int, int, str]
"""A stretch of the text, from one offset to another, and what goes in its place."""


@dataclass(frozen=True, slots=True)
class StaffHead:
    r"""Where the parts of a staff's head stand, as positions among the meaningful tokens.

    Attributes:
        options_end: The offset after the last of the type, name and ``\with``: where a
            ``\with`` can be added.
        block: The braces of the ``\with``, as the indexes of its two tokens, or None.
        music: The index of the token the music starts with.
    """

    options_end: int
    block: tuple[int, int] | None
    music: int


def quoted(value: str) -> str:
    """A value as a LilyPond string, its backslashes and quotes escaped."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def read_head(tokens: Sequence[Token], start: int) -> StaffHead | None:
    r"""The head of the ``\new`` or ``\context`` written at offset ``start``, or None.

    ``tokens`` are the file's meaningful ones.
    """
    index = next((i for i, token in enumerate(tokens) if token.start == start), None)
    if index is None or tokens[index].text not in (r"\new", r"\context"):
        return None
    index += 1
    if index >= len(tokens) or tokens[index].kind is not TokenKind.WORD:
        return None
    options_end, block = tokens[index].end, None
    index += 1
    while index + 1 < len(tokens):
        if tokens[index].text == "=":
            index += 1
        elif tokens[index].text == r"\with":
            index += 1
            if tokens[index].kind is TokenKind.OPEN_BRACE:
                close = _closing(tokens, index)
                if close is None:
                    return None
                block = block or (index, close)
                index = close
        else:
            break
        options_end = tokens[index].end
        index += 1
    return StaffHead(options_end, block, index) if index < len(tokens) else None


def settings_in(
    tokens: Sequence[Token], head: StaffHead, settings: Mapping[str, str]
) -> list[Replacement]:
    r"""The changes that give a staff's ``\with`` these settings, keeping whatever else it says.

    A setting already there has its value replaced; the rest are added, in a new ``\with`` when
    the staff has none.
    """
    changes: list[Replacement] = []
    missing = dict(settings)
    if head.block is not None:
        opening, closing = head.block
        index = opening + 1
        while index < closing - 1:
            key = tokens[index].text
            if key in missing and tokens[index + 1].text == "=":
                last = _value_end(tokens, index + 2)
                span = (tokens[index + 2].start, tokens[last].end)
                changes.append((*span, quoted(missing.pop(key))))
                index = last
            index += 1
    words = " ".join(f"{key} = {quoted(value)}" for key, value in missing.items())
    if not words:
        return changes
    if head.block is not None:
        at = tokens[head.block[0]].end
        changes.append((at, at, f" {words}"))
    else:
        changes.append((head.options_end, head.options_end, f" \\with {{ {words} }}"))
    return changes


def _closing(tokens: Sequence[Token], opening: int) -> int | None:
    """The index of the token that closes the block opened at ``opening``, or None."""
    depth = 0
    for index in range(opening, len(tokens)):
        if tokens[index].kind in _OPENING:
            depth += 1
        elif tokens[index].kind in _CLOSING:
            depth -= 1
            if depth == 0:
                return index
    return None


def _value_end(tokens: Sequence[Token], index: int) -> int:
    r"""The index of the last token of a setting's value that starts at ``index``.

    A value is one token (a string, ``#"..."``), or a command such as ``\markup`` with the
    commands after it and then one word, text or block.
    """
    while index + 1 < len(tokens) and tokens[index].kind is TokenKind.COMMAND:
        index += 1
    if tokens[index].kind in _OPENING:
        return _closing(tokens, index) or index
    return index
