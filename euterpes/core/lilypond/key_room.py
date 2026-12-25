r"""How far after a clef a file sets its keys: read from its settings, and written back."""

from __future__ import annotations

import re

_ROOM = re.compile(
    r"Clef\.space-alist\.key-signature=#?'?"
    r"\(\s*minimum-space\s*\.\s*(?P<room>\d+(?:\.\d+)?)\s*\)"
)


def with_settings(room: float | None, written: str) -> float | None:
    r"""The room with what some ``\override`` change of it, the text of its tokens joined."""
    for setting in _ROOM.finditer(written):
        room = float(setting["room"])
    return room


def settings(room: float | None) -> list[str]:
    r"""The settings a ``\Score`` context takes for the keys to stand so far from their clefs."""
    if room is None:
        return []
    return [f"\\override Clef.space-alist.key-signature = #'(minimum-space . {room:g})"]
