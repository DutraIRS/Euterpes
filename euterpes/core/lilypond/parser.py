"""A tolerant parser for the part of LilyPond the program understands.

It never raises. What it cannot make sense of becomes a diagnostic, and reading goes on after
the token that confused it. What LilyPond fixes while reading is fixed here too: the note-name
language, the duration a note inherits from the note before it, and the value of variables,
which must be defined before they are used. The result is one tree of music: the first score
of the file.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from fractions import Fraction

from euterpes.core.duration import Duration
from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.names import DUTCH, language_named, language_of_include, note_name
from euterpes.core.lilypond.syntax import (
    BarCheckNode,
    BarNode,
    ChangeNode,
    ClefNode,
    ContextNode,
    Diagnostic,
    GraceNode,
    KeyNode,
    LyricsNode,
    LyricToken,
    Marks,
    ModeNode,
    Node,
    NoteNode,
    OctaveCheckNode,
    OttavaNode,
    PartialNode,
    PitchMode,
    PitchSyntax,
    RepeatNode,
    RestNode,
    SequentialNode,
    Severity,
    SimultaneousNode,
    StemNode,
    TempoNode,
    TimeNode,
    TransposeNode,
    TranspositionNode,
    TupletNode,
    VoiceNumberNode,
)
from euterpes.core.model import (
    Barline,
    BeamMark,
    Clef,
    EventKind,
    Paragraph,
    Span,
    TextMark,
    TimeSignature,
)
from euterpes.core.text import N_

DEFINED_FUNCTION = re.compile(r"\(define-(?:void|music)-function\s+([A-Za-z][\w-]*)")
r"""The old spelling of a function definition, its name inside: ``#(define-void-function f ...``."""

FUNCTION_BODY = re.compile(r"\(define-(?:void|music)-function\b")
r"""Whether a Scheme value defines a no-op function: ``name = #(define-void-function ...``."""

INSTRUMENT_NAME = re.compile(r'instrumentName=#?"((?:[^"\\]|\\.)*)"')
r"""``instrumentName = "Violin"`` in a ``\with``, as its tokens read joined together."""

MIDI_INSTRUMENT = re.compile(r'midiInstrument=#?"((?:[^"\\]|\\.)*)"')
r"""``midiInstrument = "violin"`` in a ``\with``, as its tokens read joined together."""

STAFF_CONTEXTS = frozenset({"Staff", "RhythmicStaff", "TabStaff", "DrumStaff"})
GROUP_CONTEXTS = frozenset({"PianoStaff", "GrandStaff", "StaffGroup", "ChoirStaff"})
MUSIC_CONTEXTS = STAFF_CONTEXTS | GROUP_CONTEXTS | {"Voice", "Score", "CueVoice"}

CLEFS = {
    "treble": Clef.TREBLE,
    "violin": Clef.TREBLE,
    "G": Clef.TREBLE,
    "bass": Clef.BASS,
    "F": Clef.BASS,
    "alto": Clef.ALTO,
    "C": Clef.ALTO,
    "tenor": Clef.TENOR,
    "treble_8": Clef.TREBLE_8VB,
    "G_8": Clef.TREBLE_8VB,
}
BARLINES = {
    "|": Barline.NORMAL,
    "||": Barline.DOUBLE,
    "|.": Barline.FINAL,
    ".|:": Barline.REPEAT_START,
    ":|.": Barline.REPEAT_END,
    ":|.|:": Barline.REPEAT_END_START,
    ":..:": Barline.REPEAT_END_START,
    ":|.:": Barline.REPEAT_END_START,
    "": Barline.INVISIBLE,
}
DYNAMICS = frozenset(
    {"ppppp", "pppp", "ppp", "pp", "p", "mp", "mf", "f", "ff", "fff", "ffff", "fffff"}
    | {"fp", "sf", "sff", "sp", "spp", "sfz", "rfz", "fz", "sfp"}
)
ARTICULATIONS = frozenset(
    {"staccato", "staccatissimo", "accent", "marcato", "tenuto", "portato", "fermata"}
    | {"shortfermata", "longfermata", "verylongfermata", "trill", "prall", "mordent", "turn"}
    | {"stopped", "open", "upbow", "downbow", "flageolet", "espressivo", "snappizzicato"}
    | {"prallprall", "prallmordent", "upprall", "downprall", "upmordent", "downmordent"}
    | {"pralldown", "prallup", "lineprall", "reverseturn", "slashturn", "haydnturn"}
    | {"halfopen", "lheel", "rheel", "ltoe", "rtoe", "thumb", "veryshortfermata"}
    | {"henzeshortfermata", "henzelongfermata", "signumcongruentiae", "accentus", "ictus"}
    | {"arpeggio"}
    # Written straight after a note, as the palette writes them, they belong to that note.
    | {"breathe", "segno", "coda"}
)
SHORTHANDS = {
    ".": "staccato",
    ">": "accent",
    "-": "tenuto",
    "^": "marcato",
    "_": "portato",
    "!": "staccatissimo",
    "+": "stopped",
}
PEDALS = {
    "sustainOn": "down",
    "sustainOff": "up",
    "sostenutoOn": "sostenuto down",
    "sostenutoOff": "sostenuto up",
    "unaCorda": "una corda",
    "treCorde": "tre corde",
}
TRILL_SPANS = {"startTrillSpan": "start", "stopTrillSpan": "stop"}
HAIRPINS = {
    **{sign: (sign, False) for sign in ("<", ">", "!")},
    **{"cr": ("<", False), "decr": (">", False), "endcr": ("!", False)},
    **{"enddecr": ("!", False), "endcresc": ("!", False), "enddim": ("!", False)},
    **{"cresc": ("<", True), "decresc": (">", True), "dim": (">", True)},
}
r"""Each hairpin command: its sign, and whether it is written as words (``\\cresc``)."""
r"""A trill line begins at ``\startTrillSpan`` and ends at ``\stopTrillSpan``."""
r"""The sustain pedal marks read after a note: ``\sustainOn`` puts the pedal down."""
HARMLESS_AFTER_NOTE = frozenset(
    {"<", ">", "!", "[", "]", "glissando", "laissezVibrer", "repeatTie"}
    | {"startTrillSpan", "stopTrillSpan", "sustainOn", "sustainOff", "sostenutoOn"}
    | {"sostenutoOff", "unaCorda", "treCorde", "startTextSpan", "stopTextSpan"}
    | {"harmonic", "noBeam"}
    | {"startGroup", "stopGroup", "fermataMarkup", "melisma", "melismaEnd", "breathe"}
    | {"sustainUp", "sustainDown", "startTrillSpan", "stopTrillSpan", "~"}
)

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

