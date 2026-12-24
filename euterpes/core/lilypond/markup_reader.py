r"""Reading ``\markup`` for its words, and skipping the settings that only shape the print."""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace

from euterpes.core.duration import QUARTER, Duration
from euterpes.core.lilypond import bar_number_look, key_room, lyric_look
from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.token_reader import ONCE, TokenReader, on_network
from euterpes.core.lilypond.value_reader import LONG_DURATIONS

MARKUP_GLYPHS = frozenset({"musicglyph", "char", "note-by-number", "note", "image"})
"""Markup commands that draw a sign of their own: at the top of a markup, one ends it."""

MARKUP_WHOLE = MARKUP_GLYPHS | {
    "hspace",
    "vspace",
    "null",
    "strut",
    "fromproperty",
    "draw-line",
    "draw-circle",
    "epsfile",
    "fret-diagram",
    "flat",
    "sharp",
    "natural",
    "doubleflat",
    "doublesharp",
}
r"""Markup commands that are a whole markup once their arguments are read, as the glyphs are:
``\markup \vspace #2`` ends there, and what follows is not part of it."""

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
    "with-dimensions": 2,
    "with-dimension": 2,
    "with-dimensions-from": 1,
    "with-outline": 1,
    "extender": 0,
    "rotate": 1,
    "scale": 1,
    "pad-markup": 1,
    "pad-around": 1,
    "with-color": 1,
    "with-url": 1,
    "override": 1,
    "musicglyph": 1,
    "char": 1,
    "fromproperty": 1,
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
_WORD_PIECES = frozenset({TokenKind.WORD, TokenKind.PUNCTUATION, TokenKind.NUMBER})
"""The tokens an unquoted word of a markup may be read as: ``D.C.`` is four of them."""

COLUMNS = frozenset({"column", "center-column", "left-column", "right-column"})
COLUMN_ALIGNS = {"center-column": "centre", "right-column": "right"}
"""How the lines of a column stand on one another, where not by their left edges."""
r"""The markup commands that set one item under another."""

_FINGER_ROW = re.compile(r"[0-5](?:[-~][0-5])*")
r"""A line of a ``\finger`` markup: a finger, or several that change on one key (``3-5``)."""


def finger_row(text: str) -> str:
    """A text that is a line of fingering, its dashes single and with no spaces; else empty."""
    row = re.sub(r"\s*([-~])[-\s]*", r"\1", text.strip())
    return row if _FINGER_ROW.fullmatch(row) else ""


PATH_COMMANDS = frozenset({"override", "revert", "set", "unset", "omit", "hide"})
"""The settings commands: a path of names, and for some a value after it."""

FONT_SIZES = {"teeny": -3.0, "tiny": -2.0, "small": -1.0, "normalsize": 0.0}
FONT_SIZES |= {"large": 1.0, "huge": 2.0}
r"""The markup commands that set the size, in LilyPond's steps: ``\small`` is -1."""

FONT_STEPS = {"larger": 1.0, "bigger": 1.0, "smaller": -1.0}
r"""The markup commands that make the size a step larger or smaller."""

TEXT_POINTS = 11.0
r"""The size of LilyPond's text at step 0, in points, which ``\abs-fontsize`` measures from."""

LILYPOND_COLOURS = {
    "black": "#000000",
    "white": "#ffffff",
    "red": "#ff0000",
    "green": "#00ff00",
    "blue": "#0000ff",
    "cyan": "#00ffff",
    "magenta": "#ff00ff",
    "yellow": "#ffff00",
    "grey": "#808080",
    "darkred": "#800000",
    "darkgreen": "#008000",
    "darkblue": "#000080",
    "darkcyan": "#008080",
    "darkmagenta": "#800080",
    "darkyellow": "#808000",
}
r"""LilyPond's own colour names (``\with-color #red``), as it mixes them."""

