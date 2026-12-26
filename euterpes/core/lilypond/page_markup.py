r"""The page headers and footers a ``\paper`` block writes: the page number and the footer.

LilyPond builds them from markups (``oddHeaderMarkup``, ``evenFooterMarkup`` ...): a
``\fill-line`` sets its items apart across the page, so the page number's place among them
says where it stands, and ``\if \on-first-page`` keeps lines to the first page. The words are
read line by line, each ``\line`` or ``\fill-line`` one line, with its indent, the width a
``\justify-line`` spreads it to and the size and style of each piece of it.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field, replace
from itertools import pairwise

from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.markup_reader import font_size, unquoted
from euterpes.core.model import FooterLine, TextRun

PAGE_NUMBER = "page:page-number-string"
"""The property a markup prints the page number with."""

_INLINE = frozenset({"\\line", "\\concat"})
"""The lines that go on the line they are written in."""
_LINES = _INLINE | {"\\fill-line", "\\justify-line", "\\wordwrap", "\\justify"}
_FIRST_PAGE = frozenset({"\\on-first-page", "\\on-first-page-of-part"})
_LAST_PAGE = frozenset({"\\on-last-page", "\\on-last-page-of-part"})
_BRACES = (TokenKind.OPEN_BRACE, TokenKind.CLOSE_BRACE)
_MEASURED = frozenset({"\\fontsize", "\\hspace", "\\vspace", "\\lower", "\\raise", "\\pad-markup"})
"""Commands a number follows, which is no word then."""
_NO_WORDS = {*_BRACES, TokenKind.STRING, TokenKind.COMMAND, TokenKind.SCHEME}
_NUMBER = "\0"
"""Stands for the page number among a line's words."""


def markup_settings(tokens: Sequence[Token]) -> dict[str, list[Token]]:
    r"""Each ``name = \markup ...`` of a block, by name: the tokens of its markup."""
    found: dict[str, list[Token]] = {}
    depth, name, current = 0, "", None
    for index, token in enumerate(tokens):
        inside = depth  # how deep the token stands, its own brace not counted
        if token.kind is TokenKind.OPEN_BRACE:
            depth += 1
        elif token.kind is TokenKind.CLOSE_BRACE:
            depth -= 1
            inside = depth
        if inside == 1 and token.kind is TokenKind.WORD and _assigns(tokens, index):
            name, current = token.text, None
            continue
        if inside == 1 and name and token.text == "\\markup" and current is None:
            current = found.setdefault(name, [])
            continue
        if current is not None and inside >= 1:
            current.append(token)
    return found


def _assigns(tokens: Sequence[Token], index: int) -> bool:
    following = tokens[index + 1] if index + 1 < len(tokens) else None
    return following is not None and following.text == "="


_PLAIN = TextRun("")
"""Words no command says anything about."""


@dataclass(frozen=True, slots=True)
class _Word:
    r"""Words written as one string.

    Attributes:
        run: The words, how they are set and how far after those before them (``\hspace``).
        at: Where the string stands among the tokens.
        glued: Whether no space parts it from the words before it (``\concat``).
    """

    run: TextRun
    at: int
    glued: bool = False


@dataclass
class _Frame:
    lined: bool
    first_only: bool
    words: list[_Word] = field(default_factory=list)
    start: int = 0
    """Where its brace stands among the tokens."""
    part_first: bool = False
    r"""Whether only the first page of a ``\bookpart`` prints it."""
    later_only: bool = False
    r"""Whether every page but the first prints it (``\unless \on-first-page``)."""
    column: bool = False
    r"""Whether it is a ``\column``: each word written in it straight is a line."""
    filled: bool = False
    r"""Whether it is a ``\fill-line``: its words stand apart across the page."""
    inline: bool = False
    r"""Whether it is a ``\line`` or a ``\concat``, part of a line it is written in."""
    glued: bool = False
    r"""Whether it is a ``\concat``: no space parts its words."""
    look: TextRun = _PLAIN
    """How the commands before it and around it set its words, and the room it leaves before."""
    last_only: bool = False
    """Whether only the last page prints it."""
    skip: float = 0.0
    """How far apart the lines of a column stand (``baseline-skip``); 0 for LilyPond's own."""
    pad: float = 0.0
    """How much room a column leaves around itself (``\\pad-markup``)."""
    begun: bool = False
    """Whether a column holds a line already."""
    cells: list[tuple[int, MarkupLine]] = field(default_factory=list)
    """The lines set as items of a ``\\fill-line``, each with its place among them."""
    combined: int = 0
    """How many more lines are set over the last of those (``\\combine``)."""
    combining: int = 0
    """How many ``\\combine`` stand before the next of them."""
    ended: int = 0
    """Where the last of them ends among the tokens."""

    def item(self, line: MarkupLine, at: int) -> None:
        """Take a line that ends ``at`` a token for the next item, or for more of the last."""
        if self.combined:
            self.combined -= 1
        else:
            self.words.append(_Word(TextRun(""), at))
        self.combined += self.combining
        self.combining, self.ended = 0, at
        self.cells.append((len(self.words) - 1, line))

    def of_pages(self, pages: str) -> _Frame:
        """The frame, its words for the pages a condition before it says (:func:`_pages`)."""
        self.first_only |= pages == "page"
        self.part_first |= pages in ("part", "later-part")
        self.later_only |= pages in ("later", "later-part")
        self.last_only |= pages == "last"
        return self


