"""Reading what is written after a note: articulations, slurs, beams, dynamics, words, ties."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from itertools import pairwise
from typing import NamedTuple

from euterpes.core.lilypond.function_reader import FUNCTIONS, MARK_FUNCTIONS, FunctionReader
from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.markup_reader import MarkupText, unquoted
from euterpes.core.lilypond.names import LANGUAGES, note_name
from euterpes.core.lilypond.syntax import Marks, Severity
from euterpes.core.model import BeamMark, TextMark
from euterpes.core.reading.names import script
from euterpes.core.text import N_

_TRANSLATE = re.compile(r"\\translate#'\(\s*(-?\d+(?:\.\d+)?)\s*\.\s*(-?\d+(?:\.\d+)?)\s*\)")
r"""``\translate #'(-6 . 0)`` in a markup, its tokens joined."""
_NO_ROOM = re.compile(r"\\with-dimensions#'\(\s*0\s*\.\s*0\s*\)#'\(\s*0\s*\.\s*0\s*\)")
r"""``\with-dimensions #'(0 . 0) #'(0 . 0)`` in a markup, its tokens joined: no room taken."""

DYNAMICS = frozenset(
    {"ppppp", "pppp", "ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "ffff", "fffff"}
    | {"fp", "sf", "sff", "sfff", "sffff", "sfffff", "sp", "spp", "sfz", "rfz", "fz", "sfp"}
)
ARTICULATIONS = frozenset(
    {"staccato", "staccatissimo", "accent", "marcato", "tenuto", "portato", "fermata"}
    | {"shortfermata", "longfermata", "verylongfermata", "trill", "prall", "mordent", "turn"}
    | {"stopped", "open", "upbow", "downbow", "flageolet", "espressivo", "snappizzicato"}
    | {"prallprall", "prallmordent", "upprall", "downprall", "upmordent", "downmordent"}
    | {"pralldown", "prallup", "lineprall", "reverseturn", "slashturn", "haydnturn"}
    | {"halfopen", "lheel", "rheel", "ltoe", "rtoe", "thumb", "veryshortfermata"}
    | {"henzeshortfermata", "henzelongfermata", "signumcongruentiae", "accentus", "ictus"}
    | {"arpeggio", "glissando"}
    # Written straight after a note, as the palette writes them, they belong to that note.
    | {"breathe", "caesura", "segno", "coda"}
)
SHORTHANDS = {
    ".": "staccato",
    ">": "accent",
    "-": "tenuto",
    "^": "marcato",
    "_": "portato",
    "!": "staccatissimo",
    "+": "stopped",
    "|": "staccatissimo",  # -| : the short spelling of a staccatissimo
}
PEDALS = {
    "sustainOn": "down",
    "sustainOff": "up",
    "sustainDown": "down",  # the names before LilyPond 2.12
    "sustainUp": "up",
    "sostenutoOn": "sostenuto down",
    "sostenutoOff": "sostenuto up",
    "unaCorda": "una corda",
    "treCorde": "tre corde",
}
r"""The sustain pedal marks read after a note: ``\sustainOn`` puts the pedal down."""
TRILL_SPANS = {"startTrillSpan": "start", "stopTrillSpan": "stop"}
TEXT_SPANS = {"startTextSpan": "start", "stopTextSpan": "stop"}
r"""A line of words begins at ``\startTextSpan`` and ends at ``\stopTextSpan``."""
r"""A trill line begins at ``\startTrillSpan`` and ends at ``\stopTrillSpan``."""
HAIRPINS = {
    **{sign: (sign, False) for sign in ("<", ">", "!")},
    **{"cr": ("<", False), "decr": (">", False), "endcr": ("!", False)},
    **{"enddecr": ("!", False), "endcresc": ("!", False), "enddim": ("!", False)},
    **{"cresc": ("<", True), "decresc": (">", True), "dim": (">", True)},
}
_HAIRPIN_WORDS = {"cresc": "cresc.", "decresc": "decresc.", "dim": "dim."}
r"""What the commands that write a hairpin as words print."""
r"""Each hairpin command: its sign, and whether it is written as words (``\\cresc``)."""
OPEN_TIES = {"laissezVibrer": "laissez-vibrer", "repeatTie": "repeat-tie"}
r"""The ties with one end: ``\laissezVibrer`` leaves its note, ``\repeatTie`` reaches it."""
HARMLESS_AFTER_NOTE = frozenset(
    {"<", ">", "!", "[", "]"}
    | {"startTrillSpan", "stopTrillSpan", "sustainOn", "sustainOff", "sostenutoOn"}
    | {"sostenutoOff", "unaCorda", "treCorde"}
    | {"noBeam"}
    | {"startGroup", "stopGroup", "breathe"}
    | {"~"}
)


_FINGERS = 5
"""The highest finger number shown; 0 is the thumb of some books, or an open string."""


class MarkupRead(NamedTuple):
    """A markup as read."""

    dynamic: str
    """The dynamic in it, or empty."""
    text: MarkupText
    """Its words and how they are set."""
    signs: tuple[str, ...]
    """The turn and the accidentals it stacks, as SMuFL names."""
    fingers: tuple[str, ...]
    r"""The lines of fingering it is made of (``\finger "3-5"``), from the top."""
    marks: tuple[str, ...]
    """The articulations and ornaments it draws among its words."""


_SIGN_COMMANDS = {
    "flat": "accidentalFlat",
    "sharp": "accidentalSharp",
    "natural": "accidentalNatural",
    "doubleflat": "accidentalDoubleFlat",
    "doublesharp": "accidentalDoubleSharp",
}
_SIGN_GLYPHS = {
    "scripts.turn": "ornamentTurn",
    "scripts.reverseturn": "ornamentTurnInverted",
    "accidentals.flat": "accidentalFlat",
    "accidentals.sharp": "accidentalSharp",
    "accidentals.natural": "accidentalNatural",
    "accidentals.flatflat": "accidentalDoubleFlat",
    "accidentals.doublesharp": "accidentalDoubleSharp",
}
r"""What ``\flat`` and ``\musicglyph #"scripts.turn"`` set in a markup, as SMuFL names."""


def text_mark(words: str, found: MarkupText) -> TextMark:
    """Words set as their markup asks."""
    return TextMark(
        words,
        italic=found.italic,
        bold=found.bold,
        boxed=found.boxed,
        circled=found.circled,
        size=found.size,
        colour=found.colour,
        shift=found.shift,
        hangs=found.hangs,
        whiteout=found.whiteout,
        align=found.align,
        angle=found.angle,
    )


_NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
_PAIR = re.compile(r"\(\s*(-?\d+(?:\.\d+)?)\s*\.\s*(-?\d+(?:\.\d+)?)\s*\)")


@dataclass
class MarkCollector:
    """The marks found after one note, as they are read."""

    articulations: list[str] = field(default_factory=list)
    forced_above: list[str] = field(default_factory=list)
    forced_below: list[str] = field(default_factory=list)
    slur_side: int = 0  # ^( or _( : the side of a slur that begins here
    phrase_side: int = 0  # ^\( or _\( : the same for a phrasing slur
    hairpin_side: int = 0  # ^\< or _\< : the side of a hairpin that begins here
    dynamic: str = ""
    slur_starts: int = 0
    slur_ends: int = 0
    phrase_starts: int = 0
    phrase_ends: int = 0
    beam: BeamMark = BeamMark.AUTO
    tie: bool = False
    tie_side: str = "-"  # ^~ or _~ : the side of a tie that begins here
    rest: bool = False
    hairpin_start: str = ""
    hairpin_end: bool = False
    hairpin_text: bool = False
    hairpin_words: str = ""
    texts: list[TextMark] = field(default_factory=list)
    pedal: list[str] = field(default_factory=list)
    trill_span: list[str] = field(default_factory=list)
    text_span: list[str] = field(default_factory=list)
    tremolo: int = 0
    fingers: list[int] = field(default_factory=list)
    finger_sides: list[str] = field(default_factory=list)
    dynamic_above: bool = False
    harmonic: bool = False
    melisma: int = 0
    dynamic_shift: tuple[float, float] = (0.0, 0.0)
    tie_shift: tuple[float, float] = (0.0, 0.0)
    offsets: list[tuple[str, float, float]] = field(default_factory=list)
    """Moves ``\\tweak`` asks of kinds of mark: the kind (a LilyPond object), right, down."""

    def made_harmonic(self, _name: str) -> None:
        r"""``\harmonic``: the note is drawn with a diamond head."""
        self.harmonic = True

    def held(self, name: str) -> None:
        r"""``\melisma`` or ``\melismaEnd``: one syllable is held over the notes between them."""
        self.melisma += 1 if name == "melisma" else -1

    def merge(self, other: MarkCollector) -> None:
        r"""Add the marks kept in a variable, such as ``tei = ^\markup { Tempo I. }``."""
        self.articulations.extend(other.articulations)
        self.forced_above.extend(other.forced_above)
        self.forced_below.extend(other.forced_below)
        self.slur_side = other.slur_side or self.slur_side
        self.phrase_side = other.phrase_side or self.phrase_side
        self.hairpin_side = other.hairpin_side or self.hairpin_side
        self.texts.extend(other.texts)
        self.pedal.extend(other.pedal)
        self.trill_span.extend(other.trill_span)
        self.text_span.extend(other.text_span)
        self.dynamic = other.dynamic or self.dynamic
        self.hairpin_start = other.hairpin_start or self.hairpin_start
        self.hairpin_end = self.hairpin_end or other.hairpin_end
        self.hairpin_text = self.hairpin_text or other.hairpin_text
        self.hairpin_words = other.hairpin_words or self.hairpin_words

    def line_mark(self, name: str) -> None:
        r"""Read a pedal mark (``\sustainOn``) or a trill line's start or stop."""
        if name in PEDALS:
            self.pedal.append(PEDALS[name])
        elif name in TEXT_SPANS:
            self.text_span.append(TEXT_SPANS[name])
        else:
            self.trill_span.append(TRILL_SPANS[name])

    def hairpin(self, symbol: str, words: bool = False) -> None:
        r"""Read ``\\<``, ``\\>`` or ``\\!``: start a hairpin, or end the one running."""
        if symbol == "!":
            self.hairpin_end = True  # ends the hairpin running, wherever it began
        else:
            if self.hairpin_start:
                self.close_hairpin()
            self.hairpin_start = "cresc" if symbol == "<" else "dim"
            self.hairpin_text = words

    def close_hairpin(self) -> None:
        r"""A hairpin that has begun on this note ends where a dynamic or ``\\!`` stands."""
        if self.hairpin_start:
            self.hairpin_end = True

    def slur(self, symbol: str) -> None:
        """Read ``(`` or ``)``."""
        if symbol == "(":
            self.slur_starts += 1
        else:
            self.slur_ends += 1

    def slur_begins(self, token: Token, side: int) -> None:
        r"""``^`` or ``_`` before ``token``: the side of the slur it opens, if it opens one."""
        if token.kind is TokenKind.OPEN_PAREN:
            self.slur_side = side
        elif token.text == "\\(":
            self.phrase_side = side

    def phrase(self, symbol: str) -> None:
        r"""Read ``\(`` or ``\)``, a phrasing slur's ends."""
        if symbol == "(":
            self.phrase_starts += 1
        else:
            self.phrase_ends += 1

    def markup(self, read: MarkupRead, below: bool, neutral: bool = False) -> None:
        """Take a markup: a dynamic in it is drawn as the sign, other words stay words."""
        dynamic, found, signs, fingers, marks = read
        if fingers:
            self.fingered(fingers, below, neutral, found.size)
            return
        words = found.text
        inline = ""
        first = False
        if dynamic in DYNAMICS:
            self.louder(dynamic)
            sign = re.search(rf"\b{dynamic}\b", words)
            first = sign is not None and not words[: sign.start()].strip()
            rest = re.sub(rf"\b{dynamic}\b", " ", words, count=1)
            words = " ".join(rest.split()).replace("( ", "(").replace(" )", ")")
            if words == "()":
                words = ""
        if len(marks) == 1 and len(signs) <= (marks == ("turn",)) and not words.strip():
            self.articulations.append(marks[0])  # a turn set as a sign: the turn itself
        elif words or signs or marks:
            inline = dynamic if dynamic in DYNAMICS else ""
            self.texts.append(
                replace(
                    text_mark(words, found),
                    below=below,
                    dynamic=inline,
                    dynamic_first=first,
                    glyphs=signs,
                    marks=marks,
                    neutral=neutral,
                )
            )

    def fingered(
        self, rows: tuple[str, ...], below: bool, neutral: bool, size: float = 0.0
    ) -> None:
        r"""Take a markup that is all fingerings, its lines from the top.

        A line of one digit is the finger ``-3`` writes; one that changes finger on the key
        (``3-5``), or is set larger or smaller, stays words, marked as a fingering.
        """
        for row in rows if below else reversed(rows):  # the nearest to the note first
            if len(row) == 1 and not size:
                self.fingers.append(int(row))
                self.finger_sides.append("-" if neutral else "_" if below else "^")
            else:
                self.texts.append(TextMark(row, below, neutral=neutral, fingering=True, size=size))

    def louder(self, name: str) -> None:
        """Read a dynamic, which ends a hairpin begun on the same note."""
        self.dynamic = name
        self.close_hairpin()

    def open_tie(self, name: str) -> None:
        r"""``\laissezVibrer`` or ``\repeatTie``: a tie drawn on one side of its note."""
        self.articulations.append(OPEN_TIES[name])

    def articulated(self, name: str) -> None:
        """Read an articulation or an ornament."""
        self.articulations.append(name)

    def made_rest(self, _name: str) -> None:
        r"""Read ``\rest``: the note is a rest set at its height."""
        self.rest = True

    def ignored(self, _name: str) -> None:
        """A mark that changes nothing here."""

    def _moved_texts(self) -> tuple[TextMark, ...]:
        r"""The words, each moved as the ``\tweak`` of ``TextScript`` before them asked."""
        right = sum(x for kind, x, _y in self.offsets if kind == "TextScript")
        down = sum(y for kind, _x, y in self.offsets if kind == "TextScript")
        if not right and not down:
            return tuple(self.texts)
        return tuple(
            replace(text, shift=(text.shift[0] + right, text.shift[1] + down))
            for text in self.texts
        )

    def marks(self) -> Marks:
        """What was collected, as the note keeps it."""
        return Marks(
            tuple(self.articulations),
            self.dynamic,
            self.slur_starts,
            self.slur_ends,
            self.phrase_starts,
            self.phrase_ends,
            self.beam,
            self.hairpin_start,
            self.hairpin_end,
            self._moved_texts(),
            tuple(self.pedal),
            tuple(self.trill_span),
            self.hairpin_text,
            self.tremolo,
            tuple(self.fingers),
            tuple(self.text_span),
            tuple(self.finger_sides),
            self.dynamic_above and bool(self.dynamic),
            self.harmonic,
            self.dynamic_shift if self.dynamic else (0.0, 0.0),
            tuple(self.forced_above),
            tuple(self.forced_below),
            self.slur_side,
            self.hairpin_side,
            self.phrase_side,
            tie_shift=self.tie_shift,
            offsets=tuple(self.offsets),
            tie_side=self.tie_side,
            hairpin_words=self.hairpin_words,
            melisma=self.melisma,
        )


def _set_tie(collected: MarkCollector) -> None:
    collected.tie = True


def _set_beam(mark: BeamMark) -> Callable[[MarkCollector], None]:
    def apply(collected: MarkCollector) -> None:
        collected.beam = mark

    return apply


def _no_beam(collected: MarkCollector, _name: str) -> None:
    r"""``\noBeam``: the note takes a flag, whatever the metre beams, unless a ``[`` is there."""
    if collected.beam is BeamMark.AUTO:
        collected.beam = BeamMark.OFF


_SIMPLE_MARKS: dict[TokenKind, Callable[[MarkCollector], None]] = {
    TokenKind.TIE: _set_tie,
    TokenKind.OPEN_PAREN: lambda collected: collected.slur("("),
    TokenKind.CLOSE_PAREN: lambda collected: collected.slur(")"),
    TokenKind.OPEN_BRACKET: _set_beam(BeamMark.START),
    TokenKind.CLOSE_BRACKET: _set_beam(BeamMark.END),
}


def _hairpin_command(collected: MarkCollector, name: str) -> None:
    collected.hairpin(*HAIRPINS[name])
    if HAIRPINS[name][0] != "!":
        collected.hairpin_words = _HAIRPIN_WORDS.get(name, "")


_MARK_COMMANDS: dict[str, Callable[[MarkCollector, str], None]] = {
    # A name in two of these groups is read as the later group says.
    **dict.fromkeys(HARMLESS_AFTER_NOTE, MarkCollector.ignored),
    **dict.fromkeys(("melisma", "melismaEnd"), MarkCollector.held),
    **dict.fromkeys(OPEN_TIES, MarkCollector.open_tie),
    "noBeam": _no_beam,
    "rest": MarkCollector.made_rest,
    "harmonic": MarkCollector.made_harmonic,
    **dict.fromkeys(("(", ")"), MarkCollector.phrase),
    **dict.fromkeys((*PEDALS, *TRILL_SPANS, *TEXT_SPANS), MarkCollector.line_mark),
    **dict.fromkeys(ARTICULATIONS, MarkCollector.articulated),
    # The fermata of a whole bar's rest, before LilyPond 2.24: a markup that is the sign.
    "fermataMarkup": lambda collected, _name: collected.articulated("fermata"),
    **dict.fromkeys(HAIRPINS, _hairpin_command),
    **dict.fromkeys(DYNAMICS, MarkCollector.louder),
}
"""What each command written after a note adds to its marks."""

_HAND_FINGER_ALIAS = re.compile(r"\(define\s+([A-Za-z][\w-]*)\s+rightHandFinger\s*\)")
r"""A Scheme definition that gives the right-hand finger command a shorter name."""

_MARKS_ALONE = frozenset((*PEDALS, *TRILL_SPANS, *TEXT_SPANS, *ARTICULATIONS, *HAIRPINS, *DYNAMICS))
r"""The commands that are a mark and nothing else: a variable made of them, as ``sf =
\sustainOff``, holds marks, not music."""


_SCHEME_FUNCTION = re.compile(r"\(define-scheme-function\s*\([^)]*\)\s*\(([^)]*)\)")
r"""A Scheme function the file defines, with the predicates of its arguments inside."""


def _function_signatures(tokens: Sequence[Token]) -> dict[str, tuple[str, ...]]:
    r"""The argument predicates of each ``name = #(define-scheme-function ...)`` of the file."""
    found: dict[str, tuple[str, ...]] = {}
    for index, token in enumerate(tokens):
        if token.kind is not TokenKind.SCHEME or index < 2 or tokens[index - 1].text != "=":
            continue
        match = _SCHEME_FUNCTION.search(token.text)
        if match is not None:
            found[tokens[index - 2].text] = tuple(match[1].split())
    return found


_REMOVED_TAG = re.compile(r"[A-Za-z][\w-]*")


def _removed_tags(tokens: Sequence[Token]) -> frozenset[str]:
    r"""The tags a file removes with ``\removeWithTag #'midi``.

    What is tagged with one is not printed.
    """
    found: set[str] = set()
    for index, token in enumerate(tokens[:-1]):
        following = tokens[index + 1]
        if token.text == "\\removeWithTag" and following.kind is TokenKind.SCHEME:
            found.update(_REMOVED_TAG.findall(following.text))
    return frozenset(found)


class MarkReader(FunctionReader):
    """Reads the marks after notes, those kept in variables included."""

    def __init__(self, tokens: Sequence[Token]) -> None:
        super().__init__(tokens)
        self._mark_variables: dict[str, MarkCollector] = {}
        self._markup_variables: dict[str, MarkupRead] = {}
        self._in_chord = False  # whether the marks being read are a chord note's
        self._hand_fingers = {"rightHandFinger"} | {
            found[1]
            for token in self._tokens
            if token.kind is TokenKind.SCHEME
            for found in _HAND_FINGER_ALIAS.finditer(token.text)
        }
        r"""The names that mean ``\rightHandFinger``: ``#(define RH rightHandFinger)``."""
        self._defined: set[str] = set()
        """The no-op functions the file defines for itself; the parser fills it in."""
        self._removed_tags = _removed_tags(self._tokens)
        r"""The tags the file removes, whose ``-\tag #'midi \p`` marks are not on the page."""
        self._signatures = _function_signatures(self._tokens)
        """What each function the file defines takes, by name: ``("number-pair?", "string?")``."""
        self._noted: set[str] = set()
        """The kinds of mark kept but not shown that were reported already, once each."""
        self._tremolo = 8
        """The value of the last tremolo, which a ``:`` without one repeats."""

    def _marks(self) -> tuple[Marks, bool, bool]:
        """What is written after a note: articulations, slurs, beams, a dynamic, a tie."""
        collected = MarkCollector()
        while self._peek() is not None and self._mark(collected):
            pass
        return collected.marks(), collected.tie, collected.rest

    def _mark(self, collected: MarkCollector) -> bool:
        """Take one mark if the next token is one. Returns whether it was."""
        token = self._peek()
        assert token is not None
        simple = _SIMPLE_MARKS.get(token.kind)
        if simple is not None:
            self._take()
            simple(collected)
            return True
        if token.kind is TokenKind.DIRECTION:
            self._take()
            count = len(collected.articulations)
            after = self._peek()
            if after is not None and token.text in ("^", "_"):
                collected.slur_begins(after, 1 if token.text == "^" else -1)
                if after.kind is TokenKind.TIE:
                    collected.tie_side = token.text
            self._directed_mark(collected, token.text)
            written = collected.articulations[count:]
            if token.text == "^":  # ^> puts it over the note, whichever way the stem goes
                collected.forced_above.extend(written)
            elif token.text == "_":
                collected.forced_below.extend(written)
            return True
        if token.kind is TokenKind.COMMAND:
            return self._command_mark(token.text[1:], collected)
        if token.text == ":":
            self._take()
            self._tremolo_mark(collected)
            return True
        return False

    def _tremolo_mark(self, collected: MarkCollector) -> None:
        """The value after the ``:`` of a tremolo: a power of two from 8, else the last one."""
        written = self._accept(TokenKind.NUMBER)
        value = int(written.text) if written else self._tremolo
        if 8 <= value <= 128 and value & (value - 1) == 0:
            self._tremolo = collected.tremolo = value
        else:
            message = N_("{value} is not a note value")
            span = self._end(self._tokens[self._index - 1].start)
            self._report(Severity.ERROR, message, span, value=str(value))

    def _directed_mark(self, collected: MarkCollector, side: str = "^") -> None:
        """What follows ``-``, ``^`` or ``_``: an articulation, a fingering, a text.

        Words after ``-`` go below, as LilyPond sets them, unless the voice puts them above:
        the interpreter, which knows the voice, decides that.
        """
        token = self._peek()
        if token is None:
            return
        below = side != "^"
        neutral = side == "-"
        if token.text in SHORTHANDS:
            self._take()
            collected.articulations.append(SHORTHANDS[token.text])
        elif token.kind in (TokenKind.STRING, TokenKind.WORD):
            self._directed_words(token, collected, below, neutral)
        elif token.kind is TokenKind.NUMBER:
            self._directed_finger(collected, side)
        elif token.kind is TokenKind.COMMAND:
            self._directed_command(token.text[1:], collected, below, neutral)

    def _directed_words(
        self, token: Token, collected: MarkCollector, below: bool, neutral: bool
    ) -> None:
        """A string, or a bare word that is text, after a direction: words over or under."""
        if token.kind is TokenKind.STRING:
            self._take()
            words = unquoted(token.text)
            if words.strip():
                collected.texts.append(TextMark(words, below, neutral=neutral))
        elif self._is_bare_text(token):
            self._take()
            if token.text in self._markup_variables:
                collected.markup(self._markup_variables[token.text], below, neutral)
            else:
                collected.texts.append(TextMark(token.text, below, neutral=neutral))

    def _directed_finger(self, collected: MarkCollector, side: str) -> None:
        """A number after a direction: a fingering."""
        finger = int(self._take().text)
        if finger <= _FINGERS:  # larger numbers are printed by LilyPond, not shown here
            collected.fingers.append(finger)
            collected.finger_sides.append(side)

    def _is_bare_text(self, token: Token) -> bool:
        """Whether a word after ``^``, ``_`` or ``-`` is text, as in ``d4^dolce``.

        LilyPond reads such a word as a string, or as the markup it names. A word that is a
        note name in any language, or a rest, stays what it was: the next note.
        """
        if token.text in self._markup_variables:
            return True
        if token.text in ("r", "R", "s", "q") or not token.text.isalpha():
            return False
        return not any(note_name(token.text, language) for language in LANGUAGES)

    def _directed_command(
        self, name: str, collected: MarkCollector, below: bool, neutral: bool = False
    ) -> None:
        """A command after ``-``, ``^`` or ``_``: a markup, a kept text or a mark."""
        if name == "tweak" and (offset := self._offset_tweak()) is not None:
            self._directed_tweak(offset, collected, below, neutral)
        elif name == "markup":
            self._take()
            collected.markup(self._read_markup(), below, neutral)
        elif name in self._markup_variables:
            self._take()
            collected.markup(self._markup_variables[name], below, neutral)
        elif name in self._strings:  # words kept in a variable: -\retenir
            self._take()
            collected.texts.append(TextMark(self._strings[name], below, neutral=neutral))
        elif self._own_command(name, collected):
            return
        elif name in FUNCTIONS and name not in ("tweak", "tag"):
            self._mark_function(name, collected, "-" if neutral else "_" if below else "^")
        else:
            self._directed_mark_command(name, collected, below, neutral)

    def _mark_function(self, name: str, collected: MarkCollector, side: str = "") -> None:
        r"""A function that makes a mark, or that has one after it: ``-\parenthesize -.``.

        ``side`` is the direction it is written after, empty for none.
        """
        start = self._take().start
        if name == "finger":
            self._finger_text(collected, side or "-")
            return
        followed = self._skip_before_music(name)
        self._kept(name, start)
        token = self._peek()
        if not followed or token is None:
            return
        if side and (token.kind is TokenKind.COMMAND or token.text in SHORTHANDS):
            self._directed_mark(collected, side)
        else:
            self._mark(collected)

    def _finger_text(self, collected: MarkCollector, side: str) -> None:
        r"""``\finger "5-4"``: a fingering written as words, on the side the direction says."""
        neutral, below = side == "-", side != "^"
        if self._at(TokenKind.STRING):
            words = unquoted(self._take().text).strip()
            if words:
                collected.fingered((words,), below, neutral)
        elif self._at(TokenKind.NUMBER):
            self._directed_finger(collected, side)
        elif self._at_command("markup"):
            self._take()
            collected.markup(self._read_markup(), below, neutral)

    def _directed_tweak(
        self, offset: tuple[float, float], collected: MarkCollector, below: bool, neutral: bool
    ) -> None:
        r"""A ``\tweak`` after a direction: the move it makes, then the command it stands before."""
        token = self._peek()
        kind = self._tweaked_kind()
        if token is not None and token.text[1:] in OPEN_TIES:
            collected.tie_shift = offset
        elif kind:
            collected.offsets.append((kind, *offset))
        else:
            collected.dynamic_shift = offset
        if token is None:
            return
        if token.kind is TokenKind.COMMAND:
            self._directed_command(token.text[1:], collected, below, neutral)
        elif kind and token.text == "-" and not neutral:  # _\tweak … ->: its side is the first
            self._take()
            self._directed_mark(collected, "_" if below else "^")

    def _directed_mark_command(
        self, name: str, collected: MarkCollector, below: bool, neutral: bool
    ) -> None:
        r"""A dynamic, a hairpin or another mark after a direction, on the side it names."""
        before = collected.hairpin_start
        if self._command_mark(name, collected) and name in DYNAMICS:
            collected.dynamic_above = not below  # ^\mf: over the staff
        if collected.hairpin_start != before and not neutral:
            collected.hairpin_side = -1 if below else 1

    def _own_command(self, name: str, collected: MarkCollector) -> bool:
        r"""Take a function or a text variable the file defines, written after a direction."""
        if name in self._defined:
            start = self._take().start  # a function of the file's own: ^\mn "words"
            self._take_arguments(name, collected)
            self._kept(name, start)
        elif name in self._variables:
            self._take()  # a text kept in a variable, such as  ^\pedalMark
        else:
            return False
        return True

    def _tweaked_kind(self) -> str:
        r"""The LilyPond object the ``\tweak`` just read is for, from what it stands before.

        A fingering digit or an articulation, each by its own name (``Fingering.3``), words, or
        a hairpin written as words; empty for a dynamic, a tie or anything else, whose moves
        have fields of their own.
        """
        after = (t for t in self._tokens[self._index :] if t.kind is not TokenKind.SPACE)
        token = next(after, None)
        if token is not None and token.kind is TokenKind.DIRECTION:
            token = next(after, None)
            if token is not None and token.text in SHORTHANDS:
                return f"Script.{SHORTHANDS[token.text]}"
        if token is None:
            return ""
        name = token.text[1:]
        if token.kind is TokenKind.NUMBER:
            return f"Fingering.{token.text}"
        if token.kind is TokenKind.COMMAND and name in ARTICULATIONS:
            return f"Script.{name}"
        if token.kind is TokenKind.STRING or name == "markup" or name in self._markup_variables:
            return "TextScript"
        if token.kind is TokenKind.COMMAND and name in HAIRPINS and HAIRPINS[name][1]:
            return "DynamicTextSpanner"
        return ""

    def _offset_tweak(self) -> tuple[float, float] | None:
        r"""Read ``\tweak extra-offset #'(x . y)`` as a move right and down.

        ``X-offset`` and ``Y-offset`` with one number move along one way. None, with nothing
        read, for a tweak of anything else.
        """
        start = self._index
        self._take()
        first = self._index
        self._skip_path()
        path = "".join(token.text for token in self._tokens[first : self._index]).strip()
        value = self._index
        self._skip_argument()
        written = "".join(token.text for token in self._tokens[value : self._index])
        pair = _PAIR.search(written)
        single = _NUMBER.search(written)
        if path in ("X-offset", "Y-offset") and single is not None:
            moved = float(single[0])
            return (moved, 0.0) if path == "X-offset" else (0.0, 0.0 - moved)
        if path != "extra-offset" or pair is None:
            self._index = start
            return None
        return float(pair[1]), 0.0 - float(pair[2])  # LilyPond counts upwards

    def _read_markup(self) -> MarkupRead:
        r"""Read what follows ``\markup``: the dynamic in it, and its words."""
        dynamic = self._markup_command_string("dynamic")
        start = self._index
        found = self._markup_words() or MarkupText("")
        end = self._index
        signs = self._signs_between(start, end)
        fingers = self._finger_rows(start, end)
        written = "".join(token.text for token in self._tokens[start:end])
        moved = _TRANSLATE.search(written)
        if moved is not None:  # LilyPond's y goes up, the page's down
            found = replace(found, shift=(float(moved[1]), -float(moved[2])))
        if _NO_ROOM.search(written):
            found = replace(found, hangs=True)
        lines = self._column_lines(start, end)
        if len(lines) > 1:
            text = "\n".join(line.text for line in lines)
            found = replace(found, text=text, align=lines[0].align)
        return MarkupRead(dynamic, found, signs, fingers, self._marks_between(start, end))

    def _marks_between(self, start: int, end: int) -> tuple[str, ...]:
        r"""The articulations a markup draws with ``\musicglyph "scripts.trill"``, in order."""
        tokens = [t for t in self._tokens[start:end] if t.kind is not TokenKind.SPACE]
        found = (
            script(unquoted(following.text.lstrip("#")))
            for token, following in pairwise(tokens)
            if token.text == "\\musicglyph"
        )
        return tuple(name for name in found if name is not None)

    def _signs_between(self, start: int, end: int) -> tuple[str, ...]:
        r"""The turn and accidentals a markup stacks, top to bottom: ``\flat``, ``\musicglyph``."""
        found: list[str] = []
        tokens = [t for t in self._tokens[start:end] if t.kind is not TokenKind.SPACE]
        for index, token in enumerate(tokens):
            if token.kind is not TokenKind.COMMAND:
                continue
            name = token.text[1:]
            if name in _SIGN_COMMANDS:
                found.append(_SIGN_COMMANDS[name])
            elif name == "musicglyph" and index + 1 < len(tokens):
                glyph = _SIGN_GLYPHS.get(unquoted(tokens[index + 1].text.lstrip("#")))
                if glyph:
                    found.append(glyph)
        return tuple(found)

    def _is_mark_command(self, token: Token) -> bool:
        r"""Whether a token is a mark written as a command: ``\sustainOff``, ``\p``, ``\accent``."""
        name = token.text[1:]
        return token.kind is TokenKind.COMMAND and (
            name in _MARKS_ALONE or name in self._mark_variables or name in self._hand_fingers
        )

    def _take_arguments(self, name: str, collected: MarkCollector) -> None:
        r"""The arguments of a call of a function of the file's own, as its signature says.

        A signature not known, or a word as its first argument, takes the plain strings that
        follow. An argument that is music stands for a mark: the ``\4`` of ``-\strXY #'(0 . 1) \4``.
        """
        signature = self._signatures.get(name)
        if signature is None:
            while self._at(TokenKind.STRING):
                self._take()
            return
        for predicate in signature:
            if self._accept(TokenKind.STRING) or self._accept(TokenKind.SCHEME):
                continue
            if predicate.startswith(("ly:music", "string-or-music", "post-event")):
                self._mark(collected)

    def _unshown_fingering(self, name: str) -> None:
        r"""A string number (``c\3``) or a right-hand finger (``\rightHandFinger #1``): taken.

        Neither is drawn yet, so the first of each kind in a file is reported as kept.
        """
        start = self._take().start
        if name in self._hand_fingers:
            if self._at(TokenKind.SCHEME) or self._at(TokenKind.NUMBER):
                self._take()
            name = "rightHandFinger"
        else:
            name = "string number"
        if name not in self._noted:
            self._noted.add(name)
            self._kept(name, start)

    def _tagged_mark(self, collected: MarkCollector) -> bool:
        r"""``-\tag #'midi \p``: the mark, unless the file removes that tag from its pages.

        False, with nothing read, for ``c'4 \tag #'midi d'``: the tag is the next note's.
        """
        first = self._index
        self._take()
        tags = self._names_given()
        if self._mark(MarkCollector() if tags & self._removed_tags else collected):
            return True
        self._index = first
        return False

    def _command_mark(self, name: str, collected: MarkCollector) -> bool:
        if name in self._mark_variables:
            collected.merge(self._mark_variables[name])
        elif name == "tweak" and not self._in_chord:
            start = self._take().start
            self._skip_tweak()
            self._kept("tweak", start)
            return True
        elif name in MARK_FUNCTIONS and name not in self._defined:
            self._mark_function(name, collected)
            return True
        elif name.isdigit() or name in self._hand_fingers:
            self._unshown_fingering(name)
            return True
        elif name == "=":  # \=1( names one slur of several: which one is not followed
            self._take()
            self._skip_value()
            if self._peek() is not None:
                self._mark(collected)
            return True
        elif name == "tag":
            return self._tagged_mark(collected)
        elif name in _MARK_COMMANDS:
            _MARK_COMMANDS[name](collected, name)
        else:
            return False
        self._take()
        return True
