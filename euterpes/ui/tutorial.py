"""Orpheus Prepares: an optional adventure that teaches Euterpes.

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

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QAction, QColor
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QToolButton,
    QVBoxLayout,
)

from euterpes import settings
from euterpes.core.transport import TransportState
from euterpes.i18n import N_, _, n_
from euterpes.ui import theme

OFFER_DELAY_MS = 900
POLL_MS = 400
MARGIN = 16

QUEST_TITLE = N_("Orpheus Prepares")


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
    return bool(settings.get(settings.METRONOME_ON))


def _tempo(window: Any) -> int:
    return window._bar.tempo


def _practising(window: Any) -> bool:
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
        N_("Press Play and let the minuet sound, just to hear the strings again."),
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
        N_("The Crack in the String"),
        (N_("“A cracked string fails in front of the throne,” Euterpe warns. “Mend it now.”"),),
        N_("Break a note (type zz4 in the text), then mend the text again."),
        N_(
            "What cannot be read is underlined in the text; rest the mouse on it to read why. "
            "The warning sign in the bottom bar jumps to it."
        ),
        (N_("The string rings true again, and the fifth skill is yours."),),
        _problems,
        _grew,
    ),
    Chapter(
        "pulse",
        "⏱",
        N_("The Heartbeat of Eurydice"),
        (N_("“Down there you will walk to a heartbeat,” says Euterpe. “Learn to keep it.”"),),
        N_("Turn on the click of the metronome."),
        N_("The Click button with the metronome sits beside the tempo, in the bottom bar."),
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
        N_("Open Practise, choose your part and press Start."),
        N_(
            "Practise is in the rail on the left (Ctrl+2). Play on the keys on screen, the "
            "computer keys, a MIDI keyboard or into the microphone."
        ),
        (N_("The shades answer your notes. The eighth skill is yours."),),
        _practising,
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
        N_("The magnifying glasses are in the toolbar; Ctrl and the mouse wheel work too."),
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
        N_("Save is in the toolbar and the File menu. Export packs the song for the road."),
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
        "“Practise first,” she says. “Each skill hides in a corner of this program. Learn "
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
        "Wherever music is written, heard and practised, it is mine.”"
    ),
)


def _lines(pieces: tuple[str, ...]) -> str:
    return "\n".join(_(piece) for piece in pieces)


class TutorialCard(QFrame):
    """A lower-right card that never grabs focus or blocks the editor."""

    def __init__(self, window: QMainWindow) -> None:
        super().__init__(window)
        self.setObjectName("TutorialCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedWidth(360)
        self.apply_style()
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(26)
        shadow.setOffset(0, 5)
        shadow.setColor(QColor(0, 0, 0, 65))
        self.setGraphicsEffect(shadow)

        self._column = QVBoxLayout(self)
        self._column.setContentsMargins(16, 14, 16, 14)
        self._column.setSpacing(6)

        self._kicker = QLabel()
        self._kicker.setObjectName("TutorialKicker")
        self._title = QLabel()
        self._title.setObjectName("TutorialTitle")
        self._story = QLabel()
        self._story.setWordWrap(True)
        self._task = QLabel()
        self._task.setWordWrap(True)
        self._task.setObjectName("TutorialTask")
        self._task.hide()
        self._hint = QPushButton()
        self._hint.setObjectName("TutorialHint")
        self._hint.setCheckable(True)
        self._hint.clicked.connect(self._toggle_hint)
        self._hint.hide()
        self._hint_text = QLabel()
        self._hint_text.setWordWrap(True)
        self._hint_text.hide()
        self._dots = QLabel()
        self._buttons = QHBoxLayout()
        self._buttons.setSpacing(8)

        for widget in (
            self._kicker,
            self._title,
            self._story,
            self._task,
            self._hint,
            self._hint_text,
            self._dots,
        ):
            self._column.addWidget(widget)
        self._column.addLayout(self._buttons)

        close = QToolButton()
        close.setText("×")
        close.setAccessibleName(_("Close"))
        close.setToolTip(_("Close"))
        close.setObjectName("TutorialClose")
        close.clicked.connect(self._closed)
        top = QHBoxLayout()
        top.addWidget(self._title, 1)
        top.addWidget(close, 0, Qt.AlignmentFlag.AlignTop)
        self._column.removeWidget(self._title)
        self._column.insertLayout(1, top)

    def apply_style(self) -> None:
        """Take the colours of the current theme."""
        current = theme.current()
        self.setStyleSheet(
            "QFrame#TutorialCard {"
            f"background: {current.surface}; color: {current.text};"
            f"border: 1px solid {current.border}; border-radius: 8px;}}"
            "QLabel {border: none; background: transparent;}"
            f"QLabel#TutorialKicker {{color: {current.text_muted}; font-size: 11px;}}"
            "QLabel#TutorialTitle {font-weight: 600; font-size: 15px;}"
            "QLabel#TutorialTask {font-weight: 600;}"
            "QPushButton#TutorialHint, QToolButton#TutorialClose {"
            f"color: {current.text_muted}; background: transparent; border: none;"
            "text-decoration: underline;}"
            "QToolButton#TutorialClose {font-size: 18px; text-decoration: none; padding: 0 4px;}"
            "QPushButton#TutorialPrimary {"
            f"background: {current.accent}; color: {current.on_accent}; border: none;"
            "padding: 6px 12px; border-radius: 4px;}"
        )

    def _toggle_hint(self) -> None:
        self._hint_text.setVisible(self._hint.isChecked())

    def _closed(self) -> None:
        self.hide()
        if self.on_close is not None:
            self.on_close()

    on_close: Callable[[], None] | None = None
    primary_slot: Callable[[], None] | None = None

    def set_content(
        self,
        kicker: str,
        title: str,
        story: str,
        task: str | None = None,
        hint: str | None = None,
        hint_label: str | None = None,
        dots: str | None = None,
        primary: tuple[str, Callable[[], None]] | None = None,
        secondary: tuple[str, Callable[[], None]] | None = None,
        on_close: Callable[[], None] | None = None,
    ) -> None:
        """Fill the card and show it. Story may contain blank lines between paragraphs."""
        self.on_close = on_close
        self.apply_style()
        self._kicker.setText(kicker)
        self._title.setText(title)
        self._story.setText(story)
        self._task.setText(task or "")
        self._task.setVisible(task is not None)
        self._hint.setText(hint_label or "")
        self._hint.setVisible(hint is not None)
        self._hint.setChecked(False)
        self._hint_text.setText(hint or "")
        self._hint_text.setVisible(False)
        self._dots.setText(dots or "")
        self._dots.setVisible(dots is not None)
        while self._buttons.count():
            item = self._buttons.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        buttons: list[tuple[str, object, str]] = [
            *(((*primary, "primary"),) if primary else ()),
            *(((*secondary, "secondary"),) if secondary else ()),
        ]
        for text, slot, kind in buttons:
            button = QPushButton(text)
            button.setObjectName("TutorialPrimary" if kind == "primary" else "")
            button.clicked.connect(slot)
            self._buttons.addWidget(button)
        self._buttons.addStretch(1)
        self.adjustSize()
        self.show()
        self.reposition()

    def reposition(self) -> None:
        """Keep the card at the lower-right of its owner."""
        window = self.window()
        self.adjustSize()
        self.move(
            window.width() - self.width() - MARGIN,
            window.height() - self.height() - MARGIN,
        )
        self.raise_()


class Tutorial(QObject):
    """Runs the adventure: shows the card, watches the app and remembers progress."""

    def __init__(self, window: QMainWindow):
        super().__init__(window)
        self.window = window
        self.card = TutorialCard(window)
        self.card.hide()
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

    def _dots(self, current: int) -> str:
        found = set(self.clues())
        return "  ".join(
            "●" if key in found else "◐" if i == current else "○"
            for i, key in enumerate(CHAPTER_KEYS)
        )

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
        self._show(
            kicker=_("An optional adventure · about 10 minutes"),
            title=_(QUEST_TITLE),
            story=_lines(PROLOGUE),
            primary=(_("Begin the adventure"), self.begin),
            secondary=(_("Not now"), self.decline),
            on_close=self.decline,
        )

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
        self._show(
            kicker=_("Chapter {n} of {total}").format(n=index + 1, total=len(CHAPTERS)),
            title=_(chapter.title),
            story=_lines(chapter.story),
            task=_(chapter.task),
            hint=_(chapter.hint),
            hint_label=_("Need a hint?"),
            dots=self._dots(index),
            secondary=(_("Skip this step"), self.skip),
            on_close=self.pause,
        )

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
        self._show(
            kicker=_("Chapter {n} of {total}").format(n=index + 1, total=len(CHAPTERS)),
            title=_("Skill learned!"),
            story=_lines(chapter.clue),
            dots=self._dots(index),
            primary=(_("Follow the clue"), lambda: self._begin(nxt)),
            on_close=self.pause,
        )

    def _finale(self) -> None:
        found = len(self.clues())
        self._show(
            kicker=n_(
                "You learned {n} skill of {total}", "You learned {n} skills of {total}", found
            ).format(n=found, total=len(CHAPTERS)),
            title=_("Orpheus is ready!"),
            story=_lines(FINALE),
            dots=self._dots(len(CHAPTERS)),
            primary=(_("The end"), self.hide),
            on_close=self.hide,
        )

    # --- the card --------------------------------------------------------------------------

    def _show(self, **content: Any) -> None:
        self.card.set_content(**content)
        self.card.reposition()

    def _status(self, text: str) -> None:
        self.window.flash(text.format(title=_(QUEST_TITLE)))

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 - Qt's name
        """Keep the card in its corner while the window is resized."""
        if watched is self.window and event.type() == QEvent.Type.Resize and self.is_visible():
            self.card.reposition()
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