NOTE_SIGNS = {"0": "𝅝", "1": "𝅗𝅥", "2": "♩", "3": "♪"}
"""The note of a metronome mark in a markup (``\\note-by-number #2``), by its duration log."""
LAYOUT_ONLY = frozenset(
    {"break", "pageBreak", "noBreak", "pageTurn", "noPageBreak", "noPageTurn", "breathe"}
    | {"slurUp", "slurDown", "slurNeutral", "tieUp"}
    | {"tieDown", "tieNeutral", "dynamicUp", "dynamicDown", "dynamicNeutral", "tupletUp"}
    | {"tupletDown", "tupletNeutral", "phrasingSlurUp", "phrasingSlurDown", "slurDashed"}
    | {"slurDotted", "slurSolid", "autoBeamOff", "autoBeamOn", "cadenzaOn", "cadenzaOff"}
    | {"numericTimeSignature", "defaultTimeSignature", "fine", "segno", "coda", "default"}
    | {"pointAndClickOff", "pointAndClickOn", "compressMMRests", "compressEmptyMeasures"}
    | {"expandEmptyMeasures", "shiftOn", "shiftOff", "shiftOnn", "shiftOnnn", "hideNotes"}
    | {"unHideNotes", "mergeDifferentlyHeadedOn", "mergeDifferentlyDottedOn", "once"}
    | {"temporary", "undo", "major", "minor", "sustainOn", "sustainOff", "arpeggio"}
    | {"crescTextCresc", "dimTextDim", "crescHairpin", "dimHairpin", "newSpacingSection"}
    | {"teeny", "tiny", "small", "normalsize", "large", "huge", "voiceNeutralStyle"}
    | {"textLengthOn", "textLengthOff", "showStaffSwitch", "hideStaffSwitch", "markLengthOn"}
)
KEPT_BLOCKS = frozenset(
    {"lyricmode", "lyrics", "addlyrics", "chordmode", "chords", "drummode", "drums"}
    | {"figuremode", "figures", "notemode", "markuplist"}
)
PATH_COMMANDS = frozenset({"override", "revert", "set", "unset", "omit", "hide"})
ONE_ARGUMENT = frozenset({"mark", "textMark", "sectionLabel", "jump", "tag", "barNumberCheck"})
PATH_ARGUMENT = frozenset({"accidentalStyle"})
VOICE_NUMBERS = {"oneVoice": 0, "voiceOne": 1, "voiceTwo": 2, "voiceThree": 3, "voiceFour": 4}
STEMS = {"stemUp": 1, "stemDown": -1, "stemNeutral": 0}
"""The commands that point the stems of the notes after them, and which way."""
MODES = frozenset(
    {"major", "minor", "ionian", "dorian", "phrygian", "lydian", "mixolydian", "aeolian"}
    | {"locrian"}
)
GRACES = frozenset({"grace", "acciaccatura", "appoggiatura", "slashedGrace"})
SLASHED_GRACES = frozenset({"acciaccatura", "slashedGrace"})
"""The grace kinds drawn with a slash through their stem."""
SILENT_BLOCKS = frozenset({"layout", "midi", "paper"})
LONG_DURATIONS = {"breve": -1, "longa": -2, "maxima": -3}
SHORTEST_VALUE = 128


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
    diagnostics: list[Diagnostic] = field(default_factory=list)
    paragraphs: list[Paragraph] = field(default_factory=list)
    """The ``\\markup`` blocks written outside the music, as words set under it."""
    tempo_shown: str = "all"
    """How tempo marks print: all, words, or none; see :attr:`Score.tempo_shown`."""
    remove_empty: str = ""
    r"""What a ``\layout`` asks of empty staves: nothing, ``empty`` (``\RemoveEmptyStaves``:
    hidden from the second line on while empty) or ``all`` (``\RemoveAllEmptyStaves``)."""
    paragraph_padding: float | None = None
    r"""``\paper``'s ``markup-markup-spacing`` padding, or None when it is not set."""
    language: str = DUTCH
    r"""The language the file names its notes in, as its last ``\language`` or include says."""


_PARAGRAPH_PADDING = re.compile(
    r"markup-markup-spacing(?:\.padding=#?|=#?'?\(.*?\(padding\.)(?P<value>-?\d+(?:\.\d+)?)"
)
"""``markup-markup-spacing.padding = #2`` or its padding in the alist form, tokens joined."""


@dataclass(frozen=True, slots=True)
class _ContextOptions:
    r"""What follows a context type before its music: ``= "name"`` and ``\with { }``.

    Attributes:
        name: The name given with ``=``, or empty.
        removal: Whether it hides while empty: ``""``, ``empty`` (``\RemoveEmptyStaves``:
            from the second line on) or ``all`` (``\RemoveAllEmptyStaves``, or ``\override
            VerticalAxisGroup.remove-first = ##t``: on the first line too).
        instrument: The ``instrumentName``, or empty.
        sound: The ``midiInstrument``, or empty.
    """

    name: str
    removal: str
    instrument: str
    sound: str


def _removal(words: str) -> str:
    r"""What a context's ``\with``, its tokens joined, asks of it while empty."""
    if "\\RemoveAllEmptyStaves" in words or "remove-first=##t" in words.replace(" ", ""):
        return "all"
    return "empty" if "\\RemoveEmptyStaves" in words else ""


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


def parse_tokens(tokens: Sequence[Token]) -> ParsedFile:
    """Parse the meaningful tokens of a file (no whitespace or comments)."""
    parser = _Parser(tokens)
    parser.parse_file()
    return parser.result


