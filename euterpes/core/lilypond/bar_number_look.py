r"""How a file sets its bar numbers: read from ``\override BarNumber``, and written back."""

from __future__ import annotations

import re
from dataclasses import replace

from euterpes.core.model import BarNumberLook

_SETTING = re.compile(
    r"BarNumber\.(?P<what>font-size|font-shape|font-series|self-alignment-X|padding)"
    r"=#?'?(?P<value>[-+]?\d*\.?\d+|[a-zA-Z]+)"
)
r"""``\override BarNumber.font-size = #0`` and the like, tokens joined."""
_SIDES = {"LEFT": -1.0, "CENTER": 0.0, "RIGHT": 1.0}


def with_settings(look: BarNumberLook, written: str) -> BarNumberLook:
    r"""A look with what some settings change of it, the text of their tokens joined."""
    for setting in _SETTING.finditer(written):
        what, value = setting["what"], setting["value"]
        if what == "font-shape":
            look = replace(look, italic=value in ("italic", "oblique", "slanted"))
        elif what == "font-series":
            look = replace(look, bold=value.startswith("bold"))
        elif what == "self-alignment-X":
            side = _SIDES.get(value, _number(value))
            look = look if side is None else replace(look, side=side)
        elif (number := _number(value)) is None:
            continue
        elif what == "font-size":
            look = replace(look, steps=number)
        else:
            look = replace(look, padding=number)
    return look


def _number(value: str) -> float | None:
    try:
        return float(value)
    except ValueError:
        return None


def settings(look: BarNumberLook) -> list[str]:
    r"""The settings a ``\Score`` context takes for its bar numbers to look so."""
    usual = BarNumberLook()
    names = {side: f"#{name}" for name, side in _SIDES.items()}
    asked = [
        ("font-size", look.steps != usual.steps, f"#{look.steps:g}"),
        ("font-shape", look.italic, "#'italic"),
        ("font-series", look.bold, "#'bold"),
        ("self-alignment-X", look.side != usual.side, names.get(look.side, f"#{look.side:g}")),
        ("padding", look.padding != usual.padding, f"#{look.padding:g}"),
    ]
    return [f"\\override BarNumber.{name} = {value}" for name, said, value in asked if said]
