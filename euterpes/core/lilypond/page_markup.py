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
from dataclasses import dataclass, field, replace

from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.markup_reader import font_size, unquoted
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
    places: list[int] = field(default_factory=list)
    """Where each word's token stands."""
    start: int = 0
    """Where its brace stands among the tokens."""
    part_first: bool = False
    r"""Whether only the first page of a ``\bookpart`` prints it."""
    later_only: bool = False
    r"""Whether every page but the first prints it (``\unless \on-first-page``)."""
    column: bool = False
    r"""Whether it is a ``\column``: each word written in it straight is a line."""
    filled: bool = False
    r"""Whether it is a ``\fill-line``: its words stand apart across the page."""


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
        items: For a ``\fill-line``, each word's own size and style, as the commands
            written just before it ask.
        later_only: Whether every page but the first prints it.
        style: How the words of a line that is not a ``\fill-line`` are set: ``bold``,
            ``italic``, both or empty.
    """

    words: list[str]
    filled: bool
    first_only: bool
    size: float = 0.0
    spread: float = 0.0
    indent: float = 0.0
    part_first: bool = False
    items: tuple[tuple[float, str], ...] = ()
    later_only: bool = False
    style: str = ""


SPREAD = re.compile(r"line-width\s*\.\s*(\d+(?:\.\d+)?)\s*\)")
r"""The width ``\override #'(line-width . 108.6)`` gives a markup, tokens joined."""
_INDENT = re.compile(r"\\hspace#?(\d+(?:\.\d+)?)")


def _setting(tokens: Sequence[Token]) -> tuple[float, float, float]:
    """The size, spread width and indent the commands of a line's markup ask for."""
    written = "".join(token.text for token in tokens)
    size = 0.0
    for command, argument in zip(tokens, [*tokens[1:], None], strict=False):
        if command.kind is TokenKind.COMMAND:
            size = font_size(command.text[1:], argument.text if argument else "", size)
    spread = SPREAD.search(written) if "\\justify-line" in written else None
    indent = _INDENT.search(written)
    return size, float(spread[1]) if spread else 0.0, float(indent[1]) if indent else 0.0


def _style(tokens: Sequence[Token]) -> str:
    """``bold``, ``italic`` or both, as the commands among the tokens ask."""
    written = {token.text for token in tokens}
    return " ".join(name for name in ("bold", "italic") if "\\" + name in written)


def _items(tokens: Sequence[Token], frame: _Frame) -> tuple[tuple[float, str], ...]:
    """Each word's own size and style: those of the commands after the word before it."""
    found = []
    start = frame.start
    for place in frame.places:
        own = tokens[start:place]
        found.append((_setting(own)[0], _style(own)))
        start = place + 1
    return tuple(found)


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
    words = frame.words
    if frame.lined and any(words):
        start = next((f.start for f in stack[1:] if f.lined), frame.start)
        size, spread, indent = _setting(tokens[start : at + 1])
        items = _items(tokens, frame) if frame.filled else ()
        lines.append(
            MarkupLine(
                words,
                frame.filled,
                frame.first_only,
                size,
                spread,
                indent,
                frame.part_first,
                items,
                frame.later_only,
            )
        )
    elif words:
        for word, place in zip(words, frame.places, strict=True):
            if word:
                stack[-1].words.append(word)
                stack[-1].places.append(place)


def _pages(condition: str, unless: bool) -> str:
    r"""Which pages a condition of ``\if`` or ``\unless`` keeps a block to."""
    if unless:
        return "later-part" if condition.endswith("-part") else "later"
    return "part" if condition.endswith("-part") else "page"


def _column_line(column: _Frame, words: str, pending: str) -> MarkupLine:
    r"""A word written straight in a ``\column``, which is a line of it."""
    return MarkupLine(
        [words],
        False,
        column.first_only or pending == "page",
        part_first=column.part_first or pending in ("part", "later-part"),
        later_only=column.later_only or pending in ("later", "later-part"),
    )


def _loose(outer: _Frame, tokens: Sequence[Token], pages: str) -> list[MarkupLine]:
    """The line of the words outside any braces, if there are any, set as the first is.

    ``pages`` says which pages they are for, as a condition before them does.
    """
    words = [word for word in outer.words if word]
    if not words:
        return []
    before = tokens[: outer.places[0]]
    line = replace(_column_line(outer, "", pages), words=words, size=_setting(before)[0])
    return [replace(line, style=_style(before))]


