r"""The files a LilyPond score names with ``\include``, for a copy of it kept elsewhere.

A score opened where it stands finds them beside it (:mod:`euterpes.core.lilypond.document`). A
copy in the library, or one opened as a new score, stands in another folder or in none: without
these files it would have lost its music.
"""

from __future__ import annotations

from collections.abc import Iterator
from itertools import pairwise
from pathlib import Path

from euterpes.core.lilypond import Token, TokenKind, tokenize
from euterpes.core.lilypond.lexer import significant
from euterpes.core.lilypond.markup_reader import unquoted
from euterpes.core.lilypond.parser import MAX_INCLUDED, MAX_INCLUDED_BYTES
from euterpes.core.lilypond.token_reader import on_network


def with_includes(text: str, folder: Path) -> str:
    r"""A score's text with each file it includes written in its place, as LilyPond reads it.

    ``folder`` is the score's own. An ``\include`` stays as written when no such file is there: a
    note-name language, a file of LilyPond's own, or one that is missing. So does one that names
    its file from the root of the disk: that file is not the score's.
    """
    return _Included(folder).put_into(text, ())


def included_files(text: str, folder: Path) -> list[Path]:
    r"""The files within ``folder`` that a score standing there includes, and those they do."""
    included = _Included(folder)
    included.put_into(text, ())
    root = folder.resolve()
    return [root / file for file in dict.fromkeys(included.found) if file.is_relative_to(root)]


class _Included:
    """Finds the files included in one score, no more of them than the reader would."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self.found: list[Path] = []

    def put_into(self, text: str, around: tuple[Path, ...]) -> str:
        """``text`` with its included files in their places.

        ``around`` are the files it is written inside, the innermost first.
        """
        written, end = [], 0
        for word, name in _includes(text):
            file = self._file(unquoted(name.text), around)
            if file is None:
                continue
            try:
                inner = file.read_text(encoding="utf-8-sig", errors="replace")
            except OSError:
                continue
            self.found.append(file)
            written += [text[end : word.start], self.put_into(inner, (file, *around)), "\n"]
            end = name.end
        return "".join([*written, text[end:]])

    def _file(self, name: str, around: tuple[Path, ...]) -> Path | None:
        """The file of that name beside the one it is written in, or beside the score."""
        if not name or on_network(name) or Path(name).is_absolute():
            return None
        if len(self.found) >= MAX_INCLUDED:
            return None
        beside = around[0].parent if around else self._folder
        for candidate in (beside / name, self._folder / name):
            try:
                path = candidate.resolve()
                if path.is_file() and path.stat().st_size <= MAX_INCLUDED_BYTES:
                    return None if path in around else path
            except OSError:
                continue
        return None


def _includes(text: str) -> Iterator[tuple[Token, Token]]:
    r"""Each ``\include`` of a text, with the name after it."""
    for word, name in pairwise(significant(tokenize(text))):
        if word.text == r"\include" and name.kind is TokenKind.STRING:
            yield word, name
