r"""A top-level ``\markup`` whose items stand side by side, read as a tree of boxes.

``\fill-line`` sets columns and rules apart across the page, which lines of words one under
another cannot say: a heading in two languages, a legend of signs beside its translation.
A ``\box`` round a column of ``\justify-line`` lines is read so too: a page of prose in a frame,
and so is a markup holding an ``\image``.
A line whose words differ in weight or slant is read so as well, as a paragraph has one style.
Only such markups are read this way; every other one stays a paragraph of words.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import replace

from euterpes.core.engraving.primitives import UNDERLINE
from euterpes.core.lilypond.lexer import Token, TokenKind
from euterpes.core.lilypond.markup_reader import (
    FONT_SIZES,
    FONT_STEPS,
    SUPERSCRIPT,
    font_size,
    unquoted,
)
from euterpes.core.lilypond.page_markup import _joined
from euterpes.core.model import MarkupBox

_COLUMNS = {
    "\\column": "left",
    "\\left-column": "left",
    "\\center-column": "center",
    "\\right-column": "right",
}
_ROWS = {"\\line": "row", "\\fill-line": "fill", "\\concat": "concat"}
_ARGUMENT = frozenset(
    {
        "\\vspace",
        "\\fontsize",
        "\\draw-line",
        "\\musicglyph",
        "\\hspace",
        "\\raise",
        "\\char",
        "\\override",
        "\\image",
        "\\with-url",
    }
)
_PLAIN = {"\\upright": ("italic",), "\\normal-text": ("bold", "italic")}
_PLAIN |= {"\\medium": ("bold",), "\\normal-weight": ("bold",)}
_DRAWN = frozenset(  # a markup of these alone loses nothing when read as boxes
    {*_ROWS, *_COLUMNS, *_ARGUMENT, *_PLAIN, "\\roman", "\\serif", "\\markup"}
    | {"\\justify-line", "\\box", "\\null", "\\bold", "\\italic", "\\underline", "\\super"}
    | {"\\" + name for name in (*FONT_SIZES, *FONT_STEPS)}
)
_SKIP = re.compile(r"baseline-skip\s*\.\s*(\d+(?:\.\d+)?)")
_WIDTH = re.compile(r"line-width\s*\.\s*(\d+(?:\.\d+)?)")
_NUMBERS = re.compile(r"-?\d+(?:\.\d+)?")


def markup_boxes(tokens: Sequence[Token]) -> MarkupBox | None:
    r"""The tree of a markup that words one under another would not say; None for any other."""
    words = _joined(tokens)
    if words and words[0].text == "\\vspace":  # room of its own between what stands around it
        return _item(words, 0, MarkupBox("text"))[0]
    commands = {t.text for t in words if t.kind is TokenKind.COMMAND}
    framed = {"\\box", "\\justify-line"} <= commands and commands & set(_COLUMNS)
    set_apart = commands & {"\\fill-line", "\\line"} and commands & (
        set(_COLUMNS) | {"\\draw-line", "\\raise"}
    )
    needed = "\\image" in commands or framed or set_apart
    if not needed and not commands <= _DRAWN:
        return None
    found, _ = _item(words, 0, MarkupBox("text"))
    if needed or _room_between(words) or (found is not None and _mixed(found)):
        return found
    return None


def _mixed(box: MarkupBox) -> bool:
    """Whether the words of one line differ in weight or slant."""
    if box.kind in _ROWS.values() and len({(w.bold, w.italic) for w in _words_of(box)}) > 1:
        return True
    return any(_mixed(child) for child in box.children)


def _words_of(box: MarkupBox) -> Iterator[MarkupBox]:
    if box.kind == "text":
        yield box
    for child in box.children:
        yield from _words_of(child)


def _room_between(tokens: Sequence[Token]) -> bool:
    r"""Whether an ``\hspace`` stands after a word: room that running words would lose."""
    written = (TokenKind.STRING, TokenKind.WORD)
    first = next((at for at, t in enumerate(tokens) if t.kind in written), len(tokens))
    return any(t.text == "\\hspace" for t in tokens[first + 1 :])


def _item(tokens: Sequence[Token], at: int, style: MarkupBox) -> tuple[MarkupBox | None, int]:
    """One markup from ``at``, in the style of the commands before it; and where it ends."""
    while at < len(tokens):
        token = tokens[at]
        at += 1
        if token.kind is TokenKind.CLOSE_BRACE:  # nothing to style: the outer markup's end
            return None, at - 1
        if token.kind is TokenKind.COMMAND:
            found, at, style = _command(token.text, tokens, at, style)
            if found is not None:
                return found, at
        elif token.kind is TokenKind.OPEN_BRACE:
            children, at = _children(tokens, at - 1, style)
            return MarkupBox("row", children=children), at
        elif token.kind in (TokenKind.STRING, TokenKind.WORD):
            return replace(style, text=unquoted(token.text)), at
    return None, at


def _command(
    name: str, tokens: Sequence[Token], at: int, style: MarkupBox
) -> tuple[MarkupBox | None, int, MarkupBox]:
    """What a command makes: a box, or None and the style of what follows it."""
    if name in _ROWS or name in _COLUMNS:
        children, at = _children(tokens, at, style)
        kind = _COLUMNS.get(name) or _ROWS[name]
        skip = style.amount if name in _COLUMNS else 0.0
        return MarkupBox(kind, children=children, amount=skip), at, style
    if name in ("\\justify-line", "\\box"):
        return _boxed(name, tokens, at, style)
    if name in _ARGUMENT:
        return _with_argument(name, tokens, at, style)
    if name == "\\null":
        return MarkupBox("null"), at, style
    if name in ("\\underline", "\\super"):
        inner, at = _item(tokens, at, style)
        return (None if inner is None else _marked(inner, name)), at, style
    return None, at, _restyled(name, style)


def _boxed(
    name: str, tokens: Sequence[Token], at: int, style: MarkupBox
) -> tuple[MarkupBox | None, int, MarkupBox]:
    """As :func:`_command`, for the justified line and the frame."""
    if name == "\\justify-line":
        children, at = _children(tokens, at, style)
        return MarkupBox("spread", children=children, across=style.across), at, style
    inner, at = _item(tokens, at, style)
    return MarkupBox("frame", children=(inner,) if inner else ()), at, style


def _restyled(name: str, style: MarkupBox) -> MarkupBox:
    """The style a command leaves for what follows it: bold, italic, plain or a font size."""
    if name == "\\bold":
        return replace(style, bold=True)
    if name == "\\italic":
        return replace(style, italic=True)
    if name in _PLAIN:
        bold, italic = (
            kept and word not in _PLAIN[name]
            for word, kept in (("bold", style.bold), ("italic", style.italic))
        )
        return replace(style, bold=bold, italic=italic)
    return replace(style, size=font_size(name[1:], "", style.size))


def _marked(box: MarkupBox, name: str) -> MarkupBox:
    r"""The box with its words underlined (``\underline``) or raised (``\super``)."""
    text = box.text
    if box.kind == "text" and name == "\\super":
        text = text.translate(SUPERSCRIPT)
    elif box.kind == "text":
        text = "".join(letter + UNDERLINE for letter in text)
    return replace(box, text=text, children=tuple(_marked(child, name) for child in box.children))


def _with_argument(
    name: str, tokens: Sequence[Token], at: int, style: MarkupBox
) -> tuple[MarkupBox | None, int, MarkupBox]:
    """As :func:`_command`, for a command that takes an argument first."""
    argument, at = _argument(tokens, at)
    if name == "\\image":  # axis, size and file: \image #Y #16 "fingering.png"
        size, at = _argument(tokens, at)
        file, at = _argument(tokens, at)
        found = _NUMBERS.findall(size)
        picture = MarkupBox(
            "image",
            text=unquoted(file),
            amount=float(found[0]) if found else 0.0,
            across=1.0 if argument.endswith("X") else 0.0,  # sized by its width
        )
        return picture, at, style
    if name == "\\override":  # the two settings read: a column's line pitch, a line's width
        skip, wide = _SKIP.search(argument), _WIDTH.search(argument)
        style = replace(style, amount=float(skip[1]) if skip else style.amount)
        return None, at, replace(style, across=float(wide[1]) if wide else style.across)
    if name == "\\with-url":
        return None, at, replace(style, url=unquoted(argument.lstrip("#")))
    numbers = [float(n) for n in _NUMBERS.findall(argument)]
    first = numbers[0] if numbers else 0.0
    if name == "\\fontsize":
        return None, at, replace(style, size=style.size + first)
    if name == "\\musicglyph":
        return MarkupBox("glyph", text=unquoted(argument.lstrip("#"))), at, style
    if name == "\\char":  # a character by its number: #169, ##x00A9
        digits = argument.replace(" ", "").lstrip("#")
        code = int(digits[1:], 16) if digits.startswith("x") else int(first)
        return replace(style, text=chr(code)), at, style
    if name == "\\raise":  # what follows, moved up
        raised, at = _item(tokens, at, style)
        children = (raised,) if raised else ()
        return MarkupBox("raise", amount=first, children=children), at, style
    if name == "\\draw-line":
        across = max(numbers[0], 0.0) if len(numbers) > 1 else 0.0
        return MarkupBox("rule", amount=numbers[-1] if numbers else 0.0, across=across), at, style
    kind = "space" if name == "\\vspace" else "null"  # \hspace is room across
    return MarkupBox(kind, amount=first), at, style


def _argument(tokens: Sequence[Token], at: int) -> tuple[str, int]:
    """The command's argument as written: one token, or a Scheme value with its parentheses."""
    text, depth, end = "", 0, None
    while at < len(tokens):
        token = tokens[at]
        if text and depth == 0 and token.start != end:
            break
        text += token.text + " "
        depth += token.text.count("(") - token.text.count(")")
        end = token.end
        at += 1
        if depth == 0 and token.text[-1:] not in ("#", "'"):
            break
    return text.strip(), at


def _children(
    tokens: Sequence[Token], at: int, style: MarkupBox
) -> tuple[tuple[MarkupBox, ...], int]:
    """The markups in the braces that open at ``at``."""
    if at >= len(tokens) or tokens[at].kind is not TokenKind.OPEN_BRACE:
        return (), at
    at += 1
    found: list[MarkupBox] = []
    while at < len(tokens) and tokens[at].kind is not TokenKind.CLOSE_BRACE:
        box, at = _item(tokens, at, style)
        if box is not None:
            found.append(box)
    return tuple(found), at + 1