X11_NOT_CSS = {"green": "#00ff00", "grey": "#bebebe", "gray": "#bebebe"}
X11_NOT_CSS |= {"maroon": "#b03060", "purple": "#a020f0"}
r"""The X11 colours (``#(x11-color 'Name)``) a CSS name of the same spelling would change."""


PLAIN_WEIGHT = frozenset({"normal-text", "normal-weight", "medium"})
r"""The markup commands that ask for letters that are not bold; ``\medium`` is what LilyPond
called ``\normal-weight`` before 2.24."""

DRAWN_MARKUP = frozenset(
    {"markup", "etc", "italic", "bold", "box", "circle", "with-color"}
    | {"with-url"}
    | {"fontsize", "magnify", "abs-fontsize", *FONT_SIZES, *FONT_STEPS}
    | {"column", "center-column", "left-column", "right-column", "fill-line", "line", "concat"}
    | {"justify", "justify-string", "dynamic", "note-by-number", "note", "musicglyph"}
    | {"flat", "sharp", "natural", "doubleflat", "doublesharp", "image", "super", "underline"}
    | {"whiteout", "rotate", "finger", "transparent"}
    # The plain letters, which the words already have.
    | {"roman", "upright", "serif"}
    | PLAIN_WEIGHT
)
r"""The markup commands whose effect the score shows. Any other is kept and noted for
``check --left-out``: ``\hspace``, ``\raise``, a command made in Scheme."""

_RAISING = {"raise": 1.0, "lower": -1.0}
"""The markup commands that move words up or down, and the sign of their number."""

GLUE = "\x02"
r"""Marks a word that joins the one before it, as in a ``\concat``."""

SUPERSCRIPT = str.maketrans(
    "0123456789+-=()abcdefghijklmnoprstuvwxyzABDEGHIJKLMNOPRTUVW",
    "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻᴬᴮᴰᴱᴳᴴᴵᴶᴷᴸᴹᴺᴼᴾᴿᵀᵁⱽᵂ",
)
r"""The raised letters ``\super`` sets a word in, where the alphabet has them."""

MAX_EXPANSION = 20
"""How deep markup commands of the file's own are read inside one another."""


@dataclass(slots=True)
class _Shaping:
    """A markup being read: its words so far and how they are set."""

    words: list[str] = field(default_factory=list)
    styles: set[str] = field(default_factory=set)
    size: float = 0.0
    colour: str = ""
    angle: float = 0.0
    end: int = -1
    """Where the last word read ends, so a piece written against it joins it."""
    level: int = 0
    """How many braces deep the reader stands in the whole markup."""
    concat: list[int] = field(default_factory=list)
    r"""The levels of the ``\concat`` blocks the reader is inside: their words join."""
    concat_next: bool = False
    r"""Whether a ``\concat`` was just read, so the block after it joins its words."""
    started: set[int] = field(default_factory=set)
    r"""The ``\concat`` levels whose first word is read: the words after it join it."""
    marks: list[str] = field(default_factory=list)
    r"""How the next word is set: ``super`` (raised) and ``underline``, as read."""
    raised: float = 0.0

    def add(self, word: str) -> None:
        """Take a word, set as the commands before it ask, joined to the last in a concat."""
        if "super" in self.marks:
            word = word.translate(SUPERSCRIPT)
        if "underline" in self.marks:
            word = "".join(letter + "̲" for letter in word)
        self.marks.clear()
        inner = self.concat[-1] if self.concat else None
        if inner is not None and inner in self.started and self.words:
            word = GLUE + word
        if inner is not None:
            self.started.add(inner)
        self.words.append(word)

    def set(self, command: str, argument: str) -> None:
        """Take what a command says of the words' size, colour, angle and height."""
        self.size = font_size(command, argument, self.size)
        if command == "with-color":
            self.colour = colour_of(argument) or self.colour
        elif command == "rotate":
            self.angle = _number(argument, self.angle)
        elif command in _RAISING:
            self.raised += _RAISING[command] * _number(argument, 0.0)

    def result(self) -> MarkupText | None:
        """The words and their setting; None when there are no words."""
        text = ""
        for word in self.words:
            if word.startswith(GLUE):
                text += word[1:]
            elif word:
                text += (" " if text else "") + word
        text = text.replace("( ", "(").replace(" )", ")")
        if not text.strip():
            return None
        styles = self.styles
        return MarkupText(
            text,
            "italic" in styles,
            "bold" in styles,
            not styles.isdisjoint({"box", "rounded-box"}),
            "circle" in styles,
            self.size,
            self.colour,
            not styles.isdisjoint(PLAIN_WEIGHT),
            whiteout="whiteout" in styles,
            angle=self.angle,
            raised=self.raised,
        )