class _Parser:
    """The reader of one file. Its state is what LilyPond keeps while reading."""

    def __init__(self, tokens: Sequence[Token]) -> None:
        self._tokens = tuple(tokens)
        self._index = 0
        self._language = DUTCH
        self._inherited = Duration(2)
        self._variables: dict[str, Node | None] = {}
        self._mark_variables: dict[str, _MarkCollector] = {}
        self._duration_at = 0
        self._score_header: dict[str, str] = {}
        self._defined = {
            match.group(1)
            for token in self._tokens
            if token.kind is TokenKind.SCHEME
            for match in DEFINED_FUNCTION.finditer(token.text)
        }
        """The no-op functions the file defines for itself (ADR 10): called, kept, ignored."""
        self.result = ParsedFile()

    # Reading tokens ------------------------------------------------------------------------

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

    def _report(self, severity: Severity, message: str, span: Span, **values: str) -> None:
        self.result.diagnostics.append(Diagnostic(severity, message, tuple(values.items()), span))

    def _unexpected(self) -> None:
        token = self._take()
        self._report(Severity.ERROR, N_("Unexpected {text}"), token.span, text=token.text)

    # The file ------------------------------------------------------------------------------

    def parse_file(self) -> None:
        """Read the whole file: settings, variables and scores."""
        while self._peek() is not None:
            self._top_level_item()
        self.result.header.update(self._score_header)
        self.result.language = self._language

    def _top_level_item(self) -> None:
        token = self._peek()
        assert token is not None
        if token.kind is TokenKind.WORD and self._word_assigns():
            self._assignment()
        elif token.kind is TokenKind.COMMAND and token.text[1:] in _FILE_COMMANDS:
            _FILE_COMMANDS[token.text[1:]](self)
        else:
            start = token.start
            music = self._music()
            if music is not None:
                self._offer_score(music, self._end(start))

    def _offer_score(self, music: Node, span: Span) -> None:
        if self.result.music is None:
            self.result.music = music
        else:
            self._report(Severity.INFO, N_("Only the first score is shown; this one is kept"), span)

    def _word_assigns(self) -> bool:
        """Whether the word ahead starts an assignment: ``name =``, hyphens included."""
        ahead = 1
        while (
            (dash := self._peek(ahead)) is not None
            and dash.text == "-"
            and (word := self._peek(ahead + 1)) is not None
            and word.kind is TokenKind.WORD
            and dash.start == self._peek(ahead - 1).end
            and word.start == dash.end
        ):
            ahead += 2
        following = self._peek(ahead)
        return following is not None and following.text == "="

    def _assignment(self) -> None:
        start = self._peek()
        assert start is not None
        name = self._joined_word()
        assert name is not None
        self._take()  # '='
        token = self._peek()
        if token is None:
            self._report(Severity.ERROR, N_("{name} is given no value"), start.span, name=name)
            return
        if token.kind is TokenKind.DIRECTION:
            collected = _MarkCollector()
            while self._peek() is not None and self._mark(collected):
                pass
            self._mark_variables[name] = collected
        elif token.kind in (TokenKind.STRING, TokenKind.SCHEME, TokenKind.NUMBER):
            self._take()
            if token.kind is TokenKind.SCHEME and FUNCTION_BODY.search(token.text):
                self._defined.add(name)  # a no-op function Euterpes must keep, not run
            self._variables[name] = None
        elif self._at_command("markup"):
            self._take()
            self._skip_markup()
            self._variables[name] = None
        else:
            self._variables[name] = self._music()

    def _version(self) -> None:
        self._take()
        self._accept(TokenKind.STRING)

    def _language_command(self) -> None:
        command = self._take()
        token = self._accept(TokenKind.STRING)
        language = language_named(token.text.strip('"')) if token else None
        if language is None:
            message = N_("This note-name language is not understood; reading Dutch names")
            self._report(Severity.WARNING, message, self._end(command.start))
        self._language = language or DUTCH

    def _parallel_music(self) -> None:
        r"""``\parallelMusic #'(a b) { ... }``: bars dealt in turn to the named variables."""
        start = self._take().start
        token = self._accept(TokenKind.SCHEME)
        names = re.findall(r"[A-Za-z]+", token.text[2:]) if token else []
        music = self._music()
        if not names or not isinstance(music, SequentialNode):
            message = N_("\\parallelMusic needs a list of names and music in braces")
            self._report(Severity.ERROR, message, self._end(start))
            return
        segments: list[list[Node]] = [[]]
        for item in music.items:
            segments[-1].append(item)
            if isinstance(item, BarCheckNode):
                segments.append([])
        for index, name in enumerate(names):
            dealt = [item for segment in segments[index :: len(names)] for item in segment]
            self._variables[name] = SequentialNode(music.span, tuple(dealt))

    def _include(self) -> None:
        r"""``\include``: a note-name language such as ``"english.ly"``, or a file kept as is."""
        start = self._take().start
        token = self._accept(TokenKind.STRING)
        language = language_of_include(token.text.strip('"')) if token else None
        if language is not None:
            self._language = language
        else:
            self._kept("include", start)

    def _header(self, into: dict[str, str] | None = None) -> None:
        self._take()
        target = self.result.header if into is None else into
        if not self._accept(TokenKind.OPEN_BRACE):
            return
        while self._peek() is not None and not self._accept(TokenKind.CLOSE_BRACE):
            self._header_field(target)

    def _header_field(self, target: dict[str, str]) -> None:
        name = self._joined_word()
        if name is None or not self._accept(TokenKind.PUNCTUATION, "="):
            self._unexpected()
            return
        value = self._accept(TokenKind.STRING)
        if value is not None:
            target[name] = value.text[1:-1]
        elif self._at_command("markup"):
            self._take()
            start = self._index
            self._skip_markup()
            end = self._index
            image = _image_of(self._tokens[start:end])
            if image:
                target[IMAGE_FIELD + name] = image
            self._index = start  # read it again for its words: "Seikilos" under a picture
            found = self._markup_words()
            self._index = end
            if found is not None:
                target[name] = found[0]
        elif self._peek() is not None:
            self._take()

    def _joined_word(self) -> str | None:
        r"""A word with its hyphenated parts joined: ``euterpes-source``; None without a word."""
        token = self._accept(TokenKind.WORD)
        if token is None:
            return None
        parts = [token.text]
        end = token.end
        while True:
            dash, word = self._peek(), self._peek(1)
            if dash is None or word is None or dash.start != end or dash.text != "-":
                break
            if word.kind is not TokenKind.WORD or word.start != dash.end:
                break
            self._take()
            self._take()
            parts.append(word.text)
            end = word.end
        return "-".join(parts)

    def _silent_block(self) -> None:
        self._take()
        start = self._index
        self._skip_block()
        commands = {token.text for token in self._tokens[start : self._index]}
        words = "".join(token.text for token in self._tokens[start : self._index])
        padding = _PARAGRAPH_PADDING.search(words.replace(" ", ""))
        if padding is not None:
            self.result.paragraph_padding = float(padding["value"])
        if "\\RemoveAllEmptyStaves" in commands:
            self.result.remove_empty = "all"
        elif "\\RemoveEmptyStaves" in commands and not self.result.remove_empty:
            self.result.remove_empty = "empty"

    def _score(self) -> None:
        start = self._take().start
        if not self._accept(TokenKind.OPEN_BRACE):
            self._report(Severity.ERROR, N_("A score needs braces"), self._end(start))
            return
        music: Node | None = None
        while self._peek() is not None and not self._accept(TokenKind.CLOSE_BRACE):
            if self._at_command("header"):
                self._header(self._score_header if self.result.music is None else {})
            elif self._at_command(*SILENT_BLOCKS):
                self._silent_block()
            else:
                found = self._music()
                music = music or found
        if music is not None:
            self._offer_score(music, self._end(start))

    def _book(self) -> None:
        self._take()
        if self._accept(TokenKind.OPEN_BRACE):
            while self._peek() is not None and not self._accept(TokenKind.CLOSE_BRACE):
                self._top_level_item()

    def _kept_markup(self) -> None:
        r"""A ``\markup`` outside the music: words set under it, a link kept with them."""
        start = self._take().start
        first = self._index
        self._skip_markup()
        end = self._index
        tokens = self._tokens[first:end]
        self._index = first
        found = self._markup_words()
        self._index = end
        if found is None:
            self._kept("markup", start)
            return
        names = {t.text for t in tokens if t.kind is TokenKind.COMMAND}
        centred = bool(names & {"\\fill", "\\center", "\\centre"})
        text, italic, bold, _boxed = found
        lines = self._column_lines(first, end)
        if lines:
            text = "\n".join(line[0] for line in lines)
        styles = tuple((line[1], line[2]) for line in lines)
        justified = "\\justify" in names
        self.result.paragraphs.append(
            Paragraph(text, italic, bold, centred, _url_of(tokens), justified, styles)
        )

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

    # Music ---------------------------------------------------------------------------------

    def _music(self) -> Node | None:
        """One music expression, or None after reporting or skipping what is not music.

        Always takes at least one token, so loops over it always end.
        """
        token = self._peek()
        assert token is not None
        handler = _MUSIC_BY_KIND.get(token.kind)
        if handler is not None:
            music = handler(self)
            # ``music \addlyrics { ... }`` is one expression: the lyrics go with that music.
            while music is not None and self._at_command("addlyrics"):
                lyrics = self._addlyrics()
                assert lyrics is not None
                music = SequentialNode(Span(music.span.start, lyrics.span.end), (music, lyrics))
            return music
        if token.kind is TokenKind.SCHEME:
            self._take()
            self._kept("Scheme", token.start)
            return None
        self._unexpected()
        return None

    def _sequential(self) -> Node:
        start = self._take().start
        items = self._items_until(TokenKind.CLOSE_BRACE)
        if not self._accept(TokenKind.CLOSE_BRACE):
            self._report(Severity.ERROR, N_("A brace is not closed"), Span(start, start + 1))
        return SequentialNode(self._end(start), tuple(items))

    def _items_until(self, closer: TokenKind) -> list[Node]:
        items: list[Node] = []
        while self._peek() is not None and not self._at(closer):
            item = self._music()
            if item is not None:
                items.append(item)
        return items

    def _simultaneous(self) -> Node:
        start = self._take().start
        groups: list[list[Node]] = [[]]
        while self._peek() is not None and not self._at(TokenKind.CLOSE_SIMULTANEOUS):
            if self._at_command("\\"):
                self._take()
                groups.append([])
                continue
            item = self._music()
            if item is not None:
                groups[-1].append(item)
        if not self._accept(TokenKind.CLOSE_SIMULTANEOUS):
            self._report(Severity.ERROR, N_("A << is not closed"), Span(start, start + 2))
        return SimultaneousNode(self._end(start), tuple(tuple(group) for group in groups))

    def _bar_check(self) -> Node:
        return BarCheckNode(self._take().span)

    def _word(self) -> Node | None:
        token = self._peek()
        assert token is not None
        if token.text in ("r", "R", "s"):
            return self._rest(_REST_KINDS[token.text])
        if token.text == "q":
            return self._chord_repeat()
        if note_name(token.text, self._language) is not None:
            return self._note()
        self._take()
        self._report(Severity.ERROR, N_("{word} is not a note name"), token.span, word=token.text)
        return None

    def _note(self) -> Node:
        start = self._index
        pitch = self._pitch()
        assert pitch is not None
        duration, written = self._duration_or_inherited()
        marks, tie, rest = self._marks()
        return NoteNode(
            self._end(self._tokens[start].start),
            (pitch,),
            False,
            duration,
            written,
            tie,
            marks,
            rest,
            language=self._language,
            duration_at=self._duration_at,
        )

    def _chord(self) -> Node:
        start = self._take().start
        pitches: list[PitchSyntax] = []
        while self._peek() is not None and not self._at(TokenKind.CLOSE_CHORD):
            pitch = self._pitch()
            if pitch is None:
                self._unexpected()
                continue
            _marks, tie, _rest = self._marks()  # a chord note may carry a tie or an articulation
            pitches.append(replace(pitch, tie=True) if tie else pitch)
        if not self._accept(TokenKind.CLOSE_CHORD):
            self._report(Severity.ERROR, N_("A chord is not closed"), Span(start, start + 1))
        duration, written = self._duration_or_inherited()
        marks, tie, _rest = self._marks()
        span = self._end(start)
        return NoteNode(
            span,
            tuple(pitches),
            True,
            duration,
            written,
            tie,
            marks,
            language=self._language,
            duration_at=self._duration_at,
        )

    def _chord_repeat(self) -> Node:
        start = self._take().start
        duration, written = self._duration_or_inherited()
        marks, tie, _rest = self._marks()
        span = self._end(start)
        return NoteNode(
            span,
            (),
            True,
            duration,
            written,
            tie,
            marks,
            repeat=True,
            language=self._language,
            duration_at=self._duration_at,
        )

    def _rest(self, kind: EventKind) -> Node:
        start = self._take().start
        duration, written = self._duration_or_inherited()
        marks, _tie, _rest = self._marks()
        return RestNode(
            self._end(start), kind, duration, written, marks, self._language, self._duration_at
        )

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

    def _marks(self) -> tuple[Marks, bool, bool]:
        """What is written after a note: articulations, slurs, beams, a dynamic, a tie."""
        collected = _MarkCollector()
        while self._peek() is not None and self._mark(collected):
            pass
        return collected.marks(), collected.tie, collected.rest

    def _mark(self, collected: _MarkCollector) -> bool:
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
            self._directed_mark(collected, below=token.text == "_")
            return True
        if token.kind is TokenKind.COMMAND:
            return self._command_mark(token.text[1:], collected)
        return False

    def _directed_mark(self, collected: _MarkCollector, below: bool = False) -> None:
        """What follows ``-``, ``^`` or ``_``: an articulation, a fingering, a text."""
        token = self._peek()
        if token is None:
            return
        if token.text in SHORTHANDS:
            self._take()
            collected.articulations.append(SHORTHANDS[token.text])
        elif token.kind is TokenKind.STRING:
            self._take()
            words = _unquoted(token.text)
            if words.strip():
                collected.texts.append(TextMark(words, below))
        elif token.kind is TokenKind.NUMBER:
            self._take()
        elif token.kind is TokenKind.COMMAND:
            self._directed_command(token.text[1:], collected, below)

    def _directed_command(self, name: str, collected: _MarkCollector, below: bool) -> None:
        """A command after ``-``, ``^`` or ``_``: a markup, a kept text or a mark."""
        if name == "markup":
            self._take()
            found = self._markup_words()
            if found is not None:
                words, italic, bold, boxed = found
                collected.texts.append(TextMark(words, below, italic, bold, boxed))
        elif name in self._variables:
            self._take()  # a text kept in a variable, such as  ^\pedalMark
        else:
            self._command_mark(name, collected)

    def _command_mark(self, name: str, collected: _MarkCollector) -> bool:
        if name in self._mark_variables:
            collected.merge(self._mark_variables[name])
        elif name == "tweak":
            start = self._take().start
            self._skip_tweak()
            self._kept("tweak", start)
            return True
        elif name in _MARK_COMMANDS:
            _MARK_COMMANDS[name](collected, name)
        else:
            return False
        self._take()
        return True

    # Commands ------------------------------------------------------------------------------

    def _command(self) -> Node | None:
        token = self._peek()
        assert token is not None
        base = token.text[1:]
        handler = _MUSIC_COMMANDS.get(base)
        if handler is not None:
            return handler(self)
        name = self._joined_command()
        if name in self._defined:
            start = token.start
            self._take_command()
            while self._at(TokenKind.STRING):
                self._take()  # the call's plain-string arguments (ADR 10); music reads on
            self._kept(name, start)
            return None
        if name in self._variables:
            self._take_command()
            return self._variables[name]
        if base in VOICE_NUMBERS:
            return VoiceNumberNode(self._take().span, VOICE_NUMBERS[base])
        if base in STEMS:
            return StemNode(self._take().span, STEMS[base])
        if base in GRACES:
            return self._grace(base in SLASHED_GRACES)
        if base == "ottava":
            return self._ottava()
        self._other_command(name)
        return None

    def _joined_command(self) -> str:
        r"""The name of the command ahead, its hyphenated parts joined: ``euterpes-note``."""
        token = self._peek()
        assert token is not None
        name, end, ahead = token.text[1:], token.end, 1
        while True:
            dash, word = self._peek(ahead), self._peek(ahead + 1)
            if dash is None or word is None or dash.start != end or dash.text != "-":
                return name
            if word.kind is not TokenKind.WORD or word.start != dash.end:
                return name
            name, end, ahead = f"{name}-{word.text}", word.end, ahead + 2

    def _take_command(self) -> None:
        r"""Take the command ahead and its hyphenated parts (see :meth:`_joined_command`)."""
        token = self._take()
        end = token.end
        while True:
            dash, word = self._peek(), self._peek(1)
            if dash is None or word is None or dash.start != end or dash.text != "-":
                return
            if word.kind is not TokenKind.WORD or word.start != dash.end:
                return
            self._take()
            self._take()
            end = word.end

    def _other_command(self, name: str) -> None:
        token = self._peek()
        assert token is not None
        start = token.start
        self._take_command()
        if name in LAYOUT_ONLY:
            return
        if self._skip_arguments(name):
            self._kept(name, start)
        elif name == "\\":
            self._report(
                Severity.ERROR, N_("\\\\ separates voices only inside << >>"), self._end(start)
            )
        else:
            message = N_("Unknown command \\{name}, read as taking no arguments")
            self._report(Severity.INFO, message, self._end(start), name=name)

    def _skip_arguments(self, name: str) -> bool:
        """Skip what a command that is only kept takes. False for a command not known."""
        if name in KEPT_BLOCKS:
            self._skip_block()
        elif name == "lyricsto":
            self._accept(TokenKind.STRING) or self._accept(TokenKind.WORD)
            self._skip_block()
        elif name in PATH_COMMANDS:
            self._skip_path_and_value(assigns=name in ("override", "set"), command=name)
        elif name in ONE_ARGUMENT:
            self._skip_argument()
        elif name in PATH_ARGUMENT:
            self._skip_path()
        elif name in _SKIPPERS:
            _SKIPPERS[name](self)
        else:
            return False
        return True

    def _ottava(self) -> Node:
        r"""``\ottava #1``: how many octaves lower the notes after it are printed."""
        start = self._take().start
        shift = 0
        token = self._accept(TokenKind.SCHEME) or self._accept(TokenKind.NUMBER)
        if token is not None:
            number = token.text.lstrip("#")
            shift = int(number) if number.lstrip("-").isdigit() else 0
        return OttavaNode(self._end(start), max(-2, min(shift, 2)))

    def _relative(self) -> Node:
        start = self._take().start
        pitch = self._pitch()
        body = self._body()
        return ModeNode(self._end(start), PitchMode.RELATIVE, pitch, body)

    def _fixed(self) -> Node:
        start = self._take().start
        pitch = self._pitch()
        if pitch is None:
            self._report(Severity.ERROR, N_("\\fixed needs a pitch"), self._end(start))
        return ModeNode(self._end(start), PitchMode.FIXED, pitch, self._body())

    def _absolute(self) -> Node:
        start = self._take().start
        return ModeNode(self._end(start), PitchMode.ABSOLUTE, None, self._body())

    def _transpose(self) -> Node | None:
        start = self._take().start
        origin, target = self._pitch(), self._pitch()
        body = self._body()
        if origin is None or target is None:
            self._report(Severity.ERROR, N_("\\transpose needs two pitches"), self._end(start))
            return body
        return TransposeNode(self._end(start), origin, target, body)

    def _body(self) -> Node | None:
        """The music a command applies to, or None at the end of the file."""
        return self._music() if self._peek() is not None else None

    def _context(self) -> Node | None:
        start = self._take().start
        kind = self._accept(TokenKind.WORD)
        if kind is None:
            self._report(Severity.ERROR, N_("A context type is missing"), self._end(start))
            return None
        options = self._context_options()
        if kind.text in MUSIC_CONTEXTS:
            body = self._body()
            return ContextNode(
                self._end(start),
                kind.text,
                options.name,
                body,
                options.removal,
                options.instrument,
                options.sound,
            )
        if kind.text == "Lyrics":
            return self._lyrics_context(start)
        self._skip_foreign_body()
        self._kept(kind.text, start)
        return None

    # Lyrics --------------------------------------------------------------------------------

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
        voice = target.text.strip('"') if target is not None else ""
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
            self._accept(TokenKind.NUMBER)
            return [LyricToken("skip", "", token.span)]
        if name in PATH_COMMANDS:
            self._skip_path_and_value(assigns=name in ("override", "set"))
        elif name == "markup":
            self._skip_markup()
        return []

    def _octave_check(self) -> Node | None:
        start = self._take().start
        pitch = self._pitch()
        if pitch is None:
            self._report(Severity.ERROR, N_("\\octaveCheck needs a pitch"), self._end(start))
            return None
        return OctaveCheckNode(self._end(start), pitch)

    def _change(self) -> Node | None:
        start = self._take().start
        kind = self._accept(TokenKind.WORD)
        name = self._context_name() if kind is not None else ""
        if kind is None or not name:
            message = N_("\\change needs a staff and its name")
            self._report(Severity.ERROR, message, self._end(start))
            return None
        return ChangeNode(self._end(start), kind.text, name)

    def _skip_foreign_body(self) -> None:
        """Skip what a lyrics, chord-name or other context holds: a command and its block."""
        if self._at(TokenKind.COMMAND):
            self._take()
            if not self._accept(TokenKind.STRING):
                self._accept(TokenKind.WORD)
        self._skip_block()

    def _context_name(self) -> str:
        r"""The optional ``= "name"`` and ``\with { }`` after a context type, in either order."""
        return self._context_options().name

    def _context_options(self) -> _ContextOptions:
        r"""The context's name, and what its ``\with`` asks of it."""
        name = removal = instrument = sound = ""
        for _ in range(2):
            if self._accept(TokenKind.PUNCTUATION, "="):
                token = self._accept(TokenKind.STRING) or self._accept(TokenKind.WORD)
                name = token.text.strip('"') if token else ""
            elif self._at_command("with"):
                self._take()
                start = self._index
                self._skip_block()
                words = "".join(t.text for t in self._tokens[start : self._index])
                removal = _removal(words) or removal
                found = INSTRUMENT_NAME.search(words)
                instrument = found.group(1) if found else instrument
                played = MIDI_INSTRUMENT.search(words)
                sound = played.group(1) if played else sound
        return _ContextOptions(name, removal, instrument, sound)

    def _repeat(self) -> Node | None:
        start = self._take().start
        kind = self._accept(TokenKind.WORD)
        count = self._accept(TokenKind.NUMBER)
        body = self._body()
        alternatives: list[Node] = []
        if self._at_command("alternative"):
            self._take()
            if self._accept(TokenKind.OPEN_BRACE):
                alternatives = self._items_until(TokenKind.CLOSE_BRACE)
                self._accept(TokenKind.CLOSE_BRACE)
        written = kind.text if kind else "volta"
        if written in ("percent", "tremolo"):
            self._report(Severity.INFO, N_("This repeat is shown written out"), self._end(start))
        times = max(int(count.text), 1) if count else 2
        return RepeatNode(self._end(start), written, times, body, tuple(alternatives))

    def _alternative(self) -> Node | None:
        start = self._take().start
        self._skip_block()
        self._report(Severity.ERROR, N_("\\alternative must follow a \\repeat"), self._end(start))
        return None

    def _tuplet(self) -> Node | None:
        start = self._take().start
        fraction = self._fraction()
        if self._at(TokenKind.NUMBER):
            self._duration()  # the length of each group: only for printing brackets
        body = self._body()
        if fraction is None or 0 in fraction:
            self._report(
                Severity.ERROR, N_("A tuplet needs a fraction such as 3/2"), self._end(start)
            )
            return body
        return TupletNode(self._end(start), fraction[0], fraction[1], body)

    def _times(self) -> Node | None:
        start = self._take().start
        fraction = self._fraction()
        body = self._body()
        if fraction is None or 0 in fraction:
            self._report(
                Severity.ERROR, N_("\\times needs a fraction such as 2/3"), self._end(start)
            )
            return body
        return TupletNode(self._end(start), fraction[1], fraction[0], body)

    def _fraction(self) -> tuple[int, int] | None:
        numerator = self._accept(TokenKind.NUMBER)
        if numerator is None or not self._accept(TokenKind.PUNCTUATION, "/"):
            return None
        denominator = self._accept(TokenKind.NUMBER)
        return (int(numerator.text), int(denominator.text)) if denominator else None

    def _grace(self, slashed: bool = False) -> Node | None:
        start = self._take().start
        body = self._body()
        if body is None:
            return None
        return GraceNode(self._end(start), body, slashed)

    def _after_grace(self) -> Node | None:
        start = self._take().start
        main = self._body()
        grace = self._body()
        items = [item for item in (main, GraceNode(grace.span, grace) if grace else None) if item]
        return SequentialNode(self._end(start), tuple(items))

    def _time(self) -> Node | None:
        start = self._take().start
        while self._at(TokenKind.NUMBER) and (following := self._peek(1)) and following.text == ",":
            self._take()
            self._take()  # a beat structure such as 2,2,3 before 7/8
        fraction = self._fraction()
        if fraction is None or 0 in fraction:
            self._report(
                Severity.ERROR, N_("\\time needs a fraction such as 3/4"), self._end(start)
            )
            return None
        return TimeNode(self._end(start), TimeSignature(*fraction))

    def _transposition(self) -> Node | None:
        start = self._take().start
        pitch = self._pitch()
        if pitch is None:
            self._report(Severity.ERROR, N_("\\transposition needs a pitch"), self._end(start))
            return None
        return TranspositionNode(self._end(start), pitch)

    def _key(self) -> Node | None:
        start = self._take().start
        tonic = self._pitch()
        mode = self._peek()
        if mode is not None and mode.kind is TokenKind.COMMAND and mode.text[1:] in MODES:
            self._take()
            name = mode.text[1:]
        else:
            name = "major"
        if tonic is None:
            self._report(Severity.ERROR, N_("\\key needs a pitch and a mode"), self._end(start))
            return None
        return KeyNode(self._end(start), tonic, name)

    def _clef(self) -> Node | None:
        start = self._take().start
        token = self._accept(TokenKind.STRING) or self._accept(TokenKind.WORD)
        name = token.text.strip('"') if token else ""
        if name not in CLEFS:
            self._report(Severity.WARNING, N_("Unknown clef {name}"), self._end(start), name=name)
            return None
        return ClefNode(self._end(start), CLEFS[name])

    def _tempo(self) -> Node:
        start = self._take().start
        text = ""
        if self._at(TokenKind.STRING):
            text = self._take().text[1:-1]
        elif self._at_command("markup"):
            self._take()
            self._skip_markup()
        beat, per_minute = self._metronome_mark()
        return TempoNode(self._end(start), beat, per_minute, text)

    def _metronome_mark(self) -> tuple[Fraction | None, float | None]:
        """The ``4 = 120`` of a tempo mark; a range such as ``100-120`` counts as its start."""
        written = self._duration() if self._at(TokenKind.NUMBER) else None
        if written is None or not self._accept(TokenKind.PUNCTUATION, "="):
            return None, None
        number = self._accept(TokenKind.NUMBER)
        if self._accept(TokenKind.DIRECTION, "-"):
            self._accept(TokenKind.NUMBER)
        if number is None or int(number.text) == 0:
            return None, None
        return written[0].length, float(number.text)

    def _partial(self) -> Node | None:
        start = self._take().start
        written = self._duration()
        if written is None:
            self._report(Severity.ERROR, N_("\\partial needs a duration"), self._end(start))
            return None
        return PartialNode(self._end(start), written[0].length)

    def _bar(self) -> Node | None:
        start = self._take().start
        token = self._accept(TokenKind.STRING)
        kind = token.text[1:-1] if token else None
        if kind not in BARLINES:
            self._report(
                Severity.INFO, N_("This bar line is shown as a plain one"), self._end(start)
            )
            return BarNode(self._end(start), Barline.NORMAL)
        return BarNode(self._end(start), BARLINES[kind])

    def _skip_command(self) -> Node | None:
        start = self._take().start
        written = self._duration()
        if written is None:
            self._report(Severity.ERROR, N_("\\skip needs a duration"), self._end(start))
            return None
        return RestNode(self._end(start), EventKind.SKIP, written[0], written[1])

    # Skipping what is kept but not understood ----------------------------------------------

    def _kept(self, what: str, start: int) -> None:
        message = N_("Kept as written but not shown: {what}")
        self._report(Severity.INFO, message, self._end(start), what=what)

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
                self._take()
            return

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
                word = _unquoted(token.text) if token.kind is TokenKind.STRING else token.text
                if token.start == end and words:  # "D.C." is read in pieces; one word
                    words[-1] += word
                else:
                    words.append(word)
                end = token.end
            if depth <= 0:
                break
        text = " ".join(word for word in words if word).replace("( ", "(").replace(" )", ")")
        if not text.strip():
            return None
        return text, "italic" in styles, "bold" in styles, "box" in styles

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
        taken = [self._take().text for _ in range(MARKUP_ARGUMENTS.get(name, 0)) if self._peek()]
        if name == "image" and self._at(TokenKind.STRING):
            self._take()  # the file: a picture has no words
        if name in ("note-by-number", "note") and taken:
            log = taken[0].lstrip("#").strip('"').split(".")[0]
            return [NOTE_SIGNS.get(log, "♩")]
        return []

    def _skip_argument(self) -> None:
        if self._at_command("markup"):
            self._take()
            self._skip_markup()
        elif self._at(TokenKind.OPEN_BRACE):
            self._skip_block()
        elif self._peek() is not None:
            self._take()

    def _skip_path_and_value(self, assigns: bool, command: str = "") -> None:
        """Skip ``Staff.TimeSignature.stencil = ##f`` and the like, noting how tempos print."""
        start = self._index
        self._skip_path()
        if self._at(TokenKind.SCHEME):
            self._take()  # the old #'property spelling
        if assigns and self._accept(TokenKind.PUNCTUATION, "="):
            self._skip_argument()
        written = "".join(token.text for token in self._tokens[start : self._index])
        shown = tempo_display(command, written)
        if shown is not None:
            self.result.tempo_shown = shown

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

    def _skip_tweak(self) -> None:
        self._skip_path()
        self._skip_argument()


