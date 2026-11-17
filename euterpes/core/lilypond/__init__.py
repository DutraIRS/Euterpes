"""Reading LilyPond text into the score model.

The text of a score is the single source of truth. :func:`parse` reads it into a
:class:`Document`: its tokens, a score model and diagnostics. Reading never raises and never
runs anything: what is not understood is kept in the text and reported.
"""

from euterpes.core.lilypond.document import Document, parse
from euterpes.core.lilypond.lexer import Token, TokenKind, tokenize
from euterpes.core.lilypond.syntax import Diagnostic, NoteSyntax, PitchMode, PitchSyntax, Severity

__all__ = [
    "Diagnostic",
    "Document",
    "NoteSyntax",
    "PitchMode",
    "PitchSyntax",
    "Severity",
    "Token",
    "TokenKind",
    "parse",
    "tokenize",
]
