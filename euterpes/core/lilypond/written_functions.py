r"""Music functions a file writes for itself in LilyPond code: ``#{ \times 2/3 $music #}``.

One whose body is such code and nothing else stands for it, with what it is given in the places of
the names of its arguments, so a call of it can be read as if that were written there. One that is
Scheme is not run.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace

from euterpes.core.lilypond.function_reader import Argument
from euterpes.core.lilypond.lexer import Token, TokenKind, significant, tokenize

_FUNCTION = re.compile(
    r"#\s*\(\s*define-music-function"
    r"\s*\((?:\s*parser\s+location\b)?([^()]*)\)"  # its arguments; two were written until 2.18
    r"\s*\(([^()]*)\)"  # what each must be
    r'(?:\s*"(?:[^"\\]|\\.)*")?'  # what it says of itself
    r"\s*#\{(.*)#\}\s*\)",
    re.DOTALL,
)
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
    names, asked = tuple(match[1].split()), match[2].split()
    if len(names) != len(asked) or "." in names:
        return None
    at = token.start + match.start(3)
    code = [
        replace(each, start=each.start + at, end=each.end + at)
        for each in significant(tokenize(match[3]))
    ]
    kinds = tuple(_KINDS.get(each, Argument.VALUE) for each in asked)
    return WrittenFunction(names, kinds, tuple(code))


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