@dataclass
class _MarkCollector:
    """The marks found after one note, as they are read."""

    articulations: list[str] = field(default_factory=list)
    dynamic: str = ""
    slur_starts: int = 0
    slur_ends: int = 0
    beam: BeamMark = BeamMark.AUTO
    tie: bool = False
    rest: bool = False
    hairpin_start: str = ""
    hairpin_end: bool = False
    hairpin_text: bool = False
    texts: list[TextMark] = field(default_factory=list)
    pedal: list[str] = field(default_factory=list)
    trill_span: list[str] = field(default_factory=list)

    def merge(self, other: _MarkCollector) -> None:
        """Add the articulations and the dynamic of marks kept in a variable."""
        self.articulations.extend(other.articulations)
        self.dynamic = other.dynamic or self.dynamic
        self.hairpin_start = other.hairpin_start or self.hairpin_start
        self.hairpin_end = self.hairpin_end or other.hairpin_end
        self.hairpin_text = self.hairpin_text or other.hairpin_text

    def line_mark(self, name: str) -> None:
        r"""Read a pedal mark (``\sustainOn``) or a trill line's start or stop."""
        if name in PEDALS:
            self.pedal.append(PEDALS[name])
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
        if symbol == "(":
            self.slur_starts += 1
        else:
            self.slur_ends += 1

    def louder(self, name: str) -> None:
        """Read a dynamic, which ends a hairpin begun on the same note."""
        self.dynamic = name
        self.close_hairpin()

    def articulated(self, name: str) -> None:
        self.articulations.append(name)

    def made_rest(self, _name: str) -> None:
        r"""Read ``\rest``: the note is a rest set at its height."""
        self.rest = True

    def ignored(self, _name: str) -> None:
        """A mark that changes nothing here."""

    def marks(self) -> Marks:
        return Marks(
            tuple(self.articulations),
            self.dynamic,
            self.slur_starts,
            self.slur_ends,
            self.beam,
            self.hairpin_start,
            self.hairpin_end,
            tuple(self.texts),
            tuple(self.pedal),
            tuple(self.trill_span),
            self.hairpin_text,
        )


