"""Orpheus' Journey: an optional adventure that teaches Euterpes.

Orpheus walks down into Hades to bring back Eurydice, and the Muse Euterpe walks with him.
Each stage of the descent teaches one skill of the program, and the last brings him before
the throne.

Each chapter points at one feature. The program notices when the reader has really used it
(playback started, the text edited, a note dragged…) by looking at the window while a chapter
is open, so there is never an "I did it" button. Solving a chapter reveals the clue that leads
to the next one. Progress lives in the settings: the adventure is offered once, at the first
start, and can be resumed or restarted from the Help menu.

The story and its rules are in :mod:`euterpes.core.quest`, which the Android app tells too; here
are the desktop's words for each task, what it watches, and its card.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMainWindow, QMenu

from euterpes import settings
from euterpes.core import quest
from euterpes.core.quest import FINALE, PROLOGUE, QUEST_TITLE
from euterpes.core.transport import TransportState
from euterpes.i18n import N_, _, n_
from euterpes.ui.nav_rail import METRONOME, PRACTICE, TUNER, WRITE
from euterpes.ui.quest_card import CardContent, QuestCard, Spotlight, Target

OFFER_DELAY_MS = 900
POLL_MS = 400


# --- what the window shows now ---------------------------------------------------------------


def _playing(window: Any) -> bool:
    return window._player.state is TransportState.PLAYING


def _text(window: Any) -> str:
    return window._editor.toPlainText()


def _note_clicks(window: Any) -> int:
    return window.note_click_count


def _staff_edits(window: Any) -> int:
    return window.staff_edit_count


def _problems(window: Any) -> int:
    return len(window._document.diagnostics)


def _metronome(window: Any) -> bool:
    return bool(window.metronome_on)


def _tempo(window: Any) -> int:
    return window._bar.tempo


def _practicing(window: Any) -> bool:
    return window._practice.running


def _tuning(window: Any) -> bool:
    return window._tuner.tone_playing or window._tuner.listening


def _zoom(window: Any) -> float:
    return window._view.zoom


def _saves(window: Any) -> int:
    return window.save_count


Probe = Callable[[Any], Any]

PROBES: dict[str, Probe] = {
    "silence": _playing,
    "feather": _text,
    "eye": _note_clicks,
    "stones": _staff_edits,
    "crack": _problems,
    "pulse": _metronome,
    "tempo": _tempo,
    "chorus": _practicing,
    "fork": _tuning,
    "glass": _zoom,
    "keep": _saves,
}


# --- what each chapter asks, in the desktop's words -------------------------------------------

WORDS: dict[str, tuple[str, str]] = {
    "silence": (
        N_("Press Play and let the old song sound, just to hear the strings again."),
        N_(
            "Play is at the left of the bar along the bottom of the window. Space on the score "
            "plays too, and Ctrl+Space anywhere."
        ),
    ),
    "feather": (
        N_("Edit the music: change any note in the text, like d4 to e4."),
        N_("The music is the text on the left. Pause a moment after typing; the score follows."),
    ),
    "eye": (
        N_("Click a note in the score: its text lights up in the editor."),
        N_("Click any notehead in the score on the right."),
    ),
    "stones": (
        N_("With the Move hand, drag a note up or down on the staff to change it."),
        N_(
            "Move, the hand on the Write tab, is chosen for you; press it if it is not. Press on "
            "a notehead, move the mouse up or down and let go. Ctrl+Z puts it back."
        ),
    ),
    "crack": (
        N_("Break a note (type zz4 in the text), then mend the text again."),
        N_(
            "What cannot be read is underlined in the text; rest the mouse on it to read why. "
            "The warning sign in the bottom bar jumps to it."
        ),
    ),
    "pulse": (
        N_("Turn on the metronome."),
        N_(
            "The Metronome button beside the tempo, in the bottom bar, starts and stops it; "
            "its arrow opens the Metronome page."
        ),
    ),
    "tempo": (
        N_("Change the tempo to anything other than 100 per cent."),
        N_("The Tempo box sits beside Play. It changes the speed without changing the score."),
    ),
    "chorus": (
        N_("Open Practice, choose your part and press Start practicing."),
        N_(
            "Practice is in the rail on the left (Ctrl+2). Play on the keys on screen, the "
            "computer keys, a MIDI keyboard or into the microphone."
        ),
    ),
    "fork": (
        N_("Open the Tuner and play its tone, or let it listen to you."),
        N_("The Tuner is in the rail on the left (Ctrl+3). Long tone sounds the note you pick."),
    ),
    "glass": (
        N_("Zoom the score in or out (Ctrl+Plus / Ctrl+Minus)."),
        N_(
            "Smaller and Larger are on the View tab of the ribbon; Ctrl and the mouse wheel "
            "work too."
        ),
    ),
    "keep": (
        N_("Save the score (Ctrl+S) so nothing is lost on the way down."),
        N_(
            "Save is the disk at the top left, before the ribbon's tabs, and in the File menu. "
            "Export, at the top right, packs the song for the road."
        ),
    ),
}


@dataclass(frozen=True)
class Chapter(quest.Stage):
    """A stage of the story with what the desktop asks for it, and what it watches."""

    task: str
    hint: str
    probe: Probe


CHAPTERS: list[Chapter] = [
    Chapter(
        **vars(stage),
        task=WORDS[stage.key][0],
        hint=WORDS[stage.key][1],
        probe=PROBES[stage.key],
    )
    for stage in quest.STAGES
]
CHAPTER_KEYS = quest.KEYS


def _lines(pieces: tuple[str, ...]) -> str:
    return "\n".join(_(piece) for piece in pieces)


def target(window: Any, key: str) -> Target | None:
    """The control a chapter is about, for the spotlight to outline.

    A control on a page not open is reached through that page's button in the rail first.
    """

    def on_write(find: Callable[[], Target | None]) -> Callable[[], Target | None]:
        return lambda: find() if window.page == WRITE else window._nav.button_for(WRITE)

    def start() -> Target:
        """The Start of a run, or Play, which starts one too, while the ribbon is folded."""
        button = window._practice.start_button
        return button if button.isVisibleTo(window) else window._bar.play_button

    finders: dict[str, Callable[[], Target | None]] = {
        "silence": lambda: window._bar.play_button,
        "feather": on_write(lambda: window._editor),
        "eye": on_write(lambda: window._scroll),
        "stones": on_write(lambda: window._scroll),
        "crack": on_write(lambda: window._editor),
        "pulse": lambda: (
            window._metronome.start_button
            if window.page == METRONOME
            else window._bar.metronome_button
        ),
        "tempo": lambda: window._bar.tempo_box,
        "chorus": lambda: start() if window.page == PRACTICE else window._nav.button_for(PRACTICE),
        "fork": lambda: (
            window._tuner.play_button if window.page == TUNER else window._nav.button_for(TUNER)
        ),
        "glass": on_write(lambda: window.tool_button("zoom_in")),
        "keep": on_write(lambda: window.tool_button("save")),
    }
    finder = finders.get(key)
    try:
        return finder() if finder is not None else None
    except (AttributeError, RuntimeError):
        return None


def _prepare(window: Any, key: str) -> None:
    """Make a chapter's task possible.

    The note of "stones" moves only with the Move tool, so it is armed (which leaves Read for
    Edit); the zoom buttons of "glass" are on the View tab, so that tab is shown.
    """
    if key == "stones":
        editor = getattr(window, "_staff_editor", None)
        if editor is not None and editor.armed != "move":
            editor.tool("move")
        return
    if key != "glass":
        return
    button = window.tool_button("zoom_in")
    ribbon = getattr(window, "_toolbar", None)
    if button is None or ribbon is None:
        return
    for index in range(ribbon.tabs.count()):
        if ribbon.page(index).isAncestorOf(button):
            ribbon.tabs.setCurrentIndex(index)
            return


class Tutorial(QObject):
    """Runs the adventure: shows the card, watches the app and remembers progress."""

    def __init__(self, window: QMainWindow):
        super().__init__(window)
        self.window = window
        self._on_close: Callable[[], None] = self.hide
        self.card = QuestCard(window, lambda: self._on_close(), _("Close"))
        self.card.hide()
        self.spotlight = Spotlight(window)
        self.spotlight.moved = lambda rect: self.card.reposition(rect)
        self.chapter: Chapter | None = None
        self.watch = quest.Watch()
        self.menu_action: QAction | None = None
        self.restart_action: QAction | None = None
        self._poll = QTimer(self, interval=POLL_MS, timeout=self.check)
        window.installEventFilter(self)

    # --- state ------------------------------------------------------------------------

    @staticmethod
    def state() -> str:
        """Where the adventure stands: "", active, paused, declined or finished."""
        return settings.get(settings.TUTORIAL_STATE) or ""

    def _set_state(self, state: str) -> None:
        settings.put(settings.TUTORIAL_STATE, state)

    @staticmethod
    def clues() -> list[str]:
        """The keys of the chapters already solved."""
        return [k for k in settings.get_list(settings.TUTORIAL_CLUES) if k in CHAPTER_KEYS]

    def current_index(self) -> int:
        """The saved chapter's number, or 0 when none was saved."""
        key = settings.get(settings.TUTORIAL_CHAPTER) or ""
        return CHAPTER_KEYS.index(key) if key in CHAPTER_KEYS else 0

    def _dots(self, current: int) -> list[str]:
        """Each chapter's state: found, current, skipped (passed unsolved), or to come."""
        return quest.dots(self.clues(), current)

    # --- entry points ------------------------------------------------------------------

    def start_up(self) -> None:
        """Offer the adventure once, or bring back one that was in progress."""
        if not self.state():
            QTimer.singleShot(OFFER_DELAY_MS, self.offer)
        elif self.state() == "active":
            QTimer.singleShot(OFFER_DELAY_MS, self.resume)

    def offer(self) -> None:
        """The prologue, with Begin the adventure and Not now."""
        self._leave_chapter()
        content = CardContent(
            image="prologue.png",
            glyph="♪",
            kicker=_("An optional adventure · about 10 minutes"),
            title=_(QUEST_TITLE),
            story=_lines(PROLOGUE),
            primary=(_("Begin the adventure"), self.begin),
            secondary=(_("Not now"), self.decline),
        )
        self._show(content, self.decline)

    def begin(self) -> None:
        """Start from the first chapter with a clean slate."""
        settings.put(settings.TUTORIAL_CLUES, [])
        settings.put(settings.TUTORIAL_CHAPTER, CHAPTER_KEYS[0])
        self._set_state("active")
        self._begin(0)

    def resume(self) -> None:
        """Continue the chapter that was saved."""
        self._set_state("active")
        self._begin(self.current_index())

    def decline(self) -> None:
        """Hide the offer; the adventure waits in the Help menu."""
        if not self.state():
            self._set_state("declined")
        self.hide()
        self._status(_("You can start the adventure any time from Help ▸ {title}."))

    def pause(self) -> None:
        """Close on a chapter: hide the card, keep the progress."""
        self._set_state("paused")
        self.hide()
        self._status(_("The adventure is paused. Resume it any time from Help ▸ {title}."))

    def skip(self) -> None:
        """Move on to the next chapter without solving this one."""
        if self.chapter is not None:
            self._advance(CHAPTER_KEYS.index(self.chapter.key), solved=False)

    def play_from_menu(self) -> None:
        """Open the adventure from the Help menu."""
        if self.state() in ("active", "paused"):
            self.resume()
        else:
            self.offer()

    def restart(self) -> None:
        """Begin the whole adventure again."""
        settings.put(settings.TUTORIAL_CLUES, [])
        settings.put(settings.TUTORIAL_CHAPTER, CHAPTER_KEYS[0])
        self.offer()

    def hide(self) -> None:
        """Hide the card and stop watching the app."""
        self._leave_chapter()
        self.card.hide()
        self.spotlight.stop()

    def is_visible(self) -> bool:
        """Whether the card is on screen."""
        return self.card.isVisible()

    # --- chapters ------------------------------------------------------------------------

    def _begin(self, index: int) -> None:
        chapter = CHAPTERS[index]
        self.chapter = chapter
        self.watch = quest.Watch()
        self.watch.see(chapter.rule, self._probe(chapter))
        self._show_chapter(index)
        self._poll.start()

    def _show_chapter(self, index: int) -> None:
        chapter = CHAPTERS[index]
        content = CardContent(
            image=f"{chapter.key}.png",
            glyph=chapter.glyph,
            kicker=_("Chapter {n} of {total}").format(n=index + 1, total=len(CHAPTERS)),
            title=_(chapter.title),
            story=_lines(chapter.story),
            task=_(chapter.task),
            hint=_(chapter.hint),
            hint_label=_("Need a hint?"),
            progress=self._dots(index),
            secondary=(_("Skip this step"), self.skip),
        )
        self._show(content, self.pause)
        _prepare(self.window, chapter.key)
        self.spotlight.point_at(lambda: target(self.window, chapter.key))

    def _leave_chapter(self) -> None:
        self.chapter = None
        self.watch = quest.Watch()
        self._poll.stop()

    def _probe(self, chapter: Chapter) -> Any:
        try:
            return chapter.probe(self.window)
        except Exception:
            return None

    def check(self) -> None:
        """Has the reader done what the current chapter asks?"""
        chapter = self.chapter
        if chapter is None or not self.is_visible():
            return
        if self.watch.see(chapter.rule, self._probe(chapter)):
            self._advance(CHAPTER_KEYS.index(chapter.key), solved=True)

    def _advance(self, index: int, solved: bool) -> None:
        chapter = CHAPTERS[index]
        self._leave_chapter()
        if solved:
            settings.put(settings.TUTORIAL_CLUES, [*self.clues(), chapter.key])
        if index + 1 >= len(CHAPTERS):
            self._set_state("finished")
            self._finale()
            return
        nxt = index + 1
        settings.put(settings.TUTORIAL_CHAPTER, CHAPTER_KEYS[nxt])
        if not solved:
            self._begin(nxt)
            return
        content = CardContent(
            image=f"{chapter.key}.png",
            glyph=chapter.glyph,
            kicker=_("Chapter {n} of {total}").format(n=index + 1, total=len(CHAPTERS)),
            title=_("Skill learned!"),
            story=_lines(chapter.clue),
            progress=self._dots(index + 1),
            primary=(_("Follow the clue"), lambda: self._begin(nxt)),
        )
        self._show(content, self.pause)

    def _finale(self) -> None:
        found = len(self.clues())
        content = CardContent(
            image="finale.png",
            glyph="✦",
            kicker=n_(
                "You learned {n} skill of {total}", "You learned {n} skills of {total}", found
            ).format(n=found, total=len(CHAPTERS)),
            title=_("Orpheus is ready!"),
            story=_lines(FINALE),
            progress=self._dots(len(CHAPTERS)),
            primary=(_("The end"), self.hide),
        )
        self._show(content, self.hide)

    # --- the card --------------------------------------------------------------------------

    def _show(self, content: CardContent, on_close: Callable[[], None]) -> None:
        """Show the card with new content; closing it calls ``on_close``."""
        self._on_close = on_close
        self.spotlight.stop()
        self.card.avoid = None
        self.card.set_content(content)
        self.card.show()
        self.card.raise_()

    def _status(self, text: str) -> None:
        self.window.flash(text.format(title=_(QUEST_TITLE)))

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt's name
        """Keep the card in its corner while the window is resized."""
        if watched is self.window and event.type() == QEvent.Type.Resize and self.is_visible():
            self.card.reposition()
            self.spotlight.setGeometry(self.window.rect())
        return False

    # --- menu ----------------------------------------------------------------------------------

    def add_menu_actions(self, menu: QMenu) -> None:
        """Help ▸ <the adventure> (begin or resume); Restart only once it is under way."""
        title = _(QUEST_TITLE).replace("&", "&&")
        self.menu_action = QAction(title, menu)
        self.menu_action.triggered.connect(lambda *_args: self.play_from_menu())
        self.restart_action = QAction(_("Restart the Adventure"), menu)
        self.restart_action.triggered.connect(lambda *_args: self.restart())
        menu.addAction(self.menu_action)
        menu.addAction(self.restart_action)
        menu.aboutToShow.connect(self._update_menu)
        self._update_menu()

    def _update_menu(self) -> None:
        playing = self.state() in ("active", "paused")
        self.menu_action.setStatusTip(
            _("Resume the adventure where you left it")
            if playing
            else _("A short adventure through Euterpes' features")
        )
        # Before the adventure has begun both entries would do the same; show Restart only
        # when there is progress to start over from.
        self.restart_action.setVisible(playing)