@dataclass(frozen=True, slots=True)
class MarkupLine:
    r"""A line of a header or footer markup, as it is set.

    Attributes:
        words: Its words, each with its own size and style, the page number among them as
            :data:`_NUMBER`. Those of a ``\fill-line`` are its items; else they are the whole
            text, with its spaces.
        filled: Whether a ``\fill-line`` sets them apart across the page.
        first_only: Whether only the first page prints it.
        spread: The width a ``\justify-line`` spreads it to, in staff spaces; 0 for none.
        indent: The room before it (``\hspace``), in staff spaces.
        part_first: Whether only the first page of each part prints it
            (``\on-first-page-of-part``).
        later_only: Whether every page but the first prints it.
        last_only: Whether only the last page prints it.
        gap: How far under the line before it stands, as the column asks; 0 for LilyPond's own.
        pad: How much room its column leaves around itself.
        side: Where it stands across the page, for an item of a ``\fill-line``; else empty.
        beside: Whether it stands level with the line before it.
    """

    words: tuple[TextRun, ...]
    filled: bool
    first_only: bool
    spread: float = 0.0
    indent: float = 0.0
    part_first: bool = False
    later_only: bool = False
    last_only: bool = False
    gap: float = 0.0
    pad: float = 0.0
    side: str = ""
    beside: bool = False


_A_SPACE = 0.25
"""The least gap that parts two words, in staff spaces."""
SPREAD = re.compile(r"line-width\s*\.\s*(\d+(?:\.\d+)?)\s*\)")
r"""The width ``\override #'(line-width . 108.6)`` gives a markup, tokens joined."""
_NUMBER_GIVEN = re.compile(r"#?(-?\d+(?:\.\d+)?)$")
_WORD_SPACE = re.compile(r"word-space\s*\.\s*(\d+(?:\.\d+)?)\s*\)")
_WORD_ROOM = 0.6
r"""The room a ``\line`` leaves between two words of the plain size, in staff spaces."""
_INDENT = re.compile(r"\\hspace#?(\d+(?:\.\d+)?)")
_PAD = re.compile(r"\\pad-markup#?(\d+(?:\.\d+)?)")
_SKIP = re.compile(r"baseline-skip\s*\.\s*(\d+(?:\.\d+)?)\s*\)")


def _look(tokens: Sequence[Token], at: int, around: TextRun) -> TextRun:
    """How what stands ``at`` a token is set, by the commands right before it.

    ``around`` tells how the block it stands in is.
    """
    look = replace(around, gap=0.0)
    own = tokens[_written_from(tokens, at) : at]
    for command, argument in pairwise([*own, None]):
        given = argument.text if argument else ""
        if command is None or command.kind is not TokenKind.COMMAND:
            continue
        size = font_size(command.text[1:], given, look.size)
        if size != look.size:  # the room between words grows with them
            room = look.word_space * 2 ** ((size - look.size) / 6)
            look = replace(look, size=size, word_space=room)
        elif command.text == "\\hspace" and (number := _NUMBER_GIVEN.match(given)):
            look = replace(look, gap=look.gap + float(number[1]))
        elif spaced := _WORD_SPACE.search(given):
            look = replace(look, word_space=float(spaced[1]))
    written = {*around.style.split(), *(token.text.removeprefix("\\") for token in own)}
    return replace(look, style=" ".join(name for name in ("bold", "italic") if name in written))


def _written_from(tokens: Sequence[Token], at: int) -> int:
    """Where the commands before a token begin: after the brace or the string before them."""
    ends = (*_BRACES, TokenKind.STRING)
    return next((n + 1 for n in reversed(range(at)) if tokens[n].kind in ends), 0)


