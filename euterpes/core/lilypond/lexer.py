"""Lossless lexing of LilyPond source text.

The lexer never loses a character: joining the ``text`` of every token gives back
the input exactly, so an editor can highlight a whole file from the token stream
alone. Whitespace and comments are tokens like any other; nothing is dropped and
every token knows where it came from.
"""

from __future__ import annotations

from dataclasses import dataclass

from euterpes.core.model import Span

PUNCTUATION = frozenset("{}<>~|()=.,!*#/")
"""The characters that are punctuation on their own."""

KIND_SPACE = "space"
KIND_COMMENT = "comment"
KIND_STRING = "string"
KIND_COMMAND = "command"
KIND_WORD = "word"
KIND_NUMBER = "number"
KIND_PUNCT = "punct"
KIND_OTHER = "other"

_SKIPPED = (KIND_SPACE, KIND_COMMENT)


@dataclass(frozen=True, slots=True)
class Token:
    """One piece of the source text.

    Attributes:
        kind: One of ``space``, ``comment``, ``string``, ``command``, ``word``,
            ``number``, ``punct`` or ``other``.
        text: The exact characters of the token.
        start: The offset of its first character.
        end: The offset one past its last character.
    """

    kind: str
    text: str
    start: int
    end: int

    @property
    def span(self) -> Span:
        """Where the token is written."""
        return Span(self.start, self.end)

    def is_punct(self, text: str) -> bool:
        """Whether this is the punctuation token ``text``."""
        return self.kind == KIND_PUNCT and self.text == text


def tokenize(text: str) -> tuple[Token, ...]:
    """Split ``text`` into tokens whose concatenation is ``text`` exactly.

    The scanner always advances by at least one character, so no character is
    ever lost and the tokens tile the input with no gaps or overlaps.
    """
    tokens: list[Token] = []
    i = 0
    length = len(text)
    while i < length:
        start = i
        kind, i = _scan(text, i)
        tokens.append(Token(kind, text[start:i], start, i))
    return tuple(tokens)


def significant(tokens: tuple[Token, ...]) -> tuple[Token, ...]:
    """The tokens that carry meaning: everything but whitespace and comments."""
    return tuple(t for t in tokens if t.kind not in _SKIPPED)


def _scan(text: str, i: int) -> tuple[str, int]:
    """Read one token from ``i`` and return its kind and its end offset."""
    ch = text[i]
    if ch.isspace():
        return KIND_SPACE, _advance_while(text, i + 1, str.isspace)
    if ch == "%":
        return KIND_COMMENT, _comment_end(text, i)
    if ch == '"':
        return KIND_STRING, _string_end(text, i)
    if ch == "\\" and i + 1 < len(text) and text[i + 1].isalpha():
        return KIND_COMMAND, _advance_while(text, i + 1, str.isalpha)
    if ch.isalpha():
        return KIND_WORD, _advance_while(text, i + 1, str.isalpha)
    if ch.isdigit():
        return KIND_NUMBER, _advance_while(text, i + 1, str.isdigit)
    if ch in PUNCTUATION:
        return KIND_PUNCT, i + 1
    return KIND_OTHER, i + 1


def _advance_while(text: str, i: int, predicate) -> int:  # type: ignore[no-untyped-def]
    """The first offset at or after ``i`` where ``predicate`` fails."""
    while i < len(text) and predicate(text[i]):
        i += 1
    return i


def _comment_end(text: str, i: int) -> int:
    """The end of a comment starting at ``i``: ``%{...%}`` or to end of line."""
    if text.startswith("%{", i):
        close = text.find("%}", i + 2)
        return len(text) if close < 0 else close + 2
    newline = text.find("\n", i + 1)
    return len(text) if newline < 0 else newline


def _string_end(text: str, i: int) -> int:
    """The end of a string starting at the quote at ``i``, escapes included."""
    j = i + 1
    while j < len(text):
        if text[j] == '"':
            return j + 1
        j += 2 if text[j] == "\\" else 1
    return len(text)
