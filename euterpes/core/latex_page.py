"""A LaTeX text block as a web page, for a device with no TeX: its formulas as MathML.

The desktop compiles a LaTeX block with a TeX program and keeps the picture. A phone has no
TeX, so it writes the block as a page its web view draws: the words as text, with the common
text commands (bold, italic, sizes, accents, dashes, line breaks), and each formula turned into
MathML by the converter it is given (on the phone, latex2mathml's). The page is set as the
desktop's: 10 pt type (20 px, as TeX's page is read at 144 dpi) on a line no wider than the
article class's 345 pt, so the picture it makes is drawn at the same size. Anything the phone
cannot draw is refused with what it was, rather than left out.
"""

from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Callable

from euterpes.core.text import N_, MarkedError

UNKNOWN_COMMAND = N_("The phone cannot draw \\{command} in a LaTeX block.")
UNKNOWN_ENVIRONMENT = N_("The phone cannot draw the {name} environment in a LaTeX block.")
BAD_FORMULA = N_("The phone could not read this formula: {formula}")
UNCLOSED = N_("Something opened in this LaTeX block is not closed: {opened}")
EMPTY = N_("The LaTeX block contains no visible text.")

# 10 pt at 144 dpi, and the article class's text width, 345 pt.
_FONT_PX = 20
_WIDTH_PX = 690

_STYLE = f"""
html, body {{ margin: 0; padding: 0; background: transparent; }}
body {{
  display: inline-block; max-width: {_WIDTH_PX}px; padding: 2px;
  font: {_FONT_PX}px/1.2 "Noto Serif", serif; color: #000;
}}
.par + .par {{ text-indent: 1.5em; }}
ul, ol {{ margin: 0.3em 0; padding-left: 1.5em; }}
math {{ font-size: 1em; }}
math[display="block"] {{ display: block; margin: 0.5em 0; text-align: center; }}
.sc {{ font-variant: small-caps; }}
code {{ font-family: monospace; }}
"""

# Commands that take one argument and set it in a style.
_STYLED = {
    "textbf": ("<b>", "</b>"),
    "textit": ("<i>", "</i>"),
    "emph": ("<i>", "</i>"),
    "textsl": ("<i>", "</i>"),
    "underline": ("<u>", "</u>"),
    "texttt": ("<code>", "</code>"),
    "textsc": ('<span class="sc">', "</span>"),
    "textrm": ("<span>", "</span>"),
    "textsf": ('<span style="font-family: sans-serif">', "</span>"),
    "textup": ('<span style="font-style: normal">', "</span>"),
    "textnormal": ('<span style="font-style: normal; font-weight: normal">', "</span>"),
    "textsuperscript": ("<sup>", "</sup>"),
    "textsubscript": ("<sub>", "</sub>"),
    "mbox": ("<span>", "</span>"),
    "text": ("<span>", "</span>"),
}

# Declarations: they style the rest of the group they are in. TeX's sizes, against 10 pt.
_SIZES = {
    "tiny": 0.5,
    "scriptsize": 0.7,
    "footnotesize": 0.8,
    "small": 0.9,
    "normalsize": 1.0,
    "large": 1.2,
    "Large": 1.44,
    "LARGE": 1.728,
    "huge": 2.074,
    "Huge": 2.488,
}
_DECLARED = {
    "bfseries": "font-weight: bold",
    "itshape": "font-style: italic",
    "slshape": "font-style: italic",
    "em": "font-style: italic",
    "upshape": "font-style: normal",
    "mdseries": "font-weight: normal",
    "scshape": "font-variant: small-caps",
    "ttfamily": "font-family: monospace",
    "sffamily": "font-family: sans-serif",
    "rmfamily": "font-family: serif",
    "centering": "display: block; text-align: center",
    **{name: f"font-size: {scale}em" for name, scale in _SIZES.items()},
}

# Commands that stand for a sign, and commands that are dropped as they change nothing here.
_SIGNS = {
    "ldots": "…",
    "dots": "…",
    "textellipsis": "…",
    "LaTeX": "LaTeX",
    "TeX": "TeX",
    "S": "§",
    "P": "¶",
    "dag": "†",
    "ddag": "‡",
    "copyright": "©",
    "textcopyright": "©",
    "textregistered": "®",
    "texttrademark": "™",
    "pounds": "£",
    "euro": "€",
    "textdegree": "°",
    "textbullet": "•",
    "textendash": "–",
    "textemdash": "—",
    "quad": "\u2003",
    "qquad": "\u2003\u2003",
    "enspace": "\u2002",
    "thinspace": "\u2009",
    ",": "\u2009",
    " ": " ",
    "%": "%",
    "&": "&",
    "#": "#",
    "_": "_",
    "$": "$",
    "{": "{",
    "}": "}",
    "textbackslash": "\\",
    "ss": "ß",
    "ae": "æ",
    "AE": "Æ",
    "oe": "œ",
    "OE": "Œ",
    "o": "ø",
    "O": "Ø",
    "aa": "å",
    "AA": "Å",
    "l": "ł",
    "L": "Ł",
    "i": "ı",
}
_DROPPED = {"noindent", "indent", "par", "relax", "hfill", "medskip", "bigskip", "smallskip"}

