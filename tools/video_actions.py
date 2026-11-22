"""What a video can do on screen, by id: each action is one function of the stage.

An action acts through the stage (move the pointer, click, drag, press keys, let time pass),
so everything shown goes through the program's own code paths. It may take less time than the
narration of its step; the stage lets the picture run on until the words are done.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QPointF, Qt

if TYPE_CHECKING:
    from tools.video_stage import Stage

ZOOM = 13
"""Pixels per staff space in the videos: a little larger than usual, so it reads at small sizes."""

Action = Callable[..., None]
ACTIONS: dict[str, Action] = {}
"""Every action, by the id scripts use."""


def action(function: Action) -> Action:
    """Register a function as an action under its own name."""
    ACTIONS[function.__name__] = function
    return function


# Finding things -------------------------------------------------------------------------------


def note_events(stage: Stage) -> list[Any]:
    """The written events that hold notes, in order."""
    return [event for event in stage.window._document.score.events() if event.notes]


def head(stage: Stage, index: int) -> QPointF:
    """Where the head of the note-event with this number is, in the score view's pixels."""
    view = stage.window._view
    event = note_events(stage)[index]
    for box, event_id, note in view.layout.targets:
        if event_id == event.id and note is not None:
            return QPointF((box.left + box.right) / 2, (box.top + box.bottom) / 2) * view.zoom
    raise LookupError(f"no head for note {index}")


def show(stage: Stage, point: QPointF) -> None:
    """Scroll the score so a point of the view is on screen."""
    stage.window._scroll.ensureVisible(round(point.x()), round(point.y()), 80, 80)
    stage.wait(0.05)


# The Write page -----------------------------------------------------------------------------


@action
def idle(stage: Stage) -> None:
    """Do nothing: the picture runs on."""


@action
def point_at_text(stage: Stage) -> None:
    """Rest the pointer on the text of the score."""
    stage.move_to(stage.point(stage.window._editor, 0.5, 0.35), 0.8)


@action
def point_at_staff(stage: Stage) -> None:
    """Rest the pointer on the staff."""
    stage.move_to(stage.point(stage.window._scroll, 0.5, 0.3), 0.8)


@action
def type_note(stage: Stage, index: int, text: str) -> None:
    """Select the written note and type something else over it; the staff follows."""
    window = stage.window
    event = note_events(stage)[index]
    stage.move_to(stage.point(window._editor, 0.5, 0.4), 0.7)
    window._editor.select_span(event.span.start, event.span.end)
    window._editor.setFocus()
    stage.wait(0.7)
    for letter in text:
        key = getattr(Qt.Key, f"Key_{letter.upper()}")
        stage.key(window._editor, key, text=letter)
        window._reread_now()
        stage.wait(0.2)


@action
def click_note(stage: Stage, index: int) -> None:
    """Click a note on the staff: the text shows where it is written."""
    view = stage.window._view
    local = head(stage, index)
    show(stage, local)
    stage.press(view, local)
    stage.release(view)
    stage.wait(0.5)


@action
def play(stage: Stage, seconds: float = 0.0) -> None:
    """Press play and let the music run for some seconds, or to the end of the step."""
    stage.click(stage.window._bar.play_button)
    stage.wait(seconds or stage.remaining())


@action
def stop(stage: Stage) -> None:
    """Press stop."""
    stage.click(stage.window._bar._stop)


# Editing on the staff ---------------------------------------------------------------------------


@action
def hide_text(stage: Stage) -> None:
    """Slide the text away so the staff has the room."""
    stage.window.show_text_panel(False)
    stage.wait(0.6)
    stage.window._view.set_zoom(ZOOM)
    stage.wait(0.4)


@action
def drag_note(stage: Stage, index: int, steps: int) -> None:
    """Drag a note head up (or down, with negative steps) the staff, and let go."""
    view = stage.window._view
    start = head(stage, index)
    show(stage, start)
    stage.press(view, start)
    stage.drag(view, start - QPointF(0, steps * view.zoom / 2), 1.3)
    stage.wait(0.3)
    stage.release(view)
    stage.wait(0.6)


