r"""How the markup of a header field sets it: read from a ``\header`` block, and written back.

A look says how the words come out, whatever the field: ``title = \markup \fontsize #1 "Air"`` is
five steps larger than plain words, as LilyPond sets a title four steps larger already.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace

from euterpes.core.lilypond.markup_reader import MarkupText
from euterpes.core.model import USUAL_LOOKS, FieldLook

MOVES = frozenset({"\\raise", "\\lower"})
"""The markup commands that move a header field, and no other words."""
_ALIGNS = {"": "left", "centre": "center", "right": "right"}
_COLUMNS = {"left": "\\column", "center": "\\center-column", "right": "\\right-column"}


@dataclass(slots=True)
class HeaderBlock:
    r"""The fields of a ``\header`` block, and how each is set, by name."""

    fields: dict[str, str] = field(default_factory=dict)
    looks: dict[str, FieldLook] = field(default_factory=dict)


def usual_look(name: str) -> FieldLook:
    """How LilyPond sets a header field written as a plain string."""
    return USUAL_LOOKS.get(name, FieldLook())


def look_of(name: str, words: MarkupText, lines: Sequence[MarkupText] = ()) -> FieldLook:
    """How a field's markup sets it, read from the size LilyPond sets that field at.

    ``lines`` are those of a column its words stand in.
    """
    lower = -words.raised or 0.0
    if len(lines) < 2:
        return replace(_set_as(name, words), lower=lower)
    looks = tuple(_set_as(name, line) for line in lines)
    return replace(
        looks[0],
        lower=lower,
        lines=tuple(line.text for line in lines),
        align=_ALIGNS[lines[0].align],
        line_looks=looks if any(look != looks[0] for look in looks) else (),
    )


def _set_as(name: str, words: MarkupText) -> FieldLook:
    """How large, bold and slanted some words of a field are."""
    bold = words.bold or (usual_look(name).bold and not words.plain)
    return FieldLook(words.size, bold, words.italic)


def look_commands(name: str, look: FieldLook) -> str:
    r"""The markup commands that set a field so, each with a space after it; empty for none."""
    usual = usual_look(name)
    steps = round(look.steps - usual.steps, 2)
    commands = [
        (f"\\raise #{-look.lower:g}", look.lower != 0.0),
        ("\\bold", look.bold and not usual.bold),
        ("\\normal-weight", usual.bold and not look.bold),
        ("\\italic", look.italic),
        (f"\\fontsize #{steps:g}", steps != 0.0),
    ]
    return "".join(f"{command} " for command, asked in commands if asked)


def field_words(name: str, value: str, look: FieldLook) -> str:
    """What a header writes for a field: a string, or a markup where it is not set as usual."""
    apart = look.line_looks
    commands = look_commands(name, replace(usual_look(name), lower=look.lower) if apart else look)
    words = f'"{_escaped(value)}"'
    if look.lines:
        asked = [look_commands(name, own) for own in apart] or [""] * len(look.lines)
        lines = " ".join(
            f'{command}"{_escaped(line)}"' for command, line in zip(asked, look.lines, strict=True)
        )
        words = f"{_COLUMNS[look.align]} {{ {lines} }}"
    return ("\\markup " if commands or look.lines else "") + commands + words


def _escaped(words: str) -> str:
    return words.replace("\\", "\\\\").replace('"', '\\"')