@dataclass(frozen=True, slots=True)
class MarkupText:
    """A markup's words, and how they are set."""

    text: str
    italic: bool = False
    bold: bool = False
    boxed: bool = False
    circled: bool = False
    size: float = 0.0
    """In LilyPond's steps: 6 doubles the size."""
    colour: str = ""
    """As ``#rrggbb`` or a CSS name; empty for black."""
    plain: bool = False
    r"""Asked not to be bold (``\normal-text``, ``\normal-weight``), as a tempo's words
    otherwise are."""
    shift: tuple[float, float] = (0.0, 0.0)
    r"""How far it is moved, right and down, in staff spaces (``\translate``)."""
    hangs: bool = False
    r"""Whether it takes no room (``\with-dimensions #'(0 . 0) #'(0 . 0)``): it hangs from
    where it stands, its lines going down, and other marks do not move for it."""
    whiteout: bool = False
    r"""Whether the staff lines under it break around its letters (``\whiteout``)."""
    align: str = ""
    r"""``centre`` or ``right`` for the lines of a ``\center-column`` or ``\right-column``."""
    angle: float = 0.0
    r"""How far it is turned, in degrees, anticlockwise (``\rotate``)."""
    raised: float = 0.0
    r"""How far a ``\raise`` or ``\lower`` moves it up, in staff spaces. Only a header field is
    drawn so: a mark's ink stands where there is room for it, raised or not."""


def _number(argument: str, otherwise: float) -> float:
    """A markup command's number as written (``#15``), or ``otherwise`` if it is none."""
    try:
        return float(argument.lstrip("#"))
    except ValueError:
        return otherwise


def font_size(name: str, argument: str, size: float) -> float:
    r"""The size after a markup command, in steps: ``\fontsize #2`` adds two."""
    if name in FONT_SIZES:
        return FONT_SIZES[name]
    if name in FONT_STEPS:
        return size + FONT_STEPS[name]
    try:
        number = float(argument.lstrip("#"))
    except ValueError:
        return size
    if name == "fontsize":
        return size + number
    if name == "magnify" and number > 0:
        return size + 6 * math.log2(number)
    if name == "abs-fontsize" and number > 0:
        return 6 * math.log2(number / TEXT_POINTS)
    return size


def colour_of(argument: str) -> str:
    r"""The colour ``\with-color`` names: ``#red``, ``#(rgb-color 1 0 0)``, ``"#ff0000"``.

    Empty for one written in a way not understood, such as a colour kept in a variable.
    """
    written = argument.strip()
    if written.startswith('"') or written.startswith('#"'):
        return unquoted(written.removeprefix("#")).strip().lower()
    name = written.removeprefix("#").lower()
    if name in LILYPOND_COLOURS:
        return LILYPOND_COLOURS[name]
    mixed = re.fullmatch(r"\(rgb-colou?r\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\)", name)
    if mixed is not None:
        parts = [min(max(float(part), 0.0), 1.0) for part in mixed.groups()]
        return "#" + "".join(f"{round(part * 255):02x}" for part in parts)
    named = re.fullmatch(r"""\(x11-colou?r\s+['"]?([a-z0-9 ]+?)"?\s*\)""", name)
    if named is not None:
        x11 = named.group(1).replace(" ", "")
        return X11_NOT_CSS.get(x11, x11)
    return ""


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


