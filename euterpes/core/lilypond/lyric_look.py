r"""How a file sets its lyrics: read from a ``\Lyrics`` context's settings, and written back."""

from __future__ import annotations

import re
from dataclasses import replace

from euterpes.core.lilypond.paper import spacing
from euterpes.core.model import LyricLook

_CONTEXT = re.compile(r"\\Lyrics(?P<own>[^{}]*)")
r"""The settings of a ``\context { \Lyrics ... }``."""
_FONT = re.compile(
    r"LyricText\.(?P<what>font-size|font-shape|font-series)=#?'?(?P<value>[-+]?\d*\.?\d+|[a-zA-Z]+)"
)
_UNDER = "nonstaff-relatedstaff-spacing"
_NEXT = "nonstaff-unrelatedstaff-spacing"
_APART = "nonstaff-nonstaff-spacing"


def with_layout(look: LyricLook, words: str) -> LyricLook:
    r"""A look with what a ``\layout`` block changes of it, the text of its tokens joined."""
    for context in _CONTEXT.finditer(words):
        look = with_settings(look, context["own"])
    return look


def with_settings(look: LyricLook, written: str) -> LyricLook:
    r"""A look with what some ``\override`` of the lyrics change of it."""
    for setting in _FONT.finditer(written):
        what, value = setting["what"], setting["value"]
        if what == "font-shape":
            look = replace(look, italic=value in ("italic", "oblique", "slanted"))
        elif what == "font-series":
            look = replace(look, bold=value.startswith("bold"))
        elif not value.isalpha():
            look = replace(look, steps=float(value))
    staff = spacing(written, _UNDER)
    return replace(
        look,
        under=staff.get("basic-distance", look.under),
        room=staff.get("padding", look.room),
        next_room=spacing(written, _NEXT).get("padding", look.next_room),
        apart=spacing(written, _APART).get("minimum-distance", look.apart),
    )


def settings(look: LyricLook) -> list[str]:
    r"""The settings a ``\Lyrics`` context takes for its syllables to look so."""
    usual = LyricLook()
    group = "VerticalAxisGroup."
    asked = [
        ("LyricText.font-size", look.steps != usual.steps, f"#{look.steps:g}"),
        ("LyricText.font-shape", look.italic, "#'italic"),
        ("LyricText.font-series", look.bold, "#'bold"),
        (f"{group}{_UNDER}.basic-distance", look.under != usual.under, f"#{look.under:g}"),
        (f"{group}{_UNDER}.padding", look.room != usual.room, f"#{look.room:g}"),
        (f"{group}{_NEXT}.padding", look.next_room != usual.next_room, f"#{look.next_room:g}"),
        (f"{group}{_APART}.minimum-distance", look.apart != usual.apart, f"#{look.apart:g}"),
    ]
    return [f"\\override {name} = {value}" for name, said, value in asked if said]
