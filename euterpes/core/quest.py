"""Orpheus' Journey: the story of the adventure that teaches Euterpes, and its rules.

Orpheus walks down into Hades to bring back Eurydice, and the Muse Euterpe walks with him.
Each stage of the descent teaches one skill of the program, and the last brings him before
the throne.

Each chapter asks for one thing. The interface notices when the reader has really done it
(playback started, the text edited, a note dragged…) by reading a value of its own while the
chapter is open, so there is never an "I did it" button; this module says when that value shows
the task done. The task and the hint of a chapter name controls, so each interface words them.

:class:`Journey` is the whole adventure as a card to show and the progress to keep, for an
interface that only draws. The desktop (``euterpes/ui/tutorial.py``) runs its own card.

The story is kept in short pieces for translators, and translated when shown.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

from euterpes.core.text import N_

QUEST_TITLE = N_("Orpheus' Journey")

CHANGED = "changed"  # the value is no longer what it was
ON = "on"  # the value is true
GREW = "grew"  # the value rose above its start and came back: something broken was mended


@dataclass(frozen=True)
class Stage:
    """One step of the practice: its story, its clue, and how its task is known to be done."""

    key: str
    glyph: str
    title: str
    story: tuple[str, ...]
    clue: tuple[str, ...]
    rule: str


STAGES: tuple[Stage, ...] = (
    Stage(
        "silence",
        "♪",
        N_("The Silent Strings"),
        (
            N_("Past the gate the air is dead, and the strings of the lyre have gone quiet."),
            N_("“Only a listener can wake them,” Euterpe whispers."),
        ),
        (N_("The strings wake one by one, like birds at dawn, and the dark steps back."),),
        ON,
    ),
    Stage(
        "feather",
        "✎",
        N_("The Tuning of the Lyre"),
        (
            N_("The damp of the cave has loosened the pegs, and one note has slipped."),
            N_("“A lyre holds its tune only if you dare to touch it,” says Euterpe."),
        ),
        (N_("The note slides back into place, and the lyre hums in tune again."),),
        CHANGED,
    ),
    Stage(
        "eye",
        "◉",
        N_("The Eye of the Ferryman"),
        (
            N_("At the river Styx, Charon waits in his boat. He carries only music he can see."),
            N_("“Point at a note with your eye,” Euterpe murmurs, “and the page will answer.”"),
        ),
        (N_("Where you looked, the water sparks. Charon nods and pushes off."),),
        CHANGED,
    ),
    Stage(
        "stones",
        "↕",
        N_("The Stepping Stones of the Styx"),
        (
            N_("The boat cannot reach the far shore: the last of the river is crossed on stones."),
            N_("Some lie out of place. “Lift one,” says Euterpe, “and set it where it sings.”"),
        ),
        (N_("The stone settles with a clear note, and the far shore is under your feet."),),
        CHANGED,
    ),
    Stage(
        "crack",
        "!",
        N_("The Cracked Lyre"),
        (
            N_("On the grey shore, the chill of the river has cracked the arm of the lyre."),
            N_("“A cracked lyre goes false before the throne,” Euterpe warns. “Mend it now.”"),
        ),
        (N_("The wood closes under the golden thread. The lyre is whole again."),),
        GREW,
    ),
    Stage(
        "pulse",
        "⏱",
        N_("The Stair of Heartbeats"),
        (
            N_("A long stair winds into the mist. On every step a soft light beats, like a heart."),
            N_("“Hers, as you remember it,” says Euterpe. “Keep in time, and you will not stray.”"),
        ),
        (N_("Click by click, your feet find the beat, and the mist parts ahead."),),
        ON,
    ),
    Stage(
        "tempo",
        "⏩",
        N_("The Rivers of Time"),
        (
            N_(
                "At the foot of the stair, under the pale sun of the underworld, a river runs "
                "two ways: slow and wide, fast and white."
            ),
            N_("“Here time pools and rushes,” Euterpe says. “Slow it to hear inside it.”"),
        ),
        (N_("Time bends like water around you, and you cross where it runs smooth."),),
        CHANGED,
    ),
    Stage(
        "chorus",
        "♫",
        N_("The Chorus of Shades"),
        (
            N_("In the meadows of asphodel the shades sit in a ring and sing. One place is empty."),
            N_("“Let them sing the rest,” Euterpe whispers, “and play your part.”"),
        ),
        (N_("The shades answer your notes, and their song carries you on."),),
        ON,
    ),
    Stage(
        "fork",
        "⑂",
        N_("Apollo's Tuning Fork"),
        (
            N_("Beyond the meadows a golden fork stands in the sand, left there by Apollo."),
            N_("“One true note,” says Euterpe. “Hear it, then match it.”"),
        ),
        (N_("The fork hums, and your string hums with it, true as sunlight."),),
        ON,
    ),
    Stage(
        "glass",
        "🔍",
        N_("The Lamp of Hermes"),
        (
            N_("The road narrows into a dim passage. Hermes, guide of souls, lends his lamp."),
            N_("“Look closer,” Euterpe murmurs. “Small in the dark is plain in the light.”"),
        ),
        (N_("In the lamp's circle the music grows large and clear, and the passage leads on."),),
        CHANGED,
    ),
    Stage(
        "keep",
        "💾",
        N_("The Last Stair"),
        (
            N_("The last stair winds down to the throne of Hades, where the song will be played."),
            N_("“Keep it safe,” says Euterpe. “Nothing must be lost now.”"),
        ),
        (
            N_(
                "The song is safe, rolled and tied. The lyre hums on Orpheus' back as he "
                "steps onto the last stair."
            ),
        ),
        CHANGED,
    ),
)
KEYS = [stage.key for stage in STAGES]

PROLOGUE = (
    N_(
        "Eurydice is gone, taken into Hades. Orpheus stands at the cave that leads down, "
        "and the Muse Euterpe answers him from the strings of his own lyre."
    ),
    N_(
        "“I will walk down with you,” she says. “Each step will teach you a skill of this "
        "program. Learn them all, and Hades himself will listen to you.”"
    ),
)
FINALE = (
    N_(
        "Orpheus plays before the throne, and the hall rings like a bell. Hades listens, "
        "and Eurydice may follow him back to the light."
    ),
    N_(
        "“Sing, and she will follow,” says Euterpe. “But do not look back until you "
        "are both in the light.”"
    ),
    N_(
        "“One more thing, singer. Euterpes, the name of this program, means ‘of Euterpe.’ "
        "Wherever music is written, heard and practiced, it is mine.”"
    ),
)


def solved(rule: str, before: Any, peak: Any, now: Any) -> bool:
    """Whether a value, from its start through its highest to now, shows a task done."""
    if rule == ON:
        return bool(now)
    if rule == GREW:
        if now is None or before is None or peak is None:
            return False
        return bool(peak > before and now <= before)
    return bool(now != before)


@dataclass
class Watch:
    """The value of an open chapter, as it was seen over time."""

    before: Any = None
    peak: Any = None

    def see(self, rule: str, now: Any) -> bool:
        """Take the value as it is now, and say whether the chapter is solved."""
        if self.before is None:
            self.before = self.peak = now
        if isinstance(self.peak, int | float) and isinstance(now, int | float):
            self.peak = max(self.peak, now)
        try:
            return solved(rule, self.before, self.peak, now)
        except TypeError:  # a value of another kind than the first
            return False


def dots(found: Sequence[str], current: int) -> list[str]:
    """Each chapter's state: found, current, skipped (passed unsolved), or to come ("")."""
    return [
        "found" if key in found else "current" if i == current else "skipped" if i < current else ""
        for i, key in enumerate(KEYS)
    ]