def _spread_and_indent(tokens: Sequence[Token], start: int, frame: _Frame) -> tuple[float, float]:
    """The width a line is spread to and the room before it, by the tokens from ``start`` on."""
    written = "".join(token.text for token in tokens[start:])
    spread = SPREAD.search(written) if "\\justify-line" in written else None
    first = frame.words[0].at if frame.words else start
    indent = _INDENT.search("".join(token.text for token in tokens[start:first]))
    return float(spread[1]) if spread else 0.0, float(indent[1]) if indent else 0.0


def _joined(tokens: Sequence[Token]) -> list[Token]:
    r"""The tokens with each hyphenated command whole: ``\fill`` ``-`` ``line`` as one."""
    out: list[Token] = []
    for token in tokens:
        last = out[-1] if out else None
        if (
            last is not None
            and last.kind is TokenKind.COMMAND
            and last.end == token.start
            and (token.text == "-" or (last.text.endswith("-") and token.kind is TokenKind.WORD))
        ):
            out[-1] = Token(TokenKind.COMMAND, last.text + token.text, last.start, token.end)
        else:
            out.append(token)
    return out


def _worded(tokens: Sequence[Token]) -> list[Token]:
    """The tokens with each word written without quotes as a string.

    Only a block holds such words here: what stands after a markup without one is no part of it.
    """
    out: list[Token] = []
    depth = 0
    for token in tokens:
        depth += (token.kind is TokenKind.OPEN_BRACE) - (token.kind is TokenKind.CLOSE_BRACE)
        last = out[-1] if out else token
        if last.text == "-" and len(out) > 1 and out[-2].text in _MEASURED:  # \\fontsize -2
            out[-1] = Token(TokenKind.SCHEME, f"-{token.text}", last.start, token.end)
            continue
        asked = last.text in _MEASURED and (_NUMBER_GIVEN.match(token.text) or token.text == "-")
        if not depth or token.kind in _NO_WORDS or asked:
            out.append(token)
            continue
        start, before = token.start, ""
        if last.kind is TokenKind.STRING and last.end == token.start:
            start, before = last.start, out.pop().text[1:-1]
        out.append(Token(TokenKind.STRING, f'"{before}{token.text}"', start, token.end))
    return out


def _closed(stack: list[_Frame], lines: list[MarkupLine], tokens: Sequence[Token], at: int) -> None:
    r"""End the innermost block: a line of its own, or its words given to the one around it.

    A line is indented as the outermost line around it asks: ``\line { \hspace #3
    \justify-line { ... } }`` is one line.
    """
    frame = stack.pop()
    outer = stack[-1]
    parted = not frame.lined or (
        frame.inline and outer.lined and not outer.filled and (len(stack) > 1 or frame.glued)
    )
    if parted:
        words = [word for word in frame.words if word.run.text]
        for number, word in enumerate(words):
            if not number:  # it stands as the block does
                gap = word.run.gap + frame.look.gap
                word = replace(word, run=replace(word.run, gap=gap), glued=outer.glued)
            outer.words.append(word)
    elif frame.cells or any(word.run.text for word in frame.words):
        start = next((f.start for f in stack[1:] if f.lined), frame.start)
        if outer.filled:  # an item of its own, after those before it
            start = max(outer.start, outer.ended, *(word.at for word in outer.words))
        spread, indent = _spread_and_indent(tokens[: at + 1], start, frame)
        line = MarkupLine(
            tuple(word.run for word in frame.words) if frame.filled else _spaced(frame.words),
            frame.filled,
            frame.first_only,
            spread,
            indent,
            frame.part_first,
            frame.later_only,
            frame.last_only,
            pad=frame.pad,
        )
        if outer.filled:
            outer.item(line, at)
        else:
            lines += _level_lines(frame, line, _gap(stack))


def _spaced(words: Sequence[_Word]) -> tuple[TextRun, ...]:
    r"""The words of one line as pieces, with the spaces between them.

    ``\line`` parts two words by about a space of the font, or by the ``word-space`` it is given,
    and by any ``\hspace`` between them besides.
    """
    found: list[TextRun] = []
    for word in words:
        run = word.run
        if not run.text:
            continue
        if not found:
            found.append(replace(run, gap=0.0))
            continue
        last = found[-1]
        room = 0.0 if word.glued else run.word_space
        if run.gap:
            room = room or (0.0 if word.glued else _WORD_ROOM * run.scale)
            found.append(replace(run, gap=round(run.gap + room, 2)))
        elif _NUMBER not in (last.text, run.text) and _alike(last, run, word.glued):
            found[-1] = replace(last, text=last.text + ("" if word.glued else " ") + run.text)
        elif room:
            found.append(replace(run, gap=round(room, 2)))
        else:
            if not word.glued and last.text != _NUMBER:
                found[-1] = replace(last, text=f"{last.text} ")
            found.append(run)
    return tuple(found)


