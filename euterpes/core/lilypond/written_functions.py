r"""Music functions a file writes for itself in LilyPond code: ``#{ \times 2/3 $music #}``.

One whose body is such code and nothing else stands for it, with what it is given in the places of
the names of its arguments, so a call of it can be read as if that were written there. One that is
Scheme is not run: its definition still says what each thing it takes must be, so a call of it is
read past, all but its music.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace

from euterpes.core.lilypond.function_reader import Argument
from euterpes.core.lilypond.lexer import Token, TokenKind, significant, tokenize

_ARGUMENTS = (
    r"\s*\(([^()]*)\)"  # its arguments
    r"\s*\(([^()]*)\)"  # what each must be
)
_FUNCTION = re.compile(
    r"#\s*\(\s*define-music-function"
    + _ARGUMENTS
    + r'(?:\s*"(?:[^"\\]|\\.)*")?'  # what it says of itself
    r"\s*#\{(.*)#\}\s*\)",
    re.DOTALL,
)
_DEFINITION = re.compile(r"#\s*\(\s*define-(?:void|music|scheme)-function" + _ARGUMENTS)
_PAIR = re.compile(r"\(cons\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)")
_KINDS = {"ly:music?": Argument.MUSIC, "ly:pitch?": Argument.PITCH}


@dataclass(frozen=True, slots=True)
class WrittenFunction:
    """A music function written in LilyPond code.

    Attributes:
        names: The names of its arguments.
        kinds: What each of them is.
        code: What it stands for.
    """

    names: tuple[str, ...]
    kinds: tuple[Argument, ...]
    code: tuple[Token, ...]


def function_written(token: Token) -> WrittenFunction | None:
    """The function a Scheme value is, if it is one in LilyPond code alone."""
    match = _FUNCTION.fullmatch(token.text)
    if match is None:
        return None
    told = _arguments(match)
    if told is None:
        return None
    at = token.start + match.start(3)
    code = [
        replace(each, start=each.start + at, end=each.end + at)
        for each in significant(tokenize(match[3]))
    ]
    return WrittenFunction(*told, tuple(code))


def arguments_asked(token: Token) -> tuple[Argument, ...] | None:
    """What a function a file defines takes, by what its definition says each must be.

    None where it does not say so one by one: an argument that may be left out is written with
    what it then is, in a list of its own.
    """
    match = _DEFINITION.match(token.text)
    told = None if match is None else _arguments(match)
    return None if told is None else told[1]


def _arguments(match: re.Match[str]) -> tuple[tuple[str, ...], tuple[Argument, ...]] | None:
    """The names of a definition's arguments and what each is; None if not told one by one.

    Until 2.18 two names came before them, whatever they were called: the parser's and that of
    the place in the file.
    """
    names, asked = match[1].split(), match[2].split()
    if len(names) == len(asked) + 2:
        names = names[2:]
    if len(names) != len(asked) or "." in names:
        return None
    return tuple(names), tuple(_KINDS.get(each, Argument.VALUE) for each in asked)


def filled(function: WrittenFunction, given: Sequence[Sequence[Token]]) -> list[Token]:
    """What a call stands for, ``given`` being the tokens of each argument."""
    arguments = dict(zip(function.names, given, strict=True))
    code: list[Token] = []
    for token in function.code:
        name = token.text.lstrip("#$")
        if token.kind is not TokenKind.SCHEME:
            code.append(token)
        elif name in arguments:
            code += arguments[name]
        else:
            code.append(replace(token, text=_reckoned(token.text, arguments)))
    return code


def _reckoned(text: str, arguments: dict[str, Sequence[Token]]) -> str:
    """Scheme code with the values it names in it: ``(cons $a $b)`` is a pair of numbers."""
    for name, tokens in arguments.items():
        value = "".join(token.text for token in tokens).lstrip("#")
        named = rf"(?<![\w:'-])(?:\$|\b){re.escape(name)}(?![\w?!-])"
        text = re.sub(named, lambda _match, value=value: value, text)  # type: ignore[misc]
    return _PAIR.sub(r"'(\1 . \2)", text)
