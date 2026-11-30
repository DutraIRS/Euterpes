"""Reading pitches and durations, and keeping what a note inherits from the one before."""

from __future__ import annotations

from collections.abc import Sequence
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.names import DUTCH, note_name
from euterpes.core.lilypond.syntax import PitchSyntax, Severity
from euterpes.core.lilypond.token_reader import TokenReader
from euterpes.core.model import Span
from euterpes.core.text import N_

LONG_DURATIONS = {"breve": -1, "longa": -2, "maxima": -3}
SHORTEST_VALUE = 128


class ValueReader(TokenReader):
    """Reads pitches and durations, in the note-name language the file has chosen."""

    def __init__(self, tokens: Sequence[Token]) -> None:
        super().__init__(tokens)
        self._language = DUTCH
        self._inherited = Duration(2)
        self._duration_at = 0
        """Where the last note's duration is written, or would be."""

    def _pitch(self) -> PitchSyntax | None:
        """A written pitch with its octave marks, accidental marks and octave check."""
        token = self._peek()
        if token is None or token.kind is not TokenKind.WORD:
            return None
        name = note_name(token.text, self._language)
        if name is None:
            return None
        self._take()
        before = self._index
        marks = self._octave_marks()
        marks_end = self._tokens[self._index - 1].end if self._index > before else token.end
        marks_span = Span(token.end, marks_end)
        forced = self._attached(TokenKind.PUNCTUATION, "!") is not None
        cautionary = self._attached(TokenKind.PUNCTUATION, "?") is not None
        check = self._octave_marks() if self._attached(TokenKind.PUNCTUATION, "=") else None
        return PitchSyntax(
            name[0], name[1], marks, token.span, marks_span, forced, cautionary, check=check
        )

    def _octave_marks(self) -> int:
        count = 0
        while True:
            if self._attached(TokenKind.PUNCTUATION, "'"):
                count += 1
            elif self._attached(TokenKind.PUNCTUATION, ","):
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
        while self._attached(TokenKind.PUNCTUATION, "."):
            dots += 1
        multiplier = self._multiplier()
        return Duration(log2, dots, multiplier), self._end(token.start)

    def _note_value(self, token: Token) -> int | None:
        """The power of two of a written note value, taking its token. None if there is none."""
        if token.kind is TokenKind.COMMAND and token.text[1:] in LONG_DURATIONS:
            self._take()
            return LONG_DURATIONS[token.text[1:]]
        if token.kind is not TokenKind.NUMBER:
            return None
        self._take()
        value = int(token.text)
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
            zero = denominator is not None and int(denominator.text) == 0
            if numerator is None or zero:
                self._report(Severity.ERROR, N_("Not a duration multiplier"), self._end(star.start))
                continue
            factor *= Fraction(int(numerator.text), int(denominator.text) if denominator else 1)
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
