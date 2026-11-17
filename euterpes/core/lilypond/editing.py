r"""Edits of the score as edits of its text: pure functions that return a :class:`TextEdit`.

The text is the truth. A change made on the staff or in a dialog is worked out here as a change
to the LilyPond text, applied by the editor like typing (so it can be undone), and the score is
then read again from the new text. Nothing here changes a score model and writes it back.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.lilypond.lexer import significant, tokenize
from euterpes.core.lilypond.parser import parse_tokens
from euterpes.core.lilypond.syntax import ContextNode, ModeNode, Node, SimultaneousNode
from euterpes.core.lilypond.words import CLEF_WORDS, as_duration, duration_text, key_text
from euterpes.core.model import Clef, Score, Span

BRACKETED = frozenset({"StaffGroup", "ChoirStaff"})
"""Groups a new staff may join: a bracket. A brace (PianoStaff, GrandStaff) belongs to one
instrument and is never joined."""


@dataclass(frozen=True, slots=True)
class TextEdit:
    """A change to a text: what is between ``start`` and ``end`` becomes ``text``.

    Attributes:
        start: The first offset replaced.
        end: The offset after the last one replaced; equal to ``start`` for an insertion.
        text: What goes in its place.
        focus: Where the changed music starts in the new text, to select it afterwards.
    """

    start: int
    end: int
    text: str
    focus: int | None = None

    def apply(self, source: str) -> str:
        """The text with this edit made."""
        return source[: self.start] + self.text + source[self.end :]


def extent(node: Node) -> Span:
    r"""Where a node is written, with its body: ``\new Staff`` and the music after it."""
    body = getattr(node, "body", None)
    if not isinstance(node, (ContextNode, ModeNode)) or body is None:
        body_end = node.span.end
    else:
        body_end = extent(body).end
    return Span(node.span.start, max(node.span.end, body_end))


def _indent_of(text: str, offset: int) -> str:
    line_start = text.rfind("\n", 0, offset) + 1
    line = text[line_start:offset]
    return line[: len(line) - len(line.lstrip())]


def _indented(block: str, indent: str) -> str:
    return "\n".join(indent + line if line.strip() else line for line in block.split("\n"))


def insert_staff(text: str, staff: str) -> TextEdit:
    r"""Add a staff to the score: in its list of staves, or around the music if it has none.

    A staff joins the score's ``<< >>``, or the bracket of a staff group that holds the score.
    A single staff or a piano's brace is wrapped in ``<< >>`` first, so the new instrument
    stands beside it rather than inside it.
    """
    root = parse_tokens(significant(tokenize(text))).music
    if root is None:
        addition = ("\n" if text and not text.endswith("\n") else "") + staff + "\n"
        return TextEdit(len(text), len(text), addition, len(text))
    holder = root.body if isinstance(root, ContextNode) and root.kind in BRACKETED else root
    if isinstance(holder, SimultaneousNode):
        closing = holder.span.end - 2  # the ">>"
        line_start = text.rfind("\n", 0, closing) + 1
        if text[line_start:closing].strip():
            line_start = closing  # ">>" shares its line with music: insert just before it
        indent = _indent_of(text, closing)
        block = _indented(staff, indent + "  ") + "\n" + (indent if line_start == closing else "")
        if line_start == closing:
            block = "\n" + block
        focus = line_start + len(block) - len(block.lstrip())
        return TextEdit(line_start, line_start, block, focus)
    span = extent(root)
    indent = _indent_of(text, span.start)
    inner = indent + "  "
    music = text[span.start : span.end].replace("\n", "\n  ")
    wrapped = f"<<\n{inner}{music}\n{_indented(staff, inner)}\n{indent}>>"
    focus = span.start + wrapped.index(staff.split("\n", 1)[0], len(music))
    return TextEdit(span.start, span.end, wrapped, focus)


def staff_text(name: str, clef: Clef, score: Score) -> str:
    r"""A new staff for an instrument: its name, clef, the key, and rests for every bar."""
    lines = [
        f'\\new Staff \\with {{ instrumentName = "{name}" }} {{',
        f"  \\clef {CLEF_WORDS[clef]}",
    ]
    key = score.staves[0].key_at(Fraction(0)) if score.staves else None
    if key is not None and key.fifths:
        lines.append(f"  {key_text(key)}")
    lines.append(f"  {bar_rests(score)}")
    lines.append("}")
    return "\n".join(lines)


def bar_rests(score: Score) -> str:
    """Whole-bar rests for every bar of a score, bars of one length counted together."""
    groups: list[tuple[Fraction, int]] = []
    for bar in score.bars or ():
        if groups and groups[-1][0] == bar.length:
            groups[-1] = (bar.length, groups[-1][1] + 1)
        else:
            groups.append((bar.length, 1))
    if not groups:
        return "R1"
    words = []
    for length, count in groups:
        written = duration_text(as_duration(length))
        words.append(f"R{written}" + (f"*{count}" if count > 1 else ""))
    return " ".join(words)
