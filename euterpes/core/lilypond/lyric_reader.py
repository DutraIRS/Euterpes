"""Reading lyrics: their blocks, the syllables in them and the voice they are sung to."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import replace
from fractions import Fraction

from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.markup_reader import PATH_COMMANDS, MarkupReader, unquoted
from euterpes.core.lilypond.syntax import (
    LyricsNode,
    LyricToken,
    Node,
    Severity,
    SimultaneousNode,
)
from euterpes.core.model import Span
from euterpes.core.text import N_

_LYRIC_MARKS = {"--": "hyphen", "__": "extender", "_": "skip"}
_DURATION_AFTER = re.compile(r"(.*?\D)(\d+\.*)(--|__)?")
_LENGTH = re.compile(r"(\d+)(\.*)(?:\*(\d+)(?:/(\d+))?)?")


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


class LyricReader(MarkupReader):
    """Reads lyrics, those kept in variables included."""

    def _addlyrics(self) -> Node | None:
        r"""``\addlyrics { ... }``: syllables for the music written just before."""
        start = self._take().start
        tokens, body = self._lyric_block()
        return LyricsNode(self._end(start), "", tokens, body)

    def _lyricmode(self) -> Node | None:
        r"""``\lyricmode { ... }``: syllables kept, most often in a variable for ``\lyricsto``."""
        start = self._take().start
        if self._wraps_lyricsto():
            return self._wrapped_lyricsto()
        tokens, body = self._lyric_block()
        return LyricsNode(self._end(start), "", tokens, body, _is_timed(tokens))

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
        tokens, body = self._lyric_block()
        return LyricsNode(self._end(start), voice, tokens, body)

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
        tokens, body = self._lyric_block()
        return LyricsNode(self._end(start), "", tokens, body, _is_timed(tokens))

    def _declares_only(self) -> bool:
        r"""True when a Lyrics context is named but holds nothing: the next context follows it.

        ``\context Lyrics = verse`` on a line of its own only declares the context, to be
        filled by a later ``\lyricsto``; it is not lyrics with the braces left out.
        """
        token = self._peek()
        return token is None or self._at_command("new", "context")

    def _skip_lyrics_header(self) -> None:
        r"""The old ``\lyricsto mel \new Lyrics \words``: step over ``\new Lyrics = name``."""
        following = self._peek(1)
        if (
            self._at_command("new", "context")
            and following is not None
            and following.text == "Lyrics"
        ):
            self._take()
            self._take()
            if self._accept(TokenKind.PUNCTUATION, "="):
                self._accept(TokenKind.STRING) or self._accept(TokenKind.WORD)

    def _lyric_block(self) -> tuple[tuple[LyricToken, ...], Span]:
        """The syllables of a lyrics block in braces, or of a variable that holds lyrics."""
        token = self._peek()
        if token is not None and token.kind is TokenKind.COMMAND:
            held = self._variables.get(token.text[1:])
            if isinstance(held, LyricsNode):
                self._take()
                return held.tokens, held.body
        if not self._at(TokenKind.OPEN_BRACE):
            here = token.span if token is not None else Span(0, 0)
            self._report(Severity.ERROR, N_("Lyrics need their syllables in braces"), here)
            return (), here
        opening = self._take()
        found: list[LyricToken] = []
        words: list[list[Token]] = []
        depth = 1
        while self._peek() is not None and depth:
            token = self._take()
            if token.kind is TokenKind.OPEN_BRACE:
                depth += 1
            elif token.kind is TokenKind.CLOSE_BRACE:
                depth -= 1
            elif token.kind is TokenKind.COMMAND:
                found.extend(_lyric_words(words))
                words = []
                found.extend(self._lyric_command(token))
            elif words and words[-1][-1].end == token.start:
                words[-1].append(token)
            else:
                words.append([token])
        found.extend(_lyric_words(words))
        return tuple(found), self._end(opening.start)

    def _lyric_command(self, token: Token) -> list[LyricToken]:
        r"""What a command inside lyrics stands for: a held line, a skipped note, or nothing."""
        name = token.text[1:]
        held = self._variables.get(name)
        if isinstance(held, LyricsNode):
            return list(held.tokens)
        if name == "skip":
            text, end = "", token.end
            while (ahead := self._peek()) is not None and (not text or ahead.start == end):
                if not re.fullmatch(r"[\d.*/]+", ahead.text):
                    break
                text, end = text + ahead.text, self._take().end
            return [LyricToken("skip", "", Span(token.start, end), _length(text))]
        if name in PATH_COMMANDS:
            self._skip_path_and_value(assigns=name in ("override", "set"))
        elif name == "markup":
            self._skip_markup()
        return []