# Accents written before a letter: \'e, \"{o}, \c c. Each a combining mark.
_ACCENTS = {
    "'": "\u0301",
    "`": "\u0300",
    "^": "\u0302",
    '"': "\u0308",
    "~": "\u0303",
    "=": "\u0304",
    ".": "\u0307",
    "u": "\u0306",
    "v": "\u030c",
    "H": "\u030b",
    "c": "\u0327",
    "k": "\u0328",
    "r": "\u030a",
    "d": "\u0323",
    "b": "\u0331",
}

# Displayed formulas, by environment. latex2mathml aligns rows in split, not aligned, and
# centres them in a matrix of one column.
_ALIGNED = "\\begin{{split}}{}\\end{{split}}"
_CENTRED = "\\begin{{matrix}}{}\\end{{matrix}}"
_DISPLAYED = {
    "equation": "{}",
    "equation*": "{}",
    "displaymath": "{}",
    "math": "{}",
    "align": _ALIGNED,
    "align*": _ALIGNED,
    "gather": _CENTRED,
    "gather*": _CENTRED,
    "multline": _CENTRED,
    "multline*": _CENTRED,
}
_BLOCKS = {"center": "text-align: center", "flushleft": "", "flushright": "text-align: right"}

# Formulas by their opening and closing signs ($$ before $), and whether each is displayed.
_FORMULAS = (("$$", "$$", True), ("\\[", "\\]", True), ("$", "$", False), ("\\(", "\\)", False))
# What is typed for a sign in TeX's words, longest first.
_TYPED = (
    ("---", "—"),
    ("--", "–"),
    ("``", "“"),
    ("''", "”"),
    ("`", "‘"),
    ("'", "’"),
    ("~", " "),
)

_COMMAND = re.compile(r"\\([A-Za-z]+\*?|.)", re.DOTALL)
_BLANK_LINE = re.compile(r"\n[ \t]*\n\s*")
_ITEM = "\x00"  # where a list's \item starts one, until the list is written


class LatexPageError(MarkedError, ValueError):
    """What in a block the phone cannot draw: an English message, marked, and its values."""


MathML = Callable[[str, bool], str]
"""Writes one formula, displayed or not, as MathML; raises on one it cannot read."""


def block_page(text: str, mathml: MathML) -> str:
    """Return a LaTeX block as a whole web page, its formulas written by ``mathml``.

    Raises:
        LatexPageError: If the block holds something the phone cannot draw, or nothing.
    """
    body = _Reader(text, mathml).paragraphs()
    if not re.sub(r"<[^>]*>|\s", "", body):
        raise LatexPageError(EMPTY)
    return (
        '<!DOCTYPE html><html><head><meta charset="utf-8">'
        f"<style>{_STYLE}</style></head><body>{body}</body></html>"
    )