def bar_numbers_hidden(command: str, written: str) -> bool:
    r"""Whether a setting such as ``\omit Score.BarNumber`` takes the bar numbers away."""
    return grob_hidden("BarNumber", command, written)


def grob_hidden(grob: str, command: str, written: str) -> bool:
    r"""Whether a setting such as ``\hide Staff.BarLine`` takes away the signs it names."""
    if re.search(rf"(?:^|\.){grob}(?![\w])", written) is None:
        return False
    if command in ("omit", "hide"):
        return True
    return command == "override" and (
        written.endswith("transparent=##t") or written.endswith("stencil=##f")
    )


def unquoted(text: str) -> str:
    """A LilyPond string without its quotes, with its escaped quotes and backslashes undone."""
    inner = text[1:-1] if len(text) >= 2 and text[0] == text[-1] == '"' else text
    return re.sub(r'\\(["\\])', r"\1", inner)


_LOGS = {**LONG_DURATIONS, **{str(1 << log): log for log in range(8)}}
"""The note values by the names files write them with: ``4`` is 2, ``breve`` -1."""


def _note_sign(name: str, arguments: list[str]) -> list[str]:
    r"""The sign of a metronome mark's note as a word; none for any other command.

    ``\note {4.} #1``, before LilyPond 2.22 ``\note #"4." #1``, names a duration, and
    ``\note-by-number #2 #1 #1`` its log and its dots.
    """
    if name == "note" and arguments:
        written = arguments[0].strip('#"{}\\')
        value = written.rstrip(".")
        return [Duration(_LOGS.get(value, QUARTER.log2), len(written) - len(value)).sign]
    if name == "note-by-number" and len(arguments) > 1:
        log, dots = (re.fullmatch(r"#(-?\d)", argument) for argument in arguments[:2])
        return [Duration(int(log[1]) if log else QUARTER.log2, int(dots[1]) if dots else 0).sign]
    return []


def url_of(tokens: Sequence[Token]) -> str:
    r"""The address of a ``\with-url "https://..."`` in a markup, or empty."""
    words = [t for t in tokens if t.kind is not TokenKind.SPACE and t.text.strip()]
    for index in range(len(words) - 3):
        joined = "".join(t.text for t in words[index : index + 3])
        if joined == "\\with-url" and words[index + 3].kind is TokenKind.STRING:
            return unquoted(words[index + 3].text)
    return ""


def image_of(tokens: Sequence[Token]) -> str:
    r"""The ``\image`` of a markup as ``axis size file``: ``"Y 16 seikilos.png"``; empty if none."""
    words = [t for t in tokens if t.kind is not TokenKind.SPACE and t.text.strip()]
    for index, token in enumerate(words[:-3]):
        if token.text == "\\image":
            axis, size, file = (t.text for t in words[index + 1 : index + 4])
            axis = axis.lstrip("#'").upper()
            size = size.lstrip("#")
            if axis in ("X", "Y") and re.fullmatch(r"\d+(\.\d+)?", size):
                name = unquoted(file)
                return "" if on_network(name) else f"{axis} {size} {name}"
    return ""


