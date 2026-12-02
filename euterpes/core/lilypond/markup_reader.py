r"""Reading ``\markup`` for its words, and skipping the settings that only shape the print."""

from __future__ import annotations

import re
from collections.abc import Sequence

from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.token_reader import TokenReader

MARKUP_GLYPHS = frozenset({"musicglyph", "char", "note-by-number", "note", "image"})
"""Markup commands that draw a sign of their own: at the top of a markup, one ends it."""

MARKUP_ARGUMENTS = {
    "image": 2,
    "general-align": 2,
    "halign": 1,
    "fontsize": 1,
    "abs-fontsize": 1,
    "magnify": 1,
    "hspace": 1,
    "vspace": 1,
    "raise": 1,
    "lower": 1,
    "translate": 1,
    "translate-scaled": 1,
    "rotate": 1,
    "scale": 1,
    "pad-markup": 1,
    "pad-around": 1,
    "with-color": 1,
    "with-url": 1,
    "override": 1,
    "musicglyph": 1,
    "char": 1,
    "fret-diagram": 1,
    "note-by-number": 3,
    "note": 2,
    "draw-line": 1,
    "draw-circle": 3,
    "epsfile": 3,
}
"""Markup commands and the arguments they take that are not words to show: numbers, glyph
names, colours. Their arguments are skipped; the glyphs they draw are not shown."""

_MARKUP_DEPTH = {
    TokenKind.OPEN_BRACE: 1,
    TokenKind.OPEN_SIMULTANEOUS: 1,
    TokenKind.CLOSE_BRACE: -1,
    TokenKind.CLOSE_SIMULTANEOUS: -1,
}
_MARKUP_SILENT = frozenset({*_MARKUP_DEPTH, TokenKind.SCHEME})
_WORD_PIECES = frozenset({TokenKind.WORD, TokenKind.PUNCTUATION, TokenKind.NUMBER})
"""The tokens an unquoted word of a markup may be read as: ``D.C.`` is four of them."""

NOTE_SIGNS = {"0": "𝅝", "1": "𝅗𝅥", "2": "♩", "3": "♪"}
"""The note of a metronome mark in a markup (``\\note-by-number #2``), by its duration log."""

PATH_COMMANDS = frozenset({"override", "revert", "set", "unset", "omit", "hide"})
"""The settings commands: a path of names, and for some a value after it."""


def tempo_display(command: str, written: str) -> str | None:
    """How tempo marks print after a setting such as ``Score.MetronomeMark.transparent=##t``.

    None when the setting is about something else.
    """
    if "tempoHideNote" in written and command == "set":
        return "words" if written.endswith("##t") else "all"
    if "MetronomeMark" not in written:
        return None
    if command in ("omit", "hide"):
        return "none"
    if command == "override" and (
        written.endswith("transparent=##t") or written.endswith("stencil=##f")
    ):
        return "none"
    return None


def unquoted(text: str) -> str:
    """A LilyPond string without its quotes, with its escaped quotes and backslashes undone."""
    inner = text[1:-1] if len(text) >= 2 and text[0] == text[-1] == '"' else text
    return inner.replace('\\"', '"').replace("\\\\", "\\")


def url_of(tokens: Sequence[Token]) -> str:
    r"""The address of a ``\with-url "https://..."`` in a markup, or empty."""
    words = [t for t in tokens if t.kind is not TokenKind.SPACE and t.text.strip()]
    for index in range(len(words) - 3):
        joined = "".join(t.text for t in words[index : index + 3])
        if joined == "\\with-url" and words[index + 3].kind is TokenKind.STRING:
            return unquoted(words[index + 3].text)
    return ""


def image_of(tokens: Sequence[Token]) -> str:
    r"""The ``\image`` of a markup as ``axis size file``: ``"Y 16 seikilos.png"``; empty if none."""
    words = [t for t in tokens if t.kind is not TokenKind.SPACE and t.text.strip()]
    for index, token in enumerate(words[:-3]):
        if token.text == "\\image":
            axis, size, file = (t.text for t in words[index + 1 : index + 4])
            axis = axis.lstrip("#'").upper()
            size = size.lstrip("#")
            if axis in ("X", "Y") and re.fullmatch(r"\d+(\.\d+)?", size):
                return f"{axis} {size} {unquoted(file)}"
    return ""