class _Reader:
    """Reads a block from left to right, writing its HTML."""

    def __init__(self, text: str, mathml: MathML) -> None:
        self.mathml = mathml
        # A % starts a comment, unless it is \%: it takes the line's end too, unless a blank
        # line follows, which still starts a paragraph. The \\ before a % is a line break.
        comment = r"(?<!\\)((?:\\\\)*)%[^\n]*(?:\n[ \t]*(?![\n \t]))?"
        self.text = re.sub(comment, r"\1", text).strip()
        self.at = 0

    def paragraphs(self) -> str:
        """The whole block, a paragraph wherever a line is left blank."""
        written = [""]
        while self.at < len(self.text):
            blank = _BLANK_LINE.match(self.text, self.at)
            if blank:
                self.at = blank.end()
                written.append("")
            else:
                written[-1] += self.next_piece()
        return "".join(f'<div class="par">{words}</div>' for words in written if words.strip())

    def until(self, closing: str) -> str:
        """Read up to ``closing`` and past it; return what was read, as HTML."""
        out: list[str] = []
        while self.at < len(self.text):
            if self.text.startswith(closing, self.at):
                self.at += len(closing)
                return "".join(out)
            out.append(self.next_piece())
        raise LatexPageError(UNCLOSED, opened=closing)

    def next_piece(self) -> str:
        """Read the next thing: a formula, a group, a command, a letter, or a blank line.

        A blank line met here is inside a group or an environment, whose tag it cannot close to
        begin a paragraph: it begins a line.
        """
        text, at = self.text, self.at
        blank = _BLANK_LINE.match(text, at)
        if blank:
            self.at = blank.end()
            return "<br>"
        for opening, closing, display in _FORMULAS:
            if text.startswith(opening, at):
                return self.math(len(opening), closing, display)
        if text[at] == "{":
            self.at += 1
            return f"<span>{self.until('}')}</span>"
        if text[at] == "\\":
            return self.command()
        for typed, sign in _TYPED:
            if text.startswith(typed, at):
                self.at += len(typed)
                return sign
        self.at += 1
        return html.escape(text[at])

    def math(self, skip: int, closing: str, display: bool) -> str:
        """Read a formula up to its closing sign and write it as MathML."""
        start = self.at + skip
        end = self.text.find(closing, start)
        while end > 0 and self.text[end - 1] == "\\" and closing == "$":
            end = self.text.find(closing, end + 1)  # \$ is a dollar inside the formula
        if end < 0:
            raise LatexPageError(UNCLOSED, opened=self.text[self.at : self.at + skip])
        self.at = end + len(closing)
        return self.formula(self.text[start:end], display)

    def formula(self, latex: str, display: bool) -> str:
        """Write one formula as MathML, or refuse it with what it was."""
        try:
            return self.mathml(latex, display)
        except Exception as error:  # a converter raises many kinds of error on a bad formula
            raise LatexPageError(BAD_FORMULA, formula=latex.strip()) from error

    def skip_spaces(self) -> None:
        """Pass the spaces and line ends here."""
        while self.at < len(self.text) and self.text[self.at] in " \t\n":
            self.at += 1

    def skip_option(self) -> None:
        """Pass an optional argument in brackets here, as a line break's space or an item's mark."""
        if self.at < len(self.text) and self.text[self.at] == "[":
            self.at = self.text.find("]", self.at) + 1 or len(self.text)

    def argument(self) -> str:
        """Read a command's argument: a group, or the next letter."""
        self.skip_spaces()
        if self.at >= len(self.text):
            return ""
        if self.text[self.at] == "{":
            self.at += 1
            return self.until("}")
        return self.next_piece()

    def raw_argument(self) -> str:
        """Read a group as it is written, as an environment's name."""
        match = re.match(r"\s*\{([^}]*)\}", self.text[self.at :])
        if match is None:
            return ""
        self.at += match.end()
        return match.group(1).strip()

    def command(self) -> str:
        """Read a command after its backslash and write what it stands for."""
        match = _COMMAND.match(self.text, self.at)
        if match is None:  # a backslash at the very end
            self.at += 1
            return ""
        name = match.group(1)
        self.at = match.end()
        if name.isalpha():
            self.skip_spaces()  # a space after a command's name only ends the name
        if name in _SIGNS:
            return html.escape(_SIGNS[name])
        if name in _DROPPED:
            return ""
        if name in _STYLED:
            opening, closing = _STYLED[name]
            return f"{opening}{self.argument()}{closing}"
        if name in _DECLARED:
            # It styles the rest of the group, up to the brace that closes it.
            rest = self.rest_of_group()
            return f'<span style="{_DECLARED[name]}">{rest}</span>'
        if name in _ACCENTS:
            letter = html.unescape(re.sub(r"<[^>]*>", "", self.argument()))
            marked = unicodedata.normalize("NFC", letter[:1] + _ACCENTS[name]) + letter[1:]
            return html.escape(marked)
        return self.structure(name)

    def structure(self, name: str) -> str:
        """Write a command that shapes the block: a line break, a list's item, an environment."""
        if name in ("\\", "newline", "linebreak"):
            self.skip_option()
            return "<br>"
        if name == "item":
            self.skip_option()
            return _ITEM
        if name == "begin":
            return self.environment(self.raw_argument())
        raise LatexPageError(UNKNOWN_COMMAND, command=name)

    def rest_of_group(self) -> str:
        """Read to the end of the group a declaration is in, leaving its brace to be read."""
        out: list[str] = []
        while self.at < len(self.text):
            if self.text[self.at] == "}" or self.text.startswith("\\end{", self.at):
                break
            out.append(self.next_piece())
        return "".join(out)

    def environment(self, name: str) -> str:
        """Read an environment to its end and write it."""
        end = f"\\end{{{name}}}"
        if name in _DISPLAYED:
            stop = self.text.find(end, self.at)
            if stop < 0:
                raise LatexPageError(UNCLOSED, opened=f"\\begin{{{name}}}")
            inner = self.text[self.at : stop]
            self.at = stop + len(end)
            return self.formula(_DISPLAYED[name].format(inner), True)
        if name in _BLOCKS:
            inner = self.until(end)
            return f'<div style="{_BLOCKS[name]}">{inner}</div>'
        if name in ("itemize", "enumerate"):
            inner = self.until(end)
            items = [item for item in inner.split(_ITEM) if re.sub(r"<br>|\s", "", item)]
            tag = "ul" if name == "itemize" else "ol"
            return f"<{tag}>" + "".join(f"<li>{item}</li>" for item in items) + f"</{tag}>"
        raise LatexPageError(UNKNOWN_ENVIRONMENT, name=name)