class MarkupReader(TokenReader):
    """Reads markups, and skips arguments that may be markups."""

    def __init__(self, tokens: Sequence[Token]) -> None:
        super().__init__(tokens)
        self._markup_commands: dict[str, tuple[tuple[Token, ...], bool]] = {}
        r"""The markup commands the file defines (``\markup name = \markup \bold \etc``): what
        each stands for, up to its ``\etc``, and whether it has one, an argument to take."""
        self._strings: dict[str, str] = {}
        r"""The words of the file's string variables (``phrase = "Sorte de Valse"``): a markup
        or a mark after a note that names one says them."""
        self._expanding = 0
        """How many of those are being read inside one another: a definition that calls itself
        is read only so deep."""
        self._undrawn: set[int] = set()
        """Where the markup commands already noted as not drawn stand, so each is noted once."""

    def _skip_markup(self) -> None:
        """Skip markup: commands that shape it, then one text, word or block."""
        while self._peek() is not None:
            token = self._peek()
            assert token is not None
            if token.kind is TokenKind.COMMAND:
                name = self._markup_command(self._take())
                self._markup_arguments(name)
                if name in MARKUP_WHOLE:  # a sign of its own, \image's file and all: done
                    return
                if name == "etc":  # the end of a markup command's definition
                    return
                if name in self._markup_commands and not self._markup_commands[name][1]:
                    return  # one of the file's own that takes nothing: it is the whole markup
                if name in self._variables and name not in MARKUP_ARGUMENTS:
                    return  # a variable that holds words is the whole markup
                continue
            if token.kind in (TokenKind.OPEN_BRACE, TokenKind.OPEN_SIMULTANEOUS):
                self._skip_block()
            elif token.kind in (
                TokenKind.STRING,
                TokenKind.WORD,
                TokenKind.SCHEME,
                TokenKind.NUMBER,
            ):
                self._take_whole()
            return

    def _take_whole(self) -> None:
        """Take a token, and with a word the rest of it, written against it."""
        if self._take().kind is TokenKind.WORD:
            while self._word_goes_on():
                self._take()

    def _word_goes_on(self) -> bool:
        """Whether the next token is more of the word just taken, as the dot of ``rit.``."""
        following = self._peek()
        return (
            following is not None
            and following.start == self._tokens[self._index - 1].end
            and following.kind in _WORD_PIECES
        )

    def _markup_words(self, size: float = 0.0) -> MarkupText | None:
        """Read a markup for its words, and how it sets them: italics, bold, a box, size, colour.

        The shaping commands are noted for the whole markup, not drawn word by word as they
        would be; words in nested blocks are joined with spaces. None for a markup with no
        words, such as one built by Scheme. ``size`` is what its place sets it at.
        """
        shaping = _Shaping(size=size)
        self._read_shaping(shaping)
        return shaping.result()

    def _read_shaping(self, shaping: _Shaping, whole: bool = False) -> None:
        r"""Read one markup into ``shaping``; with ``whole``, every token left.

        A markup command the file defines for itself is read as what it stands for, its
        argument after it, as LilyPond reads it. Commands that change nothing drawn here are
        noted once each, for ``check --left-out``.
        """
        depth = 0
        while self._peek() is not None:
            token = self._take()
            if token.kind is TokenKind.COMMAND:
                if self._shape_command(token, shaping) and depth <= 0 and not whole:
                    break
                continue
            depth += _MARKUP_DEPTH.get(token.kind, 0)
            self._concat_level(token, shaping)
            if token.kind is TokenKind.STRING or token.kind not in _MARKUP_SILENT:
                word = unquoted(token.text) if token.kind is TokenKind.STRING else token.text
                if token.start == shaping.end and shaping.words:  # "D.C." in pieces: one word
                    shaping.words[-1] += word
                else:
                    shaping.add(word)
                shaping.end = token.end
            if whole:
                continue
            if depth <= 0 and not (token.kind in _WORD_PIECES and self._word_goes_on()):
                break

    @staticmethod
    def _concat_level(token: Token, shaping: _Shaping) -> None:
        r"""Follow the braces: a ``\concat``'s block opens and closes with them."""
        step = _MARKUP_DEPTH.get(token.kind, 0)
        if step > 0:
            shaping.level += 1
            if shaping.concat_next:
                shaping.concat.append(shaping.level)
                shaping.concat_next = False
        elif step < 0:
            if shaping.concat and shaping.concat[-1] == shaping.level:
                shaping.started.discard(shaping.concat.pop())
            shaping.level -= 1

    def _shape_command(self, token: Token, shaping: _Shaping) -> bool:
        r"""Read a markup command and its arguments into ``shaping``.

        Returns whether it ends the markup, as a glyph does, or a command of the file's own
        that takes no argument; ``\italic`` and the like shape what follows.
        """
        name = self._markup_command(token)
        if name in self._markup_commands and self._expanding < MAX_EXPANSION:
            return not self._expand(name, shaping)
        if name == "transparent":  # it takes its room, and nothing of it shows
            start = self._index
            self._skip_markup()
            if self._index == start and self._peek() is not None:
                self._take()  # a dash alone, which is a word here
            return True
        if name in self._strings:  # a string the file named: its words
            shaping.add(self._strings[name])
            shaping.end = -1
            return True
        self._note_undrawn(name, token)
        if name == "concat":
            shaping.concat_next = True
        elif name in ("super", "underline"):
            shaping.marks.append(name)
            return False
        shaping.styles.add(name)
        arguments = self._command_arguments(name)
        if not any(shaping.words):  # one setting for all the words: that of the first
            shaping.set(name, arguments[0] if arguments else "")
        shaping.words.extend(_note_sign(name, arguments))
        return name in MARKUP_WHOLE

    def _expand(self, name: str, shaping: _Shaping) -> bool:
        r"""Read what a markup command of the file's own stands for, as if written here.

        Returns whether it takes an argument (its definition ends in ``\etc``).
        """
        body, takes = self._markup_commands[name]
        saved = self._tokens, self._index
        self._tokens, self._index = list(body), 0
        self._expanding += 1
        try:
            self._read_shaping(shaping, whole=True)
        finally:
            self._expanding -= 1
            self._tokens, self._index = saved
        shaping.end = -1  # the argument is a word of its own, not more of the last one
        return takes

    def _note_undrawn(self, name: str, token: Token) -> None:
        r"""Note, once, a markup command whose effect is not drawn: ``\raise``, ``\hspace``."""
        if name in DRAWN_MARKUP or token.start in self._undrawn:
            return
        self._undrawn.add(token.start)
        self._kept(f"\\{name}", token.start)

    def _skip_looks(self) -> None:
        r"""Skip what only sets how a markup looks: ``\dynamic \whiteout "pp"``."""
        while (token := self._peek()) is not None and token.text in ("\\whiteout", "\\with-color"):
            self._take()
            self._command_arguments(token.text[1:])

    def _markup_command_string(self, command: str) -> str:
        r"""The first string or word argument of one command in the markup ahead."""
        start = self._index
        depth = 0
        opened = False
        answer = ""
        try:
            while self._peek() is not None:
                token = self._take()
                if token.kind in (TokenKind.OPEN_BRACE, TokenKind.OPEN_SIMULTANEOUS):
                    opened = True
                depth += _MARKUP_DEPTH.get(token.kind, 0)
                if (
                    opened
                    and depth <= 0
                    and token.kind
                    in (
                        TokenKind.CLOSE_BRACE,
                        TokenKind.CLOSE_SIMULTANEOUS,
                    )
                ):
                    break
                if token.kind is not TokenKind.COMMAND:
                    if not opened and token.kind in (TokenKind.STRING, TokenKind.WORD):
                        break
                    continue
                if self._markup_command(token) != command:
                    continue
                self._skip_looks()
                while (space := self._peek()) is not None and space.kind is TokenKind.SPACE:
                    self._take()
                argument = self._peek()
                if argument is not None and argument.kind in (
                    TokenKind.STRING,
                    TokenKind.WORD,
                ):
                    answer = unquoted(self._take().text)
                    break
                if (
                    argument is not None
                    and argument.kind is TokenKind.SCHEME
                    and argument.text.startswith('#"')
                    and argument.text.endswith('"')
                ):
                    answer = argument.text[2:-1]  # \musicglyph #"scripts.ufermata"
                break
            return answer
        finally:
            self._index = start

    def _column_lines(self, first: int, end: int, size: float = 0.0) -> list[MarkupText]:
        r"""The lines of a ``\column { "a" \italic "b" }`` markup, one per item; else none.

        The column may stand in braces of its own, as long as nothing else stands in them, and
        what is asked of it is asked of each line: ``\bold \column { ... }``. ``size`` is what
        its place sets it at.
        """
        self._index = first
        asked: set[str] = set()
        align = ""
        braced = self._accept(TokenKind.OPEN_BRACE)
        while self._at(TokenKind.COMMAND):
            name = self._markup_command(self._take())
            if name == "fill-line" and self._accept(TokenKind.OPEN_BRACE):
                continue  # \fill-line { \center-column { ... } }: a column centred on the page
            asked.add(name)
            size = font_size(name, "".join(self._command_arguments(name)), size)
            if name in COLUMNS:
                align = COLUMN_ALIGNS.get(name, "")
                break
        lines: list[MarkupText] = []
        if asked & COLUMNS and self._accept(TokenKind.OPEN_BRACE):
            while self._index < end and not self._accept(TokenKind.CLOSE_BRACE):
                item = self._index
                self._skip_markup()
                after = self._index
                if after == item:  # nothing a markup can hold: step past it
                    self._take()
                    continue
                self._index = item
                found = self._markup_words(size)
                self._index = after
                if found is not None:
                    lines.append(
                        replace(
                            found,
                            align=align,
                            italic=found.italic or "italic" in asked,
                            bold=found.bold or ("bold" in asked and not found.plain),
                            plain=found.plain or bool(asked & PLAIN_WEIGHT),
                        )
                    )
        rest = self._tokens[self._index : end]
        self._index = end
        if braced and any(token.kind is not TokenKind.CLOSE_BRACE for token in rest):
            return []
        return lines

    def _finger_rows(self, first: int, end: int) -> tuple[str, ...]:
        r"""The lines of a markup that shows fingerings and nothing else, from the top.

        ``\finger "3"`` is one line, ``\finger \column { 1 "3 - 5" }`` is two, the second a change
        of finger on one key. Empty for a markup that shows anything besides.
        """
        self._index = first
        rows = self._finger_markup(end, False)
        self._index = end
        return tuple(rows or ())

    def _finger_markup(self, end: int, fingering: bool) -> list[str] | None:
        """The lines of the one markup ahead; None when it is not all fingerings."""
        stacked = False
        while self._index < end and self._at(TokenKind.COMMAND):
            name = self._markup_command(self._take())
            known = name not in self._markup_commands and name not in self._strings
            if name in MARKUP_WHOLE or name == "transparent" or not known:
                return None
            self._command_arguments(name)
            fingering = fingering or name == "finger"
            stacked = stacked or name in COLUMNS
        if not self._accept(TokenKind.OPEN_BRACE):
            row = finger_row(self._next_text(end))
            return [row] if fingering and row else None
        items: list[list[str]] = []
        while self._index < end and not self._accept(TokenKind.CLOSE_BRACE):
            item = self._finger_markup(end, fingering)
            if item is None:
                return None
            items.append(item)
        return [row for item in items for row in item] if stacked or len(items) == 1 else None

    def _next_text(self, end: int) -> str:
        """The next word or string, with what is written against it: ``5-4``."""
        word = ""
        while self._index < end:
            token = self._take()
            word += unquoted(token.text.removeprefix("#"))
            following = self._peek()
            if following is None or following.start != token.end or following.text == "}":
                break
        return word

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
        return _note_sign(name, self._command_arguments(name))

    def _command_arguments(self, name: str) -> list[str]:
        """Take the arguments a markup command needs that are not words, as written."""
        taken = []
        for _ in range(MARKUP_ARGUMENTS.get(name, 0)):
            if self._at(TokenKind.OPEN_BRACE):  # the duration of \note {4.} #1
                first = self._index
                self._skip_block()
                taken.append("".join(token.text for token in self._tokens[first : self._index]))
            elif self._peek():
                argument = self._take().text
                taken.append(argument + (self._spaced_number() if argument == "#" else ""))
        if name == "image" and self._at(TokenKind.STRING):
            self._take()  # the file: a picture has no words
        return taken

    def _spaced_number(self) -> str:
        r"""The number of ``\hspace # -1.0``, written apart from its ``#``."""
        number = ""
        token = self._peek()
        if token is not None and token.text == "-":
            number = self._take().text
            token = self._peek()
        if token is None or token.kind is not TokenKind.NUMBER:
            return number
        number += self._take().text
        while (part := self._peek()) is not None and part.start == self._tokens[
            self._index - 1
        ].end:
            if part.kind is not TokenKind.NUMBER and part.text != ".":
                break
            number += self._take().text
        return number

    # Settings that only shape the print -------------------------------------------------------

    def _skip_argument(self) -> None:
        if self._at_command("markup"):
            self._take()
            self._skip_markup()
        elif self._at(TokenKind.OPEN_BRACE):
            self._skip_block()
        elif self._at(TokenKind.DIRECTION, "-") or self._at(TokenKind.NUMBER):
            self._skip_number()
        elif self._peek() is not None:
            self._take()

    def _skip_number(self) -> None:
        """Skip a number such as ``-1.7`` written as an assigned value, or a list ``4,4``."""
        self._skip_one_number()
        while (
            (comma := self._peek()) is not None
            and comma.text == ","
            and (number := self._peek(1)) is not None
            and number.kind is TokenKind.NUMBER
        ):
            self._take()
            self._skip_one_number()
        under = self._peek(1)
        fraction = under is not None and under.kind is TokenKind.NUMBER
        if fraction and self._accept(TokenKind.PUNCTUATION, "/"):  # 3/4
            self._take()

    def _skip_one_number(self) -> None:
        self._accept(TokenKind.DIRECTION, "-")
        whole = self._accept(TokenKind.NUMBER)
        point = self._peek()
        if (
            whole is not None
            and point is not None
            and point.text == "."
            and point.start == whole.end
            and (digits := self._peek(1)) is not None
            and digits.kind is TokenKind.NUMBER
            and digits.start == point.end
        ):
            self._take()
            self._take()

    def _skip_path_and_value(self, assigns: bool, command: str = "") -> None:
        """Skip ``Staff.TimeSignature.stencil = ##f`` and the like, noting how tempos print."""
        start = self._index
        self._skip_path()
        while self._at(TokenKind.SCHEME):
            self._take()  # the old #'property #'subproperty spelling
        if assigns and self._accept(TokenKind.PUNCTUATION, "="):
            self._skip_argument()
        written = "".join(token.text for token in self._tokens[start : self._index])
        shown = tempo_display(command, written)
        # One sign only, as \once \omit Staff.TimeSignature hides one, turns nothing off.
        before = self._tokens[start - 2].text if start >= 2 else ""
        once = before in ONCE
        # \undo \omit Staff.TimeSignature hides nothing. Another score's signs are its own.
        for reading in () if before == "\\undo" else self._readings():
            if shown is not None:
                reading.tempo_shown = shown
            if once:
                continue
            if bar_numbers_hidden(command, written):
                reading.bar_numbers = False
            numbers = bar_number_look.with_settings(reading.bar_number_look, written)
            reading.bar_number_look = numbers
            reading.key_room = key_room.with_settings(reading.key_room, written)
            if written.startswith("Lyrics."):
                reading.lyric_look = lyric_look.with_settings(reading.lyric_look, written)
            if grob_hidden("BarLine", command, written):
                reading.bar_lines = False
            if grob_hidden("TimeSignature", command, written):
                reading.time_signatures = False

    def _skip_tweak(self) -> None:
        self._skip_path()
        self._skip_argument()
