"""A tolerant recursive-descent parser for the LilyPond subset.

The result is an immutable tree of nodes. Anything the parser does not
understand becomes a :class:`DiagnosticNode` that keeps the span of the input,
and parsing continues after skipping one token: the parser never raises on any
input. See PLAN.md 5.3 for the subset.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.lilypond.lexer import (
    KIND_COMMAND,
    KIND_NUMBER,
    KIND_STRING,
    KIND_WORD,
    Token,
    significant,
    tokenize,
)
from euterpes.core.model import Span

NOTE_LETTERS = frozenset("cdefgabh")
"""Letters that begin a LilyPond pitch, Dutch and German included."""

ALTERATIONS = {
    "eeses": -2,
    "eses": -2,
    "isis": 2,
    "is": 1,
    "ees": -1,
    "es": -1,
    "sharp": 1,
    "flat": -1,
}
"""Accidental suffixes and their semitone change, matched longest first."""

STRING_ARG_COMMANDS = frozenset({"version", "language", "bar"})
MUSIC_ARG_COMMANDS = frozenset({"new", "context", "times", "transpose"})
HEADER_FIELDS = frozenset(
    {
        "title",
        "composer",
        "subtitle",
        "subsubtitle",
        "instrument",
        "opus",
        "piece",
        "poet",
        "arranger",
    }
)
LAYOUT_COMMANDS = frozenset({"layout", "midi", "paper"})


@dataclass(frozen=True, slots=True)
class Node:
    """The base of every syntax node.

    Attributes:
        span: Where the node is written in the source.
    """

    span: Span


@dataclass(frozen=True, slots=True)
class MusicSeq(Node):
    """Music in sequence: ``{ ... }``."""

    items: tuple[Node, ...]


@dataclass(frozen=True, slots=True)
class MusicSim(Node):
    """Simultaneous music: ``<< ... >>``."""

    items: tuple[Node, ...]


@dataclass(frozen=True, slots=True)
class PitchAtom(Node):
    """One written pitch.

    Attributes:
        name: The letter, without alteration or octave marks.
        alter: Semitones of the written accidental, 0 for none.
        octave_marks: ``'`` up, ``,`` down.
        forced: The ``!`` mark.
        cautionary: The ``?`` mark.
    """

    name: str
    alter: int = 0
    octave_marks: int = 0
    forced: bool = False
    cautionary: bool = False


@dataclass(frozen=True, slots=True)
class DurationLit(Node):
    """A written duration: value, dots and multiplier.

    Attributes:
        log2: The note value as a power of two (4 is a quarter), or None absent.
        dots: The number of augmentation dots.
        multiplier: The ``*n/m`` factor, None when absent.
    """

    log2: int | None
    dots: int = 0
    multiplier: Fraction | None = None


@dataclass(frozen=True, slots=True)
class NoteNode(Node):
    """A note or chord with its duration and tie.

    Attributes:
        pitches: The written pitches; several make a chord.
        duration: The written duration with dots and multiplier, or None when
            inherited.
        tie: Whether a tie follows.
    """

    pitches: tuple[PitchAtom, ...]
    duration: DurationLit | None
    tie: bool = False


@dataclass(frozen=True, slots=True)
class RestNode(Node):
    """A rest ``r`` or full-bar rest ``R``.

    Attributes:
        full_bar: Whether this is the full-bar rest ``R``.
        duration: The written duration, or None when inherited.
    """

    full_bar: bool
    duration: DurationLit | None = None


@dataclass(frozen=True, slots=True)
class SkipNode(Node):
    """An invisible skip ``s``.

    Attributes:
        duration: The written duration, or None when inherited.
    """

    duration: DurationLit | None = None


@dataclass(frozen=True, slots=True)
class BarCheckNode(Node):
    """A bar check ``|``."""


@dataclass(frozen=True, slots=True)
class CommandNode(Node):
    r"""A command such as ``\\time 3/4``.

    Attributes:
        name: The command without the backslash.
        args: The parsed arguments: tokens, strings and nested nodes.
    """

    name: str
    args: tuple[Token | Node | str, ...] = ()


@dataclass(frozen=True, slots=True)
class AssignmentNode(Node):
    """``name = music``: the binding of a variable.

    Attributes:
        name: The variable name.
        value: The music it is bound to, or None when absent.
    """

    name: str
    value: Node | None


@dataclass(frozen=True, slots=True)
class HeaderNode(Node):
    r"""A ``\\header`` block with its fields."""

    fields: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, slots=True)
class ScoreNode(Node):
    r"""A ``\\score`` block: one body of music, layout blocks skipped."""

    music: Node | None


@dataclass(frozen=True, slots=True)
class RepeatNode(Node):
    r"""``\\repeat kind count body`` with optional ``\\alternative`` branches.

    Attributes:
        kind: ``unfold`` or ``volta``.
        count: The repeat count.
        body: The repeated music, or None.
        alternatives: The ``\\alternative`` branches in order, if present.
    """

    kind: str
    count: int
    body: Node | None
    alternatives: tuple[Node, ...] = ()


@dataclass(frozen=True, slots=True)
class VarRefNode(Node):
    """A use of a variable: a bare word at music position.

    Attributes:
        name: The variable name.
    """

    name: str


@dataclass(frozen=True, slots=True)
class DiagnosticNode(Node):
    """Input the parser did not understand, kept with its place.

    Attributes:
        message: The English message, marked for translation at the document.
        args: The values the message formats with.
        kind: ``error``, ``warning`` or ``info``.
    """

    message: str
    args: tuple[object, ...] = ()
    kind: str = "error"


@dataclass(frozen=True, slots=True)
class SourceFile(Node):
    """A whole file: the top-level items in order."""

    items: tuple[Node, ...]


def parse(text: str) -> SourceFile:
    """Parse LilyPond text into a tree that never omits input silently.

    Never raises: input outside the subset becomes :class:`DiagnosticNode`.
    """
    return MusicParser(significant(tokenize(text))).parse_file()


def parse_tokens(tokens: Sequence[Token]) -> SourceFile:
    """Parse a token sequence; the fuzz-test entry point for random tokens."""
    return MusicParser(tuple(tokens)).parse_file()


class _Cursor:
    """A cursor over the significant tokens."""

    def __init__(self, tokens: Sequence[Token]) -> None:
        self.tokens = tuple(tokens)
        self.i = 0

    def peek(self, ahead: int = 0) -> Token | None:
        """The token ``ahead`` positions from here, or None past the end."""
        index = self.i + ahead
        return self.tokens[index] if index < len(self.tokens) else None

    def advance(self) -> Token | None:
        """Consume and return the current token, or None at the end."""
        token = self.peek()
        if token is not None:
            self.i += 1
        return token

    def at_end(self) -> bool:
        """Whether every token is consumed."""
        return self.i >= len(self.tokens)

    def span_from(self, start: int) -> Span:
        """The span from offset ``start`` to the last consumed token's end."""
        end = self.tokens[self.i - 1].end if self.i else start
        return Span(start, max(start, end))

    def skip_one(self, message: str, kind: str = "error") -> DiagnosticNode:
        """Report the current token and skip exactly it."""
        token = self.peek()
        if token is None:
            return DiagnosticNode(Span(self.i, self.i), message, (), kind)
        self.advance()
        return DiagnosticNode(token.span, message, (token.text,), kind)