def _alike(last: TextRun, run: TextRun, glued: bool) -> bool:
    """Whether a piece goes on as the one before it is set."""
    if (last.size, last.style, last.word_space) != (run.size, run.style, run.word_space):
        return False
    return not run.word_space or not (glued or " " in run.text)


def _level_lines(frame: _Frame, line: MarkupLine, gap: float) -> Iterator[MarkupLine]:
    r"""The lines set as items of a ``\fill-line``, if it has any, and the line of its words."""
    beside = False
    for at, item in frame.cells:
        yield replace(
            item, side=side_of(at, len(frame.words)), gap=0.0 if beside else gap, beside=beside
        )
        beside = True
    if any(word.text for word in line.words):
        yield replace(line, gap=0.0 if beside else gap, beside=beside)


def side_of(at: int, items: int) -> str:
    r"""Where an item of a ``\fill-line`` stands across the page: its last at the right."""
    if items == 1:
        return "center"
    return "left" if at == 0 else "right" if at == items - 1 else "center"


def _gap(stack: Sequence[_Frame]) -> float:
    """How far under the line before the next one stands: as the columns around it ask.

    The first line of a column inside another is a line of the outer one.
    """
    gap = 0.0
    for frame in reversed(stack):
        if frame.column:
            if frame.begun:
                gap = frame.skip
                break
            frame.begun = True
    return gap


def _asked(setting: re.Pattern[str], tokens: Sequence[Token], otherwise: float) -> float:
    """The number the commands right before a brace set, else ``otherwise``."""
    start = next((n for n in reversed(range(len(tokens))) if tokens[n].kind in _BRACES), -1)
    asked = setting.search("".join(token.text for token in tokens[start + 1 :]))
    return float(asked[1]) if asked else otherwise


def _pages(condition: str, unless: bool) -> str:
    r"""Which pages a condition of ``\if`` or ``\unless`` keeps a block to."""
    if condition in _LAST_PAGE:
        return "" if unless else "last"
    if unless:
        return "later-part" if condition.endswith("-part") else "later"
    return "part" if condition.endswith("-part") else "page"


def _column_line(
    column: _Frame, words: tuple[TextRun, ...], pending: str, gap: float = 0.0
) -> MarkupLine:
    r"""A word written straight in a ``\column``, which is a line of it."""
    own = replace(column).of_pages(pending)
    return MarkupLine(
        words,
        False,
        own.first_only,
        part_first=own.part_first,
        later_only=own.later_only,
        last_only=own.last_only,
        gap=gap,
        pad=own.pad,
    )


def _loose(outer: _Frame, pages: str) -> list[MarkupLine]:
    """The line of the words outside any braces, if there are any.

    ``pages`` says which pages they are for, as a condition before them does.
    """
    words = _spaced(outer.words)
    return [_column_line(outer, words, pages)] if words else []


def markup_lines(tokens: Sequence[Token]) -> list[MarkupLine]:
    r"""The lines of a markup, each with whether it is a ``\fill-line`` and for page one only.

    The page number stands among the words as :data:`_NUMBER`.
    """
    lines: list[MarkupLine] = []
    stack: list[_Frame] = [_Frame(lined=True, first_only=False)]
    pending_kind = ""
    pending_first = ""  # which pages the next block is for: see _pages
    unless = False
    joined = _worded(_joined(tokens))
    for at, token in enumerate(joined):
        stack[-1].combining += token.text == "\\combine"
        if token.kind is TokenKind.COMMAND and token.text in _LINES | {"\\column"}:
            pending_kind = token.text
        elif token.kind is TokenKind.COMMAND and token.text == "\\unless":
            unless = True
        elif token.kind is TokenKind.COMMAND and token.text in _FIRST_PAGE | _LAST_PAGE:
            pending_first, unless = _pages(token.text, unless), False
        elif token.kind is TokenKind.OPEN_BRACE:
            outer = stack[-1]
            # Words in braces alone are one item of a \\fill-line, as those of a \\line are.
            lined = pending_kind != "\\column" if pending_kind else outer.filled
            frame = _Frame(
                lined,
                outer.first_only,
                start=at,
                part_first=outer.part_first,
                later_only=outer.later_only,
                column=pending_kind == "\\column",
                filled=pending_kind == "\\fill-line",
                inline=pending_kind in _INLINE,
                glued=pending_kind == "\\concat",
                look=_look(joined, at, outer.look),
                last_only=outer.last_only,
                skip=_asked(_SKIP, joined[:at], outer.skip),
                pad=_asked(_PAD, joined[:at], outer.pad),
            )
            stack.append(frame.of_pages(pending_first))
            pending_kind, pending_first = "", ""
        elif token.kind is TokenKind.CLOSE_BRACE and len(stack) > 1:
            _closed(stack, lines, joined, at)
        elif token.kind is TokenKind.STRING or PAGE_NUMBER in token.text:
            text = unquoted(token.text) if token.kind is TokenKind.STRING else _NUMBER
            frame = stack[-1]
            run = replace(_look(joined, at, frame.look), text=text)
            if frame.column and text != _NUMBER:  # a line of the column
                lines.append(_column_line(frame, (run,), pending_first, _gap(stack)))
                pending_first = ""
            elif frame.filled and (frame.combining or frame.combined):
                frame.item(_column_line(frame, (run,), ""), at)
            else:
                frame.words.append(_Word(run, at, frame.glued))
    return lines + _loose(stack[0], pending_first)