def _url_of(tokens: Sequence[Token]) -> str:
    r"""The address of a ``\with-url "https://..."`` in a markup, or empty."""
    words = [t for t in tokens if t.kind is not TokenKind.SPACE and t.text.strip()]
    for index in range(len(words) - 3):
        joined = "".join(t.text for t in words[index : index + 3])
        if joined == "\\with-url" and words[index + 3].kind is TokenKind.STRING:
            return _unquoted(words[index + 3].text)
    return ""


IMAGE_FIELD = "image:"
r"""The header key that holds a header field's picture: ``image:dedication`` for a dedication
written ``\markup \image #Y #16 "file.png"``. Its value is ``axis size file``."""


def _image_of(tokens: Sequence[Token]) -> str:
    r"""The ``\image`` of a markup as ``axis size file``: ``"Y 16 seikilos.png"``; empty if none."""
    words = [t for t in tokens if t.kind is not TokenKind.SPACE and t.text.strip()]
    for index, token in enumerate(words[:-3]):
        if token.text == "\\image":
            axis, size, file = (t.text for t in words[index + 1 : index + 4])
            axis = axis.lstrip("#'").upper()
            size = size.lstrip("#")
            if axis in ("X", "Y") and re.fullmatch(r"\d+(\.\d+)?", size):
                return f"{axis} {size} {_unquoted(file)}"
    return ""


