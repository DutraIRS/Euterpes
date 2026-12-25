"""The parser's cursor over a file's tokens: looking, taking, skipping and reporting.

The readers of values, markup, marks and lyrics build on it, and :mod:`.parser` on them.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.names import DUTCH
from euterpes.core.lilypond.syntax import Diagnostic, Node, Severity
from euterpes.core.model import (
    BarNumberLook,
    FieldLook,
    FooterLine,
    LyricLook,
    Paragraph,
    Span,
)
from euterpes.core.text import N_


@dataclass
class ParsedFile:
    """What the parser found in a file.

    Attributes:
        music: The music of the first score, or None if there is none.
        header: The header fields, the score's own overriding the file's.
        diagnostics: What went wrong or was kept without being understood, in text order.
    """

    music: Node | None = None
    header: dict[str, str] = field(default_factory=dict)
    header_looks: dict[str, FieldLook] = field(default_factory=dict)
    r"""How the ``\markup`` of each header field sets it, by name; every field read is here."""
    title_top: float | None = None
    r"""The ``top-markup-spacing.basic-distance`` of the file's ``\paper``, in staff spaces."""
    title_padding: float | None = None
    r"""Its ``top-markup-spacing.padding``, in staff spaces."""
    diagnostics: list[Diagnostic] = field(default_factory=list)
    paragraphs: list[Paragraph] = field(default_factory=list)
    r"""The ``\markup`` blocks written outside the music, as words set under or over it."""
    scores: int = 0
    r"""How many scores the file holds: ``\score`` blocks and music written alone."""
    midi_only: set[int] = field(default_factory=set)
    r"""Which of those are for MIDI alone (``\midi`` and no ``\layout``), counted from 0."""
    accidental_style: str = ""
    """The style with reminders asked for; see :attr:`Score.accidental_style`."""
    tempo_shown: str = "all"
    """How tempo marks print: all, words, or none; see :attr:`Score.tempo_shown`."""
    numeric_time: bool = False
    """Whether 4/4 and 2/2 print as numbers; see :attr:`Score.numeric_time`."""
    bar_numbers: bool = True
    """Whether lines start with their bar numbers; see :attr:`Score.bar_numbers`."""
    bar_number_look: BarNumberLook = field(default_factory=BarNumberLook)
    """How they are set; see :attr:`Score.bar_number_look`."""
    key_room: float | None = None
    """How far after a clef a key signature begins; see :attr:`Score.key_room`."""
    lyric_look: LyricLook = field(default_factory=LyricLook)
    """How the lyrics are set; see :attr:`Score.lyric_look`."""
    arpeggios_joined: bool = False
    r"""Whether a ``\layout`` joins the arpeggios of a brace's staves (``connectArpeggios``)."""
    bar_lines: bool = True
    """Whether bar lines are drawn; see :attr:`Score.bar_lines`."""
    time_signatures: bool = True
    """Whether time signatures are drawn; see :attr:`Score.time_signatures`."""
    paper_mm: tuple[float, float] | None = None
    """The sheet the file asks for; see :attr:`Score.paper_mm`."""
    staff_size: float | None = None
    """The staff height the file sets, in points; see :attr:`Score.staff_size`."""
    page_staff_size: float | None = None
    """See :attr:`Score.page_staff_size`."""
    system_spacing: tuple[float, float] | None = None
    """See :attr:`Score.system_spacing`."""
    staff_spacing: float | None = None
    """See :attr:`Score.staff_spacing`."""
    page_number_place: str | None = None
    """See :attr:`Score.page_number_place`."""
    pages_numbered: bool = True
    r"""False where ``print-page-number`` is off: no page number, whatever the headers."""
    page_number_drop: float = 0.0
    long_rests: bool = False
    r"""Whether a ``\layout`` prints rests of several bars as one; see :attr:`Score.joined`."""
    mark_formatter: str = ""
    r"""How a ``\layout`` prints the marks that are counted (``rehearsalMarkFormatter``)."""
    head: tuple[FooterLine, ...] = ()
    """See :attr:`Score.head`."""
    footer: tuple[FooterLine, ...] = ()
    """See :attr:`Score.footer`."""
    first_page: int | None = None
    """The number of the first page; see :attr:`Score.first_page`."""
    first_page_numbered: bool | None = None
    """Whether the first page is numbered; see :attr:`Score.first_page_numbered`."""
    margins_mm: tuple[float, float, float, float, bool] | None = None
    """See :attr:`Score.margins_mm`."""
    margin_settings: Mapping[str, float] = field(default_factory=dict)
    r"""The margins the ``\paper`` blocks have set so far, by name; see :func:`.paper.margins`."""
    margin_scale: tuple[float, float] | None = None
    """How ``set-paper-size`` scales LilyPond's usual margins; see :func:`.paper.margin_scale`."""
    indents_mm: tuple[float | None, float | None] = (None, None)
    """See :attr:`Score.indents_mm`."""
    line_width_mm: float | None = None
    """See :attr:`Score.line_width_mm`."""
    part: int = 0
    """See :attr:`Score.part`."""
    opens_page: bool = False
    r"""Whether a ``\pageBreak`` stands before the score read; see :attr:`Score.opens_page`."""
    remove_empty: str = ""
    r"""What a ``\layout`` asks of empty staves: nothing, ``empty`` (``\RemoveEmptyStaves``:
    hidden from the second line on while empty) or ``all`` (``\RemoveAllEmptyStaves``)."""
    paragraph_padding: float | None = None
    r"""``\paper``'s ``markup-markup-spacing`` padding, or None when it is not set."""
    language: str = DUTCH
    r"""The language the file names its notes in, as its last ``\language`` or include says."""
    included: list[tuple[int, int, Span]] = field(default_factory=list)
    r"""The files read in by ``\include``: where their text was placed, past the end of the
    score's own (start and end), and where their ``\include`` is written."""
    missing: dict[str, tuple[str, ...]] = field(default_factory=dict)
    r"""The files an ``\include`` names that were not there to read, LilyPond's own aside: by
    the name written, the places looked for them, from the score's folder."""

    @property
    def printed(self) -> list[int]:
        """The scores LilyPond prints: all but those for MIDI alone, unless every one is."""
        every = range(self.scores)
        return [index for index in every if index not in self.midi_only] or list(every)


