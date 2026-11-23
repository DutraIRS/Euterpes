"""Orpheus' Journey: an optional adventure that teaches Euterpes.

Orpheus means to walk into Hades to bring back Eurydice, and he asks the help of the Muse
Euterpe. She trains him through the program itself: each chapter is one skill.

Each chapter points at one feature. The program notices when the reader has really used it
(playback started, the text edited, a note dragged…) by looking at the window while a chapter
is open, so there is never an "I did it" button. Solving a chapter reveals the clue that leads
to the next one. Progress lives in the settings: the adventure is offered once, at the first
start, and can be resumed or restarted from the Help menu.

The story is kept in short pieces for translators, and translated when shown.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMainWindow, QMenu

from euterpes import settings
from euterpes.core.transport import TransportState
from euterpes.i18n import N_, _, n_
from euterpes.ui.nav_rail import METRONOME, PRACTICE, TUNER
from euterpes.ui.quest_card import CardContent, QuestCard, Spotlight, Target

OFFER_DELAY_MS = 900
POLL_MS = 400

QUEST_TITLE = N_("Orpheus' Journey")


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


def _grew(before: Any, peak: Any, now: Any) -> bool:
    """A value rose above its start and came back down: something was broken and mended."""
    return (
        now is not None
        and before is not None
        and peak is not None
        and peak > before
        and now <= before
    )


def _changed(before: Any, peak: Any, now: Any) -> bool:
    return now != before


def _on(before: Any, peak: Any, now: Any) -> bool:
    return bool(now)


Probe = Callable[[Any], Any]


# --- the story -------------------------------------------------------------------------------


@dataclass(frozen=True)
class Chapter:
    """One step of the practice: a story, a task, and how to tell it was done."""

    key: str
    glyph: str
    title: str
    story: tuple[str, ...]
    task: str
    hint: str
    clue: tuple[str, ...]
    probe: Probe
    solved: Callable[[Any, Any, Any], bool]


CHAPTERS: list[Chapter] = [
    Chapter(
        "silence",
        "♪",
        N_("The Silent Strings"),
        (
            N_("“The strings have gone quiet,” says Euterpe."),
            N_("“Tonight they must sing. Only a listener can wake them.”"),
        ),
        N_("Press Play and let the old song sound, just to hear the strings again."),
        N_("Play is at the left of the bar along the bottom of the window, or press Ctrl+Space."),
        (N_("The strings wake one by one, like birds at dawn. The first skill is yours."),),
        _playing,
        _on,
    ),
    Chapter(
        "feather",
        "✎",
        N_("The Tuning of the Lyre"),
        (N_("“A lyre holds its tune only if you dare to touch it,” says Euterpe."),),
        N_("Edit the music: change any note in the text, like d4 to e4."),
        N_("The music is the text on the left. Pause a moment after typing; the score follows."),
        (N_("Your note glows. The second skill hums back, in tune."),),
        _text,
        _changed,
    ),
    Chapter(
        "eye",
        "◉",
        N_("The Eye of the Ferryman"),
        (
            N_("“Charon watches every note,” says Euterpe. “Show him you see them too.”"),
            N_("“Point at one with your eye, and the other answers.”"),
        ),
        N_("Click a note in the score: its text lights up in the editor."),
        N_("Click any notehead in the score on the right."),
        (N_("Where you clicked, the staves ripple, and the third skill surfaces."),),
        _note_clicks,
        _changed,
    ),
    Chapter(
        "stones",
        "↕",
        N_("The Stepping Stones of the Styx"),
        (
            N_("“The river is crossed on stones,” says Euterpe. “Some lie out of place.”"),
            N_("“Lift one with your hand and set it where it sings.”"),
        ),
        N_("Drag a note up or down on the staff to change it."),
        N_(
            "Press on a notehead, move the mouse up or down and let go. The text changes "
            "with it, and Ctrl+Z puts it back."
        ),
        (N_("The stone settles with a clear note. The fourth skill is yours."),),
        _staff_edits,
        _changed,
    ),
    Chapter(
        "crack",
        "!",
        N_("The Cracked Lyre"),
        (
            N_(
                "“A lyre cracked in its wood goes false before the throne,” Euterpe warns. "
                "“Mend it now.”"
            ),
        ),
        N_("Break a note (type zz4 in the text), then mend the text again."),
        N_(
            "What cannot be read is underlined in the text; rest the mouse on it to read why. "
            "The warning sign in the bottom bar jumps to it."
        ),
        (N_("The wood closes under the golden thread, and the fifth skill is yours."),),
        _problems,
        _grew,
    ),
    Chapter(
        "pulse",
        "⏱",
        N_("The Heartbeat of Eurydice"),
        (N_("“Down there you will walk to a heartbeat,” says Euterpe. “Learn to keep it.”"),),
        N_("Turn on the metronome."),
        N_(
            "The Metronome button beside the tempo, in the bottom bar, starts and stops it; "
            "its arrow opens the Metronome page."
        ),
        (N_("Click by click, the sixth skill settles into your hands."),),
        _metronome,
        _on,
    ),
    Chapter(
        "tempo",
        "⏩",
        N_("The Rivers of Time"),
        (
            N_(
                "“Below, time pools and rushes like the rivers,” says Euterpe. "
                "“Slow it to hear inside it; speed it up to feel it fly.”"
            ),
        ),
        N_("Change the tempo to anything other than 100 per cent."),
        N_("The Tempo box sits beside Play. It changes the speed without changing the score."),
        (N_("Time bends like water, and the seventh skill is yours."),),
        _tempo,
        _changed,
    ),
    Chapter(
        "chorus",
        "♫",
        N_("The Chorus of Shades"),
        (
            N_("“The shades sing only with those who keep their part,” says Euterpe."),
            N_("“Let them sing the rest, and play yours.”"),
        ),
        N_("Open Practice, choose your part and press Start practicing."),
        N_(
            "Practice is in the rail on the left (Ctrl+2). Play on the keys on screen, the "
            "computer keys, a MIDI keyboard or into the microphone."
        ),
        (N_("The shades answer your notes. The eighth skill is yours."),),
        _practicing,
        _on,
    ),
    Chapter(
        "fork",
        "⑂",
        N_("Apollo's Tuning Fork"),
        (N_("“Apollo tunes his lyre to one true note,” says Euterpe. “Hear it, then match it.”"),),
        N_("Open the Tuner and play its tone, or let it listen to you."),
        N_("The Tuner is in the rail on the left (Ctrl+3). Play tone sounds the note you pick."),
        (N_("The fork hums, and your string hums with it. The ninth skill is yours."),),
        _tuning,
        _on,
    ),
    Chapter(
        "glass",
        "🔍",
        N_("The Lamp of Hermes"),
        (N_("“The way down is dim,” Euterpe murmurs. “Hermes lends his lamp. Look closer.”"),),
        N_("Zoom the score in or out (Ctrl+plus / Ctrl+minus)."),
        N_(
            "Smaller and Larger are on the View tab of the ribbon; Ctrl and the mouse wheel "
            "work too."
        ),
        (N_("The staff grows wide as the road to Tartarus. On it waits the tenth skill."),),
        _zoom,
        _changed,
    ),
    Chapter(
        "keep",
        "💾",
        N_("The Descent"),
        (N_("“The gate is open. Go,” says Euterpe, her voice thinning into song."),),
        N_("Save the score (Ctrl+S) so nothing is lost on the way down."),
        N_(
            "Save is the disk at the top right of the window, and in the File menu. Export "
            "packs the song for the road."
        ),
        (
            N_(
                "The song is safe on the page. Night falls; the lyre hums on Orpheus' back as "
                "he steps onto the long stair."
            ),
        ),
        _saves,
        _changed,
    ),
]
CHAPTER_KEYS = [chapter.key for chapter in CHAPTERS]

PROLOGUE = (
    N_(
        "Orpheus means to walk into Hades and bring back Eurydice. He asks the help "
        "of the Muse Euterpe, and she answers from the strings of his own lyre."
    ),
    N_(
        "“Practice first,” she says. “Each skill hides in a corner of this program. Learn "
        "them all before nightfall, and Hades itself will listen to you.”"
    ),
)
FINALE = (
    N_("The last skill is learned. The lyre rings like a bell, and the road to Hades lies open."),
    N_(
        "“Sing, and she will follow,” says Euterpe. “But do not look back until you "
        "are both in the light.”"
    ),
    N_(
        "“One more thing, singer. Euterpes, the name of this program, means ‘of Euterpe.’ "
        "Wherever music is written, heard and practiced, it is mine.”"
    ),
)


def _lines(pieces: tuple[str, ...]) -> str:
    return "\n".join(_(piece) for piece in pieces)


def target(window: Any, key: str) -> Target | None:
    """The control a chapter is about, for the spotlight to outline."""
    finders: dict[str, Callable[[], Target | None]] = {
        "silence": lambda: window._bar.play_button,
        "feather": lambda: window._editor,
        "eye": lambda: window._scroll,
        "stones": lambda: window._scroll,
        "crack": lambda: window._editor,
        "pulse": lambda: (
            window._metronome.start_button
            if window.page == METRONOME
            else window._bar.metronome_button
        ),
        "tempo": lambda: window._bar.tempo_box,
        "chorus": lambda: (
            window._practice.start_button
            if window.page == PRACTICE
            else window._nav.button_for(PRACTICE)
        ),
        "fork": lambda: (
            window._tuner.play_button if window.page == TUNER else window._nav.button_for(TUNER)
        ),
        "glass": lambda: window.tool_button("zoom_in"),
        "keep": lambda: window.tool_button("save"),
    }
    finder = finders.get(key)
    try:
        return finder() if finder is not None else None
    except (AttributeError, RuntimeError):
        return None


def _prepare(window: Any, key: str) -> None:
    """Make the control a chapter is about visible: the zoom buttons are on the View tab."""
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
        self.baseline: Any = None
        self.peak: Any = None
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
        found = set(self.clues())
        return [
            "found"
            if key in found
            else "current"
            if i == current
            else "skipped"
            if i < current
            else ""
            for i, key in enumerate(CHAPTER_KEYS)
        ]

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
        self.baseline = self.peak = self._probe(chapter)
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
        self.baseline = self.peak = None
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
        now = self._probe(chapter)
        if self.baseline is None:
            self.baseline = now
        if isinstance(self.peak, int | float) and isinstance(now, int | float):
            self.peak = max(self.peak, now)
        try:
            solved = chapter.solved(self.baseline, self.peak, now)
        except Exception:
            solved = False
        if solved:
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
        """Help ▸ <the adventure> (begin or resume) and Restart the Adventure."""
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
        self.restart_action.setEnabled(playing or self.state() == "finished")
