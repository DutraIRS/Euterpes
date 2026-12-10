r"""The page headers and footers a ``\paper`` block writes: the page number and the footer.

LilyPond builds them from markups (``oddHeaderMarkup``, ``evenFooterMarkup`` ...): a
``\fill-line`` sets its items apart across the page, so the page number's place among them
says where it stands, and ``\if \on-first-page`` keeps lines to the first page. The words are
read line by line, each ``\line`` or ``\fill-line`` one line, without the markup's finer
setting (a justified line is set as a plain one).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.markup_reader import unquoted
from euterpes.core.model import FooterLine

PAGE_NUMBER = "page:page-number-string"
"""The property a markup prints the page number with."""

_LINES = frozenset({"\\line", "\\fill-line", "\\justify-line", "\\wordwrap", "\\justify"})
_FIRST_PAGE = frozenset({"\\on-first-page", "\\on-first-page-of-part"})
_NUMBER = "\0"
"""Stands for the page number among a line's words."""


def markup_settings(tokens: Sequence[Token]) -> dict[str, list[Token]]:
    r"""Each ``name = \markup ...`` of a block, by name: the tokens of its markup."""
    found: dict[str, list[Token]] = {}
    depth, name, current = 0, "", None
    for index, token in enumerate(tokens):
        inside = depth  # how deep the token stands, its own brace not counted
        if token.kind is TokenKind.OPEN_BRACE:
            depth += 1
        elif token.kind is TokenKind.CLOSE_BRACE:
            depth -= 1
            inside = depth
        if inside == 1 and token.kind is TokenKind.WORD and _assigns(tokens, index):
            name, current = token.text, None
            continue
        if inside == 1 and name and token.text == "\\markup" and current is None:
            current = found.setdefault(name, [])
            continue
        if current is not None and inside >= 1:
            current.append(token)
    return found


def _assigns(tokens: Sequence[Token], index: int) -> bool:
    following = tokens[index + 1] if index + 1 < len(tokens) else None
    return following is not None and following.text == "="


@dataclass
class _Frame:
    lined: bool
    first_only: bool
    words: list[str] = field(default_factory=list)


def _joined(tokens: Sequence[Token]) -> list[Token]:
    r"""The tokens with each hyphenated command whole: ``\fill`` ``-`` ``line`` as one."""
    out: list[Token] = []
    for token in tokens:
        last = out[-1] if out else None
        if (
            last is not None
            and last.kind is TokenKind.COMMAND
            and last.end == token.start
            and (token.text == "-" or (last.text.endswith("-") and token.kind is TokenKind.WORD))
        ):
            out[-1] = Token(TokenKind.COMMAND, last.text + token.text, last.start, token.end)
        else:
            out.append(token)
    return out


def _closed(stack: list[_Frame], lines: list[tuple[list[str], bool, bool]]) -> None:
    """End the innermost block: a line of its own, or its words given to the one around it."""
    frame = stack.pop()
    filled, words = frame.words[0] == "\1", frame.words[1:]
    if frame.lined and any(words):
        lines.append((words, filled, frame.first_only))
    elif words:
        stack[-1].words.extend(word for word in words if word)


def markup_lines(tokens: Sequence[Token]) -> list[tuple[list[str], bool, bool]]:
    r"""The lines of a markup: words, whether a ``\fill-line``, whether for page one only.

    The page number stands among the words as :data:`_NUMBER`.
    """
    lines: list[tuple[list[str], bool, bool]] = []
    stack: list[_Frame] = [_Frame(lined=True, first_only=False, words=[""])]
    pending_kind = ""
    pending_first = False
    for token in _joined(tokens):
        if token.kind is TokenKind.COMMAND and token.text in _LINES:
            pending_kind = token.text
        elif token.kind is TokenKind.COMMAND and token.text in _FIRST_PAGE:
            pending_first = True
        elif token.kind is TokenKind.OPEN_BRACE:
            frame = _Frame(lined=bool(pending_kind), first_only=stack[-1].first_only)
            frame.first_only = frame.first_only or pending_first
            frame.words.append("\1" if pending_kind == "\\fill-line" else "")
            stack.append(frame)
            pending_kind, pending_first = "", False
        elif token.kind is TokenKind.CLOSE_BRACE and len(stack) > 1:
            _closed(stack, lines)
        elif token.kind is TokenKind.STRING:
            stack[-1].words.append(unquoted(token.text))
        elif PAGE_NUMBER in token.text:
            stack[-1].words.append(_NUMBER)
    loose = [word for word in stack[0].words[1:] if word]  # words outside any braces
    if loose:
        lines.append((loose, False, False))
    return lines


def page_number_side(tokens: Sequence[Token]) -> str | None:
    """Where a header or footer markup puts the page number: left, center or right.

    None if it prints none.
    """
    for words, filled, _first in markup_lines(tokens):
        if _NUMBER not in words:
            continue
        if not filled or len(words) == 1:
            return "center"
        at = words.index(_NUMBER)
        return "left" if at == 0 else "right" if at == len(words) - 1 else "center"
    return None


def footer_lines(tokens: Sequence[Token]) -> tuple[FooterLine, ...]:
    """The lines a footer markup prints, the page number left out."""
    found = []
    for words, filled, first_only in markup_lines(tokens):
        shown = [word for word in words if word and word != _NUMBER]
        if not shown:
            continue
        side = "left"
        if filled and len(words) > 1:
            at = words.index(shown[0])
            side = "left" if at == 0 else "right" if at == len(words) - 1 else "center"
        elif filled:
            side = "center"
        found.append(FooterLine(" ".join(shown), side, first_only))
    return tuple(found)
