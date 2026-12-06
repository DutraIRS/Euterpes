"""What the staff's tools tell the player goes through the app's translation, worded for touch."""

import json
from pathlib import Path

from euterpes.core.editing import armed
from euterpes.core.editing.armed import ArmedTools

MELODY = r"\relative c' { c4 d e f | g1 }"
CATALOGUE = Path(armed.__file__).parents[2] / "resources" / "locales" / "messages.json"


def _translate(text: str) -> str:
    return f"<{text}>"


def _count(singular: str, plural: str, count: int) -> str:
    return f"<{singular if count == 1 else plural}>"


def _opened(tools: ArmedTools) -> list[int]:
    tools.open(MELODY)
    return [event.id for event in tools.score.events() if event.notes]


def test_without_a_language_the_words_are_english():
    tools = ArmedTools()
    ids = _opened(tools)
    tools.sweep(ids[:2])
    assert tools.done().message == "2 selected"
    tools.command("copy")
    assert tools.done().message == "Copied 2"


def test_every_message_is_translated_and_counted():
    tools = ArmedTools(_translate, _count)
    ids = _opened(tools)
    tools.tool("mark accent")
    tools.tool("mark accent")
    assert tools.done().message == "<Nothing armed: a tap selects>"
    tools.sweep(ids[:3])
    assert tools.done().message == "<3 selected>"
    tools.command("copy")
    assert tools.done().message == "<Copied 3>"


def test_a_refusal_says_tap_where_the_desktop_says_click():
    tools = ArmedTools(_translate, _count)
    _opened(tools)
    tools.command("copy")  # nothing chosen
    assert tools.done().message == "<Tap a note first, then choose what to do with it>"


def test_each_desktop_message_reworded_for_touch_is_one_the_core_still_says():
    known = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    for desktop, touch in armed._BY_TOUCH.items():
        assert desktop in known, desktop
        assert touch in known, touch