def markup_lines(tokens: Sequence[Token]) -> list[MarkupLine]:
    r"""The lines of a markup, each with whether it is a ``\fill-line`` and for page one only.

    The page number stands among the words as :data:`_NUMBER`.
    """
    lines: list[MarkupLine] = []
    stack: list[_Frame] = [_Frame(lined=True, first_only=False)]
    pending_kind = ""
    pending_first = ""  # "page", "part" or "later": which pages the next block is for
    unless = False
    joined = _joined(tokens)
    for at, token in enumerate(joined):
        if token.kind is TokenKind.COMMAND and token.text in _LINES | {"\\column"}:
            pending_kind = token.text
        elif token.kind is TokenKind.COMMAND and token.text == "\\unless":
            unless = True
        elif token.kind is TokenKind.COMMAND and token.text in _FIRST_PAGE:
            pending_first, unless = _pages(token.text, unless), False
        elif token.kind is TokenKind.OPEN_BRACE:
            outer = stack[-1]
            lined = bool(pending_kind) and pending_kind != "\\column"
            frame = _Frame(lined, outer.first_only or pending_first == "page", start=at)
            frame.part_first = outer.part_first or pending_first in ("part", "later-part")
            frame.later_only = outer.later_only or pending_first in ("later", "later-part")
            frame.column = pending_kind == "\\column"
            frame.filled = pending_kind == "\\fill-line"
            stack.append(frame)
            pending_kind, pending_first = "", ""
        elif token.kind is TokenKind.CLOSE_BRACE and len(stack) > 1:
            _closed(stack, lines, joined, at)
        elif token.kind is TokenKind.STRING and stack[-1].column:  # a line of the column
            lines.append(_column_line(stack[-1], unquoted(token.text), pending_first))
            pending_first = ""
        elif token.kind is TokenKind.STRING:
            stack[-1].words.append(unquoted(token.text))
            stack[-1].places.append(at)
        elif PAGE_NUMBER in token.text:
            stack[-1].words.append(_NUMBER)
            stack[-1].places.append(at)
    return lines + _loose(stack[0], joined, pending_first)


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


_LOWER = re.compile(r"\\lower#?(\d+(?:\.\d+)?)")


def page_number_drop(tokens: Sequence[Token]) -> float:
    r"""How far a header markup lowers its page number (``\lower``), in staff spaces."""
    lowered = _LOWER.search("".join(token.text for token in tokens))
    return float(lowered[1]) if lowered else 0.0


_RAISE = re.compile(r"^(?:\\with-dimensions-from\\null)?\\raise#?(\d+(?:\.\d+)?)")


def footer_lines(tokens: Sequence[Token]) -> tuple[FooterLine, ...]:
    r"""The lines a footer markup prints, the page number left out.

    The items of a ``\fill-line`` stand apart on one line: the first at the left, the last
    at the right, any between them in the middle.
    """
    found: list[FooterLine] = []
    for line in markup_lines(tokens):
        words = line.words
        shown = [at for at, word in enumerate(words) if word and word != _NUMBER]
        if not shown:
            continue
        if not line.filled:
            found.append(
                FooterLine(
                    " ".join(words[at] for at in shown),
                    "left",
                    line.first_only,
                    size=line.size,
                    spread=line.spread,
                    indent=line.indent,
                    part_first=line.part_first,
                    style=line.style,
                    later_only=line.later_only,
                )
            )
            continue
        for order, at in enumerate(shown):
            side = "left" if at == 0 else "right" if at == len(words) - 1 else "center"
            if len(words) == 1:
                side = "center"
            size, style = line.items[at] if line.items else (line.size, "")
            found.append(
                FooterLine(
                    words[at],
                    side,
                    line.first_only,
                    size=size,
                    part_first=line.part_first,
                    style=style,
                    beside=order > 0,
                    later_only=line.later_only,
                )
            )
    raised = _RAISE.match("".join(token.text for token in _joined(tokens)))  # the whole's
    if raised:
        return tuple(replace(line, raised=float(raised[1])) for line in found)
    return tuple(found)