class MusicParser(_Cursor):
    """The parser: file structure and, inside braces, music tokens."""

    def __init__(self, tokens: Sequence[Token]) -> None:
        super().__init__(tokens)
        self._extra: list[Node] = []

    def parse_file(self) -> SourceFile:
        """Read top-level items until the input ends."""
        items = self.parse_items_until()
        end = self.tokens[-1].end if self.tokens else 0
        return SourceFile(Span(0, end), items)

    def parse_items_until(self, *stoppers: str) -> tuple[Node, ...]:
        """Read items until a stopper token or the end; the stopper stays."""
        items: list[Node] = []
        while not self.at_end():
            token = self.peek()
            assert token is not None
            if stoppers and token.kind == "punct" and token.text in stoppers:
                break
            item = self.parse_item()
            if item is not None:
                items.append(item)
            items.extend(self._extra)
            self._extra.clear()
        return tuple(items)

    def parse_item(self) -> Node | None:
        """Read one item: a command, a group, an assignment or a music token."""
        token = self.peek()
        if token is None:
            return None
        if token.kind == KIND_COMMAND:
            return self.parse_command()
        if token.kind == "punct":
            return self.parse_punct()
        if token.kind == KIND_WORD:
            return self.parse_word()
        if token.kind == KIND_STRING:
            return self.skip_one("a string alone is not music here")
        return self.skip_one("unexpected token")

    def parse_punct(self) -> Node:
        """Read one punctuation item: a group, a bar check or a chord."""
        token = self.peek()
        assert token is not None
        start = token.start
        if token.is_punct("{"):
            self.advance()
            items = self.parse_items_until("}")
            self._close("}")
            return MusicSeq(self.span_from(start), items)
        if token.is_punct("<<"):
            self.advance()
            items = self.parse_items_until(">>")
            self._close(">>")
            return MusicSim(self.span_from(start), items)
        if token.is_punct("|"):
            self.advance()
            return BarCheckNode(token.span)
        if token.is_punct("<"):
            return self.parse_chord()
        if token.is_punct("~"):
            return self.skip_one("a tie must follow a note")
        return self.skip_one("unexpected punctuation")

    def _close(self, closer: str) -> None:
        """Consume the closing token when it is there, report otherwise."""
        token = self.peek()
        if token is not None and token.is_punct(closer):
            self.advance()
        elif token is not None:
            self._extra.append(
                DiagnosticNode(token.span, "group is missing its closing bar", (closer,))
            )

    def parse_word(self) -> Node:
        """Read one word: an assignment, a pitch, a rest, a skip or a variable."""
        token = self.peek()
        assert token is not None
        if self._is_assignment():
            return self.parse_assignment()
        first = token.text[0].lower()
        if first in NOTE_LETTERS and self._is_pitch_word(token.text):
            return self.parse_note()
        if token.text in ("r", "R"):
            return self.parse_rest()
        if token.text == "s":
            return self.parse_skip()
        self.advance()
        return VarRefNode(token.span, token.text)

    def _is_assignment(self) -> bool:
        """Whether the current word is directly followed by ``=``."""
        nxt = self.peek(1)
        return nxt is not None and nxt.is_punct("=")

    def parse_assignment(self) -> Node:
        """Read ``name = music``."""
        token = self.advance()
        assert token is not None
        self.advance()  # '='
        value = None if self.at_end() else self.parse_item()
        return AssignmentNode(self.span_from(token.start), token.text, value)

    def parse_note(self) -> Node:
        """Read a note or chord with its duration, tie and post-events."""
        start = self.peek().start
        if self.peek() is not None and self.peek().is_punct("<"):
            pitches = self._chord_pitches()
        else:
            pitch = self._read_pitch()
            pitches = (pitch,) if pitch is not None else ()
        duration = self._read_duration()
        tie = False
        if self.peek() is not None and self.peek().is_punct("~"):
            self.advance()
            tie = True
        self._read_post_events()
        return NoteNode(self.span_from(start), pitches, duration, tie)

    def _chord_pitches(self) -> tuple[PitchAtom, ...]:
        """Read ``< c e g >``: the pitches of one chord."""
        start = self.peek().start
        self.advance()  # '<'
        pitches: list[PitchAtom] = []
        while not self.at_end():
            token = self.peek()
            assert token is not None
            if token.is_punct(">"):
                self.advance()
                break
            pitch = self._read_pitch()
            if pitch is None:
                self.skip_one("unexpected token in a chord")
            else:
                pitches.append(pitch)
        del start
        return tuple(pitches)

    def _read_pitch(self) -> PitchAtom | None:
        """Read one written pitch with its marks, or None."""
        token = self.peek()
        if token is None or token.kind != KIND_WORD:
            return None
        if token.text[0].lower() not in NOTE_LETTERS or not self._is_pitch_word(token.text):
            return None
        self.advance()
        letter = token.text[0].lower()
        rest = token.text[1:]
        return PitchAtom(
            token.span,
            letter,
            _alteration_of(rest),
            _octave_marks_of(rest),
            "!" in rest,
            "?" in rest,
        )

    @staticmethod
    def _is_pitch_word(text: str) -> bool:
        """Whether a word is a pitch: a note letter plus only pitch marks."""
        rest = text[1:].lower()
        return all(ch in "isescdefgabh'.,!?riszharpfltd" for ch in rest) and rest == _pitch_suffix(
            rest
        )

    def parse_rest(self) -> Node:
        """Read ``r`` or ``R`` with its duration."""
        token = self.advance()
        assert token is not None
        duration = self._read_duration()
        return RestNode(self.span_from(token.start), token.text == "R", duration)

    def parse_skip(self) -> Node:
        """Read an invisible skip ``s`` with its duration."""
        token = self.advance()
        assert token is not None
        duration = self._read_duration()
        return SkipNode(self.span_from(token.start), duration)

    def _read_duration(self) -> DurationLit | None:
        """Read an optional duration; None when nothing is written.

        A number that is not a power of two is reported and skipped.
        """
        start = self.peek().start if self.peek() else 0
        log2: int | None = None
        token = self.peek()
        if token is not None and token.kind == KIND_NUMBER and token.text.isdigit():
            self.advance()
            value = int(token.text)
            if value > 0 and value & (value - 1) == 0:
                log2 = value.bit_length() - 1
            else:
                self._extra.append(
                    DiagnosticNode(
                        token.span, "not a note value: {0}", (token.text,), "warning"
                    )
                )
        dots = 0
        while self.peek() is not None and self.peek().is_punct("."):
            self.advance()
            dots += 1
        multiplier = self._read_multiplier()
        if log2 is None and dots == 0 and multiplier is None:
            return None
        return DurationLit(self.span_from(start), log2, dots, multiplier)

    def _read_multiplier(self) -> Fraction | None:
        """Read ``*n``, ``*n/m`` or ``*0.5`` after a duration."""
        if self.peek() is None or not self.peek().is_punct("*"):
            return None
        self.advance()
        left = self.peek()
        if left is None or left.kind != KIND_NUMBER:
            return None
        self.advance()
        if self.peek() is not None and self.peek().is_punct("/"):
            self.advance()
            right = self.peek()
            if right is not None and right.kind == KIND_NUMBER:
                self.advance()
                return _fraction(left.text, right.text)
            return None
        return _fraction(left.text, "1")

    def _read_post_events(self) -> None:
        """Consume post-events (slurs, fingerings, dynamics) after a note."""
        ignored = 0
        while self.peek() is not None:
            token = self.peek()
            if token.kind == "other" or token.is_punct("(") or token.is_punct(")"):
                self.advance()
                ignored += 1
                continue
            break
        if ignored:
            self._extra.append(
                DiagnosticNode(
                    self.tokens[self.i - 1].span if self.i else Span(0, 0),
                    "post-events are kept as written but not shown",
                    (),
                    "info",
                )
            )

    def parse_command(self) -> Node:
        r"""Read one ``\\command`` with the arguments the subset knows."""
        token = self.advance()
        assert token is not None
        name = token.text[1:]
        start = token.start
        handler = _COMMANDS.get(name)
        if handler is not None:
            return handler(self, start)
        if name in STRING_ARG_COMMANDS:
            return self._string_arg_command(name, start)
        if name in MUSIC_ARG_COMMANDS:
            return self._music_arg_command(name, start)
        return self._bare_command(name, start)

    def _bare_command(self, name: str, start: int) -> CommandNode:
        """A command with no arguments that the interpreter may still know."""
        return CommandNode(self.span_from(start), name, ())

    def _string_arg_command(self, name: str, start: int) -> CommandNode:
        """A command whose one argument is a quoted string."""
        token = self.peek()
        if token is not None and token.kind == KIND_STRING:
            self.advance()
            return CommandNode(self.span_from(start), name, (token,))
        return CommandNode(self.span_from(start), name, ())

    def _music_arg_command(self, name: str, start: int) -> CommandNode:
        """A command with an optional word, an optional name and one body."""
        args: list[Token | Node | str] = []
        token = self.peek()
        if token is not None and token.kind == KIND_WORD:
            self.advance()
            args.append(token.text)
        token = self.peek()
        if token is not None and token.kind == KIND_STRING:
            self.advance()
            args.append(token.text[1:-1])
        body = None if self.at_end() else self.parse_item()
        self._extra.extend(self._extra_pending(body))
        if body is not None:
            args.append(body)
        return CommandNode(self.span_from(start), name, tuple(args))

    def _cmd_version(self, start: int) -> CommandNode:
        r"""``\\version "2.26.0"``."""
        return self._string_arg_command("version", start)

    def _cmd_header(self, start: int) -> Node:
        r"""``\\header { title = "..." }``."""
        fields: list[tuple[str, str]] = []
        if self.peek() is not None and self.peek().is_punct("{"):
            self.advance()
            fields = self._header_fields()
        return HeaderNode(self.span_from(start), tuple(fields))

    def _header_fields(self) -> list[tuple[str, str]]:
        """The ``name = "value"`` pairs until the closing brace."""
        fields: list[tuple[str, str]] = []
        while not self.at_end():
            token = self.peek()
            assert token is not None
            if token.is_punct("}"):
                self.advance()
                break
            field = self._header_field()
            if field is not None:
                fields.append(field)
        return fields

    def _header_field(self) -> tuple[str, str] | None:
        """One header field, or None after reporting an unknown item."""
        token = self.peek()
        assert token is not None
        if token.kind != KIND_WORD or token.text not in HEADER_FIELDS:
            self.skip_one("unknown header field")
            return None
        name = self.advance()
        assert name is not None
        value = ""
        if self.peek() is not None and self.peek().is_punct("="):
            self.advance()
            value_token = self.peek()
            if value_token is not None and value_token.kind == KIND_STRING:
                self.advance()
                value = value_token.text[1:-1]
        return name.text, value

    def _cmd_score(self, start: int) -> Node:
        r"""``\\score { music \\layout { } }``: keep the music alone."""
        if self.peek() is None or not self.peek().is_punct("{"):
            return ScoreNode(self.span_from(start), None)
        self.advance()
        items: list[Node] = []
        while not self.at_end():
            token = self.peek()
            assert token is not None
            if token.is_punct("}"):
                self.advance()
                break
            if token.kind == KIND_COMMAND and token.text[1:] in LAYOUT_COMMANDS:
                self._skip_command_block()
                continue
            item = self.parse_item()
            if item is not None:
                items.append(item)
            items.extend(self._extra)
            self._extra.clear()
        music = items[0] if len(items) == 1 else MusicSeq(self.span_from(start), tuple(items))
        return ScoreNode(self.span_from(start), music)

    def _skip_command_block(self) -> None:
        r"""Skip a ``\\layout`` or ``\\midi`` block without interpreting it."""
        self.advance()
        if self.peek() is not None and self.peek().is_punct("{"):
            depth = 0
            while not self.at_end():
                token = self.advance()
                assert token is not None
                if token.is_punct("{"):
                    depth += 1
                elif token.is_punct("}"):
                    depth -= 1
                    if depth == 0:
                        return

    def _cmd_repeat(self, start: int) -> Node:
        r"""``\\repeat kind count body`` with a direct ``\\alternative``."""
        kind = self._read_word_arg() or "volta"
        count = self._read_count_arg()
        body = None if self.at_end() else self.parse_item()
        self._extra.extend(self._extra_pending(body))
        alternatives: tuple[Node, ...] = ()
        token = self.peek()
        if token is not None and token.kind == KIND_COMMAND and token.text == "\\alternative":
            alternatives = self._cmd_alternative(self.advance().start)
        return RepeatNode(self.span_from(start), kind, count, body, alternatives)

    def _read_word_arg(self) -> str | None:
        """The next word argument, when it is there."""
        token = self.peek()
        if token is not None and token.kind == KIND_WORD:
            self.advance()
            return token.text
        return None

    def _read_count_arg(self) -> int:
        """The repeat count, or 2 when it is missing."""
        token = self.peek()
        if token is not None and token.kind == KIND_NUMBER:
            self.advance()
            try:
                return max(1, int(token.text))
            except ValueError:
                return 2
        return 2

    def _cmd_alternative(self, start: int) -> tuple[Node, ...]:
        r"""``\\alternative { { } { } }``: the branches."""
        if self.peek() is None or not self.peek().is_punct("{"):
            return ()
        self.advance()
        items = self.parse_items_until("}")
        self._close("}")
        branches = tuple(items)
        self._extra.append(
            DiagnosticNode(self.span_from(start), "alternatives", (), "info")
        )
        self._extra.clear()
        return branches

    def _cmd_time(self, start: int) -> CommandNode:
        r"""``\\time 3/4`` as number, slash and number tokens."""
        args: list[Token] = []
        for _ in range(3):
            token = self.peek()
            if token is not None and (token.kind == KIND_NUMBER or token.is_punct("/")):
                args.append(self.advance())
            else:
                break
        return CommandNode(self.span_from(start), "time", tuple(args))

    def _cmd_partial(self, start: int) -> CommandNode:
        r"""``\\partial 4``."""
        duration = self._read_duration()
        args = () if duration is None else (duration,)
        return CommandNode(self.span_from(start), "partial", args)

    def _cmd_tempo(self, start: int) -> CommandNode:
        r"""``\\tempo 4 = 120`` or ``\\tempo "Andante"``."""
        args: list[Token] = []
        token = self.peek()
        if token is not None and token.kind == KIND_STRING:
            args.append(self.advance())
        token = self.peek()
        if token is not None and token.kind == KIND_NUMBER:
            args.append(self.advance())
            if self.peek() is not None and self.peek().is_punct("="):
                args.append(self.advance())
                token = self.peek()
                if token is not None and token.kind == KIND_NUMBER:
                    args.append(self.advance())
        return CommandNode(self.span_from(start), "tempo", tuple(args))

    def _cmd_key(self, start: int) -> CommandNode:
        r"""``\\key c \\major``."""
        args: list[Token] = []
        token = self.peek()
        if token is not None and token.kind == KIND_WORD:
            args.append(self.advance())
        token = self.peek()
        if token is not None and token.kind == KIND_COMMAND:
            args.append(self.advance())
        return CommandNode(self.span_from(start), "key", tuple(args))

    def _cmd_clef(self, start: int) -> CommandNode:
        r"""``\\clef "treble"`` or ``\\clef treble``."""
        token = self.peek()
        if token is not None and (token.kind == KIND_STRING or token.kind == KIND_WORD):
            self.advance()
            return CommandNode(self.span_from(start), "clef", (token,))
        return CommandNode(self.span_from(start), "clef", ())

    def _cmd_bar(self, start: int) -> CommandNode:
        r"""``\\bar "||"``."""
        return self._string_arg_command("bar", start)

    def _cmd_mode(self, start: int, name: str = "relative") -> CommandNode:
        r"""``\\relative`` and ``\\fixed``: an optional pitch and a body."""
        args: list[Token | Node] = []
        pitch = self._read_pitch()
        if pitch is not None:
            args.append(pitch)
        body = None if self.at_end() else self.parse_item()
        if body is not None:
            args.append(body)
        return CommandNode(self.span_from(start), name, tuple(args))

    def parse_chord(self) -> Node:
        """Parse a chord ``<c e g>`` (not yet implemented)."""
        # TODO: Implement chord parsing
        return self.skip_one("chord parsing not yet implemented")

    def skip_one(self, reason: str) -> DiagnosticNode:
        """Skip one token and return a diagnostic node."""
        token = self.advance()
        return DiagnosticNode(token.span if token else Span(0, 0), reason)

    def _extra_pending(self, body: Node | None) -> list[Node]:
        """Extract extra events from a body node (not yet implemented)."""
        # TODO: Implement extraction of extra events
        return []


