"""Reading lyrics: their blocks, the syllables in them and the voice they are sung to."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction

from euterpes.core.lilypond.function_reader import FunctionReader
from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.markup_reader import PATH_COMMANDS, unquoted
from euterpes.core.lilypond.syntax import (
    LyricsNode,
    LyricToken,
    Node,
    SequentialNode,
    Severity,
    SimultaneousNode,
)
from euterpes.core.model import Span
from euterpes.core.repeats import Repeat
from euterpes.core.text import N_

_LYRIC_MARKS = {"--": "hyphen", "__": "extender", "_": "skip"}
_DURATION_AFTER = re.compile(r"(.*?\D)(\d+\.*)(--|__)?")
_LENGTH = re.compile(r"(\d+)(\.*)(?:\*(\d+)(?:/(\d+))?)?")


_SILENT = LyricToken("none", "", Span(0, 0))
_SCHEME_TRUE = re.compile(r"\\set\S*\.?ignoreMelismata=#+t")
MOST_WORDS = 100_000
"""How long repeats and names make a line of lyrics: a few characters could ask for millions."""


def places(tokens: Sequence[LyricToken]) -> int:
    """How many notes a run of lyrics goes over."""
    return sum(token.kind in ("word", "skip", "none") for token in tokens)


@dataclass
class _Line:
    """Lyrics as they are read, and those sung at the same time as a part of them."""

    main: list[LyricToken] = field(default_factory=list)
    beside: list[list[LyricToken]] = field(default_factory=list)

    def add(self, more: _Line) -> None:
        """Go on with more, whose lines beside it begin where it does."""
        if len(self.main) > MOST_WORDS:
            return
        at = places(self.main)
        for number, words in enumerate(more.beside):
            if number == len(self.beside):
                self.beside.append([])
            line = self.beside[number]
            line += [_SILENT] * (at - places(line)) + words
        self.main += more.main

    def scaled(self, by: Fraction) -> _Line:
        """The same under a tuplet."""
        lines = [self.main, *self.beside]
        changed = [[replace(token, scale=token.scale * by) for token in line] for line in lines]
        return _Line(changed[0], changed[1:])


def _lyric_words(words: list[list[Token]]) -> list[LyricToken]:
    """The syllables, hyphens, extenders and skips of words of lyrics, each a run of tokens.

    Lyrics are split at spaces only: ``zêis,`` is one syllable, comma and all. A duration
    written after a syllable (``lo8``) is not part of it, nor is a bar check; one that stands on
    its own (``à 8``) is the length of the syllable before. ``_`` inside one is a space.
    """
    found: list[LyricToken] = []
    for word in words:
        text = "".join(token.text for token in word)
        span = Span(word[0].start, word[-1].end)
        if text in _LYRIC_MARKS:
            found.append(LyricToken(_LYRIC_MARKS[text], "", span))
            continue
        length = _length(text)
        if text == "|" or length is not None:
            if length is not None and found and found[-1].kind == "word":
                found[-1] = replace(found[-1], length=length)
            continue
        after = ""
        if len(word) == 1 and word[0].kind is TokenKind.STRING:
            text = unquoted(text)
        else:
            duration = _DURATION_AFTER.fullmatch(text)
            if duration is not None:
                text, after = duration[1], duration[3] or ""
                length = _length(duration[2])
                span = Span(span.start, span.end - len(after))
            text = text.replace("_", " ").strip()
        found.append(LyricToken("word", text.replace("~", "‿"), span, length))
        if after:
            found.append(LyricToken(_LYRIC_MARKS[after], "", Span(span.end, word[-1].end)))
    return found


def _length(text: str) -> Fraction | None:
    """The length a duration such as ``8.`` or ``1*3`` stands for; None for other text.

    A number that is no note value has no length: 0.
    """
    match = _LENGTH.fullmatch(text)
    if match is None:
        return None
    if int(match[1]) not in (1, 2, 4, 8, 16, 32, 64, 128):
        return Fraction(0)
    value, dots = int(match[1]), len(match[2])
    whole = Fraction(1, value) * (2 - Fraction(1, 2**dots))
    return whole * Fraction(int(match[3] or 1), int(match[4] or 1))


def _is_timed(tokens: Sequence[LyricToken]) -> bool:
    """Whether a length is written anywhere in a line of lyrics."""
    return any(token.length for token in tokens)


def _held(lyrics: LyricsNode) -> _Line:
    """Lyrics kept in a variable, to be read again."""
    return _Line(list(lyrics.tokens), [list(words) for words in lyrics.beside])


def _lyrics_of(music: object) -> LyricsNode | None:
    r"""The lyrics a name holds, also in braces: ``{ \set stanza = "1." \lyricmode { ... } }``."""
    while isinstance(music, SequentialNode) and len(music.items) == 1:
        music = music.items[0]
    return music if isinstance(music, LyricsNode) else None


class LyricReader(FunctionReader):
    """Reads lyrics, those kept in variables included."""

    def _addlyrics(self) -> Node | None:
        r"""``\addlyrics { ... }``: syllables for the music written just before."""
        start = self._take().start
        line, body = self._lyric_block()
        return self._sung(start, "", line, body)

    def _sung(
        self, start: int, voice: str, line: _Line, body: Span, timed: bool = False
    ) -> LyricsNode:
        """Lyrics that have been read, from ``start`` on, as a part of the music."""
        beside = tuple(tuple(words) for words in line.beside)
        return LyricsNode(self._end(start), voice, tuple(line.main), body, timed, beside)

    def _lyricmode(self) -> Node | None:
        r"""``\lyricmode { ... }``: syllables kept, most often in a variable for ``\lyricsto``."""
        start = self._take().start
        if self._wraps_lyricsto():
            return self._wrapped_lyricsto()
        line, body = self._lyric_block()
        return self._sung(start, "", line, body, _is_timed(line.main))

    def _wraps_lyricsto(self) -> bool:
        r"""Whether braces are ahead that hold a ``\lyricsto``, which says whose notes are sung."""
        inner = self._peek(1)
        return self._at(TokenKind.OPEN_BRACE) and inner is not None and inner.text == "\\lyricsto"

    def _wrapped_lyricsto(self) -> Node | None:
        r"""``{ \lyricsto "name" \words }``, as ``\lyricmode`` may hold it."""
        self._take()
        node = self._lyricsto()
        self._accept(TokenKind.CLOSE_BRACE)
        return node

    def _lyricsto(self) -> Node | None:
        r"""``\lyricsto "name" { ... }``: syllables for the notes of the voice of that name."""
        start = self._take().start
        target = self._accept(TokenKind.STRING) or self._accept(TokenKind.WORD)
        voice = unquoted(target.text) if target is not None else ""
        self._skip_lyrics_header()
        if self._at_command("lyricmode", "lyrics"):
            self._take()
        verses = self._variables.get(self._peek_name())
        if isinstance(verses, SimultaneousNode):  # a variable of several lines of lyrics
            self._take()
            lines = [item for group in verses.groups for item in group]
            sung = tuple(
                (replace(item, voice=voice),) for item in lines if isinstance(item, LyricsNode)
            )
            return SimultaneousNode(self._end(start), sung)
        line, body = self._lyric_block()
        return self._sung(start, voice, line, body)

    def _peek_name(self) -> str:
        r"""The name of the command ahead, or an empty one when it is not a command."""
        token = self._peek()
        return token.text[1:] if token is not None and token.kind is TokenKind.COMMAND else ""

    def _simultaneous(self) -> Node:
        r"""The ``<< >>`` ahead; the parser, which reads music, supplies it."""
        raise NotImplementedError

    def _lyrics_context(self, start: int) -> Node | None:
        r"""``\new Lyrics``: its ``\lyricsto``, or syllables for the music before it."""
        if self._at_command("lyricsto"):
            return self._lyricsto()
        if self._at_command("lyricmode", "lyrics"):
            self._take()
        elif self._declares_only():
            return None
        elif self._at(TokenKind.OPEN_SIMULTANEOUS):
            return self._simultaneous()  # \context Lyrics << \context Lyrics = "v1" \verse >>
        if self._wraps_lyricsto():
            return self._wrapped_lyricsto()
        line, body = self._lyric_block()
        return self._sung(start, "", line, body, _is_timed(line.main))

    def _declares_only(self) -> bool:
        r"""True when a Lyrics context is named but holds nothing: the next context follows it.

        ``\context Lyrics = verse`` on a line of its own only declares the context, to be
        filled by a later ``\lyricsto``; it is not lyrics with the braces left out.
        """
        token = self._peek()
        return token is None or self._at_command("new", "context")

    def _skip_lyrics_header(self) -> bool:
        r"""Step over ``\new Lyrics = name``, if that is ahead, and say whether it was.

        It stands so in the old ``\lyricsto mel \new Lyrics \words``, and within lyrics.
        """
        following = self._peek(1)
        if (
            not self._at_command("new", "context")
            or following is None
            or following.text != "Lyrics"
        ):
            return False
        self._take()
        self._skip_context_name()
        return True

    def _skip_context_name(self) -> None:
        r"""Step over the ``Lyrics = "name" \with { ... }`` of a context."""
        self._accept(TokenKind.WORD)
        if self._accept(TokenKind.PUNCTUATION, "="):
            self._accept(TokenKind.STRING) or self._accept(TokenKind.WORD)
        while self._at_command("with"):
            self._take()
            self._skip_block()

    def _lyric_block(self) -> tuple[_Line, Span]:
        """The syllables of a lyrics block in braces, or of a variable that holds lyrics."""
        token = self._peek()
        if token is not None and token.kind is TokenKind.COMMAND:
            held = _lyrics_of(self._variables.get(token.text[1:]))
            if held is not None:
                self._take()
                return _held(held), held.body
        if not self._at(TokenKind.OPEN_BRACE):
            here = token.span if token is not None else Span(0, 0)
            self._report(Severity.ERROR, N_("Lyrics need their syllables in braces"), here)
            return _Line(), here
        opening = self._take()
        return self._lyric_items(), self._end(opening.start)

    def _lyric_items(self) -> _Line:
        """The lyrics up to the brace that closes them, which is taken."""
        line = _Line()
        words: list[list[Token]] = []
        while (token := self._peek()) is not None and token.kind is not TokenKind.CLOSE_BRACE:
            if self._opens_lyrics(token):
                line.main += _lyric_words(words)
                words = []
                line.add(self._lyric_piece(token))
                continue
            self._take()
            if words and words[-1][-1].end == token.start:
                words[-1].append(token)
            else:
                words.append([token])
        self._accept(TokenKind.CLOSE_BRACE)
        line.main += _lyric_words(words)
        return line

    @staticmethod
    def _opens_lyrics(token: Token) -> bool:
        """Whether a token begins something in lyrics that is more than a word."""
        kinds = (TokenKind.OPEN_BRACE, TokenKind.OPEN_SIMULTANEOUS, TokenKind.COMMAND)
        return token.kind in kinds

    def _lyric_piece(self, token: Token) -> _Line:
        """What ``token``, which is ahead, begins: more than a word."""
        if token.kind is TokenKind.OPEN_SIMULTANEOUS:
            return self._lyrics_beside()
        self._take()
        if token.kind is TokenKind.OPEN_BRACE:
            return self._lyric_items()
        if token.text == "\\repeat":
            return self._lyric_repeat()
        if token.text in ("\\tuplet", "\\times"):
            return self._lyric_tuplet(token)
        return self._lyric_command(token)

    def _lyric_music(self) -> _Line:
        """What a repeat or a tuplet in lyrics is of: braces, a command or a single word."""
        token = self._peek()
        if token is None or token.kind is TokenKind.CLOSE_BRACE:
            return _Line()
        if self._opens_lyrics(token):
            return self._lyric_piece(token)
        word = [self._take()]
        while (more := self._peek()) is not None and more.start == word[-1].end:
            if more.kind is TokenKind.CLOSE_BRACE:
                break
            word.append(self._take())
        return _Line(_lyric_words([word]))

    def _lyric_repeat(self) -> _Line:
        r"""A ``\repeat`` of lyrics: sung once with every ending, or written out."""
        kind = self._accept(TokenKind.WORD) or self._accept(TokenKind.STRING)
        number = self._accept(TokenKind.NUMBER)
        body = self._lyric_music()
        endings: list[_Line] = []
        if self._at_command("alternative"):
            self._take()
            self._accept(TokenKind.OPEN_BRACE)
            while self._peek() is not None and not self._accept(TokenKind.CLOSE_BRACE):
                endings.append(self._lyric_music())
        line = _Line()
        if kind is not None and unquoted(kind.text) in ("volta", "segno"):
            for piece in (body, *endings):
                line.add(piece)
            return line
        count = max(int(number.text), 1) if number is not None else 2
        here = Fraction(0)
        passes = Repeat(here, here, tuple((here, here) for _ in endings), count)
        for time in range(count):
            line.add(body)
            if endings:
                line.add(endings[passes.ending_of(time)])
            if len(line.main) > MOST_WORDS or not (body.main or endings):
                break
        return line

    def _lyric_tuplet(self, command: Token) -> _Line:
        r"""``\tuplet 3/2 4 { ... }`` or ``\times 2/3 { ... }`` in lyrics with lengths."""
        first = self._accept(TokenKind.NUMBER)
        second = None
        if self._accept(TokenKind.PUNCTUATION, "/"):
            second = self._accept(TokenKind.NUMBER)
        self._accept(TokenKind.NUMBER)
        body = self._lyric_music()
        if first is None or second is None or 0 in (over := (int(first.text), int(second.text))):
            return body
        scale = Fraction(*over)
        return body.scaled(scale if command.text == "\\times" else 1 / scale)

    def _lyrics_beside(self) -> _Line:
        r"""``<< { words } \new Lyrics { words } >>``: the first go on in the line around them."""
        self._take()
        line, beside = _Line(), []
        begun = False
        while self._peek() is not None and not self._accept(TokenKind.CLOSE_SIMULTANEOUS):
            if self._at(TokenKind.CLOSE_BRACE):
                break
            apart = self._skip_lyrics_header()
            part = self._lyric_music()
            if apart or begun:
                beside.append(part.main)
            elif part.main or part.beside:
                line, begun = part, True
        line.beside += beside
        longest = max((places(words) for words in line.beside), default=0)
        line.main += [_SILENT] * (longest - places(line.main))
        return line

    def _lyric_command(self, token: Token) -> _Line:
        r"""What a command inside lyrics stands for: a held line, a skipped note, or nothing."""
        name = token.text[1:]
        held = self._variables.get(name)
        if isinstance(held, LyricsNode):
            return _held(held)
        if name == "skip":
            length = _length(self._numbers())
            return _Line([LyricToken("skip", "", self._end(token.start), length)])
        if name in PATH_COMMANDS:
            return self._lyric_setting(token)
        if name == "markup":
            words = self._markup_words()
            if words is not None:
                return _Line([LyricToken("word", words.text, self._end(token.start))])
        elif name in ("new", "context"):
            self._skip_context_name()
        elif name in ("time", "partial"):
            self._numbers()
        elif name in ("bar", "mark", "lyricsto"):
            self._skip_value()
        else:
            self._skip_before_music(name)
        return _Line()

    def _numbers(self) -> str:
        """Take the length or the fraction ahead, and give it as it is written."""
        text = ""
        while (ahead := self._peek()) is not None and re.fullmatch(r"[\d.*/]+", ahead.text):
            if text and ahead.start != self._tokens[self._index - 1].end:
                break
            text += self._take().text
        return text

    def _lyric_setting(self, token: Token) -> _Line:
        r"""A setting among lyrics: only ``ignoreMelismata`` says where the words go."""
        first = self._index
        self._skip_path_and_value(assigns=token.text in ("\\override", "\\set"))
        said = token.text + "".join(each.text for each in self._tokens[first : self._index])
        if "ignoreMelismata" not in said:
            return _Line()
        kind = "every" if _SCHEME_TRUE.fullmatch(said) else "usual"
        return _Line([LyricToken(kind, "", self._end(token.start))])