class MarkupReader(TokenReader):
    """Reads markups, and skips arguments that may be markups."""

    def _skip_markup(self) -> None:
        """Skip markup: commands that shape it, then one text, word or block."""
        while self._peek() is not None:
            token = self._peek()
            assert token is not None
            if token.kind is TokenKind.COMMAND:
                name = self._markup_command(self._take())
                self._markup_arguments(name)
                if name in MARKUP_GLYPHS:  # a sign of its own, \image's file and all: done
                    return
                continue
            if token.kind in (TokenKind.OPEN_BRACE, TokenKind.OPEN_SIMULTANEOUS):
                self._skip_block()
            elif token.kind in (
                TokenKind.STRING,
                TokenKind.WORD,
                TokenKind.SCHEME,
                TokenKind.NUMBER,
            ):
                self._take_whole()
            return

    def _take_whole(self) -> None:
        """Take a token, and with a word the rest of it, written against it."""
        if self._take().kind is TokenKind.WORD:
            while self._word_goes_on():
                self._take()

    def _word_goes_on(self) -> bool:
        """Whether the next token is more of the word just taken, as the dot of ``rit.``."""
        following = self._peek()
        return (
            following is not None
            and following.start == self._tokens[self._index - 1].end
            and following.kind in _WORD_PIECES
        )

    def _markup_words(self) -> tuple[str, bool, bool, bool] | None:
        """Read a markup for its words, and whether it asks for italics, bold or a box.

        The shaping commands are noted, not drawn as they would be; words in nested blocks are
        joined with spaces. None for a markup with no words, such as one built by Scheme.
        """
        words: list[str] = []
        styles: set[str] = set()
        depth = 0
        end = -1
        while self._peek() is not None:
            token = self._take()
            if token.kind is TokenKind.COMMAND:
                name = self._markup_command(token)
                styles.add(name)
                words.extend(self._markup_arguments(name))
                # \markup \italic "x": the shaping goes on to what follows; a glyph ends it.
                if depth <= 0 and name in MARKUP_GLYPHS:
                    break
                continue
            depth += _MARKUP_DEPTH.get(token.kind, 0)
            if token.kind is TokenKind.STRING or token.kind not in _MARKUP_SILENT:
                word = unquoted(token.text) if token.kind is TokenKind.STRING else token.text
                if token.start == end and words:  # "D.C." is read in pieces; one word
                    words[-1] += word
                else:
                    words.append(word)
                end = token.end
            if depth <= 0 and not (token.kind in _WORD_PIECES and self._word_goes_on()):
                break
        text = " ".join(word for word in words if word).replace("( ", "(").replace(" )", ")")
        if not text.strip():
            return None
        return text, "italic" in styles, "bold" in styles, "box" in styles

    def _markup_command_string(self, command: str) -> str:
        r"""The first string or word argument of one command in the markup ahead."""
        start = self._index
        depth = 0
        opened = False
        answer = ""
        try:
            while self._peek() is not None:
                token = self._take()
                if token.kind in (TokenKind.OPEN_BRACE, TokenKind.OPEN_SIMULTANEOUS):
                    opened = True
                depth += _MARKUP_DEPTH.get(token.kind, 0)
                if (
                    opened
                    and depth <= 0
                    and token.kind
                    in (
                        TokenKind.CLOSE_BRACE,
                        TokenKind.CLOSE_SIMULTANEOUS,
                    )
                ):
                    break
                if token.kind is not TokenKind.COMMAND:
                    if not opened and token.kind in (TokenKind.STRING, TokenKind.WORD):
                        break
                    continue
                if self._markup_command(token) != command:
                    continue
                while (space := self._peek()) is not None and space.kind is TokenKind.SPACE:
                    self._take()
                argument = self._peek()
                if argument is not None and argument.kind in (
                    TokenKind.STRING,
                    TokenKind.WORD,
                ):
                    answer = unquoted(self._take().text)
                    break
                if (
                    argument is not None
                    and argument.kind is TokenKind.SCHEME
                    and argument.text.startswith('#"')
                    and argument.text.endswith('"')
                ):
                    answer = argument.text[2:-1]  # \musicglyph #"scripts.ufermata"
                break
            return answer
        finally:
            self._index = start

    def _column_lines(self, first: int, end: int) -> list[tuple[str, bool, bool, bool]]:
        r"""The lines of a ``\column { "a" \italic "b" }`` markup, one per item; else none."""
        self._index = first
        column = False
        while self._at(TokenKind.COMMAND):
            name = self._markup_command(self._take())
            if name == "fill-line" and self._accept(TokenKind.OPEN_BRACE):
                continue  # \fill-line { \center-column { ... } }: a column centred on the page
            column = column or name in ("column", "center-column", "left-column")
            self._markup_arguments(name)
        lines: list[tuple[str, bool, bool, bool]] = []
        if column and self._accept(TokenKind.OPEN_BRACE):
            while self._index < end and not self._accept(TokenKind.CLOSE_BRACE):
                item = self._index
                self._skip_markup()
                after = self._index
                if after == item:  # nothing a markup can hold: step past it
                    self._take()
                    continue
                self._index = item
                found = self._markup_words()
                self._index = after
                if found is not None:
                    lines.append(found)
        self._index = end
        return lines

    def _markup_command(self, token: Token) -> str:
        r"""A markup command's name, its hyphenated parts joined: ``\general-align``."""
        name = token.text[1:]
        end = token.end
        while True:
            dash, word = self._peek(), self._peek(1)
            if dash is None or word is None or dash.start != end or dash.text != "-":
                return name
            if word.kind is not TokenKind.WORD or word.start != dash.end:
                return name
            self._take()
            self._take()
            name, end = f"{name}-{word.text}", word.end

    def _markup_arguments(self, name: str) -> list[str]:
        """Take the arguments a markup command needs; a metronome note becomes its sign."""
        taken = []
        for _ in range(MARKUP_ARGUMENTS.get(name, 0)):
            if self._peek():
                argument = self._take().text
                taken.append(argument + (self._spaced_number() if argument == "#" else ""))
        if name == "image" and self._at(TokenKind.STRING):
            self._take()  # the file: a picture has no words
        if name in ("note-by-number", "note") and taken:
            log = taken[0].lstrip("#").strip('"').split(".")[0]
            return [NOTE_SIGNS.get(log, "♩")]
        return []

    def _spaced_number(self) -> str:
        r"""The number of ``\hspace # -1.0``, written apart from its ``#``."""
        number = ""
        token = self._peek()
        if token is not None and token.text == "-":
            number = self._take().text
            token = self._peek()
        if token is None or token.kind is not TokenKind.NUMBER:
            return number
        number += self._take().text
        while (part := self._peek()) is not None and part.start == self._tokens[
            self._index - 1
        ].end:
            if part.kind is not TokenKind.NUMBER and part.text != ".":
                break
            number += self._take().text
        return number

    # Settings that only shape the print -------------------------------------------------------

    def _skip_argument(self) -> None:
        if self._at_command("markup"):
            self._take()
            self._skip_markup()
        elif self._at(TokenKind.OPEN_BRACE):
            self._skip_block()
        elif self._at(TokenKind.DIRECTION, "-") or self._at(TokenKind.NUMBER):
            self._skip_number()
        elif self._peek() is not None:
            self._take()

    def _skip_number(self) -> None:
        """Skip a number such as ``-1.7`` written as an assigned value."""
        self._accept(TokenKind.DIRECTION, "-")
        whole = self._accept(TokenKind.NUMBER)
        point = self._peek()
        if (
            whole is not None
            and point is not None
            and point.text == "."
            and point.start == whole.end
            and (digits := self._peek(1)) is not None
            and digits.kind is TokenKind.NUMBER
            and digits.start == point.end
        ):
            self._take()
            self._take()

    def _skip_path_and_value(self, assigns: bool, command: str = "") -> None:
        """Skip ``Staff.TimeSignature.stencil = ##f`` and the like, noting how tempos print."""
        start = self._index
        self._skip_path()
        while self._at(TokenKind.SCHEME):
            self._take()  # the old #'property #'subproperty spelling
        if assigns and self._accept(TokenKind.PUNCTUATION, "="):
            self._skip_argument()
        written = "".join(token.text for token in self._tokens[start : self._index])
        shown = tempo_display(command, written)
        if shown is not None:
            self.result.tempo_shown = shown

    def _skip_shape(self) -> None:
        r"""Skip ``\shape #'((0 . 1)) Slur``: the offsets, then the kind of curve."""
        self._skip_argument()
        self._skip_path()

    def _skip_tweak(self) -> None:
        self._skip_path()
        self._skip_argument()
