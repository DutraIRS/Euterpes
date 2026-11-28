r"""Edits of the score as edits of its text: pure functions that return a :class:`TextEdit`.

The text is the truth. A change made on the staff or in a dialog is worked out here as a change
to the LilyPond text, applied by the editor like typing (so it can be undone), and the score is
then read again from the new text. Nothing here changes a score model and writes it back.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction

from euterpes.core.lilypond.lexer import significant, tokenize
from euterpes.core.lilypond.parser import STAFF_CONTEXTS, parse_tokens
from euterpes.core.lilypond.syntax import (
    ContextNode,
    LyricsNode,
    ModeNode,
    Node,
    NoteNode,
    RestNode,
    SequentialNode,
    SimultaneousNode,
)
from euterpes.core.lilypond.words import (
    CLEF_WORDS,
    as_duration,
    duration_text,
    key_text,
    pitch_text,
    tonic_of,
)
from euterpes.core.model import Clef, Score, Span
from euterpes.core.pitch import Interval, Key, Pitch

UNTRANSPOSED = Interval(0, 0)
"""No transposition: an instrument that sounds as written."""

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


def _children(node: Node) -> list[Node]:
    """The nodes directly inside a node, in the order they are written."""
    found: list[Node] = []
    for name in getattr(node, "__dataclass_fields__", {}):
        value = getattr(node, name)
        values = value if isinstance(value, tuple) else (value,)
        for item in values:
            if isinstance(item, Node):
                found.append(item)
            elif isinstance(item, tuple):
                found.extend(inner for inner in item if isinstance(inner, Node))
    return sorted(found, key=lambda child: child.span.start)


def _staff_with_lyrics(node: Node) -> bool:
    r"""Whether a node is a staff followed by its ``\addlyrics``, read as one expression."""
    if not isinstance(node, SequentialNode) or not node.items:
        return False
    first, rest = node.items[0], node.items[1:]
    return (
        isinstance(first, ContextNode)
        and first.kind in STAFF_CONTEXTS
        and bool(rest)
        and all(isinstance(item, LyricsNode) for item in rest)
    )


def _is_staff(node: Node) -> bool:
    return isinstance(node, ContextNode) and node.kind in STAFF_CONTEXTS


def _holds(node: Node, test: Callable[[Node], bool]) -> bool:
    """Whether a node, or any node inside it, passes ``test``."""
    return test(node) or any(_holds(child, test) for child in _children(node))


def _sounds(node: Node) -> bool:
    return isinstance(node, (NoteNode, RestNode))


class _Staves:
    """The places of each staff, gathered in the order the interpreter numbers them."""

    def __init__(self) -> None:
        self.places: list[list[Span]] = []
        self._named: dict[str, list[Span]] = {}
        self._implicit: list[Span] | None = None

    def add(self, name: str, span: Span) -> None:
        found = self._named.get(name) if name else None
        if found is None:
            found = []
            self.places.append(found)
            if name:
                self._named[name] = found
        found.append(span)

    def add_implicit(self, span: Span) -> None:
        """Music outside every staff: LilyPond, and Euterpes, give it all one staff."""
        if self._implicit is None:
            self._implicit = []
            self.places.append(self._implicit)
        self._implicit.append(span)

    def walk(self, node: Node) -> None:
        if _is_staff(node) or _staff_with_lyrics(node):
            staff = node.items[0] if isinstance(node, SequentialNode) else node
            self.add(staff.name, extent(node))  # type: ignore[attr-defined]
        elif not _holds(node, _is_staff):
            if _holds(node, _sounds):
                self.add_implicit(extent(node))
        else:
            for child in _children(node):
                self.walk(child)


def staff_extents(text: str) -> list[list[Span]]:
    r"""Where each staff of the score is written, in order: one list of places per staff.

    A staff's place takes in the ``\addlyrics`` written after it. Contexts of one name are one
    staff, as LilyPond reads them, so a staff may be written in several places; music written
    outside every staff makes one staff of its own, numbered where it first appears.
    """
    root = parse_tokens(significant(tokenize(text))).music
    staves = _Staves()
    if root is not None:
        staves.walk(root)
    return staves.places


def part_text(text: str, staff_number: int, staff_count: int) -> str | None:
    r"""The score's text with every staff but one taken out: that staff as a part.

    Everything else is kept as written (the header, the paper, slurs, lyrics, variables), so the
    part reads exactly as the staff did. ``staff_count`` is how many staves the score has; None
    when the text's staves cannot be matched with them.
    """
    staves = staff_extents(text)
    if len(staves) != staff_count or not 0 <= staff_number < len(staves):
        return None
    cuts = sorted(
        (span for number, places in enumerate(staves) if number != staff_number for span in places),
        key=lambda span: span.start,
        reverse=True,
    )
    for span in cuts:
        start, end = span.start, span.end
        line_start = text.rfind("\n", 0, start) + 1
        line_end = text.find("\n", end)
        line_end = len(text) if line_end < 0 else line_end
        if not text[line_start:start].strip() and not text[end:line_end].strip():
            start, end = line_start, min(line_end + 1, len(text))  # the whole lines it filled
        text = text[:start] + text[end:]
    return text


def quoted(value: str) -> str:
    """A value as a LilyPond string, its backslashes and quotes escaped."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _diff(text: str, new: str) -> TextEdit:
    """The change from a text to another, as one edit of the stretch that differs."""
    start = 0
    limit = min(len(text), len(new))
    while start < limit and text[start] == new[start]:
        start += 1
    end_old, end_new = len(text), len(new)
    while end_old > start and end_new > start and text[end_old - 1] == new[end_new - 1]:
        end_old -= 1
        end_new -= 1
    return TextEdit(start, end_old, new[start:end_new], start)