def _register_commands() -> dict[str, Callable[[MusicParser, int], Node]]:
    """The command-name to handler table."""
    return {
        "version": MusicParser._cmd_version,
        "header": MusicParser._cmd_header,
        "score": MusicParser._cmd_score,
        "repeat": MusicParser._cmd_repeat,
        "time": MusicParser._cmd_time,
        "partial": MusicParser._cmd_partial,
        "tempo": MusicParser._cmd_tempo,
        "key": MusicParser._cmd_key,
        "clef": MusicParser._cmd_clef,
        "bar": MusicParser._cmd_bar,
        "relative": lambda self, start: self._cmd_mode(start, "relative"),
        "fixed": lambda self, start: self._cmd_mode(start, "fixed"),
        "alternative": lambda self, start: self._bare_command("alternative", start),
    }


_COMMANDS: dict[str, Callable[[MusicParser, int], Node]] = _register_commands()


def _alteration_of(rest: str) -> int:
    """The semitone change written in the accidental suffix of a note word."""
    lowered = rest.lower()
    for suffix in sorted(ALTERATIONS, key=len, reverse=True):
        if lowered.endswith(suffix):
            return ALTERATIONS[suffix]
    return 0


def _octave_marks_of(rest: str) -> int:
    """The net octave marks: one per ``'`` up, one per ``,`` down."""
    return rest.count("'") - rest.count(",")


def _pitch_suffix(rest: str) -> str:
    """The accidental suffix of a note word, or the empty string."""
    lowered = rest.lower()
    for suffix in sorted(ALTERATIONS, key=len, reverse=True):
        if lowered.endswith(suffix):
            return suffix
    return ""


def _fraction(left: str, right: str) -> Fraction:
    """``n/m`` as an exact fraction, with junk refused to 1."""
    try:
        return Fraction(int(left), int(right))
    except (ValueError, ZeroDivisionError):
        return Fraction(1)