def _unquoted(text: str) -> str:
    """A LilyPond string without its quotes, with its escaped quotes and backslashes undone."""
    inner = text[1:-1] if len(text) >= 2 and text[0] == text[-1] == '"' else text
    return inner.replace('\\"', '"').replace("\\\\", "\\")


def _set_tie(collected: _MarkCollector) -> None:
    collected.tie = True


def _set_beam(mark: BeamMark) -> Callable[[_MarkCollector], None]:
    def apply(collected: _MarkCollector) -> None:
        collected.beam = mark

    return apply


_SIMPLE_MARKS: dict[TokenKind, Callable[[_MarkCollector], None]] = {
    TokenKind.TIE: _set_tie,
    TokenKind.OPEN_PAREN: lambda collected: collected.slur("("),
    TokenKind.CLOSE_PAREN: lambda collected: collected.slur(")"),
    TokenKind.OPEN_BRACKET: _set_beam(BeamMark.START),
    TokenKind.CLOSE_BRACKET: _set_beam(BeamMark.END),
}


def _hairpin_command(collected: _MarkCollector, name: str) -> None:
    collected.hairpin(*HAIRPINS[name])


_MARK_COMMANDS: dict[str, Callable[[_MarkCollector, str], None]] = {
    # A name in two of these groups is read as the later group says.
    **dict.fromkeys(HARMLESS_AFTER_NOTE, _MarkCollector.ignored),
    "rest": _MarkCollector.made_rest,
    **dict.fromkeys(("(", ")"), _MarkCollector.slur),
    **dict.fromkeys((*PEDALS, *TRILL_SPANS), _MarkCollector.line_mark),
    **dict.fromkeys(ARTICULATIONS, _MarkCollector.articulated),
    **dict.fromkeys(HAIRPINS, _hairpin_command),
    **dict.fromkeys(DYNAMICS, _MarkCollector.louder),
}
"""What each command written after a note adds to its marks."""

