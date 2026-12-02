"""Android learning-quest facade operations."""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

from euterpes.core import quest
from euterpes.core.text import N_
from euterpes.i18n import _, n_
from euterpes.mobile_runtime import state
from euterpes.paths import (
    resource_path,
)

QUEST_WORDS: dict[str, tuple[str, str, str]] = {
    # chapter: the task, the hint on a phone, the hint on a tablet
    "silence": (
        N_("Tap Play and let the old song sound, just to hear the strings again."),
        N_("Play is at the left of the bar under the page."),
        N_("Play is at the left of the bar along the bottom."),
    ),
    "feather": (
        N_("Edit the music: change any note in the text, like d4 to e4."),
        N_(
            "On Write, the Text button at the top shows the text. Pause a moment after typing; "
            "the score follows."
        ),
        N_(
            "The music is the text on the left; Text, on the View tab, shows and hides it. Pause "
            "a moment after typing; the score follows."
        ),
    ),
    "eye": (
        N_("Turn on Edit, then tap a note in the score to choose it."),
        N_("Edit is the pencil at the top of Write. The Text button there brings the score back."),
        N_("Edit is the pencil at the top right of Write. Then tap any notehead."),
    ),
    "stones": (
        N_("With the Move hand, drag a note up or down on the staff to change it."),
        N_(
            "Move is chosen for you. Put a finger on a notehead, slide it up or down and let go. "
            "Undo puts it back."
        ),
        N_(
            "Move, the hand on the Write tab, is chosen for you. Put a finger on a notehead, slide "
            "it up or down and let go. Undo puts it back."
        ),
    ),
    "crack": (
        N_("Break a note (type zz4 in the text), then mend the text again."),
        N_(
            "The Text button at the top of Write shows the text. Delete zz4, or press Undo, to "
            "mend it."
        ),
        N_("Type in the text on the left. Delete zz4, or press Undo, to mend it."),
    ),
    "pulse": (
        N_("Turn on the metronome."),
        N_("Tap the tempo in the bar under the page, then tick Metronome."),
        N_("Metronome is beside the tempo, in the bar along the bottom."),
    ),
    "tempo": (
        N_("Change the tempo to anything other than 100 per cent."),
        N_(
            "Tap the tempo in the bar under the page for − and +. It changes the speed without "
            "changing the score."
        ),
        N_(
            "The − and + beside Tempo, in the bar along the bottom, change the speed without "
            "changing the score."
        ),
    ),
    "chorus": (
        N_("Open Practice, choose your part and tap Start practicing."),
        N_(
            "Practice is in the bar along the bottom. Play on the keys on screen, a MIDI keyboard "
            "or into the microphone."
        ),
        N_(
            "Practice is in the rail on the left. Play on the keys on screen, a MIDI keyboard or "
            "into the microphone."
        ),
    ),
    "fork": (
        N_("Open the Tuner and play its long tone, or let it listen to you."),
        N_("The fork in the bar under the page opens the Tuner. Long tone sounds the note shown."),
        N_(
            "The Tuner is on the Tools page, in the rail on the left. Long tone sounds the note "
            "shown."
        ),
    ),
    "glass": (
        N_("Zoom the score in or out."),
        N_("Spread or pinch two fingers on the score, or double-tap it while Edit is off."),
        N_("Pinch the score with two fingers, or use Smaller and Larger on the View tab."),
    ),
    "keep": (
        N_("Save the score so nothing is lost on the way down."),
        N_("Open ⋮ at the top of Write and tap Save. A new score asks for its title."),
        N_("Save is the disk at the top right of Write. A new score asks for its title."),
    ),
}
_QUEST_AWAY = {
    quest.DECLINE: N_("You can start the adventure any time from Options."),
    quest.PAUSE: N_("The adventure is paused. Resume it any time from Options."),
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
        message = _(_QUEST_AWAY[action]) if action in _QUEST_AWAY else ""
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
            _quest_face("prologue", "♪", quest.PROLOGUE),
            kicker=_("An optional adventure · about 10 minutes"),
            title=_(quest.QUEST_TITLE),
            dots=[],
            primary=[_("Begin the adventure"), quest.BEGIN],
            secondary=[_("Not now"), quest.DECLINE],
            close=quest.DECLINE,
        )
    elif journey.card == quest.END:
        found = len(journey.clues)
        card.update(
            _quest_face("finale", "✦", quest.FINALE),
            kicker=n_(
                "You learned {n} skill of {total}", "You learned {n} skills of {total}", found
            ).format(n=found, total=total),
            title=_("Orpheus is ready!"),
            dots=quest.dots(journey.clues, total),
            primary=[_("The end"), quest.FINISH],
            secondary=None,
            close=quest.FINISH,
        )
    else:
        stage = journey.stage
        number = quest.KEYS.index(stage.key) + 1
        card.update(
            kicker=_("Chapter {n} of {total}").format(n=number, total=total), close=quest.PAUSE
        )
        if journey.card == quest.CHAPTER:
            task, narrow_hint, wide_hint = QUEST_WORDS[stage.key]
            card.update(
                _quest_face(stage.key, stage.glyph, stage.story),
                title=_(stage.title),
                task=_(task),
                hint=_(wide_hint if wide else narrow_hint),
                chapter=stage.key,
                dots=quest.dots(journey.clues, journey.index),
                primary=None,
                secondary=[_("Skip this step"), quest.SKIP],
            )
        else:
            card.update(
                _quest_face(stage.key, stage.glyph, stage.clue),
                title=_("Skill learned!"),
                dots=quest.dots(journey.clues, journey.index),
                primary=[_("Follow the clue"), quest.PROCEED],
                secondary=None,
            )
    return card


def _quest_face(name: str, glyph: str, story: Sequence[str]) -> dict[str, Any]:
    """The picture, glyph and story paragraphs of a card, in the language in use."""
    picture = resource_path("quest", f"{name}.png")
    return {
        "image": str(picture) if picture.is_file() else "",
        "glyph": glyph,
        "story": [_(paragraph) for paragraph in story],
    }
