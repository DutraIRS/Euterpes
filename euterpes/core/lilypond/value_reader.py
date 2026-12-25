"""Reading pitches and durations, and keeping what a note inherits from the one before."""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.names import DUTCH, note_name, quarter_tone
from euterpes.core.lilypond.syntax import PitchSyntax, Severity
from euterpes.core.lilypond.token_reader import TokenReader
from euterpes.core.model import Span
from euterpes.core.text import N_

LONG_DURATIONS = {"breve": -1, "longa": -2, "maxima": -3}
SHORTEST_VALUE = 128

LONGEST_DURATION = 20_000
"""The most whole notes one written duration may last, and the most its multiplier may be.

``R1*999999`` asks for a million bars, each made one by one.
"""


def _count(token: Token) -> int:
    """The number written, or a thousand million for one of more digits than Python reads."""
    digits = token.text.lstrip("0") or "0"
    return int(digits) if len(digits) < 10 else 10**9


class ValueReader(TokenReader):
    """Reads pitches and durations, in the note-name language the file has chosen."""

    def __init__(self, tokens: Sequence[Token]) -> None:
        super().__init__(tokens)
        self._language = DUTCH
        self._version_number = (99, 0)  # without a \\version, the newest
        self._inherited = Duration(2)
        self._duration_at = 0
        """Where the last note's duration is written, or would be."""

    def _pitch(self) -> PitchSyntax | None:
        """A written pitch with its octave marks, accidental marks and octave check."""
        token = self._peek()
        if token is None or token.kind is not TokenKind.WORD:
            return None
        name = self._named(token.text)
        if name is None:
            return None
        self._take()
        if note_name(token.text, self._language) is None:
            self._kept(token.text, token.start)
        before = self._index
        marks = self._octave_marks(loose=True)
        marks_end = self._tokens[self._index - 1].end if self._index > before else token.end
        marks_span = Span(token.end, marks_end)
        forced = self._spaced(TokenKind.PUNCTUATION, "!") is not None
        cautionary = self._spaced(TokenKind.PUNCTUATION, "?") is not None
        check = self._octave_marks() if self._attached(TokenKind.PUNCTUATION, "=") else None
        return PitchSyntax(
            name[0], name[1], marks, token.span, marks_span, forced, cautionary, check=check
        )

    def _named(self, word: str) -> tuple[int, int] | None:
        """The note a word names, a quarter tone taken for the note its sign is written at."""
        return note_name(word, self._language) or quarter_tone(word, self._language)

    def _spaced(self, kind: TokenKind, text: str, loose: bool = True) -> Token | None:
        """The next token if it is the one asked for, touching the one before it or not.

        LilyPond ignores the space or the comment between a note name and its octave marks:
        ``c ' f`` and ``cis%{ %}''`` are notes.
        """
        return self._accept(kind, text) if loose else self._attached(kind, text)

    def _octave_marks(self, loose: bool = False) -> int:
        count = 0
        while True:
            if self._spaced(TokenKind.PUNCTUATION, "'", loose):
                count += 1
            elif self._spaced(TokenKind.PUNCTUATION, ",", loose):
                count -= 1
            else:
                return count

    def _duration(self) -> tuple[Duration, Span] | None:
        """A written duration with its dots and multipliers, or None if none is written."""
        token = self._peek()
        if token is None:
            return None
        log2 = self._note_value(token)
        if log2 is None:
            return None
        dots = 0
        while self._accept(TokenKind.PUNCTUATION, "."):  # c4 . as well as c4.
            dots += 1
        multiplier = self._multiplier()
        span = self._end(token.start)
        value = Duration(log2, dots).length
        most = LONGEST_DURATION // value if value > 1 else LONGEST_DURATION
        if multiplier > most:
            message = N_("This duration is too long to read; its multiplier is read as {count}")
            self._report(Severity.ERROR, message, span, count=str(most))
            multiplier = Fraction(most)
        return Duration(log2, dots, multiplier), span

    def _note_value(self, token: Token) -> int | None:
        """The power of two of a written note value, taking its token. None if there is none."""
        if token.kind is TokenKind.COMMAND and token.text[1:] in LONG_DURATIONS:
            self._take()
            return LONG_DURATIONS[token.text[1:]]
        if token.kind is not TokenKind.NUMBER:
            return None
        self._take()
        value = _count(token)
        if 0 < value <= SHORTEST_VALUE and value & (value - 1) == 0:
            return value.bit_length() - 1
        self._report(
            Severity.ERROR, N_("{value} is not a note value"), token.span, value=token.text
        )
        return self._inherited.log2

    def _multiplier(self) -> Fraction:
        factor = Fraction(1)
        while star := self._accept(TokenKind.PUNCTUATION, "*"):
            numerator = self._accept(TokenKind.NUMBER)
            denominator = None
            if numerator and self._accept(TokenKind.PUNCTUATION, "/"):
                denominator = self._accept(TokenKind.NUMBER)
            zero = denominator is not None and _count(denominator) == 0
            if numerator is None or zero:
                self._report(Severity.ERROR, N_("Not a duration multiplier"), self._end(star.start))
                continue
            factor *= Fraction(_count(numerator), _count(denominator) if denominator else 1)
        return factor

    def _duration_or_inherited(self) -> tuple[Duration, Span | None]:
        self._duration_at = self._tokens[self._index - 1].end if self._index else 0
        written = self._duration()
        if written is None:
            return self._inherited, None
        self._inherited = written[0]
        return written

    def _fraction(self) -> tuple[int, int] | None:
        numerator = self._accept(TokenKind.NUMBER)
        if numerator is None or not self._accept(TokenKind.PUNCTUATION, "/"):
            return None
        denominator = self._accept(TokenKind.NUMBER)
        return (int(numerator.text), int(denominator.text)) if denominator else None