def _without(text: str, spans: list[Span]) -> str:
    """The text with these stretches taken out, whole lines where they fill them."""
    for span in sorted(spans, key=lambda span: span.start, reverse=True):
        start, end = span.start, span.end
        line_start = text.rfind("\n", 0, start) + 1
        line_end = text.find("\n", end)
        line_end = len(text) if line_end < 0 else line_end
        if not text[line_start:start].strip() and not text[end:line_end].strip():
            start, end = line_start, min(line_end + 1, len(text))
        text = text[:start] + text[end:]
    return text


def remove_staff(text: str, staff_number: int, staff_count: int) -> TextEdit | None:
    r"""Take a staff out of the score, as one edit; None when it cannot be found.

    The score's last staff is never taken: a score keeps its music.
    """
    staves = staff_extents(text)
    if len(staves) != staff_count or len(staves) < 2 or not 0 <= staff_number < len(staves):
        return None
    return _diff(text, _without(text, staves[staff_number]))


def move_staff(text: str, staff_number: int, step: int, staff_count: int) -> TextEdit | None:
    r"""Move a staff one place up (``step`` -1) or down, as one edit; None when it cannot move.

    A staff written in several places (contexts of one name) is left where it is: its pieces
    cannot be swapped whole.
    """
    staves = staff_extents(text)
    other = staff_number + step
    if (
        len(staves) != staff_count
        or not 0 <= staff_number < len(staves)
        or not 0 <= other < len(staves)
        or len(staves[staff_number]) != 1
        or len(staves[other]) != 1
    ):
        return None
    (first,) = staves[staff_number] if staff_number < other else staves[other]
    (second,) = staves[other] if staff_number < other else staves[staff_number]
    if first.end > second.start:
        return None
    block = (
        text[second.start : second.end]
        + text[first.end : second.start]
        + text[first.start : first.end]
    )
    moved = first.start + len(text[second.start : second.end]) + len(text[first.end : second.start])
    return TextEdit(first.start, second.end, block, moved if staff_number < other else first.start)