def page_number_side(tokens: Sequence[Token]) -> str | None:
    """Where a header or footer markup puts the page number: left, center or right.

    None if it prints none.
    """
    for line in markup_lines(tokens):
        words = [word.text for word in line.words]
        if _NUMBER not in words:
            continue
        return side_of(words.index(_NUMBER), len(words)) if line.filled else line.side or "center"
    return None


_LOWER = re.compile(r"\\lower#?(\d+(?:\.\d+)?)")


def page_number_drop(tokens: Sequence[Token]) -> float:
    r"""How far a header markup lowers its page number (``\lower``), in staff spaces."""
    lowered = _LOWER.search("".join(token.text for token in tokens))
    return float(lowered[1]) if lowered else 0.0


_RAISE = re.compile(r"^(?:\\with-dimensions-from\\null)?\\raise#?(\d+(?:\.\d+)?)")


def text_of(runs: Iterable[TextRun]) -> str:
    """The words of a line's pieces, a space where they stand apart."""
    text = ""
    for run in runs:
        parted = run.gap >= _A_SPACE and text and not text.endswith(" ")
        text += (" " if parted else "") + run.text
    return text


def _trimmed(runs: Sequence[TextRun]) -> tuple[TextRun, ...]:
    """The pieces of a line without spaces at its ends."""
    first = replace(runs[0], text=runs[0].text.lstrip(), gap=0.0)
    kept = [first, *runs[1:]]
    kept[-1] = replace(kept[-1], text=kept[-1].text.rstrip())
    return tuple(run for run in kept if run.text)


def footer_lines(tokens: Sequence[Token]) -> tuple[FooterLine, ...]:
    r"""The lines a footer markup prints, the page number left out.

    The items of a ``\fill-line`` stand apart on one line: the first at the left, the last
    at the right, any between them in the middle.
    """
    found: list[FooterLine] = []
    for line in markup_lines(tokens):
        words = line.words
        shown = [at for at, word in enumerate(words) if word.text and word.text != _NUMBER]
        if not shown:
            continue
        if not line.filled:
            runs = _trimmed([words[at] for at in shown])
            if not runs:  # nothing but spaces
                continue
            plain = len(runs) == 1 and not runs[0].word_space
            found.append(
                FooterLine(
                    text_of(runs),
                    line.side or "left",
                    line.first_only,
                    size=max(run.size for run in runs),
                    spread=line.spread,
                    indent=line.indent,
                    part_first=line.part_first,
                    style=runs[0].style if plain else "",
                    runs=() if plain else runs,
                    later_only=line.later_only,
                    last_only=line.last_only,
                    gap=line.gap,
                    pad=line.pad,
                    beside=line.beside,
                )
            )
            continue
        for order, at in enumerate(shown):
            found.append(
                FooterLine(
                    words[at].text,
                    side_of(at, len(words)),
                    line.first_only,
                    size=words[at].size,
                    part_first=line.part_first,
                    style=words[at].style,
                    beside=order > 0 or line.beside,
                    later_only=line.later_only,
                    last_only=line.last_only,
                    gap=0.0 if order or line.beside else line.gap,
                    pad=line.pad,
                )
            )
    raised = _RAISE.match("".join(token.text for token in _joined(tokens)))  # the whole's
    if raised:
        return tuple(replace(line, raised=float(raised[1])) for line in found)
    return tuple(found)
