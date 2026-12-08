"""Reading lyrics: their blocks, the syllables in them and the voice they are sung to."""

from __future__ import annotations

import re

from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.markup_reader import PATH_COMMANDS, MarkupReader, unquoted
from euterpes.core.lilypond.syntax import LyricsNode, LyricToken, Node, Severity
from euterpes.core.model import Span
from euterpes.core.text import N_

_LYRIC_MARKS = {"--": "hyphen", "__": "extender", "_": "skip"}
_DURATION_AFTER = re.compile(r"(.*?[^\d.])(\d+\.*)")


def _lyric_words(words: list[list[Token]]) -> list[LyricToken]:
    """The syllables, hyphens, extenders and skips of words of lyrics, each a run of tokens.

    Lyrics are split at spaces only: ``zêis,`` is one syllable, comma and all. A duration
    written after a syllable (``lo8``) is not part of it, nor is a bar check.
    """
    found: list[LyricToken] = []
    for word in words:
        text = "".join(token.text for token in word)
        span = Span(word[0].start, word[-1].end)
        if text in _LYRIC_MARKS:
            found.append(LyricToken(_LYRIC_MARKS[text], "", span))
            continue
        if text == "|" or text.replace(".", "").isdigit():
            continue
        if len(word) == 1 and word[0].kind is TokenKind.STRING:
            text = unquoted(text)
        else:
            duration = _DURATION_AFTER.fullmatch(text)
            text = duration.group(1) if duration else text
        found.append(LyricToken("word", text.replace("~", "‿"), span))
    return found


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
        tokens, body = self._lyric_block()
        return LyricsNode(self._end(start), "", tokens, body)

    def _lyricsto(self) -> Node | None:
        r"""``\lyricsto "name" { ... }``: syllables for the notes of the voice of that name."""
        start = self._take().start
        target = self._accept(TokenKind.STRING) or self._accept(TokenKind.WORD)
        voice = unquoted(target.text) if target is not None else ""
        if self._at_command("lyricmode", "lyrics"):
            self._take()
        tokens, body = self._lyric_block()
        return LyricsNode(self._end(start), voice, tokens, body)

    def _lyrics_context(self, start: int) -> Node | None:
        r"""``\new Lyrics``: its ``\lyricsto``, or syllables for the music before it."""
        if self._at_command("lyricsto"):
            return self._lyricsto()
        if self._at_command("lyricmode", "lyrics"):
            self._take()
        tokens, body = self._lyric_block()
        return LyricsNode(self._end(start), "", tokens, body)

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
            length = self._accept(TokenKind.NUMBER)
            end = length.end if length is not None else token.end
            return [LyricToken("skip", "", Span(token.start, end))]
        if name in PATH_COMMANDS:
            self._skip_path_and_value(assigns=name in ("override", "set"))
        elif name == "markup":
            self._skip_markup()
        return []
