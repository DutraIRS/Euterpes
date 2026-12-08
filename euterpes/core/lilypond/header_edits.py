r"""The dedication, the title and the rest of the header, changed in the text as one edit.

A field given the words it already shows is left as written. A field written as a string has its
string replaced. A field written as ``\markup`` (a picture over the composer's name) keeps its
markup when the change falls within one of its strings; a change that does not is written as a
plain string. A missing field is added at the end of the header, and a missing header after
``\version``. An empty value takes a string field away.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from euterpes.core.lilypond.document import parse
from euterpes.core.lilypond.editing import TextEdit
from euterpes.core.lilypond.lexer import Token, TokenKind, significant, tokenize
from euterpes.core.lilypond.markup_reader import unquoted
from euterpes.core.lilypond.staff_head import quoted
from euterpes.core.text import N_

TITLE_FIELDS = ("dedication", "title", "subtitle", "composer", "opus")
"""The fields of the header changed from the interface, in the order they are written."""

TITLE_LABELS = {
    "dedication": N_("Dedication"),
    "title": N_("Title"),
    "subtitle": N_("Subtitle"),
    "composer": N_("Composer"),
    "opus": N_("Catalogue number (Op., BWV…)"),
}
"""What each of :data:`TITLE_FIELDS` is called in the Titles dialog, to be translated."""


def set_titles(text: str, fields: Mapping[str, str]) -> TextEdit | None:
    """Change header fields to these values, as one edit; None when nothing changes."""
    score = parse(text).score
    new = text
    for name, value in fields.items():
        shown = score.header_field(name)
        if value.split() != shown.split():  # the dialog may hand back other spacing
            new = _set_field(new, name, value, shown)
    if new == text:
        return None
    start = 0
    limit = min(len(text), len(new))
    while start < limit and text[start] == new[start]:
        start += 1
    end_old, end_new = len(text), len(new)
    while end_old > start and end_new > start and text[end_old - 1] == new[end_new - 1]:
        end_old -= 1
        end_new -= 1
    return TextEdit(start, end_old, new[start:end_new], start)


def _set_field(text: str, name: str, value: str, shown: str) -> str:
    tokens = significant(tokenize(text))
    header = _top_header(tokens)
    if header is None:
        return _with_header(text, tokens, name, value) if value else text
    open_at, close_at = header
    field = _field(tokens, open_at, close_at, name)
    if field is None:
        if not value:
            return text
        end = tokens[close_at].start
        line_start = text.rfind("\n", 0, end) + 1
        before = text[:end].rstrip(" \t")
        joint = "" if before.endswith("\n") or line_start == end else "\n"
        return before + joint + f"  {name} = {quoted(value)}\n" + text[end:]
    first, last = field
    strings = _words_tokens(tokens, first, last)
    if not strings:
        return text
    plain = last == first + 2 and strings[-1] is tokens[last]  # name = "words"
    if plain:
        if not value:
            return _without_line(text, tokens[first].start, tokens[last].end)
        return text[: strings[-1].start] + quoted(value) + text[strings[-1].end :]
    for string in reversed(strings):  # the one string of the markup the change falls within
        held = unquoted(string.text)
        before, found, after = shown.partition(held) if held else ("", "", "")
        if (
            found
            and len(value) >= len(before) + len(after)
            and value.startswith(before)
            and value.endswith(after)
        ):
            part = value[len(before) : len(value) - len(after)]
            return text[: string.start] + quoted(part) + text[string.end :]
    if not value:
        return _without_line(text, tokens[first].start, tokens[last].end)
    return text[: tokens[first + 2].start] + quoted(value) + text[tokens[last].end :]


def _top_header(tokens: Sequence[Token]) -> tuple[int, int] | None:
    r"""The indices of the braces of the first ``\header`` outside any block."""
    depth = 0
    for index, token in enumerate(tokens):
        if token.kind is TokenKind.OPEN_BRACE:
            depth += 1
        elif token.kind is TokenKind.CLOSE_BRACE:
            depth -= 1
        elif depth == 0 and token.kind is TokenKind.COMMAND and token.text == "\\header":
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


def _field(
    tokens: Sequence[Token], open_at: int, close_at: int, name: str
) -> tuple[int, int] | None:
    """The first and last token of ``name = value`` directly inside the header."""
    index = open_at + 1
    while index < close_at:
        end = _value_end(tokens, index + 2, close_at)
        if tokens[index].text == name and tokens[index + 1].text == "=":
            return index, end
        index = end + 1
    return None


def _value_end(tokens: Sequence[Token], start: int, close_at: int) -> int:
    r"""The last token of a field's value: a string, or ``\markup`` and its braces."""
    if start >= close_at:
        return close_at - 1
    if tokens[start].text != "\\markup":
        return start
    index = start + 1
    while index < close_at and tokens[index].kind not in (TokenKind.OPEN_BRACE, TokenKind.STRING):
        index += 1  # \center-column, \bold, ... (\center-column is read as three tokens)
    if index < close_at and tokens[index].kind is TokenKind.OPEN_BRACE:
        return _closing(tokens, index)
    return min(index, close_at - 1)


def _words_tokens(tokens: Sequence[Token], first: int, last: int) -> list[Token]:
    r"""The strings that hold a field's words: all but an ``\image``'s file name."""
    strings = [t for t in tokens[first + 2 : last + 1] if t.kind is TokenKind.STRING]
    files = {
        tokens[i + 3].start
        for i in range(first, last)
        if tokens[i].text == "\\image" and i + 3 <= last
    }
    return [t for t in strings if t.start not in files]


def _without_line(text: str, start: int, end: int) -> str:
    """The text with a field taken out, and its line too when nothing else is on it."""
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    line_end = len(text) if line_end < 0 else line_end + 1
    if not text[line_start:start].strip() and not text[end:line_end].strip():
        return text[:line_start] + text[line_end:]
    return text[:start] + text[end:]


def _with_header(text: str, tokens: Sequence[Token], name: str, value: str) -> str:
    r"""The text with a new header holding one field, after ``\version`` or at the top."""
    block = f"\\header {{\n  {name} = {quoted(value)}\n}}\n"
    version = next((i for i, t in enumerate(tokens) if t.text == "\\version"), None)
    if version is None or version + 1 >= len(tokens):
        return block + "\n" + text
    end = tokens[version + 1].end
    line_end = text.find("\n", end)
    at = len(text) if line_end < 0 else line_end + 1
    return text[:at] + "\n" + block + text[at:]
