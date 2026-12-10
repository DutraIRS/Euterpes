r"""The page headers and footers a ``\paper`` block writes: the page number and the footer.

LilyPond builds them from markups (``oddHeaderMarkup``, ``evenFooterMarkup`` ...): a
``\fill-line`` sets its items apart across the page, so the page number's place among them
says where it stands, and ``\if \on-first-page`` keeps lines to the first page. The words are
read line by line, each ``\line`` or ``\fill-line`` one line, with its size, its indent and
the width a ``\justify-line`` spreads it to.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.markup_reader import FONT_SIZES, FONT_STEPS, unquoted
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
    start: int = 0
    """Where its brace stands among the tokens."""
    part_first: bool = False
    r"""Whether only the first page of a ``\bookpart`` prints it."""
    column: bool = False
    r"""Whether it is a ``\column``: each word written in it straight is a line."""


@dataclass(frozen=True, slots=True)
class MarkupLine:
    r"""A line of a header or footer markup, as it is set.

    Attributes:
        words: Its words, the page number among them as :data:`_NUMBER`.
        filled: Whether a ``\fill-line`` sets them apart across the page.
        first_only: Whether only the first page prints it.
        size: How much larger it is set, in LilyPond's steps (``\fontsize #-1``: -1).
        spread: The width a ``\justify-line`` spreads it to, in staff spaces; 0 for none.
        indent: The room before it (``\hspace``), in staff spaces.
        part_first: Whether only the first page of each part prints it
            (``\on-first-page-of-part``).
    """

    words: list[str]
    filled: bool
    first_only: bool
    size: float = 0.0
    spread: float = 0.0
    indent: float = 0.0
    part_first: bool = False


_SPREAD = re.compile(r"line-width\s*\.\s*(\d+(?:\.\d+)?)\s*\)")
_INDENT = re.compile(r"\\hspace#?(\d+(?:\.\d+)?)")
_FONT_SIZE = re.compile(r"\\fontsize#?(-?\d+(?:\.\d+)?)")


def _setting(tokens: Sequence[Token]) -> tuple[float, float, float]:
    """The size, spread width and indent the commands of a line's markup ask for."""
    written = "".join(token.text for token in tokens)
    size = sum(float(found) for found in _FONT_SIZE.findall(written))
    for token in tokens:
        name = token.text[1:]
        if token.kind is TokenKind.COMMAND and name in FONT_SIZES:
            size = FONT_SIZES[name]
        elif token.kind is TokenKind.COMMAND and name in FONT_STEPS:
            size += FONT_STEPS[name]
    spread = _SPREAD.search(written) if "\\justify-line" in written else None
    indent = _INDENT.search(written)
    return size, float(spread[1]) if spread else 0.0, float(indent[1]) if indent else 0.0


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


def _closed(stack: list[_Frame], lines: list[MarkupLine], tokens: Sequence[Token], at: int) -> None:
    r"""End the innermost block: a line of its own, or its words given to the one around it.

    A line is set as the commands from the outermost line around it ask: ``\line {
    \hspace #3 \fontsize #-1 \justify-line { ... } }`` is one line, indented and smaller.
    """
    frame = stack.pop()
    filled, words = frame.words[0] == "\1", frame.words[1:]
    if frame.lined and any(words):
        start = next((f.start for f in stack[1:] if f.lined), frame.start)
        size, spread, indent = _setting(tokens[start : at + 1])
        lines.append(
            MarkupLine(words, filled, frame.first_only, size, spread, indent, frame.part_first)
        )
    elif words:
        stack[-1].words.extend(word for word in words if word)


def markup_lines(tokens: Sequence[Token]) -> list[MarkupLine]:
    r"""The lines of a markup, each with whether it is a ``\fill-line`` and for page one only.

    The page number stands among the words as :data:`_NUMBER`.
    """
    lines: list[MarkupLine] = []
    stack: list[_Frame] = [_Frame(lined=True, first_only=False, words=[""])]
    pending_kind = ""
    pending_first = ""  # "page" after \on-first-page, "part" after \on-first-page-of-part
    joined = _joined(tokens)
    for at, token in enumerate(joined):
        if token.kind is TokenKind.COMMAND and token.text in _LINES | {"\\column"}:
            pending_kind = token.text
        elif token.kind is TokenKind.COMMAND and token.text in _FIRST_PAGE:
            pending_first = "part" if token.text.endswith("-part") else "page"
        elif token.kind is TokenKind.OPEN_BRACE:
            outer = stack[-1]
            lined = bool(pending_kind) and pending_kind != "\\column"
            frame = _Frame(lined, outer.first_only or pending_first == "page", start=at)
            frame.part_first = outer.part_first or pending_first == "part"
            frame.column = pending_kind == "\\column"
            frame.words.append("\1" if pending_kind == "\\fill-line" else "")
            stack.append(frame)
            pending_kind, pending_first = "", ""
        elif token.kind is TokenKind.CLOSE_BRACE and len(stack) > 1:
            _closed(stack, lines, joined, at)
        elif token.kind is TokenKind.STRING and stack[-1].column:  # a line of the column
            outer = stack[-1]
            lines.append(
                MarkupLine(
                    [unquoted(token.text)],
                    False,
                    outer.first_only or pending_first == "page",
                    part_first=outer.part_first or pending_first == "part",
                )
            )
            pending_first = ""
        elif token.kind is TokenKind.STRING:
            stack[-1].words.append(unquoted(token.text))
        elif PAGE_NUMBER in token.text:
            stack[-1].words.append(_NUMBER)
    loose = [word for word in stack[0].words[1:] if word]  # words outside any braces
    if loose:
        lines.append(MarkupLine(loose, False, False))
    return lines


def page_number_side(tokens: Sequence[Token]) -> str | None:
    """Where a header or footer markup puts the page number: left, center or right.

    None if it prints none.
    """
    for line in markup_lines(tokens):
        words, filled = line.words, line.filled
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
    for line in markup_lines(tokens):
        words = line.words
        shown = [word for word in words if word and word != _NUMBER]
        if not shown:
            continue
        side = "left"
        if line.filled and len(words) > 1:
            at = words.index(shown[0])
            side = "left" if at == 0 else "right" if at == len(words) - 1 else "center"
        elif line.filled:
            side = "center"
        found.append(
            FooterLine(
                " ".join(shown),
                side,
                line.first_only,
                size=line.size,
                spread=line.spread,
                indent=line.indent,
                part_first=line.part_first,
            )
        )
    return tuple(found)