@action
def choose_symbol(stage: Stage, index: int, commands: list[str]) -> None:
    """Click a note, then one or more symbols of the palette."""
    window = stage.window
    click_note(stage, index)
    buttons = {button.symbol.command: button for button in window._palette._buttons}
    for command in commands:
        stage.click(buttons[command])
        stage.wait(0.5)


@action
def select_rectangle(stage: Stage, first: int, last: int) -> None:
    """Drag a rectangle round several notes."""
    view = stage.window._view
    left, right = head(stage, first), head(stage, last)
    top = min(left.y(), right.y()) - 3.2 * view.zoom
    bottom = max(left.y(), right.y()) + 3.2 * view.zoom
    show(stage, QPointF(left.x(), top))
    stage.press(view, QPointF(left.x() - 1.6 * view.zoom, top))
    stage.drag(view, QPointF(right.x() + 1.6 * view.zoom, bottom), 1.4)
    stage.wait(0.2)
    stage.release(view)
    stage.wait(0.6)


@action
def arrow(stage: Stage, key: str, times: int = 1, octave: bool = False) -> None:
    """Press an arrow key on the staff, with Ctrl for an octave."""
    view = stage.window._view
    modifier = Qt.KeyboardModifier.ControlModifier if octave else Qt.KeyboardModifier.NoModifier
    for _ in range(times):
        stage.key(view, getattr(Qt.Key, f"Key_{key}"), modifier)
        stage.wait(0.35)


@action
def undo(stage: Stage, times: int = 1) -> None:
    """Press the undo button."""
    for _ in range(times):
        stage.click(stage.window.tool_button("undo"))
        stage.window._reread_now()
        stage.wait(0.6)


# Practicing ---------------------------------------------------------------------------------


@action
def open_page(stage: Stage, page: str) -> None:
    """Click a page of the navigation rail: write, practice, tuner or library."""
    from euterpes.ui.nav_rail import LIBRARY, PRACTICE, TUNER, WRITE

    index = {"write": WRITE, "practice": PRACTICE, "tuner": TUNER, "library": LIBRARY}[page]
    stage.click(stage.window._nav.button_for(index))
    stage.wait(0.5)


@action
def switch(stage: Stage, name: str, on: bool = True) -> None:
    """Click a switch or choice of the practice panel until it is as wanted."""
    box = getattr(stage.window._panel, f"_{name}")
    if box.isChecked() != on:
        stage.click(box)
    else:
        stage.move_to(stage.point(box, 0.2, 0.5), 0.6)
    stage.wait(0.4)


@action
def start_practice(stage: Stage) -> None:
    """Click Start practicing."""
    stage.click(stage.window._panel._start)
    stage.wait(0.4)


def press_key(stage: Stage, pitch: int, seconds: float = 0.12) -> None:
    """Press a key of the on-screen keyboard with the pointer, and let go."""
    keyboard = stage.window._keyboard
    rect = keyboard.key_rect(pitch)
    local = QPointF(
        rect.center().x(), rect.height() * (0.35 if pitch % 12 in (1, 3, 6, 8, 10) else 0.7)
    )
    stage.press(keyboard, local)
    stage.wait(seconds)
    stage.release(keyboard)


def awaited(stage: Stage) -> list[int]:
    """The keys the music waits for now."""
    return sorted(stage.window._practice._practice.hints)


@action
def wait_and_play(stage: Stage, notes: int, wrong: list[int] | None = None) -> None:
    """Play the notes the music waits for, one at a time; some of them are the wrong key."""
    wrong = wrong or []
    for number in range(notes):
        stage.wait(0.25)
        keys = awaited(stage)
        if not keys:
            break
        if number in wrong:
            press_key(stage, max(keys) + 1 if max(keys) + 1 not in keys else max(keys) + 2)
            stage.wait(0.3)
            keys = awaited(stage)
        for pitch in keys:
            press_key(stage, pitch)