_SKIPPERS: dict[str, Callable[[_Parser], None]] = {
    "markup": _Parser._skip_markup,
    "tweak": _Parser._skip_tweak,
}

_REST_KINDS = {"r": EventKind.REST, "R": EventKind.MEASURE_REST, "s": EventKind.SKIP}

_MUSIC_BY_KIND: dict[TokenKind, Callable[[_Parser], Node | None]] = {
    TokenKind.OPEN_BRACE: _Parser._sequential,
    TokenKind.OPEN_SIMULTANEOUS: _Parser._simultaneous,
    TokenKind.OPEN_CHORD: _Parser._chord,
    TokenKind.WORD: _Parser._word,
    TokenKind.COMMAND: _Parser._command,
    TokenKind.BAR_CHECK: _Parser._bar_check,
}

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
            text = text[1:-1]
        else:
            duration = _DURATION_AFTER.fullmatch(text)
            text = duration.group(1) if duration else text
        found.append(LyricToken("word", text.replace("~", "‿"), span))
    return found


_MUSIC_COMMANDS: dict[str, Callable[[_Parser], Node | None]] = {
    "relative": _Parser._relative,
    "fixed": _Parser._fixed,
    "absolute": _Parser._absolute,
    "transpose": _Parser._transpose,
    "new": _Parser._context,
    "context": _Parser._context,
    "repeat": _Parser._repeat,
    "alternative": _Parser._alternative,
    "tuplet": _Parser._tuplet,
    "times": _Parser._times,
    "afterGrace": _Parser._after_grace,
    "time": _Parser._time,
    "key": _Parser._key,
    "transposition": _Parser._transposition,
    "clef": _Parser._clef,
    "tempo": _Parser._tempo,
    "partial": _Parser._partial,
    "bar": _Parser._bar,
    "skip": _Parser._skip_command,
    "change": _Parser._change,
    "octaveCheck": _Parser._octave_check,
    "include": lambda parser: parser._include(),
    "language": lambda parser: parser._language_command(),
    "addlyrics": _Parser._addlyrics,
    "lyricmode": _Parser._lyricmode,
    "lyrics": _Parser._lyricmode,
    "lyricsto": _Parser._lyricsto,
}

_FILE_COMMANDS: dict[str, Callable[[_Parser], None]] = {
    "version": _Parser._version,
    "language": _Parser._language_command,
    "include": _Parser._include,
    "parallelMusic": _Parser._parallel_music,
    "header": lambda parser: parser._header(),
    "score": _Parser._score,
    "book": _Parser._book,
    "bookpart": _Parser._book,
    "markup": _Parser._kept_markup,
    "layout": _Parser._silent_block,
    "midi": _Parser._silent_block,
    "paper": _Parser._silent_block,
}
