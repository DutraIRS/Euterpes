"""Lossless lexing of LilyPond text.

Joining the text of every token gives back the input exactly, character for character, so the
editor can highlight a whole file from the tokens and edits can be placed precisely. Whitespace
and comments are tokens like any other. The scanner always advances, so it never stops on any
input.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import Enum

from euterpes.core.model import Span


class TokenKind(Enum):
    """What a piece of LilyPond text is."""

    SPACE = "space"
    COMMENT = "comment"
    STRING = "string"
    COMMAND = "command"
    """A backslash and a name, or ``\\\\ \\< \\> \\! \\( \\) \\[ \\]``."""
    SCHEME = "scheme"
    """``#`` or ``$`` and one Scheme expression."""
    OPEN_BRACE = "{"
    CLOSE_BRACE = "}"
    OPEN_SIMULTANEOUS = "<<"
    CLOSE_SIMULTANEOUS = ">>"
    OPEN_CHORD = "<"
    CLOSE_CHORD = ">"
    BAR_CHECK = "|"
    TIE = "~"
    OPEN_PAREN = "("
    CLOSE_PAREN = ")"
    OPEN_BRACKET = "["
    CLOSE_BRACKET = "]"
    DIRECTION = "direction"
    """``-``, ``^`` or ``_`` before an articulation, a fingering or a text."""
    NUMBER = "number"
    WORD = "word"
    """Letters: a note name, a rest, a variable or a context name."""
    PUNCTUATION = "punctuation"
    """One of ``= . * / ' , ! ? : ; +``."""
    ERROR = "error"


SKIPPED = frozenset({TokenKind.SPACE, TokenKind.COMMENT})
"""The kinds that carry no meaning."""

_SINGLE = {
    "{": TokenKind.OPEN_BRACE,
    "}": TokenKind.CLOSE_BRACE,
    "|": TokenKind.BAR_CHECK,
    "~": TokenKind.TIE,
    "(": TokenKind.OPEN_PAREN,
    ")": TokenKind.CLOSE_PAREN,
    "[": TokenKind.OPEN_BRACKET,
    "]": TokenKind.CLOSE_BRACKET,
    "-": TokenKind.DIRECTION,
    "^": TokenKind.DIRECTION,
    "_": TokenKind.DIRECTION,
}
_PUNCTUATION = frozenset("=.*/',!?:;+")
_COMMAND_SYMBOLS = frozenset("\\<>!()[]=")
_ENGLISH_SUFFIXES = ("-sharpsharp", "-flatflat", "-sharp", "-flat")
_BRACKETS = {"(": ")", "[": "]", "{": "}"}


@dataclass(frozen=True, slots=True)
class Token:
    """One piece of the text.

    Attributes:
        kind: What it is.
        text: Its exact characters.
        start: The offset of its first character.
        end: The offset after its last character.
    """

    kind: TokenKind
    text: str
    start: int
    end: int

    @property
    def span(self) -> Span:
        """Where the token is written."""
        return Span(self.start, self.end)


def tokenize(text: str) -> tuple[Token, ...]:
    """Split ``text`` into tokens whose texts join to ``text`` exactly."""
    tokens: list[Token] = []
    offset = 0
    while offset < len(text):
        kind, end = _scan(text, offset)
        tokens.append(Token(kind, text[offset:end], offset, end))
        offset = end
    return tuple(tokens)


def significant(tokens: Sequence[Token]) -> tuple[Token, ...]:
    """The tokens that carry meaning: all but whitespace and comments."""
    return tuple(token for token in tokens if token.kind not in SKIPPED)


def _scan(text: str, offset: int) -> tuple[TokenKind, int]:
    """The kind and the end of the token that starts at ``offset``."""
    char = text[offset]
    for test, scanner in _SCANNERS:
        if test(text, offset, char):
            return scanner(text, offset)
    if char in _SINGLE:
        return _SINGLE[char], offset + 1
    if char in _PUNCTUATION:
        return TokenKind.PUNCTUATION, offset + 1
    return TokenKind.ERROR, offset + 1


def _while(text: str, offset: int, keep: Callable[[str], bool]) -> int:
    """The first offset from ``offset`` whose character fails ``keep``."""
    while offset < len(text) and keep(text[offset]):
        offset += 1
    return offset


def _space(text: str, offset: int) -> tuple[TokenKind, int]:
    return TokenKind.SPACE, _while(text, offset, str.isspace)


def _byte_order_mark(_text: str, offset: int) -> tuple[TokenKind, int]:
    """The mark some editors write before a file's first line: nothing, as space is."""
    return TokenKind.SPACE, offset + 1


def _comment(text: str, offset: int) -> tuple[TokenKind, int]:
    if text.startswith("%{", offset):
        close = text.find("%}", offset + 2)
        return TokenKind.COMMENT, len(text) if close < 0 else close + 2
    newline = text.find("\n", offset)
    return TokenKind.COMMENT, len(text) if newline < 0 else newline


def _string(text: str, offset: int) -> tuple[TokenKind, int]:
    return TokenKind.STRING, _string_end(text, offset)


def _string_end(text: str, offset: int) -> int:
    """The end of the string whose opening quote is at ``offset``, escapes included."""
    position = offset + 1
    while position < len(text):
        if text[position] == '"':
            return position + 1
        position += 2 if text[position] == "\\" else 1
    return len(text)


def _ascii_letter(char: str) -> bool:
    """Whether a character is a letter of the alphabet LilyPond names are written in."""
    return char.isascii() and char.isalpha()