@action
def tempo_play(stage: Stage, plan: list[str]) -> None:
    """Play along in tempo: each note on time, late, wrong or left out, as the plan says."""
    window = stage.window
    notes = [n for n in window._player.notes if n.staff == 0]
    late = 0.2
    for note, how in zip(notes, plan, strict=False):
        due = note.start + (late if how == "late" else 0.0)
        while window._player.position() < due and window._player.playing:
            stage.wait(1 / 30)
        if how == "skip":
            continue
        pitch = note.pitch + (1 if how == "wrong" else 0)
        stage.mouse = stage.point(window._keyboard, 0.5, 0.5)
        keyboard = window._keyboard
        rect = keyboard.key_rect(pitch)
        stage.mouse = stage.window_point(keyboard, rect.center())
        stage.pulse()
        keyboard._press(pitch)
        stage.wait(0.1)
        keyboard._release(pitch)


@action
def finish_practice(stage: Stage, wait: float = 3.0) -> None:
    """Let the run end by itself, or press Stop, and show the summary."""
    panel = stage.window._panel
    stage.wait(wait)
    if panel._start.property("running"):
        stage.click(panel._start)
    stage.wait(0.6)


# The tuner --------------------------------------------------------------------------------------


@action
def tuner_listen(stage: Stage) -> None:
    """Click Listen: the tuner opens the (synthetic) microphone."""
    stage.click(stage.window._tuner._listen)


@action
def sweep(stage: Stage, note: int, from_cents: float, seconds: float, wobble: float = 4.0) -> None:
    """Play a note to the microphone that starts out of tune and settles on the pitch."""
    import math

    from euterpes.core.tuning import frequency_of

    def each(progress: float) -> None:
        cents = from_cents * (1 - progress) ** 2 + wobble * (1 - progress) * math.sin(progress * 40)
        stage.mic.frequency = frequency_of(note + cents / 100)

    stage.wait(seconds, each)


@action
def hold_note(stage: Stage, note: int, seconds: float) -> None:
    """Keep playing a note exactly in tune."""
    from euterpes.core.tuning import frequency_of

    stage.mic.frequency = frequency_of(note)
    stage.wait(seconds)


@action
def quiet(stage: Stage, seconds: float = 0.5) -> None:
    """Stop playing to the microphone."""
    stage.mic.frequency = None
    stage.wait(seconds)


@action
def tuner_tone(stage: Stage, on: bool = True, seconds: float = 0.0) -> None:
    """Click Play tone or Stop tone."""
    stage.click(stage.window._tuner._play)
    stage.wait(seconds or stage.remaining())


@action
def tuner_stop(stage: Stage) -> None:
    """Click Stop listening: the session goes into the history."""
    stage.mic.frequency = None
    stage.click(stage.window._tuner._listen)
    stage.wait(0.8)


@action
def point_at_history(stage: Stage) -> None:
    """Move the pointer over the history of sessions."""
    tuner = stage.window._tuner
    stage.move_to(stage.point(tuner.sessions, 0.5, 0.5), 0.9)


# The library and importing -----------------------------------------------------------------


@action
def choose_piece(stage: Stage, slug: str) -> None:
    """Click a piece in the library tree."""
    page = stage.window._library_page
    tree = page._tree
    found = tree.findItems(slug, Qt.MatchFlag.MatchExactly | Qt.MatchFlag.MatchRecursive, 0)
    item = next(
        (node for node in _items(tree) if node.data(0, Qt.ItemDataRole.UserRole) == slug),
        None,
    )
    assert (item is not None and not found) or item is not None
    rect = tree.visualItemRect(item)
    stage.move_to(stage.window_point(tree.viewport(), QPointF(rect.center())), 0.9)
    stage.pulse()
    tree.setCurrentItem(item)
    stage.wait(0.5)


def _items(tree: Any) -> list[Any]:
    from PySide6.QtWidgets import QTreeWidgetItemIterator

    found = []
    walker = QTreeWidgetItemIterator(tree)
    while walker.value() is not None:
        found.append(walker.value())
        walker += 1
    return found


@action
def open_piece(stage: Stage) -> None:
    """Click Open to practice."""
    stage.click(stage.window._library_page._open_button)
    stage.wait(0.8)


@action
def import_file(stage: Stage, name: str) -> None:
    """Point at Import, then bring in a file of the project's test music."""
    from pathlib import Path

    button = stage.window.tool_button("import")
    stage.move_to(stage.point(button), 0.9)
    stage.pulse()
    stage.wait(0.3)
    stage.window.import_path(Path(__file__).resolve().parents[1] / "tests" / "fixtures" / name)
    stage.wait(0.8)