INCLUDED_AT = 1 << 40
r"""Where the text of the first file read in by ``\include`` is placed: past any score's own
text, so a note written there is never taken for one the score's text holds."""


LILYPOND_FILES = frozenset(
    f"{name}.ly"
    for name in (
        "arabic",
        "articulate",
        "bagpipe",
        "event-listener",
        "festival",
        "gregorian",
        "hel-arabic",
        "lilypond-book-preamble",
        "makam",
        "persian",
        "predefined-guitar-fretboards",
        "predefined-guitar-ninth-fretboards",
        "predefined-mandolin-fretboards",
        "predefined-ukulele-fretboards",
        "swing",
        "turkish-makam",
    )
)
r"""The files LilyPond brings that a score may ``\include``, its note-name languages aside: they
are not beside the score, so none is asked for."""


def on_network(name: str) -> bool:
    r"""Whether a file a score names is on another computer (``//server/share/...``).

    Such a file is never looked for: opening it would send this computer's sign-in to that one.
    """
    return name.replace("\\", "/").startswith("//")


ONCE = ("\\once", "\\single")
"""What makes the setting after it hold for one moment, or for one note, alone."""


class TokenReader:
    """A place in the tokens of one file, and what is found wrong or kept on the way."""

    def __init__(self, tokens: Sequence[Token]) -> None:
        self._tokens = list(tokens)
        self._index = 0
        self._variables: dict[str, Node | None] = {}
        """What the file's assignments hold, by name; None for what is not music."""
        self.result = ParsedFile()

    def _readings(self) -> tuple[ParsedFile, ...]:
        """The readings a setting written here holds for; a parser of several scores says which."""
        return (self.result,)

    # Looking and taking -------------------------------------------------------------------

    def _peek(self, ahead: int = 0) -> Token | None:
        index = self._index + ahead
        return self._tokens[index] if index < len(self._tokens) else None

    def _take(self) -> Token:
        token = self._tokens[self._index]
        self._index += 1
        return token

    def _at(self, kind: TokenKind, text: str | None = None) -> bool:
        token = self._peek()
        return token is not None and token.kind is kind and (text is None or token.text == text)

    def _at_command(self, *names: str) -> bool:
        token = self._peek()
        return token is not None and token.kind is TokenKind.COMMAND and token.text[1:] in names

    def _accept(self, kind: TokenKind, text: str | None = None) -> Token | None:
        return self._take() if self._at(kind, text) else None

    def _attached(self, kind: TokenKind, text: str | None = None) -> Token | None:
        """The next token, taken only if it touches the previous one and matches."""
        if self._index and self._at(kind, text):
            token = self._peek()
            assert token is not None
            if token.start == self._tokens[self._index - 1].end:
                return self._take()
        return None

    def _end(self, start: int) -> Span:
        """The span from ``start`` to the end of the last token taken."""
        last = self._tokens[self._index - 1].end if self._index else start
        return Span(start, max(start, last))

    def _joined_word(self) -> str | None:
        r"""A word with the parts joined to it: ``euterpes-source``; None without a word."""
        if not self._at(TokenKind.WORD):
            return None
        return "".join(self._take().text for _part in range(self._name_length()))

    def _name_length(self) -> int:
        r"""How many tokens the name ahead is written with: 3 for ``euterpes-source``.

        Its parts are joined by hyphens, or by dots (``violin.first``, ``violin.2``).
        """
        length = 1
        while self._joins(length):
            length += 2
        return length

    def _joins(self, ahead: int) -> bool:
        """Whether a hyphen or a dot ahead, touching both, joins two parts of a name."""
        before, joint, after = (self._peek(ahead + way) for way in (-1, 0, 1))
        if before is None or joint is None or after is None or joint.text not in ("-", "."):
            return False
        numbered = joint.text == "." and after.kind is TokenKind.NUMBER
        if after.kind is not TokenKind.WORD and not numbered:
            return False
        return before.end == joint.start and joint.end == after.start

    # Reporting ----------------------------------------------------------------------------

    def _report(self, severity: Severity, message: str, span: Span, **values: str) -> None:
        self.result.diagnostics.append(Diagnostic(severity, message, tuple(values.items()), span))

    def _unexpected(self) -> None:
        """Report the next token and step past it; at the end of the file, the last one taken."""
        token = self._peek()
        if token is None:  # the file ends where more was due: \header { title
            token = self._tokens[self._index - 1]
        else:
            self._index += 1
        self._report(Severity.ERROR, N_("Unexpected {text}"), token.span, text=token.text)

    def _kept(self, what: str, start: int) -> None:
        message = N_("Kept as written but not shown: {what}")
        self._report(Severity.INFO, message, self._end(start), what=what)

    # Skipping -----------------------------------------------------------------------------

    def _skip_block(self) -> None:
        """Skip a braced or double-angled block, or one token when there is no block."""
        if not (self._at(TokenKind.OPEN_BRACE) or self._at(TokenKind.OPEN_SIMULTANEOUS)):
            if self._peek() is not None:
                self._take()
            return
        depth = 0
        while self._peek() is not None:
            kind = self._take().kind
            if kind in (TokenKind.OPEN_BRACE, TokenKind.OPEN_SIMULTANEOUS):
                depth += 1
            elif kind in (TokenKind.CLOSE_BRACE, TokenKind.CLOSE_SIMULTANEOUS):
                depth -= 1
                if depth == 0:
                    return

    def _skip_path(self) -> None:
        """Skip ``Score.RehearsalMark.break-visibility``: names joined by dots and hyphens."""
        if self._accept(TokenKind.WORD) or self._accept(TokenKind.SCHEME):
            while self._joined() and self._attached(TokenKind.WORD):
                pass

    def _joined(self) -> bool:
        """Take a dot or a hyphen that touches the name before it."""
        joint = self._attached(TokenKind.PUNCTUATION, ".") or self._attached(
            TokenKind.DIRECTION, "-"
        )
        return joint is not None
