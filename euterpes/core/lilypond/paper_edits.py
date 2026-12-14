r"""How the score prints, written into its text: the ``\paper`` block and the staff size.

The file is the truth of how a score prints (ADR 3), so the page setup is written where
LilyPond reads it: ``name = value`` in the top-level ``\paper`` block, and
``#(set-global-staff-size n)`` at the top of the file. A setting given a value replaces the
one written, or is added at the end of the block; one given None is taken away, with its line
when nothing else is on it. A missing block is added after ``\version`` and ``\header``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from euterpes.core.lilypond.editing import TextEdit, diff
from euterpes.core.lilypond.lexer import Token, TokenKind, significant, tokenize

_NAME_PARTS = frozenset({TokenKind.WORD, TokenKind.DIRECTION, TokenKind.PUNCTUATION})
_UNITS = frozenset({"\\mm", "\\cm", "\\in", "\\pt"})
_STAFF_SIZE = re.compile(r"#\(\s*set-global-staff-size\s+[-\d.]+\s*\)")


def set_paper(text: str, values: Mapping[str, str | None]) -> TextEdit | None:
    r"""Write ``\paper`` settings, as LilyPond source (``"15\mm"``, ``"##f"``), as one edit.

    None takes a setting away. Returns None when nothing changes.
    """
    new = text
    for name, value in values.items():
        new = _set_one(new, name, value)
    return None if new == text else diff(text, new)


def set_staff_size(text: str, points: float | None) -> TextEdit | None:
    r"""Write the staff size (``#(set-global-staff-size n)``), in points; None takes it away."""
    found = _STAFF_SIZE.search(text)
    call = None if points is None else f"#(set-global-staff-size {_number(points)})"
    if found is not None:
        if call is None:
            new = _without_line(text, found.start(), found.end())
        else:
            new = text[: found.start()] + call + text[found.end() :]
    elif call is None:
        return None
    else:
        at = _after_version(text, significant(tokenize(text)))
        new = text[:at] + call + "\n" + text[at:]
    return None if new == text else diff(text, new)


def set_layout_override(text: str, context: str, path: str, value: str | None) -> TextEdit | None:
    r"""Write ``\override path = value`` for a context in the top-level ``\layout``, as one edit.

    It goes in that block's ``\context { \Score ... }`` (for ``context`` ``"Score"``), which is
    added when missing, as is the block. None takes the override away, and the ``\context``
    with it when nothing else is left in it. Returns None when nothing changes.
    """
    new = _override_one(text, context, path, value)
    return None if new == text else diff(text, new)


def layout_override(text: str, context: str, path: str) -> str | None:
    r"""The value the top-level ``\layout`` overrides ``path`` with in ``context``, as written."""
    tokens = significant(tokenize(text))
    found = _override_at(tokens, context, path)
    if found is None or found[1] is None:
        return None
    first, last = found[1]
    return text[tokens[first].start : tokens[last].end]


def _context_block(
    tokens: Sequence[Token], open_at: int, close_at: int, context: str
) -> int | None:
    r"""The opening brace of ``\context { \Name ...}`` directly in a block, or None."""
    index = open_at + 1
    while index < close_at:
        token = tokens[index]
        if (
            token.text == "\\context"
            and index + 2 < close_at
            and tokens[index + 1].kind is TokenKind.OPEN_BRACE
            and tokens[index + 2].text == f"\\{context}"
        ):
            return index + 1
        if token.kind is TokenKind.OPEN_BRACE:
            index = _closing(tokens, index)
        index += 1
    return None


def _override_at(
    tokens: Sequence[Token], context: str, path: str
) -> tuple[int, tuple[int, int] | None, tuple[int, int]] | None:
    r"""Where an override stands: its context's brace, its value's tokens and ``\override``.

    None without the ``\layout`` or the context; the value is None when it is not written,
    and then the last pair gives the context's braces.
    """
    block = _top_block(tokens, "\\layout")
    if block is None:
        return None
    brace = _context_block(tokens, *block, context)
    if brace is None:
        return None
    close = _closing(tokens, brace)
    for index in range(brace + 1, close):
        if tokens[index].text != "\\override" or index + 1 >= close:
            continue
        name, equals = _name_at(tokens, index + 1, close)
        if name == path and equals + 1 < close:
            return brace, (equals + 1, _value_end(tokens, equals + 1, close)), (index, close)
    return brace, None, (brace, close)


def _override_one(text: str, context: str, path: str, value: str | None) -> str:
    tokens = significant(tokenize(text))
    line = f"\\override {path} = {value}"
    found = _override_at(tokens, context, path)
    if found is None:
        if value is None:
            return text
        entry = f"  \\context {{\n    \\{context}\n    {line}\n  }}\n"
        block = _top_block(tokens, "\\layout")
        if block is None:
            at = _after_paper(text, tokens)
            return text[:at] + "\\layout {\n" + entry + "}\n" + text[at:]
        return _before_close(text, tokens[block[1]].start, entry)
    _brace, written, (first, last) = found
    if written is None:
        if value is None:
            return text
        return _before_close(text, tokens[last].start, f"    {line}\n")
    if value is not None:
        return text[: tokens[written[0]].start] + value + text[tokens[written[1]].end :]
    new = _without_line(text, tokens[first].start, tokens[written[1]].end)
    return _without_empty_context(new, context)


def _without_empty_context(text: str, context: str) -> str:
    r"""The text without a ``\context { \Name }`` left with nothing else in it."""
    tokens = significant(tokenize(text))
    block = _top_block(tokens, "\\layout")
    if block is None:
        return text
    brace = _context_block(tokens, *block, context)
    if brace is None or _closing(tokens, brace) != brace + 2:
        return text
    return _without_line(text, tokens[brace - 1].start, tokens[brace + 2].end)


def _before_close(text: str, end: int, entry: str) -> str:
    """The text with ``entry`` (whole lines) put on its own lines before the brace at ``end``."""
    before = text[:end].rstrip(" \t")
    line_start = text.rfind("\n", 0, end) + 1
    joint = "" if before.endswith("\n") or line_start == end else "\n"
    indent = text[line_start:end] if not text[line_start:end].strip() else ""
    return before + joint + entry + indent + text[end:]


def _after_paper(text: str, tokens: Sequence[Token]) -> int:
    r"""Where a new ``\layout`` goes: after the top-level ``\paper``, else as a new block would."""
    paper = _top_block(tokens, "\\paper")
    if paper is None:
        return _after_header(text, tokens)
    line_end = text.find("\n", tokens[paper[1]].end)
    return len(text) if line_end < 0 else line_end + 1


def paper_value(text: str, name: str) -> str | None:
    r"""The value a top-level ``\paper`` block gives ``name``, as written; None if none."""
    tokens = significant(tokenize(text))
    block = _top_block(tokens, "\\paper")
    if block is None:
        return None
    for found, first, last in _assignments(tokens, *block):
        if found == name:
            return text[tokens[first].start : tokens[last].end]
    return None


def _number(value: float) -> str:
    return f"{value:g}"


def _set_one(text: str, name: str, value: str | None) -> str:
    tokens = significant(tokenize(text))
    block = _top_block(tokens, "\\paper")
    if block is None:
        if value is None:
            return text
        at = _after_header(text, tokens)
        return text[:at] + f"\\paper {{\n  {name} = {value}\n}}\n" + text[at:]
    open_at, close_at = block
    for found, first, last in _assignments(tokens, open_at, close_at):
        if found != name:
            continue
        start = _name_start(tokens, first)
        if value is None:
            return _without_line(text, tokens[start].start, tokens[last].end)
        return text[: tokens[first].start] + value + text[tokens[last].end :]
    if value is None:
        return text
    end = tokens[close_at].start
    before = text[:end].rstrip(" \t")
    line_start = text.rfind("\n", 0, end) + 1
    joint = "" if before.endswith("\n") or line_start == end else "\n"
    return before + joint + f"  {name} = {value}\n" + text[end:]


def _top_block(tokens: Sequence[Token], command: str) -> tuple[int, int] | None:
    """The indices of the braces of the first ``command`` block outside any other."""
    depth = 0
    for index, token in enumerate(tokens):
        if token.kind is TokenKind.OPEN_BRACE:
            depth += 1
        elif token.kind is TokenKind.CLOSE_BRACE:
            depth -= 1
        elif depth == 0 and token.kind is TokenKind.COMMAND and token.text == command:
            following = index + 1
            if following < len(tokens) and tokens[following].kind is TokenKind.OPEN_BRACE:
                return following, _closing(tokens, following)
    return None


def _closing(tokens: Sequence[Token], open_at: int) -> int:
    depth = 0
    for index in range(open_at, len(tokens)):
        if tokens[index].kind is TokenKind.OPEN_BRACE:
            depth += 1
        elif tokens[index].kind is TokenKind.CLOSE_BRACE:
            depth -= 1
            if depth == 0:
                return index
    return len(tokens) - 1


def _assignments(
    tokens: Sequence[Token], open_at: int, close_at: int
) -> list[tuple[str, int, int]]:
    """Each ``name = value`` directly in a block: its name and its value's first and last token."""
    found = []
    index = open_at + 1
    while index < close_at:
        name, equals = _name_at(tokens, index, close_at)
        if name and equals + 1 < close_at:
            last = _value_end(tokens, equals + 1, close_at)
            found.append((name, equals + 1, last))
            index = last + 1
        elif tokens[index].kind is TokenKind.OPEN_BRACE:
            index = _closing(tokens, index) + 1
        else:
            index += 1
    return found


def _name_at(tokens: Sequence[Token], index: int, close_at: int) -> tuple[str, int]:
    """The setting's name written from ``index`` (touching parts joined) and its ``=``."""
    if tokens[index].kind is not TokenKind.WORD:
        return "", index
    parts = [tokens[index].text]
    at = index + 1
    while (
        at < close_at
        and tokens[at].kind in _NAME_PARTS
        and tokens[at].text != "="
        and tokens[at].start == tokens[at - 1].end
    ):
        parts.append(tokens[at].text)
        at += 1
    if at < close_at and tokens[at].text == "=":
        return "".join(parts), at
    return "", index


def _name_start(tokens: Sequence[Token], value_first: int) -> int:
    """The first token of the name before a value's ``=``."""
    at = value_first - 2
    while at > 0 and tokens[at - 1].kind in _NAME_PARTS and tokens[at - 1].end == tokens[at].start:
        at -= 1
    return at


def _value_end(tokens: Sequence[Token], start: int, close_at: int) -> int:
    r"""The last token of a value: a number and its unit, ``\markup`` and its words, or one."""
    token = tokens[start]
    if token.kind is TokenKind.NUMBER:
        following = start + 1
        if following < close_at and tokens[following].text in _UNITS:
            return following
        return start
    if token.text != "\\markup":
        return start
    index = start + 1
    while index < close_at and tokens[index].kind not in (TokenKind.OPEN_BRACE, TokenKind.STRING):
        index += 1  # \fill-line, \bold, ... (\fill-line is read as three tokens)
    if index < close_at and tokens[index].kind is TokenKind.OPEN_BRACE:
        return _closing(tokens, index)
    return min(index, close_at - 1)


def _after_version(text: str, tokens: Sequence[Token]) -> int:
    r"""Where a line after ``\version`` begins, or the start of the text."""
    version = next((i for i, t in enumerate(tokens) if t.text == "\\version"), None)
    if version is None or version + 1 >= len(tokens):
        return 0
    line_end = text.find("\n", tokens[version + 1].end)
    return len(text) if line_end < 0 else line_end + 1


def _after_header(text: str, tokens: Sequence[Token]) -> int:
    r"""Where a new top-level block goes: after ``\header``, else after ``\version``."""
    header = _top_block(tokens, "\\header")
    if header is None:
        return _after_version(text, tokens)
    line_end = text.find("\n", tokens[header[1]].end)
    return len(text) if line_end < 0 else line_end + 1


def _without_line(text: str, start: int, end: int) -> str:
    """The text with a stretch taken out, and its line too when nothing else is on it."""
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    line_end = len(text) if line_end < 0 else line_end + 1
    if not text[line_start:start].strip() and not text[end:line_end].strip():
        return text[:line_start] + text[line_end:]
    return text[:start] + text[end:]