def rename_staff(text: str, staff_number: int, staff_count: int, name: str) -> TextEdit | None:
    r"""Name a staff (its ``instrumentName``), or rename it; None when it cannot be found."""
    staves = staff_extents(text)
    if len(staves) != staff_count or not 0 <= staff_number < len(staves):
        return None
    start = staves[staff_number][0].start
    head = text[start : start + 300]
    named = re.search(r'instrumentName\s*=\s*"((?:[^"\\]|\\.)*)"', head)
    if named is not None:
        at = start + named.start(1) - 1  # the opening quote
        return TextEdit(at, start + named.end(1) + 1, quoted(name), at)
    command = re.match(r"\\new\s+\w+(?:\s*=\s*[^\s{=]+)?", head)
    if command is None:
        return None
    at = start + command.end()
    return TextEdit(at, at, f" \\with {{ instrumentName = {quoted(name)} }}", at)


def assign_instrument(
    text: str, staff_number: int, staff_count: int, name: str, transposition: Interval
) -> TextEdit | None:
    r"""Make a staff of the score played by an instrument: its name and its transposition.

    The staff's ``\\new`` head is rebuilt with ``\\with { instrumentName = ... }``, and a
    ``\\transposition`` is set just inside the braces when the instrument sounds other than
    written; one already there is replaced, and none is left behind for a non-transposing
    instrument. The written notes stay as they are: the transposition says how they sound,
    as LilyPond reads it. None when the staff cannot be found.
    """
    staves = staff_extents(text)
    if len(staves) != staff_count or not 0 <= staff_number < len(staves):
        return None
    start = staves[staff_number][0].start
    command = re.match(r"\\new\s+\w+(?:\s*=\s*[^\s{=]+)?", text[start : start + 80])
    if command is None:
        return None
    at = start + command.end()
    skipped = re.match(r"\s*\\with\s*\{[^{}]*\}", text[at : at + 200])
    if skipped is not None:
        at += skipped.end()
    brace = text.find("{", at)
    if brace < 0:
        return None
    end = brace + 1
    old = re.match(r"\s*\\transposition\s+\S+", text[end : end + 120])
    if old is not None:
        end += old.end()
    head = command.group(0) + f" \\with {{ instrumentName = {quoted(name)} }} {{"
    if transposition.semitones:
        sounds = Pitch(0, 0, 4).transposed(transposition)
        head += f"\n  \\transposition {pitch_text(sounds, sounds.octave - 3)}"
    return TextEdit(start, end, head, start)


def staff_text(
    name: str,
    clef: Clef,
    score: Score,
    transposition: Interval = UNTRANSPOSED,
    grand: bool = False,
) -> str:
    r"""A new staff for an instrument: its name, clef, the key, and rests for every bar.

    A transposing instrument (``transposition`` from written to sounding, as a clarinet in B
    flat's major second down) gets its ``\transposition``, so it plays at concert pitch, and
    the key it reads: a concert D major is written E major for it. A grand instrument (the
    piano) gets a ``PianoStaff`` brace of two staves, treble over bass, its name over the brace.
    """
    body = _staff_text(name, clef, score, transposition)
    if not grand:
        return body
    upper = _indented(body, "  ")
    lower = _indented(_staff_text("", Clef.BASS, score, transposition), "  ")
    return "\n".join([r"\new PianoStaff <<", upper, lower, ">>"])


def _staff_text(name: str, clef: Clef, score: Score, transposition: Interval) -> str:
    r"""One staff's text: ``\new Staff`` with its name when it has one, clef, key, rests."""
    head = r"\new Staff"
    if name:
        head += f' \\with {{ instrumentName = "{name}" }}'
    lines = [f"{head} {{", f"  \\clef {CLEF_WORDS[clef]}"]
    if transposition.semitones:
        sounds = Pitch(0, 0, 4).transposed(transposition)
        lines.append(f"  \\transposition {pitch_text(sounds, sounds.octave - 3)}")
    key = score.staves[0].key_at(Fraction(0)) if score.staves else None
    if key is not None and transposition.semitones:
        written = tonic_of(key).transposed(-transposition)
        key = Key.from_tonic(Pitch(written.step, written.alter, 4), key.mode)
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
