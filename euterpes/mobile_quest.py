"""Android learning-quest facade operations."""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

from euterpes.core import quest
from euterpes.mobile_runtime import state
from euterpes.paths import (
    resource_path,
)

QUEST_WORDS: dict[str, tuple[str, str, str]] = {
    # chapter: the task, the hint on a phone, the hint on a tablet
    "silence": (
        "Tap Play and let the old song sound, just to hear the strings again.",
        "Play is at the left of the bar under the page.",
        "Play is at the left of the bar along the bottom.",
    ),
    "feather": (
        "Edit the music: change any note in the text, like d4 to e4.",
        "On Write, the Text button at the top shows the text. Pause a moment after typing; "
        "the score follows.",
        "The music is the text on the left; Text, on the View tab, shows and hides it. Pause "
        "a moment after typing; the score follows.",
    ),
    "eye": (
        "Turn on Edit, then tap a note in the score to choose it.",
        "Edit is the pencil at the top of Write. The Text button there brings the score back.",
        "Edit is the pencil at the top right of Write. Then tap any notehead.",
    ),
    "stones": (
        "With the Move hand, drag a note up or down on the staff to change it.",
        "Move is chosen for you. Put a finger on a notehead, slide it up or down and let go. "
        "Undo puts it back.",
        "Move, the hand on the Write tab, is chosen for you. Put a finger on a notehead, slide "
        "it up or down and let go. Undo puts it back.",
    ),
    "crack": (
        "Break a note (type zz4 in the text), then mend the text again.",
        "The Text button at the top of Write shows the text. Delete zz4, or press Undo, to "
        "mend it.",
        "Type in the text on the left. Delete zz4, or press Undo, to mend it.",
    ),
    "pulse": (
        "Turn on the metronome.",
        "Tap the tempo in the bar under the page, then tick Metronome.",
        "Metronome is beside the tempo, in the bar along the bottom.",
    ),
    "tempo": (
        "Change the tempo to anything other than 100 per cent.",
        "Tap the tempo in the bar under the page for âˆ’ and +. It changes the speed without "
        "changing the score.",
        "The âˆ’ and + beside Tempo, in the bar along the bottom, change the speed without "
        "changing the score.",
    ),
    "chorus": (
        "Open Practice, choose your part and tap Start practicing.",
        "Practice is in the bar along the bottom. Play on the keys on screen, a MIDI keyboard "
        "or into the microphone.",
        "Practice is in the rail on the left. Play on the keys on screen, a MIDI keyboard or "
        "into the microphone.",
    ),
    "fork": (
        "Open the Tuner and play its long tone, or let it listen to you.",
        "The fork in the bar under the page opens the Tuner. Long tone sounds the note shown.",
        "The Tuner is on the Tools page, in the rail on the left. Long tone sounds the note shown.",
    ),
    "glass": (
        "Zoom the score in or out.",
        "Spread or pinch two fingers on the score, or double-tap it while Edit is off.",
        "Pinch the score with two fingers, or use Smaller and Larger on the View tab.",
    ),
    "keep": (
        "Save the score so nothing is lost on the way down.",
        "Open â‹® at the top of Write and tap Save. A new score asks for its title.",
        "Save is the disk at the top right of Write. A new score asks for its title.",
    ),
}
_QUEST_AWAY = {
    quest.DECLINE: "You can start the adventure any time from Options.",
    quest.PAUSE: "The adventure is paused. Resume it any time from Options.",
}


def quest_do(action: str, argument: str = "", wide: bool = False) -> str:
    """Do something with the adventure, and tell what to keep and what card to show.

    ``action`` is "load" (``argument`` is the progress kept last time, or nothing at the first
    start), "open" or "restart" (from Options), "check" (``argument`` is the open chapter's
    value as JSON), "show" (nothing happens: the card again, as for a screen of another width),
    or a button of the card. ``wide`` words the hints for a tablet.

    Returns JSON with the progress to keep (``saved``), whether one is ``under_way``, the
    ``card`` (or null) and a ``message`` to show.
    """
    message = ""
    if action == "load":
        saved = json.loads(argument) if argument else {}
        state().journey = quest.Journey(
            saved.get("state", ""), saved.get("chapter", ""), list(saved.get("clues", []))
        )
        state().journey.start_up()
    elif action == "open":
        state().journey.open()
    elif action == "restart":
        state().journey.restart()
    elif action == "check":
        state().journey.check(json.loads(argument))
    elif action != "show":
        state().journey.act(action)
        message = _QUEST_AWAY.get(action, "")
    return json.dumps(
        {
            "saved": {
                "state": state().journey.state,
                "chapter": state().journey.chapter,
                "clues": state().journey.clues,
            },
            "under_way": state().journey.under_way,
            "card": _quest_card(wide),
            "message": message,
        },
        ensure_ascii=False,
    )


def _quest_card(wide: bool) -> dict[str, Any] | None:
    """The card the adventure shows now: its words, picture, dots and buttons."""
    journey = state().journey
    if not journey.card:
        return None
    total = len(quest.STAGES)
    card: dict[str, Any] = {"kind": journey.card, "task": "", "hint": "", "chapter": ""}
    if journey.card == quest.OFFER:
        card.update(
            _quest_face("prologue", "â™ª", quest.PROLOGUE),
            kicker="An optional adventure Â· about 10 minutes",
            title=quest.QUEST_TITLE,
            dots=[],
            primary=["Begin the adventure", quest.BEGIN],
            secondary=["Not now", quest.DECLINE],
            close=quest.DECLINE,
        )
    elif journey.card == quest.END:
        found = len(journey.clues)
        card.update(
            _quest_face("finale", "âœ¦", quest.FINALE),
            kicker=f"You learned {found} {'skill' if found == 1 else 'skills'} of {total}",
            title="Orpheus is ready!",
            dots=quest.dots(journey.clues, total),
            primary=["The end", quest.FINISH],
            secondary=None,
            close=quest.FINISH,
        )
    else:
        stage = journey.stage
        number = quest.KEYS.index(stage.key) + 1
        card.update(kicker=f"Chapter {number} of {total}", close=quest.PAUSE)
        if journey.card == quest.CHAPTER:
            task, narrow_hint, wide_hint = QUEST_WORDS[stage.key]
            card.update(
                _quest_face(stage.key, stage.glyph, stage.story),
                title=stage.title,
                task=task,
                hint=wide_hint if wide else narrow_hint,
                chapter=stage.key,
                dots=quest.dots(journey.clues, journey.index),
                primary=None,
                secondary=["Skip this step", quest.SKIP],
            )
        else:
            card.update(
                _quest_face(stage.key, stage.glyph, stage.clue),
                title="Skill learned!",
                dots=quest.dots(journey.clues, journey.index),
                primary=["Follow the clue", quest.PROCEED],
                secondary=None,
            )
    return card


def _quest_face(name: str, glyph: str, story: Sequence[str]) -> dict[str, Any]:
    picture = resource_path("quest", f"{name}.png")
    return {
        "image": str(picture) if picture.is_file() else "",
        "glyph": glyph,
        "story": list(story),
    }