def _name_end(text: str, offset: int, letter: Callable[[str], bool] = str.isalpha) -> int:
    """The end of the letters at ``offset``, with the underscores between letters.

    LilyPond names may hold ``_`` when a letter follows it: ``guitar_staff``. An underscore
    before a digit, a quote or a backslash stays a mark of its own: ``c4_"words"``. Words take
    any letter (lyrics are in any language); a command's name takes ASCII letters only.
    """
    end = _while(text, offset, letter)
    while text.startswith("_", end) and text[end + 1 : end + 2] and letter(text[end + 1]):
        end = _while(text, end + 1, letter)
    return end


def _command(text: str, offset: int) -> tuple[TokenKind, int]:
    if offset + 1 < len(text) and _ascii_letter(text[offset + 1]):
        return TokenKind.COMMAND, _name_end(text, offset + 1, _ascii_letter)
    if offset + 1 < len(text) and text[offset + 1].isdigit():
        return TokenKind.COMMAND, _while(text, offset + 1, str.isdigit)  # a string number: \3
    if text.startswith('"', offset + 1):  # a name no plain word could be: \"violin 1"
        return TokenKind.COMMAND, _string_end(text, offset + 1)
    if offset + 1 < len(text) and text[offset + 1] in _COMMAND_SYMBOLS:
        return TokenKind.COMMAND, offset + 2
    return TokenKind.ERROR, offset + 1


def _scheme(text: str, offset: int) -> tuple[TokenKind, int]:
    return TokenKind.SCHEME, _datum_end(text, offset + 1)


def _datum_end(text: str, offset: int) -> int:
    """The end of one Scheme datum starting at ``offset``, or after space there: ``# 1``."""
    begins = _while(text, offset, str.isspace)
    offset = begins if begins < len(text) else offset
    if offset >= len(text):
        return offset
    char = text[offset]
    if char in "'`,":
        return _datum_end(text, offset + 1)
    if char == '"':
        return _string_end(text, offset)
    if char == "{" and offset > 0 and text[offset - 1] == "#":
        return _code_end(text, offset)
    if char == "#" and text[offset + 1 : offset + 2] == "(":  # a vector: #'#(#t #t #f)
        return _balanced_end(text, offset + 1)
    if char in _BRACKETS:
        return _balanced_end(text, offset)
    return _while(text, offset, lambda c: not c.isspace() and c not in '(){}[]"')


def _code_end(text: str, offset: int) -> int:
    r"""The end of the LilyPond code of ``#{ ... #}``, from its brace.

    Scheme in it may hold such code again (``#{ ... #`(text . ,#{ \markup x #}) ... #}``), which
    ends before it does.
    """
    depth = 1
    position = offset + 1
    while depth and (position := text.find("#", position)) >= 0:
        depth += {"{": 1, "}": -1}.get(text[position + 1 : position + 2], 0)
        position += 2
    return len(text) if depth else position


def _balanced_end(text: str, offset: int) -> int:
    r"""The end of a bracketed Scheme datum, strings and nesting included.

    A bracket or a quote in a character (``#\(``) or in LilyPond code (``#{ c4 \( #}``) is none.
    """
    depth = 0
    position = offset
    while position < len(text):
        char = text[position]
        if char == '"':
            position = _string_end(text, position)
            continue
        if char == "#" and text[position + 1 : position + 2] in ("\\", "{"):
            code = text[position + 1] == "{"
            position = _code_end(text, position + 1) if code else position + 3
            continue
        if char == ";":
            newline = text.find("\n", position)
            position = len(text) if newline < 0 else newline
            continue
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
            if depth == 0:
                return position + 1
        position += 1
    return len(text)


def _simultaneous(text: str, offset: int) -> tuple[TokenKind, int]:
    opening = text[offset] == "<"
    return (TokenKind.OPEN_SIMULTANEOUS if opening else TokenKind.CLOSE_SIMULTANEOUS), offset + 2


def _angle(text: str, offset: int) -> tuple[TokenKind, int]:
    return (TokenKind.OPEN_CHORD if text[offset] == "<" else TokenKind.CLOSE_CHORD), offset + 1


def _number(text: str, offset: int) -> tuple[TokenKind, int]:
    return TokenKind.NUMBER, _while(text, offset, str.isdigit)


def _word(text: str, offset: int) -> tuple[TokenKind, int]:
    end = _name_end(text, offset)
    for suffix in _ENGLISH_SUFFIXES:
        if (
            text.startswith(suffix, end)
            and not text[end + len(suffix) : end + len(suffix) + 1].isalpha()
        ):
            return TokenKind.WORD, end + len(suffix)
    return TokenKind.WORD, end


_SCANNERS: tuple[
    tuple[Callable[[str, int, str], bool], Callable[[str, int], tuple[TokenKind, int]]], ...
] = (
    (lambda _t, _o, c: c.isspace(), _space),
    (lambda _t, o, c: o == 0 and c == "﻿", _byte_order_mark),
    (lambda _t, _o, c: c == "%", _comment),
    (lambda _t, _o, c: c == '"', _string),
    (lambda _t, _o, c: c == "\\", _command),
    (lambda _t, _o, c: c in "#$", _scheme),
    (lambda t, o, c: c in "<>" and t.startswith(c * 2, o), _simultaneous),
    (lambda _t, _o, c: c in "<>", _angle),
    (lambda _t, _o, c: c.isdigit(), _number),
    (lambda _t, _o, c: c.isalpha(), _word),
)