# The cards a journey shows, and the buttons they have.
OFFER, CHAPTER, CLUE, END = "offer", "chapter", "clue", "end"
BEGIN, RESUME, DECLINE, PAUSE, SKIP, PROCEED, FINISH = (
    "begin",
    "resume",
    "decline",
    "pause",
    "skip",
    "proceed",
    "finish",
)


@dataclass
class Journey:
    """The adventure under way: what is kept between runs, and the card to show.

    ``state`` is "", "active", "paused", "declined" or "finished"; ``chapter`` the key of the
    chapter reached; ``clues`` the keys of the chapters solved. These three are the progress to
    keep. ``card`` is "" (no card), :data:`OFFER`, :data:`CHAPTER`, :data:`CLUE` or :data:`END`.
    """

    state: str = ""
    chapter: str = ""
    clues: list[str] = field(default_factory=list)
    card: str = ""
    watch: Watch = field(default_factory=Watch)

    def __post_init__(self) -> None:
        self.clues = [key for key in self.clues if key in KEYS]

    @property
    def index(self) -> int:
        """The number of the chapter reached, from 0."""
        return KEYS.index(self.chapter) if self.chapter in KEYS else 0

    @property
    def stage(self) -> Stage:
        """The chapter reached; on a clue card, the one just solved."""
        return STAGES[self.index - 1 if self.card == CLUE else self.index]

    @property
    def under_way(self) -> bool:
        """Whether there is progress to resume or to start over from."""
        return self.state in ("active", "paused")

    def start_up(self) -> None:
        """Offer the adventure the first time, or bring back one that was in progress."""
        if not self.state:
            self.card = OFFER
        elif self.state == "active":
            self.act(RESUME)

    def open(self) -> None:
        """Asked for by the reader: resume the one under way, else offer it."""
        if self.under_way:
            self.act(RESUME)
        else:
            self.card = OFFER

    def restart(self) -> None:
        """Forget the progress and offer the adventure again."""
        self.clues = []
        self.chapter = KEYS[0]
        self.card = OFFER

    def act(self, button: str) -> None:
        """Press a button of the card."""
        if button == BEGIN:
            self.clues = []
            self.state = "active"
            self._enter(0)
        elif button == RESUME:
            self.state = "active"
            self._enter(self.index)
        elif button == DECLINE:
            self.state = self.state or "declined"
            self.card = ""
        elif button == PAUSE:
            self.state = "paused"
            self.card = ""
        elif button == SKIP and self.card == CHAPTER:
            self._advance(solved_it=False)
        elif button == PROCEED and self.card == CLUE:
            self._enter(self.index)
        elif button == FINISH:
            self.card = ""

    def check(self, value: Any) -> bool:
        """Look at the open chapter's value; True when it solves the chapter."""
        if self.card != CHAPTER or not self.watch.see(self.stage.rule, value):
            return False
        self._advance(solved_it=True)
        return True

    def _enter(self, index: int) -> None:
        self.chapter = KEYS[index]
        self.watch = Watch()
        self.card = CHAPTER

    def _advance(self, solved_it: bool) -> None:
        index = self.index
        if solved_it and self.chapter not in self.clues:
            self.clues.append(self.chapter)
        if index + 1 >= len(STAGES):
            self.state = "finished"
            self.card = END
        elif solved_it:
            self.chapter = KEYS[index + 1]
            self.card = CLUE
        else:
            self._enter(index + 1)
