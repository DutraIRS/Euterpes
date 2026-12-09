"""Every function the Android app calls in the core is one the core's facade has."""

from __future__ import annotations

import re
from pathlib import Path

from euterpes import mobile

SOURCES = Path(__file__).resolve().parents[1] / "android" / "app" / "src" / "main" / "java"

_CALL = re.compile(r'(?:Core\.(?:call|number)|mobile\.callAttr)\(\s*(if\b[^\n]*|"[^"]*"|\w+)')
"""Each call's first argument, on its own line or the next: a name, an ``if`` or a value's name."""
_NAME = re.compile(r'"([a-z][a-z0-9_]*)"')


def _called() -> set[str]:
    """The names the app calls in the core: through ``Core.call`` and ``Core.number``, or
    ``callAttr`` itself; either side of an ``if``, and the name a value holds."""
    found: set[str] = set()
    for source in SOURCES.rglob("*.kt"):
        text = source.read_text("utf-8")
        for first in _CALL.findall(text):
            if re.fullmatch(r"\w+", first):
                held = re.search(rf"\b(?:val|var) {first} = ([^\n]*)", text)
                first = held.group(1) if held else ""
            found |= set(_NAME.findall(first))
    return found


def test_every_core_call_of_the_app_names_a_function_of_the_facade():
    called = _called()
    assert {
        "practice_start",
        "practice_tick",
        "practice_stop",
        "game_start",
        "game_tick",
        "game_stop",
        "game_midi",
        "dictation_new",
        "dictation_tap",
        "dictation_check",
        "dictation_engrave",
        "dictation_command",
        "engrave",
        "sound_progress",
        "bootstrap",
    } <= called
    missing = sorted(name for name in called if not callable(getattr(mobile, name, None)))
    assert missing == [], f"the app calls what the core does not have: {missing}"
